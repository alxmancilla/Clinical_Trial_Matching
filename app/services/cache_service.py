"""
MongoDB-based caching service using TTL indexes
Replaces Redis with MongoDB 8 native caching capabilities
"""
from datetime import datetime, timedelta
from typing import Optional, Any, Dict, List
import structlog

from app.db.mongo_client import mongodb_client

logger = structlog.get_logger()


class CacheService:
    """
    MongoDB-based caching service using TTL indexes for automatic expiration
    
    Uses MongoDB 8 features:
    - TTL indexes for automatic cache expiration
    - WiredTiger cache for in-memory performance
    - Compound indexes for fast lookups
    """
    
    def __init__(self):
        self.cache_collection = None
        self._initialized = False
    
    async def initialize(self):
        """Initialize cache collection and indexes"""
        if self._initialized:
            return
        
        try:
            self.cache_collection = mongodb_client.db.cache
            
            # Create TTL index for automatic expiration
            await self.cache_collection.create_index(
                "expires_at",
                expireAfterSeconds=0
            )
            
            # Create compound index for fast key lookups
            await self.cache_collection.create_index([
                ("key", 1),
                ("expires_at", 1)
            ])
            
            logger.info("Cache service initialized with TTL indexes")
            self._initialized = True
            
        except Exception as e:
            logger.error("Failed to initialize cache service", error=str(e))
            raise
    
    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        try:
            cached = await self.cache_collection.find_one({
                "key": key,
                "expires_at": {"$gt": datetime.utcnow()}
            })
            
            if cached:
                logger.debug("Cache hit", key=key)
                return cached.get("value")
            
            logger.debug("Cache miss", key=key)
            return None
            
        except Exception as e:
            logger.warning("Cache get failed", key=key, error=str(e))
            return None
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl_seconds: int = 300
    ) -> bool:
        """
        Set value in cache with TTL
        
        Args:
            key: Cache key
            value: Value to cache
            ttl_seconds: Time to live in seconds (default: 5 minutes)
            
        Returns:
            True if successful
        """
        try:
            expires_at = datetime.utcnow() + timedelta(seconds=ttl_seconds)
            
            await self.cache_collection.update_one(
                {"key": key},
                {
                    "$set": {
                        "value": value,
                        "expires_at": expires_at,
                        "updated_at": datetime.utcnow()
                    }
                },
                upsert=True
            )
            
            logger.debug("Cache set", key=key, ttl_seconds=ttl_seconds)
            return True
            
        except Exception as e:
            logger.warning("Cache set failed", key=key, error=str(e))
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete value from cache"""
        try:
            result = await self.cache_collection.delete_one({"key": key})
            return result.deleted_count > 0
        except Exception as e:
            logger.warning("Cache delete failed", key=key, error=str(e))
            return False
    
    async def get_trial_embedding(self, trial_id: str) -> Optional[List[float]]:
        """
        Get cached trial embedding
        
        Args:
            trial_id: Trial identifier
            
        Returns:
            Embedding vector or None
        """
        return await self.get(f"trial_embedding:{trial_id}")
    
    async def set_trial_embedding(
        self,
        trial_id: str,
        embedding: List[float]
    ) -> bool:
        """
        Cache trial embedding for 24 hours
        
        Args:
            trial_id: Trial identifier
            embedding: Embedding vector
            
        Returns:
            True if successful
        """
        return await self.set(
            f"trial_embedding:{trial_id}",
            embedding,
            ttl_seconds=86400  # 24 hours
        )
    
    async def get_patient_profile(self, patient_id: str) -> Optional[Dict[str, Any]]:
        """
        Get cached patient profile
        
        Args:
            patient_id: Patient identifier
            
        Returns:
            Patient data or None
        """
        return await self.get(f"patient:{patient_id}")
    
    async def set_patient_profile(
        self,
        patient_id: str,
        patient_data: Dict[str, Any]
    ) -> bool:
        """
        Cache patient profile for 5 minutes
        
        Args:
            patient_id: Patient identifier
            patient_data: Patient data dictionary
            
        Returns:
            True if successful
        """
        return await self.set(
            f"patient:{patient_id}",
            patient_data,
            ttl_seconds=300  # 5 minutes
        )
    
    async def get_trial_data(self, trial_id: str) -> Optional[Dict[str, Any]]:
        """Get cached trial data"""
        return await self.get(f"trial:{trial_id}")
    
    async def set_trial_data(
        self,
        trial_id: str,
        trial_data: Dict[str, Any]
    ) -> bool:
        """Cache trial data for 1 hour"""
        return await self.set(
            f"trial:{trial_id}",
            trial_data,
            ttl_seconds=3600  # 1 hour
        )
    
    async def clear_all(self) -> int:
        """Clear all cache entries (for testing)"""
        try:
            result = await self.cache_collection.delete_many({})
            logger.info("Cache cleared", deleted_count=result.deleted_count)
            return result.deleted_count
        except Exception as e:
            logger.error("Failed to clear cache", error=str(e))
            return 0


# Global cache service instance
cache_service = CacheService()

