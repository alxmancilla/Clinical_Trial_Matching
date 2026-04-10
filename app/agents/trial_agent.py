"""
Trial Retrieval Agent
Uses hybrid search (vector + full-text) to retrieve relevant clinical trials
"""
from typing import List, Dict, Any
import structlog

from app.db.models import PatientProfile
from app.services.vector_service import vector_service
from app.config import settings

logger = structlog.get_logger()


class TrialRetrievalAgent:
    """Agent for retrieving relevant clinical trials using hybrid search (vector + full-text)"""

    async def retrieve_trials(
        self,
        patient_profile: PatientProfile,
        limit: int = 10,
        min_score: float = 0.3
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant clinical trials for a patient using hybrid search

        Uses either:
        - Hybrid search (vector + full-text) if enabled via feature flag
        - Pure vector search as fallback

        Args:
            patient_profile: Patient profile
            limit: Maximum number of trials to retrieve
            min_score: Minimum similarity score

        Returns:
            List of relevant trials with scores
        """
        try:
            logger.info(
                "Retrieving trials",
                patient_id=patient_profile.patient_id,
                limit=limit,
                hybrid_search_enabled=settings.enable_hybrid_search
            )

            # Use hybrid search if enabled (Phase 0.2.1)
            if settings.enable_hybrid_search:
                trials = await vector_service.hybrid_search_trials(
                    patient_profile=patient_profile,
                    top_k=limit,
                    vector_weight=settings.hybrid_vector_weight,
                    text_weight=settings.hybrid_text_weight,
                    min_score=min_score
                )

                logger.info(
                    "Trials retrieved via hybrid search",
                    patient_id=patient_profile.patient_id,
                    num_trials=len(trials)
                )
            else:
                # Fallback to pure vector search
                query = self._create_search_query(patient_profile)
                logger.info("Search query created", query=query[:200])

                query_embedding = await vector_service.generate_query_embedding(query)

                trials = await vector_service.vector_search_trials(
                    query_embedding=query_embedding,
                    limit=limit,
                    min_score=min_score
                )

                logger.info(
                    "Trials retrieved via vector search",
                    patient_id=patient_profile.patient_id,
                    num_trials=len(trials)
                )

            return trials

        except Exception as e:
            logger.error("Trial retrieval failed", error=str(e))
            raise
    
    def _create_search_query(self, patient_profile: PatientProfile) -> str:
        """
        Create search query from patient profile
        
        The query should capture key clinical features that are relevant
        for trial matching
        """
        query_parts = []
        
        # Diagnosis and stage
        if patient_profile.diagnosis:
            query_parts.append(patient_profile.diagnosis)
            if patient_profile.stage:
                query_parts.append(f"stage {patient_profile.stage}")
        
        # Biomarkers
        if patient_profile.biomarkers:
            biomarker_strs = [
                f"{marker} {value}"
                for marker, value in patient_profile.biomarkers.items()
            ]
            query_parts.extend(biomarker_strs)
        
        # Current medications (treatment history)
        if patient_profile.medications:
            query_parts.append(
                f"treatment history: {', '.join(patient_profile.medications[:3])}"
            )
        
        # Age consideration
        query_parts.append(f"age {patient_profile.age}")
        
        query = " ".join(query_parts)
        
        return query

