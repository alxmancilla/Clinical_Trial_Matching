"""
LangGraph Multi-Agent Workflow for Clinical Trial Matching
"""
from typing import TypedDict, List, Dict, Any, Annotated
from langgraph.graph import StateGraph, END
import operator
import asyncio
import structlog

from app.agents.event_agent import EventInterpretationAgent
from app.agents.patient_agent import PatientStateAgent
from app.agents.trial_agent import TrialRetrievalAgent
from app.agents.eligibility_agent import EligibilityReasoningAgent
from app.agents.scoring_agent import ScoringAgent
from app.agents.explanation_agent import ExplanationAgent
from app.db.models import HealthcareEvent, PatientProfile, ClinicalTrial
from app.agents.fast_prefilter import fast_prefilter

logger = structlog.get_logger()


class MatchingState(TypedDict):
    """State for the matching workflow"""
    # Input
    event: HealthcareEvent
    patient_id: str
    
    # Event interpretation
    event_interpretation: Dict[str, Any]
    
    # Patient state
    patient_profile: PatientProfile
    
    # Trial retrieval
    candidate_trials: List[Dict[str, Any]]
    
    # Eligibility evaluation (accumulated for all trials)
    eligibility_results: Annotated[List[Dict[str, Any]], operator.add]
    
    # Final matches
    matches: Annotated[List[Dict[str, Any]], operator.add]
    
    # Errors
    errors: Annotated[List[str], operator.add]


class ClinicalTrialMatchingWorkflow:
    """LangGraph workflow for clinical trial matching"""
    
    def __init__(self):
        # Initialize agents
        self.event_agent = EventInterpretationAgent()
        self.patient_agent = PatientStateAgent()
        self.trial_agent = TrialRetrievalAgent()
        self.eligibility_agent = EligibilityReasoningAgent()
        self.scoring_agent = ScoringAgent()
        self.explanation_agent = ExplanationAgent()
        
        # Build graph
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow"""
        workflow = StateGraph(MatchingState)
        
        # Add nodes
        workflow.add_node("interpret_event", self._interpret_event_node)
        workflow.add_node("update_patient", self._update_patient_node)
        workflow.add_node("retrieve_trials", self._retrieve_trials_node)
        workflow.add_node("pre_filter_trials", self._pre_filter_trials_node)
        workflow.add_node("evaluate_eligibility", self._evaluate_eligibility_node)
        workflow.add_node("generate_matches", self._generate_matches_node)

        # Define edges
        workflow.set_entry_point("interpret_event")
        workflow.add_edge("interpret_event", "update_patient")
        workflow.add_edge("update_patient", "retrieve_trials")
        workflow.add_edge("retrieve_trials", "pre_filter_trials")
        workflow.add_edge("pre_filter_trials", "evaluate_eligibility")
        workflow.add_edge("evaluate_eligibility", "generate_matches")
        workflow.add_edge("generate_matches", END)
        
        return workflow.compile()
    
    async def _interpret_event_node(self, state: MatchingState) -> Dict[str, Any]:
        """Node: Interpret healthcare event"""
        try:
            logger.info("Node: Interpreting event")
            interpretation = await self.event_agent.interpret_event(state["event"])
            return {"event_interpretation": interpretation}
        except Exception as e:
            logger.error("Event interpretation node failed", error=str(e))
            return {"errors": [f"Event interpretation failed: {str(e)}"]}
    
    async def _update_patient_node(self, state: MatchingState) -> Dict[str, Any]:
        """Node: Update patient state"""
        try:
            logger.info("Node: Updating patient state")
            profile = await self.patient_agent.update_patient_state(
                patient_id=state["patient_id"],
                event=state["event"],
                interpretation=state["event_interpretation"]
            )
            return {"patient_profile": profile}
        except Exception as e:
            logger.error("Patient update node failed", error=str(e))
            return {"errors": [f"Patient update failed: {str(e)}"]}
    
    async def _retrieve_trials_node(self, state: MatchingState) -> Dict[str, Any]:
        """Node: Retrieve candidate trials"""
        try:
            logger.info("Node: Retrieving trials")
            trials = await self.trial_agent.retrieve_trials(
                patient_profile=state["patient_profile"],
                limit=10
            )
            return {"candidate_trials": trials}
        except Exception as e:
            logger.error("Trial retrieval node failed", error=str(e))
            return {"errors": [f"Trial retrieval failed: {str(e)}"]}
    
    async def _pre_filter_trials_node(self, state: MatchingState) -> Dict[str, Any]:
        """Node: Fast rule-based pre-filter before expensive LLM evaluation"""
        try:
            candidate_trials = state["candidate_trials"]
            patient = state["patient_profile"]

            if not patient or not candidate_trials:
                return {}

            logger.info("Node: Pre-filtering trials", num_candidates=len(candidate_trials))

            passed_trials = []
            for trial_dict in candidate_trials:
                try:
                    trial = ClinicalTrial(**trial_dict)
                    result = await fast_prefilter.evaluate(patient, trial)
                    if result["passed"]:
                        passed_trials.append(trial_dict)
                    else:
                        logger.debug(
                            "Trial excluded by pre-filter",
                            trial_id=trial_dict.get("_id"),
                            reason=result["reason"]
                        )
                except Exception as e:
                    logger.warning(
                        "Pre-filter error for trial, passing through",
                        trial_id=trial_dict.get("_id"),
                        error=str(e)
                    )
                    passed_trials.append(trial_dict)

            logger.info(
                "Pre-filter completed",
                original=len(candidate_trials),
                passed=len(passed_trials),
                filtered=len(candidate_trials) - len(passed_trials)
            )
            return {"candidate_trials": passed_trials}

        except Exception as e:
            logger.error("Pre-filter node failed", error=str(e))
            return {}  # Keep existing candidate_trials unchanged

    async def _evaluate_eligibility_node(self, state: MatchingState) -> Dict[str, Any]:
        """Node: Evaluate eligibility for all candidate trials in parallel"""
        try:
            logger.info("Node: Evaluating eligibility (parallel)")

            # Create tasks for parallel evaluation
            async def evaluate_single_trial(trial: Dict[str, Any]) -> Dict[str, Any]:
                """Evaluate a single trial"""
                try:
                    result = await self.eligibility_agent.evaluate_eligibility(
                        patient_profile=state["patient_profile"],
                        trial=trial
                    )
                    result["trial_id"] = trial["_id"]
                    result["vector_score"] = trial.get("score", 0.8)
                    return result
                except Exception as e:
                    logger.error(
                        "Single trial evaluation failed",
                        trial_id=trial.get("_id"),
                        error=str(e)
                    )
                    return {
                        "trial_id": trial["_id"],
                        "vector_score": trial.get("score", 0.8),
                        "eligible": False,
                        "reasoning": f"Evaluation error: {str(e)}",
                        "confidence": 0.0
                    }

            # Evaluate all trials in parallel
            tasks = [evaluate_single_trial(trial) for trial in state["candidate_trials"]]
            eligibility_results = await asyncio.gather(*tasks)

            logger.info(
                "Parallel eligibility evaluation completed",
                num_trials=len(eligibility_results)
            )

            return {"eligibility_results": list(eligibility_results)}
        except Exception as e:
            logger.error("Eligibility evaluation node failed", error=str(e))
            return {"errors": [f"Eligibility evaluation failed: {str(e)}"]}

    async def _generate_matches_node(self, state: MatchingState) -> Dict[str, Any]:
        """Node: Generate final match results with scores and explanations (parallel)"""
        try:
            logger.info("Node: Generating matches")

            # Index trials by id for O(1) lookup
            trials_by_id = {t["_id"]: t for t in state["candidate_trials"]}

            async def _build_match(eligibility_result: Dict[str, Any]) -> Dict[str, Any] | None:
                trial_id = eligibility_result["trial_id"]
                trial = trials_by_id.get(trial_id)
                if not trial:
                    return None

                vector_score = eligibility_result["vector_score"]
                score = self.scoring_agent.calculate_score(
                    eligibility_result=eligibility_result,
                    vector_score=vector_score
                )
                status = self.scoring_agent.determine_status(
                    eligibility_result=eligibility_result,
                    score=score
                )
                # Use explanation already returned by eligibility agent (same LLM call).
                # Fall back to explanation agent only if the field is missing.
                explanation = eligibility_result.get("explanation") or await self.explanation_agent.generate_explanation(
                    patient_profile=state["patient_profile"],
                    trial=trial,
                    eligibility_result=eligibility_result,
                    score=score,
                    status=status
                )
                return {
                    "patient_id": state["patient_id"],
                    "trial_id": trial_id,
                    "trial_title": trial.get("title", ""),
                    "score": score,
                    "status": status,
                    "explanation": explanation,
                    "reasoning_steps": [eligibility_result.get("reasoning", "")],
                    "inclusion_met": eligibility_result.get("inclusion_met", []),
                    "exclusion_violated": eligibility_result.get("exclusion_violated", []),
                    "vector_score": vector_score,
                    "confidence": eligibility_result.get("confidence", 0.0)
                }

            # Generate all explanations in parallel
            results = await asyncio.gather(
                *[_build_match(er) for er in state["eligibility_results"]],
                return_exceptions=True
            )
            matches = [r for r in results if isinstance(r, dict)]

            # Sort by score
            matches.sort(key=lambda x: x["score"], reverse=True)

            logger.info(
                "Matches generated",
                num_matches=len(matches),
                patient_id=state["patient_id"]
            )

            return {"matches": matches}
        except Exception as e:
            logger.error("Match generation node failed", error=str(e))
            return {"errors": [f"Match generation failed: {str(e)}"]}

    async def run(self, event: HealthcareEvent) -> Dict[str, Any]:
        """
        Run the matching workflow for an event

        Args:
            event: Healthcare event to process

        Returns:
            Final state with matches
        """
        initial_state = {
            "event": event,
            "patient_id": event.patient_id,
            "event_interpretation": {},
            "patient_profile": None,
            "candidate_trials": [],
            "eligibility_results": [],
            "matches": [],
            "errors": []
        }

        logger.info(
            "Starting matching workflow",
            patient_id=event.patient_id,
            event_type=event.event_type
        )

        final_state = await self.graph.ainvoke(initial_state)

        logger.info(
            "Matching workflow completed",
            patient_id=event.patient_id,
            num_matches=len(final_state.get("matches", [])),
            num_errors=len(final_state.get("errors", []))
        )

        return final_state


# Global workflow instance
matching_workflow = ClinicalTrialMatchingWorkflow()

