"""
Performance monitoring middleware with Prometheus metrics
Tracks latency, throughput, and error rates for real-time monitoring
"""
from typing import Callable
from fastapi import Request, Response
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
import time
import structlog

logger = structlog.get_logger()

# Prometheus metrics

# Latency histogram for matching operations
matching_latency_seconds = Histogram(
    'matching_latency_seconds',
    'Time to complete patient-trial matching',
    buckets=[0.5, 1.0, 2.0, 3.0, 5.0, 10.0, 30.0, 60.0]
)

# Request latency histogram for API endpoints
http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request latency',
    ['method', 'endpoint', 'status'],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0]
)

# Request counter
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

# Event processing counter
events_processed_total = Counter(
    'events_processed_total',
    'Total healthcare events processed',
    ['event_type', 'status']
)

# Trial match counter
trial_matches_total = Counter(
    'trial_matches_total',
    'Total trial matches generated',
    ['status']
)

# Pre-filter metrics
prefilter_checks_total = Counter(
    'prefilter_checks_total',
    'Total pre-filter checks performed',
    ['result']  # 'passed' or 'failed'
)

prefilter_latency_seconds = Histogram(
    'prefilter_latency_seconds',
    'Pre-filter evaluation latency',
    buckets=[0.01, 0.05, 0.1, 0.2, 0.5, 1.0]
)

# LLM evaluation metrics
llm_evaluation_total = Counter(
    'llm_evaluation_total',
    'Total LLM evaluations performed',
    ['agent_type']
)

llm_evaluation_latency_seconds = Histogram(
    'llm_evaluation_latency_seconds',
    'LLM evaluation latency',
    ['agent_type'],
    buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)

# Cache metrics
cache_operations_total = Counter(
    'cache_operations_total',
    'Total cache operations',
    ['operation', 'result']  # operation: get/set, result: hit/miss/success/failure
)

# Active connections gauge
active_connections = Gauge(
    'active_connections',
    'Number of active database connections'
)

# Pharmacy signal metrics
pharmacy_signals_sent_total = Counter(
    'pharmacy_signals_sent_total',
    'Total pharmacy signals sent',
    ['pharmacy_id']
)

# Hybrid search metrics (Phase 0.2.1)
hybrid_search_total = Counter(
    'hybrid_search_total',
    'Total hybrid search operations',
    ['search_type']  # 'hybrid', 'vector_only', 'text_only'
)

hybrid_search_latency_seconds = Histogram(
    'hybrid_search_latency_seconds',
    'Hybrid search latency',
    ['search_type'],
    buckets=[0.1, 0.2, 0.5, 1.0, 2.0, 5.0]
)

vector_search_score = Histogram(
    'vector_search_score',
    'Vector search score distribution',
    buckets=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
)

text_search_score = Histogram(
    'text_search_score',
    'Text search score distribution',
    buckets=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
)

combined_search_score = Histogram(
    'combined_search_score',
    'Combined hybrid search score distribution',
    buckets=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
)

match_quality_improvement = Gauge(
    'match_quality_improvement',
    'Match quality improvement from hybrid search (%)'
)


class PerformanceMonitoringMiddleware:
    """
    FastAPI middleware for performance monitoring
    Tracks request latency and counts
    """
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        # Extract request info
        method = scope["method"]
        path = scope["path"]
        
        # Skip metrics endpoint
        if path == "/metrics":
            await self.app(scope, receive, send)
            return
        
        # Start timer
        start_time = time.time()
        
        # Track response status
        status_code = 500
        
        async def send_wrapper(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)
        
        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            # Record metrics
            duration = time.time() - start_time
            
            # Normalize endpoint (remove IDs)
            endpoint = self._normalize_endpoint(path)
            
            http_request_duration_seconds.labels(
                method=method,
                endpoint=endpoint,
                status=status_code
            ).observe(duration)
            
            http_requests_total.labels(
                method=method,
                endpoint=endpoint,
                status=status_code
            ).inc()
            
            logger.debug(
                "HTTP request completed",
                method=method,
                path=path,
                status=status_code,
                duration_seconds=round(duration, 3)
            )
    
    def _normalize_endpoint(self, path: str) -> str:
        """Normalize endpoint path for metrics (remove IDs)"""
        parts = path.split("/")
        normalized = []
        
        for part in parts:
            # Replace UUIDs and numeric IDs with placeholder
            if part and (len(part) > 20 or part.isdigit()):
                normalized.append("{id}")
            else:
                normalized.append(part)
        
        return "/".join(normalized)


async def metrics_endpoint(request: Request) -> Response:
    """
    Prometheus metrics endpoint
    Exposes metrics in Prometheus format
    """
    metrics_data = generate_latest()
    return Response(content=metrics_data, media_type=CONTENT_TYPE_LATEST)


# Helper functions for tracking custom metrics

def track_matching_latency(duration_seconds: float):
    """Track matching operation latency"""
    matching_latency_seconds.observe(duration_seconds)


def track_event_processed(event_type: str, status: str):
    """Track event processing"""
    events_processed_total.labels(event_type=event_type, status=status).inc()


def track_trial_match(status: str):
    """Track trial match generation"""
    trial_matches_total.labels(status=status).inc()


def track_prefilter_check(passed: bool, duration_seconds: float):
    """Track pre-filter check"""
    result = "passed" if passed else "failed"
    prefilter_checks_total.labels(result=result).inc()
    prefilter_latency_seconds.observe(duration_seconds)


def track_llm_evaluation(agent_type: str, duration_seconds: float):
    """Track LLM evaluation"""
    llm_evaluation_total.labels(agent_type=agent_type).inc()
    llm_evaluation_latency_seconds.labels(agent_type=agent_type).observe(duration_seconds)


def track_cache_operation(operation: str, result: str):
    """Track cache operation"""
    cache_operations_total.labels(operation=operation, result=result).inc()


def track_pharmacy_signal(pharmacy_id: str):
    """Track pharmacy signal sent"""
    pharmacy_signals_sent_total.labels(pharmacy_id=pharmacy_id).inc()


# Hybrid search tracking functions (Phase 0.2.1)

def track_hybrid_search(search_type: str, duration_seconds: float):
    """
    Track hybrid search operation

    Args:
        search_type: Type of search ('hybrid', 'vector_only', 'text_only')
        duration_seconds: Search duration in seconds
    """
    hybrid_search_total.labels(search_type=search_type).inc()
    hybrid_search_latency_seconds.labels(search_type=search_type).observe(duration_seconds)


def track_search_scores(
    vector_score: float = None,
    text_score: float = None,
    combined_score: float = None
):
    """
    Track search score distributions for quality monitoring

    Args:
        vector_score: Vector search score (0-1)
        text_score: Text search score (0-1)
        combined_score: Combined hybrid score (0-1)
    """
    if vector_score is not None:
        vector_search_score.observe(vector_score)
    if text_score is not None:
        text_search_score.observe(text_score)
    if combined_score is not None:
        combined_search_score.observe(combined_score)


def update_match_quality_improvement(improvement_percentage: float):
    """
    Update match quality improvement gauge

    Args:
        improvement_percentage: Percentage improvement in match quality (e.g., 15.5 for 15.5%)
    """
    match_quality_improvement.set(improvement_percentage)

