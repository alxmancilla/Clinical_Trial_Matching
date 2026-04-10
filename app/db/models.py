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
    # Pharmacy enrollment events
    ENROLLMENT_INITIATED = "enrollment_initiated"
    ENROLLMENT_CONFIRMED = "enrollment_confirmed"
    ENROLLMENT_DECLINED = "enrollment_declined"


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
    pharmacy_id: Optional[str] = None  # Associated pharmacy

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


class EnrollmentStatus(str, Enum):
    """Patient enrollment status"""
    CANDIDATE = "candidate"
    SIGNALED = "signaled"
    CONTACTED = "contacted"
    SCREENING = "screening"
    ENROLLED = "enrolled"
    DECLINED = "declined"
    SCREEN_FAILED = "screen_failed"


class Pharmacy(BaseModel):
    """Pharmacy document model"""
    id: str = Field(alias="_id")
    name: str
    network: str  # CVS, Walgreens, Walmart, independent
    address: Dict[str, str] = Field(default_factory=dict)  # street, city, state, zip
    location: Dict[str, float] = Field(default_factory=dict)  # lat, lon for geo queries
    capabilities: List[str] = Field(default_factory=list)  # ["GCP certified", "cold storage", "infusion"]
    active_trials: List[str] = Field(default_factory=list)  # trial_ids
    enrollment_quota: Dict[str, int] = Field(default_factory=dict)  # {trial_id: max_enrollments}
    contact: Dict[str, str] = Field(default_factory=dict)  # pharmacist name, email, phone
    notification_preferences: Dict[str, Any] = Field(default_factory=dict)  # webhook, email, sms
    active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True


class PatientEnrollment(BaseModel):
    """Patient enrollment tracking document model"""
    id: str = Field(alias="_id")
    patient_id: str
    trial_id: str
    pharmacy_id: str
    status: EnrollmentStatus
    match_score: float  # Original match score
    eligibility_gaps: List[str] = Field(default_factory=list)  # Info needed from pharmacist
    gaps_closed: Dict[str, Any] = Field(default_factory=dict)  # Data collected by pharmacist
    revenue_share: float = 0.0  # Amount owed to pharmacy
    registration_link: Optional[str] = None  # QR code / registration URL
    signaled_at: Optional[datetime] = None
    contacted_at: Optional[datetime] = None
    enrolled_at: Optional[datetime] = None
    declined_at: Optional[datetime] = None
    decline_reason: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        use_enum_values = True


class PharmacySignal(BaseModel):
    """Pharmacy notification signal document model"""
    id: str = Field(alias="_id")
    pharmacy_id: str
    patient_id: str
    trial_id: str
    enrollment_id: str  # Reference to PatientEnrollment
    match_score: float
    confidence: float
    eligibility_gaps: List[str] = Field(default_factory=list)  # What pharmacist needs to collect
    priority: str = "normal"  # high, normal, low
    sent_at: datetime = Field(default_factory=datetime.utcnow)
    acknowledged_at: Optional[datetime] = None
    actioned_at: Optional[datetime] = None
    action_taken: Optional[str] = None  # contacted, declined, enrolled
    notification_channels: List[str] = Field(default_factory=list)  # webhook, email, sms
    delivery_status: Dict[str, str] = Field(default_factory=dict)  # {channel: status}

    class Config:
        populate_by_name = True


class PreFilterResult(BaseModel):
    """Pre-filter evaluation result"""
    patient_id: str
    trial_id: str
    passed: bool
    reason: str
    checks: List[Dict[str, Any]] = Field(default_factory=list)
    elapsed_ms: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)

