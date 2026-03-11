"""
Pydantic models for MongoDB documents
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime
from enum import Enum


class EventType(str, Enum):
    """Healthcare event types"""
    PRESCRIPTION = "prescription"
    LAB_RESULT = "lab_result"
    DIAGNOSIS = "diagnosis"
    TRIAL_PUBLISHED = "trial_published"
    PATIENT_UPDATE = "patient_update"


class MatchStatus(str, Enum):
    """Trial match status"""
    ELIGIBLE = "eligible"
    EXCLUDED = "excluded"
    PENDING = "pending"
    UNDER_REVIEW = "under_review"


class Patient(BaseModel):
    """Patient document model"""
    id: str = Field(alias="_id")
    age: int
    diagnosis: str
    stage: Optional[str] = None
    biomarkers: Dict[str, Any] = Field(default_factory=dict)
    medications: List[str] = Field(default_factory=list)
    medical_history: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True


class ClinicalTrial(BaseModel):
    """Clinical trial document model"""
    id: str = Field(alias="_id")
    title: str
    criteria_text: str
    inclusion_criteria: List[str] = Field(default_factory=list)
    exclusion_criteria: List[str] = Field(default_factory=list)
    phase: Optional[str] = None
    condition: str
    embedding: List[float] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True


class HealthcareEvent(BaseModel):
    """Healthcare event document model"""
    event_type: EventType
    patient_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    data: Dict[str, Any] = Field(default_factory=dict)
    processed: bool = False
    
    class Config:
        use_enum_values = True


class TrialMatch(BaseModel):
    """Trial match result document model"""
    patient_id: str
    trial_id: str
    score: float
    status: MatchStatus
    explanation: str
    reasoning_steps: List[str] = Field(default_factory=list)
    inclusion_met: List[str] = Field(default_factory=list)
    exclusion_violated: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        use_enum_values = True


class AgentMemory(BaseModel):
    """Agent reasoning memory document model"""
    patient_id: str
    trial_id: Optional[str] = None
    agent_name: str
    reasoning: str
    decision: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class PatientProfile(BaseModel):
    """Normalized patient profile for agent processing"""
    patient_id: str
    age: int
    diagnosis: str
    stage: Optional[str] = None
    biomarkers: Dict[str, Any] = Field(default_factory=dict)
    medications: List[str] = Field(default_factory=list)
    medical_history: List[str] = Field(default_factory=list)
    summary: str = ""
    
    def to_text(self) -> str:
        """Convert patient profile to text representation"""
        biomarker_str = ", ".join([f"{k}: {v}" for k, v in self.biomarkers.items()])
        meds_str = ", ".join(self.medications)
        
        return f"""Patient Profile:
- Age: {self.age}
- Diagnosis: {self.diagnosis}
- Stage: {self.stage or 'N/A'}
- Biomarkers: {biomarker_str or 'None'}
- Current Medications: {meds_str or 'None'}
- Medical History: {', '.join(self.medical_history) or 'None'}
"""

