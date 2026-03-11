"""
Explanation Agent
Generates physician-friendly explanations for trial matches
"""
from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import structlog

from app.config import settings
from app.db.models import PatientProfile

logger = structlog.get_logger()


class ExplanationAgent:
    """Agent for generating human-readable explanations"""

    def __init__(self):
        # Configure OpenAI client with custom headers for Grove AI
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=0.3,  # Slightly higher for more natural language
            api_key=settings.grove_api_key,
            base_url=settings.grove_endpoint,
            default_headers={"api-key": settings.grove_api_key}
        )
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a clinical research coordinator explaining trial matching results to physicians.
Your explanations should be:
- Clear and concise
- Clinically accurate
- Actionable
- Professional

Focus on the key factors that led to the eligibility decision."""),
            ("user", """Patient: {patient_id}
Trial: {trial_title}

Eligibility Status: {status}
Match Score: {score}

Eligibility Analysis:
- Eligible: {eligible}
- Inclusion Criteria Met: {inclusion_met}
- Inclusion Criteria Not Met: {inclusion_not_met}
- Exclusion Criteria Violated: {exclusion_violated}

Reasoning: {reasoning}

Generate a concise explanation (2-3 sentences) for the physician explaining why this patient is or is not a good match for this trial.
Focus on the most important clinical factors.""")
        ])
        
        self.chain = self.prompt | self.llm
    
    async def generate_explanation(
        self,
        patient_profile: PatientProfile,
        trial: Dict[str, Any],
        eligibility_result: Dict[str, Any],
        score: float,
        status: str
    ) -> str:
        """
        Generate physician-friendly explanation
        
        Args:
            patient_profile: Patient profile
            trial: Trial document
            eligibility_result: Eligibility evaluation result
            score: Match score
            status: Match status
            
        Returns:
            Human-readable explanation string
        """
        try:
            logger.info(
                "Generating explanation",
                patient_id=patient_profile.patient_id,
                trial_id=trial.get("_id")
            )
            
            response = await self.chain.ainvoke({
                "patient_id": patient_profile.patient_id,
                "trial_title": trial.get("title", ""),
                "status": status,
                "score": f"{score:.2f}",
                "eligible": eligibility_result.get("eligible", False),
                "inclusion_met": ", ".join(eligibility_result.get("inclusion_met", [])) or "None",
                "inclusion_not_met": ", ".join(eligibility_result.get("inclusion_not_met", [])) or "None",
                "exclusion_violated": ", ".join(eligibility_result.get("exclusion_violated", [])) or "None",
                "reasoning": eligibility_result.get("reasoning", "")
            })
            
            explanation = response.content.strip()
            
            logger.info(
                "Explanation generated",
                patient_id=patient_profile.patient_id,
                explanation_length=len(explanation)
            )
            
            return explanation
            
        except Exception as e:
            logger.error("Explanation generation failed", error=str(e))
            return self._fallback_explanation(
                patient_profile,
                trial,
                eligibility_result,
                status
            )
    
    def _fallback_explanation(
        self,
        patient_profile: PatientProfile,
        trial: Dict[str, Any],
        eligibility_result: Dict[str, Any],
        status: str
    ) -> str:
        """Generate simple explanation when LLM fails"""
        if status == "eligible":
            return f"Patient {patient_profile.patient_id} meets the eligibility criteria for {trial.get('title', 'this trial')}."
        elif status == "excluded":
            violations = eligibility_result.get("exclusion_violated", [])
            if violations:
                return f"Patient excluded due to: {', '.join(violations[:2])}."
            return f"Patient does not meet eligibility criteria for {trial.get('title', 'this trial')}."
        else:
            return f"Patient eligibility for {trial.get('title', 'this trial')} requires further review."

