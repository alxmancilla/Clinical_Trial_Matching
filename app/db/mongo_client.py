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
        """Connect to MongoDB with optimized connection pooling"""
        try:
            # Optimized connection pool settings for production
            self.client = AsyncIOMotorClient(
                settings.mongodb_uri,
                maxPoolSize=100,  # Maximum connections in pool
                minPoolSize=10,   # Minimum connections to maintain
                maxIdleTimeMS=45000,  # Close idle connections after 45s
                waitQueueTimeoutMS=10000,  # Wait up to 10s for connection
                serverSelectionTimeoutMS=5000,  # Server selection timeout
                connectTimeoutMS=10000,  # Connection timeout
                socketTimeoutMS=20000,  # Socket timeout
            )
            self.db = self.client[settings.mongodb_db_name]

            # Test connection
            await self.client.admin.command('ping')
            logger.info(
                "Connected to MongoDB with optimized connection pool",
                database=settings.mongodb_db_name,
                max_pool_size=100,
                min_pool_size=10
            )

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
            await self.db.patients.create_index([("pharmacy_id", ASCENDING)])

            # Trials collection
            await self.db.trials.create_index([("_id", ASCENDING)])
            await self.db.trials.create_index([("condition", ASCENDING)])
            await self.db.trials.create_index([("participating_pharmacies", ASCENDING)])

            # Events collection
            await self.db.events.create_index([("patient_id", ASCENDING)])
            await self.db.events.create_index([("timestamp", DESCENDING)])
            await self.db.events.create_index([("processed", ASCENDING)])
            await self.db.events.create_index([("event_type", ASCENDING)])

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

            # Pharmacies collection
            await self.db.pharmacies.create_index([("_id", ASCENDING)])
            await self.db.pharmacies.create_index([("network", ASCENDING)])
            await self.db.pharmacies.create_index([("active", ASCENDING)])
            # Geospatial index for location-based queries
            await self.db.pharmacies.create_index([("location", "2dsphere")])

            # Patient enrollments collection
            await self.db.patient_enrollments.create_index([("_id", ASCENDING)])
            await self.db.patient_enrollments.create_index([("patient_id", ASCENDING)])
            await self.db.patient_enrollments.create_index([("trial_id", ASCENDING)])
            await self.db.patient_enrollments.create_index([("pharmacy_id", ASCENDING)])
            await self.db.patient_enrollments.create_index([("status", ASCENDING)])
            await self.db.patient_enrollments.create_index([
                ("patient_id", ASCENDING),
                ("trial_id", ASCENDING),
                ("pharmacy_id", ASCENDING)
            ], unique=True)

            # Pharmacy signals collection
            await self.db.pharmacy_signals.create_index([("_id", ASCENDING)])
            await self.db.pharmacy_signals.create_index([("pharmacy_id", ASCENDING)])
            await self.db.pharmacy_signals.create_index([("patient_id", ASCENDING)])
            await self.db.pharmacy_signals.create_index([("trial_id", ASCENDING)])
            await self.db.pharmacy_signals.create_index([("enrollment_id", ASCENDING)])
            await self.db.pharmacy_signals.create_index([("sent_at", DESCENDING)])
            await self.db.pharmacy_signals.create_index([
                ("pharmacy_id", ASCENDING),
                ("acknowledged_at", ASCENDING)
            ])

            # Pre-filter results collection (for analytics)
            await self.db.prefilter_results.create_index([("patient_id", ASCENDING)])
            await self.db.prefilter_results.create_index([("trial_id", ASCENDING)])
            await self.db.prefilter_results.create_index([("timestamp", DESCENDING)])

            logger.info("Database indexes created successfully")

        except Exception as e:
            logger.warning("Error creating indexes", error=str(e))

        # Always create the text search index (works on any MongoDB, not Atlas-specific)
        await self.create_text_search_index()

        # Attempt to create the Atlas vector search index programmatically.
        # This works on Atlas M10+ with pymongo >= 4.7. Silently skipped on
        # local MongoDB, Atlas M0 free tier, or older pymongo versions.
        await self._try_create_vector_search_index()
    
    async def _try_create_vector_search_index(self):
        """
        Attempt to create the Atlas vector search index programmatically.

        Requires pymongo >= 4.7 and an Atlas cluster (M10+). Silently no-ops on:
        - Local MongoDB (not Atlas)
        - Atlas M0 free tier (Atlas Search not supported)
        - pymongo < 4.7 (create_search_index not available)
        - Index already exists (Atlas ignores duplicate create_search_index calls)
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
        try:
            # create_search_index is available in pymongo >= 4.7
            await self.db.trials.create_search_index(index_definition)
            logger.info(
                "Atlas vector search index created (or already exists)",
                index_name=settings.vector_index_name,
                dimensions=settings.embedding_dimension
            )
        except Exception as e:
            err = str(e).lower()
            if "already exists" in err or "duplicate" in err:
                logger.info(
                    "Atlas vector search index already exists",
                    index_name=settings.vector_index_name
                )
            else:
                # Expected on local MongoDB, Atlas M0, or pymongo < 4.7
                logger.warning(
                    "Could not create Atlas vector search index automatically — "
                    "create it manually in the Atlas UI. "
                    "Collection: trials, Field: embedding, "
                    f"Dimensions: {settings.embedding_dimension}, Similarity: cosine, "
                    f"Index name: {settings.vector_index_name}. "
                    f"Reason: {str(e)[:120]}"
                )

    async def create_vector_search_index(self):
        """
        Return the Atlas vector search index definition (for documentation / manual setup).
        Call _try_create_vector_search_index() to actually create it.
        """
        return {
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

    async def create_hybrid_search_index(self):
        """
        Create hybrid search index for trial matching (Phase 0.2.1)
        Combines vector search with full-text search capabilities

        Note: This requires MongoDB Atlas and must be created via Atlas UI or API
        This method returns the index definition for documentation purposes

        Returns:
            Dictionary containing the Atlas Search index definition
        """
        index_definition = {
            "name": "hybrid_trial_search",
            "type": "search",
            "mappings": {
                "dynamic": False,
                "fields": {
                    "criteria_text": {
                        "type": "string",
                        "analyzer": "lucene.standard"
                    },
                    "title": {
                        "type": "string",
                        "analyzer": "lucene.standard"
                    },
                    "condition": {
                        "type": "string",
                        "analyzer": "lucene.standard"
                    },
                    "inclusion_criteria": {
                        "type": "string",
                        "analyzer": "lucene.standard"
                    },
                    "exclusion_criteria": {
                        "type": "string",
                        "analyzer": "lucene.standard"
                    },
                    "embedding": {
                        "type": "knnVector",
                        "dimensions": settings.embedding_dimension,
                        "similarity": "cosine"
                    }
                }
            }
        }

        logger.info(
            "Hybrid search index definition",
            index_name="hybrid_trial_search",
            definition=index_definition
        )

        return index_definition

    async def create_text_search_index(self):
        """
        Create basic text search index for trials collection
        This is a fallback when Atlas Search is not available

        Creates a MongoDB text index on key trial fields
        """
        try:
            # Create text index on multiple fields
            await self.db.trials.create_index([
                ("criteria_text", "text"),
                ("title", "text"),
                ("condition", "text"),
                ("inclusion_criteria", "text"),
                ("exclusion_criteria", "text")
            ], name="trial_text_search")

            logger.info("Text search index created successfully")

        except Exception as e:
            logger.warning("Error creating text search index", error=str(e))

    async def verify_search_indexes(self) -> Dict[str, bool]:
        """
        Verify that required search indexes exist.

        Regular indexes (text_search) are checked via list_indexes().
        Atlas Search indexes (vector_search, hybrid_search) are checked via
        list_search_indexes() which is only available on Atlas clusters.
        """
        status = {
            "vector_search": False,
            "text_search": False,
            "hybrid_search": False,
        }

        # Regular MongoDB indexes (text search)
        try:
            regular_indexes = await self.db.trials.list_indexes().to_list(None)
            regular_names = {idx.get("name") for idx in regular_indexes}
            status["text_search"] = "trial_text_search" in regular_names
        except Exception as e:
            logger.warning("Failed to list regular indexes", error=str(e))

        # Atlas Search indexes — requires Atlas cluster + pymongo >= 4.7
        try:
            search_indexes = await self.db.trials.list_search_indexes().to_list(None)
            search_names = {idx.get("name") for idx in search_indexes}
            status["vector_search"] = settings.vector_index_name in search_names
            status["hybrid_search"] = "hybrid_trial_search" in search_names
        except Exception as e:
            # Expected on local MongoDB or pymongo < 4.7
            logger.debug(
                "list_search_indexes not available (non-Atlas or pymongo<4.7)",
                error=str(e)[:80]
            )

        logger.info("Search index status", **status)
        return status

    async def get_search_index_definitions(self) -> Dict[str, Any]:
        """
        Get all search index definitions for documentation and setup

        Returns:
            Dictionary containing all search index definitions
        """
        return {
            "vector_search": await self.create_vector_search_index(),
            "hybrid_search": await self.create_hybrid_search_index(),
            "text_search_note": "Use create_text_search_index() method to create basic text index"
        }
    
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

    @property
    def cache(self):
        """Cache collection for MongoDB-based caching"""
        return self.db.cache

    @property
    def pharmacies(self):
        """Pharmacies collection"""
        return self.db.pharmacies

    @property
    def patient_enrollments(self):
        """Patient enrollments collection"""
        return self.db.patient_enrollments

    @property
    def pharmacy_signals(self):
        """Pharmacy signals collection"""
        return self.db.pharmacy_signals

    @property
    def prefilter_results(self):
        """Pre-filter results collection"""
        return self.db.prefilter_results


# Global MongoDB client instance
mongodb_client = MongoDBClient()


async def get_database() -> AsyncIOMotorDatabase:
    """Dependency for getting database instance"""
    return mongodb_client.db

