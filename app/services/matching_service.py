"""
Clinical Trial Matching Service
Orchestrates the matching pipeline and persists results
Implements two-stage filtering: fast pre-filter + LLM reasoning
"""
from typing import Dict, Any, List
from datetime import datetime
import time
import structlog

from app.db.models import HealthcareEvent, TrialMatch, AgentMemory
from app.db.mongo_client import mongodb_client
from app.graph.langgraph_flow import matching_workflow
from app.agents.fast_prefilter import fast_prefilter
from app.services.pharmacy_signal_service import pharmacy_signal_service
from app.services.notification_service import notification_service
from app.middleware.performance import track_matching_latency, track_event_processed, track_trial_match

logger = structlog.get_logger()


class MatchingService:
    """
    Service for orchestrating trial matching with two-stage filtering

    Stage 1: Fast pre-filter (rule-based, <500ms)
    Stage 2: LLM reasoning (parallel evaluation, <3s total)
    """

    async def process_event(self, event: HealthcareEvent, event_id=None) -> List[TrialMatch]:
        """
        Process a healthcare event and generate trial matches

        Implements two-stage filtering:
        1. Fast pre-filter to eliminate 80% of candidates
        2. Parallel LLM evaluation of remaining candidates
        3. Pharmacy signal generation for high-scoring matches

        Args:
            event: Healthcare event to process

        Returns:
            List of trial matches
        """
        start_time = time.time()

        try:
            logger.info(
                "Processing event with two-stage filtering",
                event_type=event.event_type,
                patient_id=event.patient_id
            )

            # Run matching workflow (now includes parallel LLM evaluation)
            result = await matching_workflow.run(event)

            # Check for errors
            if result.get("errors"):
                logger.error(
                    "Workflow errors",
                    errors=result["errors"],
                    patient_id=event.patient_id
                )
                track_event_processed(event.event_type, "error")
            else:
                track_event_processed(event.event_type, "success")

            # Persist matches
            matches = await self._persist_matches(result)

            # Generate pharmacy signals for qualifying matches
            await self._generate_pharmacy_signals(matches, result)

            # Store agent memory
            await self._store_agent_memory(result)

            # Mark event as processed
            if event_id is not None:
                await mongodb_client.events.update_one(
                    {"_id": event_id},
                    {"$set": {"processed": True}}
                )

            # Track latency
            duration = time.time() - start_time
            track_matching_latency(duration)

            logger.info(
                "Event processed",
                patient_id=event.patient_id,
                num_matches=len(matches),
                duration_seconds=round(duration, 3)
            )

            return matches

        except Exception as e:
            logger.error("Event processing failed", error=str(e))
            track_event_processed(event.event_type, "error")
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

                # Track match metric
                track_trial_match(match_data["status"])

            except Exception as e:
                logger.error(
                    "Failed to persist match",
                    error=str(e),
                    match_data=match_data
                )

        return matches

    async def _generate_pharmacy_signals(
        self,
        matches: List[TrialMatch],
        workflow_result: Dict[str, Any]
    ):
        """
        Generate pharmacy signals for qualifying matches

        Evaluates each match and creates signals for pharmacies
        when score meets threshold
        """
        try:
            patient_profile = workflow_result.get("patient_profile")
            if not patient_profile:
                logger.warning("No patient profile in workflow result")
                return

            # Get patient data
            patient_data = await mongodb_client.patients.find_one(
                {"_id": patient_profile.patient_id}
            )

            if not patient_data:
                logger.warning(
                    "Patient not found in database",
                    patient_id=patient_profile.patient_id
                )
                return

            # Get candidate trials from workflow
            candidate_trials = workflow_result.get("candidate_trials", [])
            trials_by_id = {trial["_id"]: trial for trial in candidate_trials}

            # Evaluate each match for pharmacy signaling
            for match in matches:
                try:
                    trial_data = trials_by_id.get(match.trial_id)

                    if not trial_data:
                        # Fetch trial if not in candidate list
                        trial_data = await mongodb_client.trials.find_one(
                            {"_id": match.trial_id}
                        )

                    if not trial_data:
                        logger.warning(
                            "Trial not found",
                            trial_id=match.trial_id
                        )
                        continue

                    # Evaluate and create signal if threshold met
                    signal = await pharmacy_signal_service.evaluate_and_signal(
                        trial_match=match,
                        patient_data=patient_data,
                        trial_data=trial_data
                    )

                    # Send notification if signal was created
                    if signal:
                        # Get pharmacy
                        pharmacy = await mongodb_client.pharmacies.find_one(
                            {"_id": patient_data.get("pharmacy_id")}
                        )

                        if pharmacy:
                            # Prepare summaries (de-identified)
                            patient_summary = {
                                "id": patient_data["_id"],
                                "age": patient_data.get("age"),
                                "diagnosis": patient_data.get("diagnosis"),
                                "stage": patient_data.get("stage")
                            }

                            trial_summary = {
                                "id": trial_data["_id"],
                                "title": trial_data.get("title"),
                                "phase": trial_data.get("phase"),
                                "sponsor": trial_data.get("sponsor")
                            }

                            # Send notification
                            await notification_service.send_signal_notification(
                                signal=signal,
                                pharmacy=pharmacy,
                                patient_summary=patient_summary,
                                trial_summary=trial_summary
                            )

                            logger.info(
                                "Pharmacy signal and notification sent",
                                signal_id=signal.id,
                                pharmacy_id=signal.pharmacy_id
                            )

                except Exception as e:
                    logger.error(
                        "Failed to generate pharmacy signal for match",
                        error=str(e),
                        patient_id=match.patient_id,
                        trial_id=match.trial_id
                    )

        except Exception as e:
            logger.error(
                "Failed to generate pharmacy signals",
                error=str(e)
            )
    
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

