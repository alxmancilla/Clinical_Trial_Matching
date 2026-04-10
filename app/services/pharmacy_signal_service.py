"""
Pharmacy Signal Service
Generates and manages signals sent to pharmacies for patient recruitment
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import structlog
import uuid

from app.db.models import (
    PharmacySignal,
    PatientEnrollment,
    EnrollmentStatus,
    TrialMatch
)
from app.db.mongo_client import mongodb_client
from app.middleware.performance import track_pharmacy_signal

logger = structlog.get_logger()


class PharmacySignalService:
    """
    Service for generating and managing pharmacy signals
    
    Evaluates if a match meets the threshold for pharmacy notification
    and creates appropriate signals with eligibility gaps identified
    """
    
    def __init__(self):
        self.signal_threshold = 0.7  # Minimum match score to signal pharmacy
        self.high_priority_threshold = 0.9  # High priority signal threshold
    
    async def evaluate_and_signal(
        self,
        trial_match: TrialMatch,
        patient_data: Dict[str, Any],
        trial_data: Dict[str, Any]
    ) -> Optional[PharmacySignal]:
        """
        Evaluate if match should trigger pharmacy signal
        
        Args:
            trial_match: Trial match result
            patient_data: Patient information
            trial_data: Trial information
            
        Returns:
            PharmacySignal if threshold met, None otherwise
        """
        try:
            # Check if score meets threshold
            if trial_match.score < self.signal_threshold:
                logger.debug(
                    "Match below signal threshold",
                    patient_id=trial_match.patient_id,
                    trial_id=trial_match.trial_id,
                    score=trial_match.score
                )
                return None
            
            # Get patient's pharmacy
            pharmacy_id = patient_data.get("pharmacy_id")
            if not pharmacy_id:
                logger.warning(
                    "Patient has no associated pharmacy",
                    patient_id=trial_match.patient_id
                )
                return None
            
            # Check if pharmacy is active for this trial
            pharmacy = await mongodb_client.pharmacies.find_one({"_id": pharmacy_id})
            if not pharmacy or not pharmacy.get("active"):
                logger.debug("Pharmacy not active", pharmacy_id=pharmacy_id)
                return None
            
            # Check if trial is active at this pharmacy
            active_trials = pharmacy.get("active_trials", [])
            if trial_match.trial_id not in active_trials:
                logger.debug(
                    "Trial not active at pharmacy",
                    pharmacy_id=pharmacy_id,
                    trial_id=trial_match.trial_id
                )
                return None
            
            # Identify eligibility gaps
            eligibility_gaps = self._identify_eligibility_gaps(
                trial_match,
                patient_data,
                trial_data
            )
            
            # Create or update enrollment record
            enrollment = await self._create_enrollment_record(
                patient_id=trial_match.patient_id,
                trial_id=trial_match.trial_id,
                pharmacy_id=pharmacy_id,
                match_score=trial_match.score,
                eligibility_gaps=eligibility_gaps
            )
            
            # Create pharmacy signal
            signal = await self._create_signal(
                pharmacy_id=pharmacy_id,
                patient_id=trial_match.patient_id,
                trial_id=trial_match.trial_id,
                enrollment_id=enrollment["_id"],
                match_score=trial_match.score,
                confidence=trial_match.dict().get("confidence", 0.8),
                eligibility_gaps=eligibility_gaps,
                pharmacy=pharmacy
            )
            
            # Track metric
            track_pharmacy_signal(pharmacy_id)
            
            logger.info(
                "Pharmacy signal created",
                signal_id=signal.id,
                pharmacy_id=pharmacy_id,
                patient_id=trial_match.patient_id,
                trial_id=trial_match.trial_id,
                score=trial_match.score
            )
            
            return signal
            
        except Exception as e:
            logger.error(
                "Failed to create pharmacy signal",
                error=str(e),
                patient_id=trial_match.patient_id,
                trial_id=trial_match.trial_id
            )
            return None
    
    def _identify_eligibility_gaps(
        self,
        trial_match: TrialMatch,
        patient_data: Dict[str, Any],
        trial_data: Dict[str, Any]
    ) -> List[str]:
        """
        Identify information gaps that pharmacist can help close
        
        Returns:
            List of gap descriptions
        """
        gaps = []
        
        # Check for missing biomarkers
        required_biomarkers = trial_data.get("metadata", {}).get("required_biomarkers", [])
        patient_biomarkers = patient_data.get("biomarkers", {})
        
        for biomarker in required_biomarkers:
            if biomarker not in patient_biomarkers:
                gaps.append(f"Need {biomarker} biomarker test result")
        
        # Check for recent lab results
        if "recent_labs" not in patient_data or not patient_data["recent_labs"]:
            gaps.append("Need recent laboratory results (within 30 days)")
        
        # Check for medication history completeness
        if not patient_data.get("medications"):
            gaps.append("Need complete current medication list")
        
        # Check for consent
        if not patient_data.get("research_consent"):
            gaps.append("Need patient consent for clinical trial participation")
        
        return gaps
    
    async def _create_enrollment_record(
        self,
        patient_id: str,
        trial_id: str,
        pharmacy_id: str,
        match_score: float,
        eligibility_gaps: List[str]
    ) -> Dict[str, Any]:
        """Create or update patient enrollment record"""
        enrollment_id = f"enroll_{uuid.uuid4().hex[:12]}"
        
        enrollment_data = {
            "_id": enrollment_id,
            "patient_id": patient_id,
            "trial_id": trial_id,
            "pharmacy_id": pharmacy_id,
            "status": EnrollmentStatus.SIGNALED.value,
            "match_score": match_score,
            "eligibility_gaps": eligibility_gaps,
            "gaps_closed": {},
            "revenue_share": 0.0,
            "signaled_at": datetime.utcnow(),
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        # Upsert enrollment
        await mongodb_client.patient_enrollments.update_one(
            {
                "patient_id": patient_id,
                "trial_id": trial_id,
                "pharmacy_id": pharmacy_id
            },
            {"$set": enrollment_data},
            upsert=True
        )
        
        return enrollment_data
    
    async def _create_signal(
        self,
        pharmacy_id: str,
        patient_id: str,
        trial_id: str,
        enrollment_id: str,
        match_score: float,
        confidence: float,
        eligibility_gaps: List[str],
        pharmacy: Dict[str, Any]
    ) -> PharmacySignal:
        """Create pharmacy signal record"""
        signal_id = f"signal_{uuid.uuid4().hex[:12]}"
        
        # Determine priority
        priority = "high" if match_score >= self.high_priority_threshold else "normal"
        
        # Get notification channels from pharmacy preferences
        notification_prefs = pharmacy.get("notification_preferences", {})
        channels = notification_prefs.get("channels", ["webhook"])
        
        signal = PharmacySignal(
            id=signal_id,
            pharmacy_id=pharmacy_id,
            patient_id=patient_id,
            trial_id=trial_id,
            enrollment_id=enrollment_id,
            match_score=match_score,
            confidence=confidence,
            eligibility_gaps=eligibility_gaps,
            priority=priority,
            notification_channels=channels,
            delivery_status={}
        )
        
        # Insert signal
        await mongodb_client.pharmacy_signals.insert_one(signal.dict(by_alias=True))
        
        return signal
    
    async def get_pharmacy_signals(
        self,
        pharmacy_id: str,
        acknowledged: Optional[bool] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get signals for a pharmacy"""
        query = {"pharmacy_id": pharmacy_id}
        
        if acknowledged is not None:
            if acknowledged:
                query["acknowledged_at"] = {"$ne": None}
            else:
                query["acknowledged_at"] = None
        
        signals = []
        async for signal in mongodb_client.pharmacy_signals.find(query).sort("sent_at", -1).limit(limit):
            signals.append(signal)
        
        return signals
    
    async def acknowledge_signal(
        self,
        signal_id: str,
        pharmacy_id: str
    ) -> bool:
        """Mark signal as acknowledged by pharmacist"""
        result = await mongodb_client.pharmacy_signals.update_one(
            {"_id": signal_id, "pharmacy_id": pharmacy_id},
            {
                "$set": {
                    "acknowledged_at": datetime.utcnow()
                }
            }
        )
        
        return result.modified_count > 0


# Global pharmacy signal service instance
pharmacy_signal_service = PharmacySignalService()

