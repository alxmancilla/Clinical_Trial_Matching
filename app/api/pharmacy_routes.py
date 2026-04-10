"""
Pharmacy API Routes
REST endpoints for pharmacy-specific operations
"""
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
import structlog

from app.db.models import EnrollmentStatus
from app.services.pharmacy_signal_service import pharmacy_signal_service
from app.services.enrollment_service import enrollment_service
from app.db.mongo_client import mongodb_client

logger = structlog.get_logger()

router = APIRouter(prefix="/pharmacy", tags=["pharmacy"])


# Request/Response Models

class AcknowledgeSignalRequest(BaseModel):
    """Request to acknowledge a signal"""
    signal_id: str
    pharmacy_id: str


class UpdateEnrollmentRequest(BaseModel):
    """Request to update enrollment status"""
    enrollment_id: str
    pharmacy_id: str
    new_status: EnrollmentStatus
    notes: Optional[str] = None


class CloseGapRequest(BaseModel):
    """Request to close an eligibility gap"""
    enrollment_id: str
    pharmacy_id: str
    gap_name: str
    gap_data: dict


# Endpoints

@router.get("/signals/{pharmacy_id}")
async def get_pharmacy_signals(
    pharmacy_id: str,
    acknowledged: Optional[bool] = Query(None, description="Filter by acknowledged status"),
    limit: int = Query(50, ge=1, le=200)
):
    """
    Get signals for a pharmacy
    
    Returns list of patient-trial match signals sent to the pharmacy
    """
    try:
        signals = await pharmacy_signal_service.get_pharmacy_signals(
            pharmacy_id=pharmacy_id,
            acknowledged=acknowledged,
            limit=limit
        )
        
        return {
            "pharmacy_id": pharmacy_id,
            "count": len(signals),
            "signals": signals
        }
        
    except Exception as e:
        logger.error("Failed to get pharmacy signals", error=str(e), pharmacy_id=pharmacy_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/signals/acknowledge")
async def acknowledge_signal(request: AcknowledgeSignalRequest):
    """
    Acknowledge receipt of a signal
    
    Marks the signal as seen by the pharmacist
    """
    try:
        success = await pharmacy_signal_service.acknowledge_signal(
            signal_id=request.signal_id,
            pharmacy_id=request.pharmacy_id
        )
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail="Signal not found or not authorized"
            )
        
        return {
            "success": True,
            "signal_id": request.signal_id,
            "acknowledged": True
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to acknowledge signal", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/enrollments/{pharmacy_id}")
async def get_pharmacy_enrollments(
    pharmacy_id: str,
    status: Optional[EnrollmentStatus] = Query(None, description="Filter by enrollment status"),
    limit: int = Query(100, ge=1, le=500)
):
    """
    Get enrollments for a pharmacy
    
    Returns list of patient enrollments managed by the pharmacy
    """
    try:
        enrollments = await enrollment_service.get_pharmacy_enrollments(
            pharmacy_id=pharmacy_id,
            status=status,
            limit=limit
        )
        
        return {
            "pharmacy_id": pharmacy_id,
            "count": len(enrollments),
            "enrollments": enrollments
        }
        
    except Exception as e:
        logger.error("Failed to get pharmacy enrollments", error=str(e), pharmacy_id=pharmacy_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/enrollments/detail/{enrollment_id}")
async def get_enrollment_detail(enrollment_id: str):
    """
    Get detailed enrollment information
    
    Returns full enrollment record with patient and trial details
    """
    try:
        enrollment = await enrollment_service.get_enrollment(enrollment_id)
        
        if not enrollment:
            raise HTTPException(status_code=404, detail="Enrollment not found")
        
        return enrollment
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get enrollment detail", error=str(e), enrollment_id=enrollment_id)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/enrollments/update-status")
async def update_enrollment_status(request: UpdateEnrollmentRequest):
    """
    Update enrollment status
    
    Transitions enrollment to new status and calculates revenue share
    """
    try:
        updated_enrollment = await enrollment_service.update_enrollment_status(
            enrollment_id=request.enrollment_id,
            new_status=request.new_status,
            pharmacy_id=request.pharmacy_id,
            notes=request.notes
        )
        
        return {
            "success": True,
            "enrollment": updated_enrollment
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Failed to update enrollment status", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/enrollments/close-gap")
async def close_eligibility_gap(request: CloseGapRequest):
    """
    Close an eligibility gap
    
    Records data collected by pharmacist to address eligibility gaps
    """
    try:
        updated_enrollment = await enrollment_service.close_eligibility_gap(
            enrollment_id=request.enrollment_id,
            pharmacy_id=request.pharmacy_id,
            gap_name=request.gap_name,
            gap_data=request.gap_data
        )
        
        return {
            "success": True,
            "enrollment": updated_enrollment
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Failed to close eligibility gap", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dashboard/{pharmacy_id}")
async def get_pharmacy_dashboard(pharmacy_id: str):
    """
    Get pharmacy dashboard summary
    
    Returns key metrics and recent activity for the pharmacy
    """
    try:
        # Get pharmacy info
        pharmacy = await mongodb_client.pharmacies.find_one({"_id": pharmacy_id})
        
        if not pharmacy:
            raise HTTPException(status_code=404, detail="Pharmacy not found")
        
        # Get unacknowledged signals count
        unack_signals = await pharmacy_signal_service.get_pharmacy_signals(
            pharmacy_id=pharmacy_id,
            acknowledged=False,
            limit=1000
        )
        
        # Get enrollments by status
        all_enrollments = await enrollment_service.get_pharmacy_enrollments(
            pharmacy_id=pharmacy_id,
            limit=1000
        )
        
        # Calculate metrics
        status_counts = {}
        total_revenue = 0.0
        
        for enrollment in all_enrollments:
            status = enrollment.get("status", "unknown")
            status_counts[status] = status_counts.get(status, 0) + 1
            total_revenue += enrollment.get("revenue_share", 0.0)
        
        return {
            "pharmacy_id": pharmacy_id,
            "pharmacy_name": pharmacy.get("name"),
            "network": pharmacy.get("network"),
            "metrics": {
                "unacknowledged_signals": len(unack_signals),
                "total_enrollments": len(all_enrollments),
                "enrollments_by_status": status_counts,
                "total_revenue_share": round(total_revenue, 2)
            },
            "active_trials": pharmacy.get("active_trials", [])
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get pharmacy dashboard", error=str(e), pharmacy_id=pharmacy_id)
        raise HTTPException(status_code=500, detail=str(e))

