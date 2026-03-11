"""
Clinical Trial Matching Service
Orchestrates the matching pipeline and persists results
"""
from typing import Dict, Any, List
from datetime import datetime
import structlog

from app.db.models import HealthcareEvent, TrialMatch, AgentMemory
from app.db.mongo_client import mongodb_client
from app.graph.langgraph_flow import matching_workflow

logger = structlog.get_logger()


class MatchingService:
    """Service for orchestrating trial matching"""
    
    async def process_event(self, event: HealthcareEvent) -> List[TrialMatch]:
        """
        Process a healthcare event and generate trial matches
        
        Args:
            event: Healthcare event to process
            
        Returns:
            List of trial matches
        """
        try:
            logger.info(
                "Processing event",
                event_type=event.event_type,
                patient_id=event.patient_id
            )
            
            # Run matching workflow
            result = await matching_workflow.run(event)
            
            # Check for errors
            if result.get("errors"):
                logger.error(
                    "Workflow errors",
                    errors=result["errors"],
                    patient_id=event.patient_id
                )
            
            # Persist matches
            matches = await self._persist_matches(result)
            
            # Store agent memory
            await self._store_agent_memory(result)
            
            # Mark event as processed
            await mongodb_client.events.update_one(
                {"_id": event.dict().get("_id")},
                {"$set": {"processed": True}}
            )
            
            logger.info(
                "Event processed",
                patient_id=event.patient_id,
                num_matches=len(matches)
            )
            
            return matches
            
        except Exception as e:
            logger.error("Event processing failed", error=str(e))
            raise
    
    async def _persist_matches(self, workflow_result: Dict[str, Any]) -> List[TrialMatch]:
        """Persist trial matches to database"""
        matches = []
        
        for match_data in workflow_result.get("matches", []):
            try:
                # Create TrialMatch model
                trial_match = TrialMatch(
                    patient_id=match_data["patient_id"],
                    trial_id=match_data["trial_id"],
                    score=match_data["score"],
                    status=match_data["status"],
                    explanation=match_data["explanation"],
                    reasoning_steps=match_data.get("reasoning_steps", []),
                    inclusion_met=match_data.get("inclusion_met", []),
                    exclusion_violated=match_data.get("exclusion_violated", [])
                )
                
                # Upsert to database
                # Separate created_at from the update to avoid conflict
                match_dict = trial_match.dict()
                created_at = match_dict.pop("created_at")  # Remove from $set

                await mongodb_client.trial_matches.update_one(
                    {
                        "patient_id": trial_match.patient_id,
                        "trial_id": trial_match.trial_id
                    },
                    {
                        "$set": match_dict,
                        "$setOnInsert": {"created_at": created_at}
                    },
                    upsert=True
                )
                
                matches.append(trial_match)
                
            except Exception as e:
                logger.error(
                    "Failed to persist match",
                    error=str(e),
                    match_data=match_data
                )
        
        return matches
    
    async def _store_agent_memory(self, workflow_result: Dict[str, Any]):
        """Store agent reasoning in memory collection"""
        try:
            patient_id = workflow_result.get("patient_id")
            
            # Store event interpretation
            if workflow_result.get("event_interpretation"):
                memory = AgentMemory(
                    patient_id=patient_id,
                    agent_name="EventInterpretationAgent",
                    reasoning=str(workflow_result["event_interpretation"]),
                    decision=workflow_result["event_interpretation"]
                )
                await mongodb_client.agent_memory.insert_one(memory.dict())
            
            # Store eligibility evaluations
            for eligibility in workflow_result.get("eligibility_results", []):
                memory = AgentMemory(
                    patient_id=patient_id,
                    trial_id=eligibility.get("trial_id"),
                    agent_name="EligibilityReasoningAgent",
                    reasoning=eligibility.get("reasoning", ""),
                    decision={
                        "eligible": eligibility.get("eligible"),
                        "confidence": eligibility.get("confidence")
                    }
                )
                await mongodb_client.agent_memory.insert_one(memory.dict())
            
        except Exception as e:
            logger.warning("Failed to store agent memory", error=str(e))
    
    async def get_patient_matches(
        self,
        patient_id: str,
        min_score: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        Get all matches for a patient
        
        Args:
            patient_id: Patient identifier
            min_score: Minimum match score filter
            
        Returns:
            List of trial matches
        """
        matches = []
        
        async for match in mongodb_client.trial_matches.find({
            "patient_id": patient_id,
            "score": {"$gte": min_score}
        }).sort("score", -1):
            matches.append(match)
        
        return matches


# Global matching service instance
matching_service = MatchingService()

