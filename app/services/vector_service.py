"""
Vector embedding and search service using MongoDB AI (Voyage) and MongoDB Vector Search
"""
import httpx
from typing import List, Dict, Any, Optional
import structlog

from app.config import settings
from app.db.mongo_client import mongodb_client

logger = structlog.get_logger()


class VectorSearchService:
    """Service for generating embeddings and performing vector search"""

    def __init__(self):
        # Use HTTP requests for MongoDB AI endpoint (Voyage embeddings)
        self.voyage_endpoint = settings.voyage_endpoint
        self.voyage_api_key = settings.voyage_api_key
        self.model = settings.voyage_model
        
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

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.voyage_endpoint,
                    headers=headers,
                    json=payload,
                    timeout=30.0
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
        """
        Generate embedding for search query

        Args:
            query: Search query text

        Returns:
            List of floats representing the query embedding vector
        """
        try:
            # Use HTTP request to MongoDB AI endpoint
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.voyage_api_key}"
            }

            payload = {
                "input": query,
                "model": self.model
            }

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.voyage_endpoint,
                    headers=headers,
                    json=payload,
                    timeout=30.0
                )

                if response.status_code == 200:
                    result = response.json()
                    # MongoDB AI returns embeddings in data[0].embedding format
                    embedding = result.get("data", [{}])[0].get("embedding", [])

                    logger.info(
                        "Generated query embedding",
                        query_length=len(query),
                        embedding_dim=len(embedding)
                    )

                    return embedding
                else:
                    logger.error(
                        "Query embedding API error",
                        status_code=response.status_code,
                        response=response.text[:200]
                    )
                    raise Exception(f"Query embedding API error: {response.status_code}")

        except Exception as e:
            logger.error("Failed to generate query embedding", error=str(e))
            raise
    
    async def vector_search_trials(
        self,
        query_embedding: List[float],
        limit: int = 10,
        min_score: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Perform vector search on clinical trials
        
        Args:
            query_embedding: Query vector embedding
            limit: Maximum number of results
            min_score: Minimum similarity score threshold
            
        Returns:
            List of matching trials with scores
        """
        try:
            pipeline = [
                {
                    "$vectorSearch": {
                        "index": settings.vector_index_name,
                        "path": "embedding",
                        "queryVector": query_embedding,
                        "numCandidates": limit * 10,
                        "limit": limit
                    }
                },
                {
                    "$addFields": {
                        "score": {"$meta": "vectorSearchScore"}
                    }
                },
                {
                    "$match": {
                        "score": {"$gte": min_score}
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
                results.append(doc)
            
            logger.info(
                "Vector search completed",
                num_results=len(results),
                limit=limit
            )
            
            return results
            
        except Exception as e:
            logger.error("Vector search failed", error=str(e))
            # Fallback to simple text search if vector search fails
            return await self._fallback_text_search(limit)
    
    async def _fallback_text_search(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Fallback to simple retrieval if vector search is not available"""
        logger.warning("Using fallback text search")
        
        results = []
        async for doc in mongodb_client.trials.find().limit(limit):
            doc["score"] = 0.8  # Default score for fallback
            results.append(doc)
        
        return results


# Global vector search service instance
vector_service = VectorSearchService()

