"""
MongoDB client and database operations
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING
from typing import Optional, List, Dict, Any
import structlog

from app.config import settings

logger = structlog.get_logger()


class MongoDBClient:
    """MongoDB async client wrapper"""
    
    def __init__(self):
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
        
    async def connect(self):
        """Connect to MongoDB"""
        try:
            self.client = AsyncIOMotorClient(settings.mongodb_uri)
            self.db = self.client[settings.mongodb_db_name]
            
            # Test connection
            await self.client.admin.command('ping')
            logger.info("Connected to MongoDB", database=settings.mongodb_db_name)
            
            # Setup indexes
            await self._setup_indexes()
            
        except Exception as e:
            logger.error("Failed to connect to MongoDB", error=str(e))
            raise
    
    async def disconnect(self):
        """Disconnect from MongoDB"""
        if self.client:
            self.client.close()
            logger.info("Disconnected from MongoDB")
    
    async def _setup_indexes(self):
        """Create necessary indexes"""
        try:
            # Patients collection
            await self.db.patients.create_index([("_id", ASCENDING)])
            await self.db.patients.create_index([("diagnosis", ASCENDING)])
            
            # Trials collection
            await self.db.trials.create_index([("_id", ASCENDING)])
            await self.db.trials.create_index([("condition", ASCENDING)])
            
            # Events collection
            await self.db.events.create_index([("patient_id", ASCENDING)])
            await self.db.events.create_index([("timestamp", DESCENDING)])
            await self.db.events.create_index([("processed", ASCENDING)])
            
            # Trial matches collection
            await self.db.trial_matches.create_index([
                ("patient_id", ASCENDING),
                ("trial_id", ASCENDING)
            ], unique=True)
            await self.db.trial_matches.create_index([("patient_id", ASCENDING)])
            await self.db.trial_matches.create_index([("score", DESCENDING)])
            
            # Agent memory collection
            await self.db.agent_memory.create_index([("patient_id", ASCENDING)])
            await self.db.agent_memory.create_index([("timestamp", DESCENDING)])
            
            logger.info("Database indexes created successfully")
            
        except Exception as e:
            logger.warning("Error creating indexes", error=str(e))
    
    async def create_vector_search_index(self):
        """
        Create vector search index for trial embeddings
        Note: This requires Atlas cluster and must be done via Atlas UI or API
        """
        index_definition = {
            "name": settings.vector_index_name,
            "type": "vectorSearch",
            "definition": {
                "fields": [
                    {
                        "type": "vector",
                        "path": "embedding",
                        "numDimensions": settings.embedding_dimension,
                        "similarity": "cosine"
                    }
                ]
            }
        }
        
        logger.info(
            "Vector search index definition",
            index_name=settings.vector_index_name,
            definition=index_definition
        )
        
        return index_definition
    
    # Collection accessors
    @property
    def patients(self):
        return self.db.patients
    
    @property
    def trials(self):
        return self.db.trials
    
    @property
    def events(self):
        return self.db.events
    
    @property
    def trial_matches(self):
        return self.db.trial_matches
    
    @property
    def agent_memory(self):
        return self.db.agent_memory


# Global MongoDB client instance
mongodb_client = MongoDBClient()


async def get_database() -> AsyncIOMotorDatabase:
    """Dependency for getting database instance"""
    return mongodb_client.db

