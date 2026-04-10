"""
Event Stream Processor
Simulates Atlas Stream Processing and handles event routing
"""
import asyncio
from typing import Optional
import structlog

from app.db.models import HealthcareEvent
from app.db.mongo_client import mongodb_client
from app.services.matching_service import matching_service

logger = structlog.get_logger()


class EventStreamProcessor:
    """
    Simulates Atlas Stream Processing pipeline
    
    In production, this would be replaced by actual Atlas Stream Processing
    which would:
    1. WATCH events collection
    2. ENRICH with patient data
    3. UPDATE patient state
    4. EMIT patient.updated event
    5. TRIGGER matching pipeline
    """
    
    def __init__(self):
        self.running = False
        self.task: Optional[asyncio.Task] = None
    
    async def start(self):
        """Start the event stream processor"""
        if self.running:
            logger.warning("Event processor already running")
            return
        
        self.running = True
        self.task = asyncio.create_task(self._process_events())
        logger.info("Event stream processor started")
    
    async def stop(self):
        """Stop the event stream processor"""
        self.running = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        logger.info("Event stream processor stopped")
    
    async def _process_events(self):
        """Main event processing loop"""
        logger.info("Starting event processing loop")
        
        while self.running:
            try:
                # Find unprocessed events
                event_doc = await mongodb_client.events.find_one({
                    "processed": False
                })
                
                if event_doc:
                    event_id = event_doc["_id"]
                    event = HealthcareEvent(**event_doc)

                    logger.info(
                        "Processing event from stream",
                        event_type=event.event_type,
                        patient_id=event.patient_id
                    )

                    # Process event through matching pipeline
                    await matching_service.process_event(event, event_id)
                    
                else:
                    # No events to process, wait a bit
                    await asyncio.sleep(1)
                
            except Exception as e:
                logger.error("Error in event processing loop", error=str(e))
                await asyncio.sleep(5)  # Back off on error
    
    async def process_event_immediately(self, event: HealthcareEvent, event_id=None):
        """
        Process a single event immediately (for API calls)

        Args:
            event: Healthcare event to process
            event_id: MongoDB _id of the persisted event, used to mark it processed
        """
        logger.info(
            "Processing event immediately",
            event_type=event.event_type,
            patient_id=event.patient_id
        )

        await matching_service.process_event(event, event_id)


# Global event processor instance
event_processor = EventStreamProcessor()

