"""
Patient State Agent
Updates and maintains normalized patient profiles
"""
from typing import Dict, Any
from datetime import datetime
import structlog

from app.db.models import Patient, PatientProfile, HealthcareEvent, EventType
from app.db.mongo_client import mongodb_client

logger = structlog.get_logger()


class PatientStateAgent:
    """Agent for managing patient state updates"""
    
    async def update_patient_state(
        self,
        patient_id: str,
        event: HealthcareEvent,
        interpretation: Dict[str, Any]
    ) -> PatientProfile:
        """
        Update patient state based on event and interpretation
        
        Args:
            patient_id: Patient identifier
            event: Healthcare event
            interpretation: Event interpretation from EventInterpretationAgent
            
        Returns:
            Updated patient profile
        """
        try:
            logger.info("Updating patient state", patient_id=patient_id)
            
            # Fetch current patient data
            patient_doc = await mongodb_client.patients.find_one({"_id": patient_id})
            
            if not patient_doc:
                logger.error("Patient not found", patient_id=patient_id)
                raise ValueError(f"Patient {patient_id} not found")
            
            # Apply event-specific updates
            update_doc = self._compute_updates(event, interpretation)

            if update_doc:
                # Always update the timestamp
                if "$set" not in update_doc:
                    update_doc["$set"] = {}
                update_doc["$set"]["updated_at"] = datetime.utcnow()

                # Update patient document
                await mongodb_client.patients.update_one(
                    {"_id": patient_id},
                    update_doc
                )

                # Refresh patient data
                patient_doc = await mongodb_client.patients.find_one({"_id": patient_id})
            
            # Create normalized profile
            profile = self._create_patient_profile(patient_doc)
            
            logger.info(
                "Patient state updated",
                patient_id=patient_id,
                updates_applied=len(update_doc)
            )
            
            return profile
            
        except Exception as e:
            logger.error("Failed to update patient state", error=str(e))
            raise
    
    def _compute_updates(
        self,
        event: HealthcareEvent,
        interpretation: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Compute database updates based on event type

        Returns a MongoDB update document with operators like $set, $addToSet, etc.
        """
        update_doc = {}

        if event.event_type == EventType.PRESCRIPTION:
            drug = event.data.get("drug")
            if drug:
                update_doc["$addToSet"] = {"medications": drug}

        elif event.event_type == EventType.LAB_RESULT:
            # Update biomarkers using $set
            biomarker_updates = {}
            for key, value in event.data.items():
                biomarker_updates[f"biomarkers.{key}"] = value
            if biomarker_updates:
                update_doc["$set"] = biomarker_updates

        elif event.event_type == EventType.DIAGNOSIS:
            diagnosis = event.data.get("diagnosis")
            stage = event.data.get("stage")
            set_updates = {}
            if diagnosis:
                set_updates["diagnosis"] = diagnosis
            if stage:
                set_updates["stage"] = stage
            if set_updates:
                update_doc["$set"] = set_updates

        elif event.event_type == EventType.PATIENT_UPDATE:
            # Direct updates from event data
            set_updates = {}
            for key in ["age", "diagnosis", "stage"]:
                if key in event.data:
                    set_updates[key] = event.data[key]
            if set_updates:
                update_doc["$set"] = set_updates

        return update_doc
    
    def _create_patient_profile(self, patient_doc: Dict[str, Any]) -> PatientProfile:
        """Create normalized patient profile from document"""
        profile = PatientProfile(
            patient_id=patient_doc["_id"],
            age=patient_doc.get("age", 0),
            diagnosis=patient_doc.get("diagnosis", ""),
            stage=patient_doc.get("stage"),
            biomarkers=patient_doc.get("biomarkers", {}),
            medications=patient_doc.get("medications", []),
            medical_history=patient_doc.get("medical_history", [])
        )
        
        # Generate summary
        profile.summary = profile.to_text()
        
        return profile
    
    async def get_patient_profile(self, patient_id: str) -> PatientProfile:
        """Get current patient profile without updates"""
        patient_doc = await mongodb_client.patients.find_one({"_id": patient_id})
        
        if not patient_doc:
            raise ValueError(f"Patient {patient_id} not found")
        
        return self._create_patient_profile(patient_doc)

