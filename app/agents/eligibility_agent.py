"""
Eligibility Reasoning Agent
Evaluates patient eligibility for clinical trials using LLM reasoning
"""
from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
import structlog

from app.config import settings
from app.db.models import PatientProfile

logger = structlog.get_logger()


class EligibilityReasoningAgent:
    """Agent for evaluating trial eligibility using structured reasoning"""

    def __init__(self):
        # Configure OpenAI client with custom headers for Grove AI
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=settings.agent_temperature,
            api_key=settings.grove_api_key,
            base_url=settings.grove_endpoint,
            default_headers={"api-key": settings.grove_api_key}
        )
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a clinical trial eligibility specialist with expertise in oncology.
Your role is to evaluate whether a patient meets the eligibility criteria for a clinical trial.

You must carefully analyze:
1. Inclusion criteria - requirements the patient MUST meet
2. Exclusion criteria - conditions that DISQUALIFY the patient

Provide structured reasoning for your decision."""),
            ("user", """Patient Profile:
{patient_profile}

Clinical Trial:
Title: {trial_title}
Criteria: {trial_criteria}

Inclusion Criteria:
{inclusion_criteria}

Exclusion Criteria:
{exclusion_criteria}

Evaluate this patient's eligibility for the trial.

Provide your response as JSON with the following structure:
{{
  "eligible": true/false,
  "inclusion_met": ["list of inclusion criteria met"],
  "inclusion_not_met": ["list of inclusion criteria NOT met"],
  "exclusion_violated": ["list of exclusion criteria violated"],
  "reasoning": "detailed explanation of the decision",
  "confidence": 0.0-1.0,
  "explanation": "2-3 sentence physician-facing summary of the eligibility decision, citing the most important clinical factors"
}}""")
        ])
        
        self.parser = JsonOutputParser()
        self.chain = self.prompt | self.llm | self.parser
    
    async def evaluate_eligibility(
        self,
        patient_profile: PatientProfile,
        trial: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Evaluate patient eligibility for a trial
        
        Args:
            patient_profile: Patient profile
            trial: Trial document with criteria
            
        Returns:
            Eligibility evaluation result
        """
        try:
            logger.info(
                "Evaluating eligibility",
                patient_id=patient_profile.patient_id,
                trial_id=trial.get("_id")
            )
            
            # Format criteria
            inclusion_criteria = self._format_criteria(
                trial.get("inclusion_criteria", [])
            )
            exclusion_criteria = self._format_criteria(
                trial.get("exclusion_criteria", [])
            )
            
            # Invoke LLM
            result = await self.chain.ainvoke({
                "patient_profile": patient_profile.to_text(),
                "trial_title": trial.get("title", ""),
                "trial_criteria": trial.get("criteria_text", ""),
                "inclusion_criteria": inclusion_criteria,
                "exclusion_criteria": exclusion_criteria
            })
            
            logger.info(
                "Eligibility evaluated",
                patient_id=patient_profile.patient_id,
                trial_id=trial.get("_id"),
                eligible=result.get("eligible", False)
            )
            
            return result
            
        except Exception as e:
            logger.error("Eligibility evaluation failed", error=str(e))
            return self._fallback_evaluation(patient_profile, trial)
    
    def _format_criteria(self, criteria: List[str]) -> str:
        """Format criteria list as numbered text"""
        if not criteria:
            return "Not specified"
        
        return "\n".join([f"{i+1}. {c}" for i, c in enumerate(criteria)])
    
    def _fallback_evaluation(
        self,
        patient_profile: PatientProfile,
        trial: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Fallback evaluation when LLM fails"""
        return {
            "eligible": False,
            "inclusion_met": [],
            "inclusion_not_met": ["Unable to evaluate"],
            "exclusion_violated": [],
            "reasoning": "Evaluation failed - manual review required",
            "confidence": 0.0
        }

