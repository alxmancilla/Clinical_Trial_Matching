"""
FastAPI routes for Clinical Trial Matching Platform
"""
from fastapi import APIRouter, HTTPException, status
from typing import List, Dict, Any, Optional
from datetime import datetime
import structlog

from app.db.models import (
    Patient, ClinicalTrial, HealthcareEvent, TrialMatch,
    EventType, MatchStatus
)
from app.db.mongo_client import mongodb_client
from app.streams.event_processor import event_processor
from app.services.matching_service import matching_service
from app.services.vector_service import vector_service

logger = structlog.get_logger()

router = APIRouter()


# ============================================================================
# Patient Endpoints
# ============================================================================

@router.post("/patients", status_code=status.HTTP_201_CREATED)
async def create_patient(patient: Patient) -> Dict[str, Any]:
    """Create a new patient"""
    try:
        patient_dict = patient.dict(by_alias=True)
        await mongodb_client.patients.insert_one(patient_dict)
        
        logger.info("Patient created", patient_id=patient.id)
        return {"message": "Patient created", "patient_id": patient.id}
    
    except Exception as e:
        logger.error("Failed to create patient", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/patients/{patient_id}")
async def get_patient(patient_id: str) -> Patient:
    """Get patient by ID"""
    patient_doc = await mongodb_client.patients.find_one({"_id": patient_id})
    
    if not patient_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient {patient_id} not found"
        )
    
    return Patient(**patient_doc)


# ============================================================================
# Clinical Trial Endpoints
# ============================================================================

@router.post("/trials", status_code=status.HTTP_201_CREATED)
async def create_trial(trial: ClinicalTrial) -> Dict[str, Any]:
    """Create a new clinical trial with embedding"""
    try:
        # Generate embedding for trial criteria
        embedding = await vector_service.generate_embedding(trial.criteria_text)
        
        trial_dict = trial.dict(by_alias=True)
        trial_dict["embedding"] = embedding
        
        await mongodb_client.trials.insert_one(trial_dict)
        
        logger.info("Trial created", trial_id=trial.id)
        return {"message": "Trial created", "trial_id": trial.id}
    
    except Exception as e:
        logger.error("Failed to create trial", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/trials/{trial_id}")
async def get_trial(trial_id: str) -> ClinicalTrial:
    """Get trial by ID"""
    trial_doc = await mongodb_client.trials.find_one({"_id": trial_id})
    
    if not trial_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Trial {trial_id} not found"
        )
    
    return ClinicalTrial(**trial_doc)


@router.get("/trials")
async def list_trials(limit: int = 10) -> List[Dict[str, Any]]:
    """List all trials"""
    trials = []
    async for trial in mongodb_client.trials.find().limit(limit):
        # Remove embedding from response (too large)
        trial.pop("embedding", None)
        trials.append(trial)
    
    return trials


# ============================================================================
# Event Endpoints
# ============================================================================

@router.post("/events", status_code=status.HTTP_202_ACCEPTED)
async def create_event(event: HealthcareEvent) -> Dict[str, Any]:
    """
    Create a new healthcare event
    This triggers the matching pipeline
    """
    try:
        event_dict = event.dict()
        result = await mongodb_client.events.insert_one(event_dict)
        event_id = str(result.inserted_id)

        logger.info(
            "Event created",
            event_id=event_id,
            event_type=event.event_type,
            patient_id=event.patient_id
        )

        # Process event immediately, passing the db id so it can be marked processed
        await event_processor.process_event_immediately(event, result.inserted_id)
        
        return {
            "message": "Event created and processing started",
            "event_id": event_id,
            "patient_id": event.patient_id
        }
    
    except Exception as e:
        logger.error("Failed to create event", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# ============================================================================
# Match Endpoints
# ============================================================================

@router.get("/matches/{patient_id}")
async def get_patient_matches(
    patient_id: str,
    min_score: float = 0.0
) -> List[Dict[str, Any]]:
    """Get all trial matches for a patient"""
    try:
        matches = await matching_service.get_patient_matches(
            patient_id=patient_id,
            min_score=min_score
        )
        
        return matches
    
    except Exception as e:
        logger.error("Failed to get matches", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

