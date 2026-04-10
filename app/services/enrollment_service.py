"""
Enrollment Service
Manages patient enrollment workflow from signal to enrollment
Tracks status transitions and revenue share calculations
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import structlog

from app.db.models import EnrollmentStatus, PatientEnrollment
from app.db.mongo_client import mongodb_client

logger = structlog.get_logger()


class EnrollmentService:
    """
    Service for managing patient enrollment lifecycle
    
    Handles status transitions, gap closure tracking,
    and revenue share calculations
    """
    
    def __init__(self):
        # Revenue share per enrollment milestone
        self.revenue_share_rates = {
            EnrollmentStatus.CONTACTED: 50.0,      # $50 for patient contact
            EnrollmentStatus.SCREENING: 200.0,     # $200 for screening
            EnrollmentStatus.ENROLLED: 1000.0      # $1000 for successful enrollment
        }
    
    async def get_enrollment(
        self,
        enrollment_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get enrollment by ID"""
        return await mongodb_client.patient_enrollments.find_one({"_id": enrollment_id})
    
    async def update_enrollment_status(
        self,
        enrollment_id: str,
        new_status: EnrollmentStatus,
        pharmacy_id: str,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Update enrollment status and calculate revenue share
        
        Args:
            enrollment_id: Enrollment ID
            new_status: New status
            pharmacy_id: Pharmacy making the update (for authorization)
            notes: Optional notes about the status change
            
        Returns:
            Updated enrollment document
        """
        # Get current enrollment
        enrollment = await self.get_enrollment(enrollment_id)
        
        if not enrollment:
            raise ValueError(f"Enrollment {enrollment_id} not found")
        
        # Verify pharmacy authorization
        if enrollment["pharmacy_id"] != pharmacy_id:
            raise ValueError("Pharmacy not authorized for this enrollment")
        
        current_status = EnrollmentStatus(enrollment["status"])
        
        # Validate status transition
        if not self._is_valid_transition(current_status, new_status):
            raise ValueError(
                f"Invalid status transition: {current_status} -> {new_status}"
            )
        
        # Calculate revenue share increment
        revenue_increment = self._calculate_revenue_increment(
            current_status,
            new_status
        )
        
        # Prepare update
        update_data = {
            "status": new_status.value,
            "updated_at": datetime.utcnow()
        }
        
        # Add revenue share
        if revenue_increment > 0:
            update_data["revenue_share"] = enrollment.get("revenue_share", 0.0) + revenue_increment
        
        # Add timestamp for status
        if new_status == EnrollmentStatus.CONTACTED:
            update_data["contacted_at"] = datetime.utcnow()
        elif new_status == EnrollmentStatus.ENROLLED:
            update_data["enrolled_at"] = datetime.utcnow()
        elif new_status == EnrollmentStatus.DECLINED:
            update_data["declined_at"] = datetime.utcnow()
            if notes:
                update_data["decline_reason"] = notes
        
        # Update enrollment
        await mongodb_client.patient_enrollments.update_one(
            {"_id": enrollment_id},
            {"$set": update_data}
        )
        
        # Log event
        await self._log_enrollment_event(
            enrollment_id=enrollment_id,
            old_status=current_status.value,
            new_status=new_status.value,
            revenue_increment=revenue_increment,
            notes=notes
        )
        
        logger.info(
            "Enrollment status updated",
            enrollment_id=enrollment_id,
            old_status=current_status.value,
            new_status=new_status.value,
            revenue_increment=revenue_increment
        )
        
        # Get updated enrollment
        return await self.get_enrollment(enrollment_id)
    
    async def close_eligibility_gap(
        self,
        enrollment_id: str,
        pharmacy_id: str,
        gap_name: str,
        gap_data: Any
    ) -> Dict[str, Any]:
        """
        Record that pharmacist has closed an eligibility gap
        
        Args:
            enrollment_id: Enrollment ID
            pharmacy_id: Pharmacy ID
            gap_name: Name of the gap being closed
            gap_data: Data collected to close the gap
            
        Returns:
            Updated enrollment document
        """
        enrollment = await self.get_enrollment(enrollment_id)
        
        if not enrollment:
            raise ValueError(f"Enrollment {enrollment_id} not found")
        
        if enrollment["pharmacy_id"] != pharmacy_id:
            raise ValueError("Pharmacy not authorized for this enrollment")
        
        # Update gaps_closed
        gaps_closed = enrollment.get("gaps_closed", {})
        gaps_closed[gap_name] = {
            "data": gap_data,
            "closed_at": datetime.utcnow().isoformat()
        }
        
        await mongodb_client.patient_enrollments.update_one(
            {"_id": enrollment_id},
            {
                "$set": {
                    f"gaps_closed.{gap_name}": gaps_closed[gap_name],
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        logger.info(
            "Eligibility gap closed",
            enrollment_id=enrollment_id,
            gap_name=gap_name
        )
        
        return await self.get_enrollment(enrollment_id)
    
    async def get_pharmacy_enrollments(
        self,
        pharmacy_id: str,
        status: Optional[EnrollmentStatus] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get enrollments for a pharmacy"""
        query = {"pharmacy_id": pharmacy_id}
        
        if status:
            query["status"] = status.value
        
        enrollments = []
        async for enrollment in mongodb_client.patient_enrollments.find(query).sort("updated_at", -1).limit(limit):
            enrollments.append(enrollment)
        
        return enrollments
    
    def _is_valid_transition(
        self,
        current: EnrollmentStatus,
        new: EnrollmentStatus
    ) -> bool:
        """Validate status transition"""
        valid_transitions = {
            EnrollmentStatus.CANDIDATE: [EnrollmentStatus.SIGNALED],
            EnrollmentStatus.SIGNALED: [EnrollmentStatus.CONTACTED, EnrollmentStatus.DECLINED],
            EnrollmentStatus.CONTACTED: [EnrollmentStatus.SCREENING, EnrollmentStatus.DECLINED],
            EnrollmentStatus.SCREENING: [EnrollmentStatus.ENROLLED, EnrollmentStatus.SCREEN_FAILED, EnrollmentStatus.DECLINED],
            EnrollmentStatus.ENROLLED: [],  # Terminal state
            EnrollmentStatus.DECLINED: [],  # Terminal state
            EnrollmentStatus.SCREEN_FAILED: []  # Terminal state
        }
        
        return new in valid_transitions.get(current, [])
    
    def _calculate_revenue_increment(
        self,
        old_status: EnrollmentStatus,
        new_status: EnrollmentStatus
    ) -> float:
        """Calculate revenue share increment for status change"""
        return self.revenue_share_rates.get(new_status, 0.0)
    
    async def _log_enrollment_event(
        self,
        enrollment_id: str,
        old_status: str,
        new_status: str,
        revenue_increment: float,
        notes: Optional[str] = None
    ):
        """Log enrollment status change event"""
        event_data = {
            "event_type": "enrollment_status_change",
            "enrollment_id": enrollment_id,
            "old_status": old_status,
            "new_status": new_status,
            "revenue_increment": revenue_increment,
            "notes": notes,
            "timestamp": datetime.utcnow()
        }
        
        await mongodb_client.events.insert_one(event_data)


# Global enrollment service instance
enrollment_service = EnrollmentService()

