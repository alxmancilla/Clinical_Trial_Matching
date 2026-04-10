"""
Vector embedding and search service using MongoDB AI (Voyage) and MongoDB Vector Search
Enhanced with hybrid search (vector + full-text) capabilities
"""
import httpx
from typing import List, Dict, Any, Optional
import structlog
import re

from app.config import settings
from app.db.mongo_client import mongodb_client
from app.db.models import PatientProfile

logger = structlog.get_logger()


class VectorSearchService:
    """Service for generating embeddings and performing vector search"""

    def __init__(self):
        # Use HTTP requests for MongoDB AI endpoint (Voyage embeddings)
        self.voyage_endpoint = settings.voyage_endpoint
        self.voyage_api_key = settings.voyage_api_key
        self.model = settings.voyage_model
        self._http_client = httpx.AsyncClient(timeout=30.0)

    async def close(self):
        """Close the shared HTTP client"""
        await self._http_client.aclose()
        
    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text using MongoDB AI (Voyage)

        Args:
            text: Input text to embed

        Returns:
            List of floats representing the embedding vector
        """
        try:
            # Use HTTP request to MongoDB AI endpoint
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.voyage_api_key}"
            }

            payload = {
                "input": text,
                "model": self.model
            }

            response = await self._http_client.post(
                self.voyage_endpoint,
                headers=headers,
                json=payload
            )

            if response.status_code == 200:
                result = response.json()
                # MongoDB AI returns embeddings in data[0].embedding format
                embedding = result.get("data", [{}])[0].get("embedding", [])

                logger.info(
                    "Generated embedding",
                    text_length=len(text),
                    embedding_dim=len(embedding)
                )

                return embedding
            else:
                logger.error(
                    "Embedding API error",
                    status_code=response.status_code,
                    response=response.text[:200]
                )
                raise Exception(f"Embedding API error: {response.status_code}")

        except Exception as e:
            logger.error("Failed to generate embedding", error=str(e))
            raise
    
    async def generate_query_embedding(self, query: str) -> List[float]:
        """Generate embedding for a search query (delegates to generate_embedding)"""
        return await self.generate_embedding(query)
    
    async def vector_search_trials(
        self,
        query_embedding: List[float],
        limit: int = 10,
        min_score: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        Perform vector search on clinical trials.

        The $match score filter is intentionally omitted from the Atlas pipeline:
        $vectorSearch already returns the top-N results by similarity via `limit`,
        and a post-filter $match can silently drop all results when Atlas's
        vectorSearchScore distribution doesn't align with a fixed threshold.
        min_score is applied in Python after fetching, so callers can still filter.

        Args:
            query_embedding: Query vector embedding
            limit: Maximum number of results
            min_score: Minimum similarity score (applied in Python, not in pipeline)

        Returns:
            List of matching trials with scores
        """
        try:
            # Atlas $vectorSearch — no $match filter; rely on limit for top-N
            pipeline = [
                {
                    "$vectorSearch": {
                        "index": settings.vector_index_name,
                        "path": "embedding",
                        "queryVector": query_embedding,
                        "numCandidates": max(limit * 10, 100),
                        "limit": limit
                    }
                },
                {
                    "$addFields": {
                        "score": {"$meta": "vectorSearchScore"}
                    }
                },
                {
                    "$project": {
                        "_id": 1,
                        "title": 1,
                        "criteria_text": 1,
                        "inclusion_criteria": 1,
                        "exclusion_criteria": 1,
                        "phase": 1,
                        "condition": 1,
                        "score": 1
                    }
                }
            ]

            results = []
            async for doc in mongodb_client.trials.aggregate(pipeline):
                if min_score == 0.0 or doc.get("score", 0.0) >= min_score:
                    results.append(doc)

            if not results:
                logger.warning(
                    "Atlas $vectorSearch returned 0 results — "
                    "falling back to manual cosine similarity. "
                    "Check that (1) the vector index '%s' exists in Atlas, "
                    "(2) trials were seeded with non-empty embeddings, "
                    "(3) embedding dimensions match the index configuration.",
                    settings.vector_index_name
                )
                results = await self._manual_vector_search(query_embedding, limit, min_score)

            # Last-resort: return all trials so downstream agents always have candidates
            if not results:
                logger.warning(
                    "Manual vector search also returned 0 results "
                    "(trials may have no embeddings). "
                    "Using full-collection fallback — run Setup to regenerate embeddings."
                )
                results = await self._fallback_text_search(limit)

            logger.info(
                "Vector search completed",
                num_results=len(results),
                limit=limit
            )

            return results

        except Exception as e:
            logger.warning(f"Atlas vector search failed ({str(e)}), falling back to manual search")
            results = await self._manual_vector_search(query_embedding, limit, min_score)
            if not results:
                results = await self._fallback_text_search(limit)
            return results
    
    async def _manual_vector_search(
        self,
        query_embedding: List[float],
        limit: int = 10,
        min_score: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Manual vector search using cosine similarity (fallback when Atlas Search unavailable)

        Args:
            query_embedding: Query vector
            limit: Maximum results
            min_score: Minimum similarity threshold

        Returns:
            List of trials with similarity scores
        """
        import numpy as np

        # Fetch all trials with embeddings
        trials = []
        async for doc in mongodb_client.trials.find({"embedding": {"$exists": True, "$ne": []}}):
            trials.append(doc)

        if not trials:
            logger.warning("No trials with embeddings found")
            return []

        # Compute cosine similarity for each trial
        query_vec = np.array(query_embedding)
        query_norm = np.linalg.norm(query_vec)

        scored_trials = []
        for trial in trials:
            trial_vec = np.array(trial["embedding"])
            trial_norm = np.linalg.norm(trial_vec)

            if query_norm > 0 and trial_norm > 0:
                # Cosine similarity
                similarity = np.dot(query_vec, trial_vec) / (query_norm * trial_norm)

                if similarity >= min_score:
                    trial["score"] = float(similarity)
                    scored_trials.append(trial)

        # Sort by score and limit
        scored_trials.sort(key=lambda x: x["score"], reverse=True)
        results = scored_trials[:limit]

        logger.info(f"Manual vector search found {len(results)} trials (from {len(trials)} total)")

        return results

    async def _fallback_text_search(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Fallback to simple retrieval if vector search is not available"""
        logger.warning("Using fallback text search")

        results = []
        async for doc in mongodb_client.trials.find().limit(limit):
            doc["score"] = 0.8  # Default score for fallback
            results.append(doc)

        return results

    def _extract_keywords(self, patient_profile: PatientProfile) -> str:
        """
        Extract key medical terms for full-text search

        Args:
            patient_profile: Patient profile to extract keywords from

        Returns:
            Space-separated string of keywords for full-text search
        """
        keywords = []

        # 1. Diagnosis and common synonyms
        diagnosis = patient_profile.diagnosis.lower()
        keywords.append(patient_profile.diagnosis)

        # Add common medical abbreviations and synonyms
        if "lung cancer" in diagnosis or "nsclc" in diagnosis:
            keywords.extend(["NSCLC", "non-small cell lung cancer", "pulmonary carcinoma"])
        if "breast cancer" in diagnosis:
            keywords.extend(["breast carcinoma", "mammary carcinoma"])
        if "melanoma" in diagnosis:
            keywords.extend(["skin cancer", "malignant melanoma"])
        if "lymphoma" in diagnosis:
            keywords.extend(["non-Hodgkin", "Hodgkin", "lymphatic cancer"])

        # 2. Stage information
        if patient_profile.stage:
            keywords.append(f"stage {patient_profile.stage}")
            # Add Roman numeral variants
            stage_map = {"1": "I", "2": "II", "3": "III", "4": "IV"}
            for num, roman in stage_map.items():
                if num in patient_profile.stage:
                    keywords.append(f"stage {roman}")

        # 3. Biomarkers (critical for precision matching)
        for biomarker, value in patient_profile.biomarkers.items():
            keywords.append(biomarker)
            # Add biomarker with value for specific mutations
            if isinstance(value, str):
                keywords.append(f"{biomarker} {value}")
            # Common biomarker variations
            if "PD-L1" in biomarker or "PDL1" in biomarker:
                keywords.extend(["PD-L1", "PDL1", "programmed death-ligand 1"])
            if "EGFR" in biomarker:
                keywords.extend(["EGFR", "epidermal growth factor receptor"])
            if "HER2" in biomarker:
                keywords.extend(["HER2", "ERBB2", "human epidermal growth factor receptor 2"])
            if "BRAF" in biomarker:
                keywords.append("BRAF")
            if "KRAS" in biomarker:
                keywords.append("KRAS")

        # 4. Medications (for exclusion matching)
        for medication in patient_profile.medications:
            keywords.append(medication)
            # Add common drug name variations
            med_lower = medication.lower()
            if "nivolumab" in med_lower:
                keywords.extend(["nivolumab", "Opdivo", "anti-PD-1"])
            if "pembrolizumab" in med_lower:
                keywords.extend(["pembrolizumab", "Keytruda", "anti-PD-1"])
            if "atezolizumab" in med_lower:
                keywords.extend(["atezolizumab", "Tecentriq", "anti-PD-L1"])

        # 5. Age range (for age-based trials)
        age = patient_profile.age
        if age < 18:
            keywords.append("pediatric")
        elif age >= 65:
            keywords.append("elderly")

        # Remove duplicates and join
        unique_keywords = list(set(keywords))
        return " ".join(unique_keywords)

    def _create_profile_summary(self, patient_profile: PatientProfile) -> str:
        """
        Create a text summary of patient profile for embedding generation

        Args:
            patient_profile: Patient profile to summarize

        Returns:
            Text summary suitable for embedding
        """
        if patient_profile.summary:
            return patient_profile.summary

        return patient_profile.to_text()

    async def hybrid_search_trials(
        self,
        patient_profile: PatientProfile,
        top_k: int = 50,
        vector_weight: float = 0.7,
        text_weight: float = 0.3,
        min_score: float = 0.2
    ) -> List[Dict[str, Any]]:
        """
        Perform hybrid search combining vector search (semantic) with full-text search (keyword)

        This method leverages MongoDB Atlas Search to combine:
        - Vector search: Semantic similarity using 1024-dim Voyage embeddings
        - Full-text search: Keyword matching using Lucene analyzer

        Args:
            patient_profile: Patient profile to match against trials
            top_k: Maximum number of results to return
            vector_weight: Weight for vector search score (default: 0.7)
            text_weight: Weight for full-text search score (default: 0.3)
            min_score: Minimum combined score threshold

        Returns:
            List of matching trials with combined scores, sorted by relevance
        """
        try:
            # 1. Generate embedding for semantic search
            profile_text = self._create_profile_summary(patient_profile)
            embedding = await self.generate_embedding(profile_text)

            # 2. Extract keywords for full-text search
            keywords = self._extract_keywords(patient_profile)

            logger.info(
                "Hybrid search initiated",
                patient_id=patient_profile.patient_id,
                keywords_length=len(keywords),
                top_k=top_k
            )

            # 3. MongoDB Atlas Search with hybrid scoring
            # Note: This requires the "hybrid_trial_search" Atlas Search index
            # For now, we'll use a compound approach with separate vector and text searches

            # Perform vector search
            vector_results = await self.vector_search_trials(
                query_embedding=embedding,
                limit=top_k * 2,  # Get more candidates for reranking
                min_score=0.0  # Don't filter yet, we'll combine scores
            )

            # Create a map of trial_id -> vector_score
            vector_scores = {
                str(trial["_id"]): trial.get("score", 0.0)
                for trial in vector_results
            }

            # Perform text search if keywords exist
            text_scores = {}
            text_results = []
            if keywords.strip():
                text_results = await self._text_search_trials(
                    keywords=keywords,
                    limit=top_k * 2
                )
                text_scores = {
                    str(trial["_id"]): trial.get("score", 0.0)
                    for trial in text_results
                }

            # 4. Combine scores using weighted average
            combined_results = []
            all_trial_ids = set(vector_scores.keys()) | set(text_scores.keys())

            for trial_id in all_trial_ids:
                v_score = vector_scores.get(trial_id, 0.0)
                t_score = text_scores.get(trial_id, 0.0)

                # Weighted combination
                combined_score = (v_score * vector_weight) + (t_score * text_weight)

                # Adjust min_score based on available search types
                # If only vector search is available, use the vector score directly
                effective_min_score = min_score
                if not text_scores:
                    # When no text results, normalize the threshold for vector-only
                    effective_min_score = min_score * vector_weight if min_score > 0 else 0.0

                if combined_score >= effective_min_score:
                    # Find the trial document
                    trial_doc = None
                    for trial in vector_results:
                        if str(trial["_id"]) == trial_id:
                            trial_doc = trial
                            break
                    if not trial_doc and text_results:
                        for trial in text_results:
                            if str(trial["_id"]) == trial_id:
                                trial_doc = trial
                                break

                    if trial_doc:
                        trial_doc["score"] = combined_score
                        trial_doc["vector_score"] = v_score
                        trial_doc["text_score"] = t_score
                        combined_results.append(trial_doc)

            # 5. Sort by combined score and limit
            combined_results.sort(key=lambda x: x["score"], reverse=True)
            final_results = combined_results[:top_k]

            logger.info(
                "Hybrid search completed",
                num_results=len(final_results),
                vector_candidates=len(vector_scores),
                text_candidates=len(text_scores),
                top_k=top_k
            )

            return final_results

        except Exception as e:
            logger.error("Hybrid search failed", error=str(e))
            # Fallback to pure vector search
            logger.warning("Falling back to pure vector search")
            profile_text = self._create_profile_summary(patient_profile)
            embedding = await self.generate_embedding(profile_text)
            return await self.vector_search_trials(
                query_embedding=embedding,
                limit=top_k,
                min_score=min_score
            )

    async def _text_search_trials(
        self,
        keywords: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Perform full-text search on clinical trials using MongoDB text indexes

        Args:
            keywords: Space-separated keywords to search for
            limit: Maximum number of results

        Returns:
            List of matching trials with text search scores
        """
        try:
            # Use MongoDB text search (requires text index on trials collection)
            pipeline = [
                {
                    "$search": {
                        "index": "trial_text_search",  # Text search index name
                        "text": {
                            "query": keywords,
                            "path": ["criteria_text", "title", "condition", "inclusion_criteria", "exclusion_criteria"],
                            "fuzzy": {
                                "maxEdits": 1  # Allow 1 character difference for typos
                            }
                        }
                    }
                },
                {
                    "$addFields": {
                        "score": {"$meta": "searchScore"}
                    }
                },
                {
                    "$limit": limit
                },
                {
                    "$project": {
                        "_id": 1,
                        "title": 1,
                        "criteria_text": 1,
                        "inclusion_criteria": 1,
                        "exclusion_criteria": 1,
                        "phase": 1,
                        "condition": 1,
                        "score": 1
                    }
                }
            ]

            results = []
            try:
                async for doc in mongodb_client.trials.aggregate(pipeline):
                    results.append(doc)
            except Exception as search_error:
                # If Atlas Search index doesn't exist, fall back to basic text search
                logger.warning(
                    "Atlas Search not available, using basic text search",
                    error=str(search_error)
                )
                results = await self._basic_text_search(keywords, limit)

            logger.info(
                "Text search completed",
                num_results=len(results),
                keywords_length=len(keywords)
            )

            return results

        except Exception as e:
            logger.error("Text search failed", error=str(e))
            return []

    async def _basic_text_search(
        self,
        keywords: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Basic text search using MongoDB $text operator (requires text index)
        Fallback when Atlas Search is not available

        Args:
            keywords: Keywords to search for
            limit: Maximum number of results

        Returns:
            List of matching trials
        """
        try:
            results = []
            cursor = mongodb_client.trials.find(
                {"$text": {"$search": keywords}},
                {"score": {"$meta": "textScore"}}
            ).sort([("score", {"$meta": "textScore"})]).limit(limit)

            async for doc in cursor:
                results.append(doc)

            return results
        except Exception as e:
            logger.warning("Basic text search failed, returning empty results", error=str(e))
            return []


# Global vector search service instance
vector_service = VectorSearchService()

