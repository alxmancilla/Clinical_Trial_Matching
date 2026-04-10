"""
Event Interpretation Agent
Interprets incoming healthcare events and extracts clinical implications
"""
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import structlog

from app.config import settings
from app.db.models import HealthcareEvent, EventType

logger = structlog.get_logger()


class EventInterpretationAgent:
    """Agent for interpreting healthcare events"""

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
            ("system", """You are a clinical event interpretation specialist.
Your role is to analyze healthcare events and extract their clinical implications.

For each event, identify:
1. The clinical significance
2. Impact on patient's treatment status
3. Relevant biomarkers or conditions affected
4. Implications for clinical trial eligibility

Return your analysis in a structured format."""),
            ("user", """Event Type: {event_type}
Event Data: {event_data}

Analyze this healthcare event and provide:
1. Clinical Significance: What does this event mean clinically?
2. Treatment Implications: How does this affect the patient's treatment status?
3. Trial Eligibility Impact: What trial eligibility factors are affected?
4. Key Findings: List specific clinical findings (e.g., biomarker values, medications)

Provide your response in JSON format with keys: clinical_significance, treatment_implications, trial_impact, key_findings""")
        ])
        
        self.chain = self.prompt | self.llm
    
    # Structured event types whose data fields are self-describing — no LLM needed.
    _STRUCTURED_TYPES = {EventType.LAB_RESULT, EventType.DIAGNOSIS, EventType.PRESCRIPTION}

    async def interpret_event(self, event: HealthcareEvent) -> Dict[str, Any]:
        """
        Interpret a healthcare event.

        For structured event types (LAB_RESULT, DIAGNOSIS, PRESCRIPTION) the
        event data already contains explicit key/value fields, so we use the
        fast rule-based fallback and skip the LLM round-trip entirely.
        """
        if event.event_type in self._STRUCTURED_TYPES:
            logger.info(
                "Event interpretation: using fast path (structured event)",
                event_type=event.event_type,
                patient_id=event.patient_id
            )
            return self._fallback_interpretation(event)

        try:
            logger.info(
                "Interpreting event via LLM",
                event_type=event.event_type,
                patient_id=event.patient_id
            )

            response = await self.chain.ainvoke({
                "event_type": event.event_type,
                "event_data": str(event.data)
            })

            # Parse response
            interpretation = self._parse_response(response.content)

            # Safely extract significance for logging
            significance = interpretation.get("clinical_significance", "")
            if isinstance(significance, str):
                significance_preview = significance[:100]
            else:
                significance_preview = str(significance)[:100]

            logger.info(
                "Event interpreted",
                patient_id=event.patient_id,
                significance=significance_preview
            )

            return interpretation

        except Exception as e:
            logger.error("Event interpretation failed", error=str(e))
            return self._fallback_interpretation(event)
    
    def _parse_response(self, content: str) -> Dict[str, Any]:
        """Parse LLM response into structured format"""
        import json
        
        try:
            # Try to extract JSON from response
            start = content.find('{')
            end = content.rfind('}') + 1
            if start >= 0 and end > start:
                json_str = content[start:end]
                return json.loads(json_str)
        except:
            pass
        
        # Fallback parsing
        return {
            "clinical_significance": content[:200],
            "treatment_implications": "Requires review",
            "trial_impact": "Potential eligibility change",
            "key_findings": []
        }
    
    def _fallback_interpretation(self, event: HealthcareEvent) -> Dict[str, Any]:
        """Fallback interpretation when LLM fails"""
        interpretations = {
            EventType.PRESCRIPTION: {
                "clinical_significance": f"New medication prescribed: {event.data.get('drug', 'unknown')}",
                "treatment_implications": "Treatment regimen updated",
                "trial_impact": "May affect therapy-related eligibility criteria",
                "key_findings": [event.data.get('drug', 'unknown')]
            },
            EventType.LAB_RESULT: {
                "clinical_significance": f"Lab result received: {list(event.data.keys())}",
                "treatment_implications": "Biomarker status updated",
                "trial_impact": "May affect biomarker-based eligibility",
                "key_findings": list(event.data.items())
            },
            EventType.DIAGNOSIS: {
                "clinical_significance": f"Diagnosis updated: {event.data.get('diagnosis', 'unknown')}",
                "treatment_implications": "Disease status changed",
                "trial_impact": "May affect condition-based eligibility",
                "key_findings": [event.data.get('diagnosis', 'unknown')]
            }
        }
        
        return interpretations.get(
            event.event_type,
            {
                "clinical_significance": "Event recorded",
                "treatment_implications": "Unknown",
                "trial_impact": "Requires evaluation",
                "key_findings": []
            }
        )

