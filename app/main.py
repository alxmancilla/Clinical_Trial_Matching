"""
FastAPI application entry point
"""
from fastapi import FastAPI
from contextlib import asynccontextmanager
import structlog

from app.config import settings
from app.db.mongo_client import mongodb_client
from app.streams.event_processor import event_processor
from app.api.routes import router
from app.api.pharmacy_routes import router as pharmacy_router
from app.middleware.performance import PerformanceMonitoringMiddleware, metrics_endpoint
from app.services.notification_service import notification_service
from app.services.vector_service import vector_service

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer()
    ]
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting Clinical Trial Matching Platform")

    # Connect to MongoDB
    await mongodb_client.connect()

    # Start event processor
    await event_processor.start()

    logger.info("Application started successfully")

    yield

    # Shutdown
    logger.info("Shutting down application")

    # Stop event processor
    await event_processor.stop()

    # Close notification service
    await notification_service.close()

    # Close vector service HTTP client
    await vector_service.close()

    # Disconnect from MongoDB
    await mongodb_client.disconnect()

    logger.info("Application shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Real-Time AI Clinical Trial Matching Platform",
    description="Event-driven streaming architecture for clinical trial matching",
    version="1.0.0",
    lifespan=lifespan
)

# Add performance monitoring middleware
app.add_middleware(PerformanceMonitoringMiddleware)

# Include routes
app.include_router(router, prefix="/api/v1", tags=["Clinical Trial Matching"])
app.include_router(pharmacy_router, prefix="/api/v1", tags=["Pharmacy"])

# Add metrics endpoint
app.add_api_route("/metrics", metrics_endpoint, methods=["GET"], tags=["Monitoring"])


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "Real-Time AI Clinical Trial Matching Platform",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "database": "connected" if mongodb_client.client else "disconnected",
        "event_processor": "running" if event_processor.running else "stopped"
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True
    )

