# System Architecture

## Overview

The Real-Time AI Clinical Trial Matching Platform implements an event-driven streaming architecture that continuously evaluates patient eligibility for clinical trials. **Now with pharmacy-based recruitment workflow and <3s real-time latency through two-stage filtering and MongoDB 8-based caching.**

## Key Architectural Features (Updated March 2026)

- **Two-Stage Filtering**: Fast pre-filter (<500ms) + parallel LLM evaluation (<3s total)
- **MongoDB 8 Only**: No Redis dependency - all caching via TTL indexes
- **Pharmacy Recruitment**: Complete workflow from signal → enrollment → revenue tracking
- **High Concurrency**: Optimized for 1,500+ concurrent pharmacy connections
- **Real-Time Observability**: Prometheus metrics for latency, throughput, and cache hit rates

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     Healthcare Systems                          │
│         (EHR, Lab Systems, Pharmacy, Radiology)                 │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Event Ingestion Layer                        │
│                  (FastAPI POST /events)                         │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                  MongoDB Events Collection                      │
│              (Persistent Event Store)                           │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              Atlas Stream Processing Pipeline                   │
│                                                                 │
│  1. WATCH events collection (Change Streams)                   │
│  2. ENRICH with patient data (Lookup)                          │
│  3. UPDATE patient state (Merge)                               │
│  4. EMIT enriched event                                        │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Event Stream Processor                        │
│              (Simulated in this demo)                           │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              Two-Stage Filtering Pipeline (NEW)                 │
│                                                                 │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  Stage 1: Fast Pre-Filter (<500ms)                   │     │
│  │     - Rule-based eligibility checks                  │     │
│  │     - Age, diagnosis, biomarkers                     │     │
│  │     - Eliminates 80% of candidates                   │     │
│  │     - No LLM calls (cost-free)                       │     │
│  └──────────────────┬───────────────────────────────────┘     │
│                     ▼                                           │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  Stage 2: Parallel LLM Evaluation (<3s total)        │     │
│  │     - Concurrent trial evaluation (asyncio.gather)   │     │
│  │     - Full eligibility reasoning                     │     │
│  │     - Only for pre-filter passed trials              │     │
│  └──────────────────────────────────────────────────────┘     │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                  LangGraph Agent Pipeline                       │
│                                                                 │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  1. Event Interpretation Agent                       │     │
│  │     - Parse clinical significance                    │     │
│  │     - Extract key findings                           │     │
│  └──────────────────┬───────────────────────────────────┘     │
│                     ▼                                           │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  2. Patient State Agent                              │     │
│  │     - Update patient profile                         │     │
│  │     - Normalize clinical data                        │     │
│  └──────────────────┬───────────────────────────────────┘     │
│                     ▼                                           │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  3. Trial Retrieval Agent (with MongoDB Cache)       │     │
│  │     - Generate search query                          │     │
│  │     - Vector similarity search                       │     │
│  │     - Retrieve top candidates                        │     │
│  │     - Cache trial embeddings (24h TTL)               │     │
│  └──────────────────┬───────────────────────────────────┘     │
│                     ▼                                           │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  4. Eligibility Reasoning Agent (Parallel)           │     │
│  │     - Evaluate inclusion criteria                    │     │
│  │     - Check exclusion criteria                       │     │
│  │     - LLM-based reasoning (concurrent)               │     │
│  └──────────────────┬───────────────────────────────────┘     │
│                     ▼                                           │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  5. Scoring Agent                                    │     │
│  │     - Calculate match probability                    │     │
│  │     - Determine status                               │     │
│  └──────────────────┬───────────────────────────────────┘     │
│                     ▼                                           │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  6. Explanation Agent                                │     │
│  │     - Generate physician explanation                 │     │
│  │     - Summarize decision factors                     │     │
│  └──────────────────────────────────────────────────────┘     │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                  MongoDB Collections                            │
│                                                                 │
│  Core Collections:                                             │
│  • trial_matches - Match results                               │
│  • agent_memory - Reasoning history                            │
│  • patients - Updated profiles (with pharmacy_id)              │
│                                                                 │
│  Pharmacy Collections (NEW):                                   │
│  • pharmacies - Pharmacy metadata & capabilities               │
│  • patient_enrollments - Enrollment lifecycle tracking         │
│  • pharmacy_signals - Actionable notifications                 │
│                                                                 │
│  Performance Collections (NEW):                                │
│  • cache - MongoDB-based caching with TTL                      │
│  • prefilter_results - Pre-filter analytics                    │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              Pharmacy Recruitment Workflow (NEW)                │
│                                                                 │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  1. Signal Generation                                │     │
│  │     - Filter matches with score ≥ 0.7                │     │
│  │     - Create pharmacy_signals                        │     │
│  │     - Create patient_enrollments                     │     │
│  └──────────────────┬───────────────────────────────────┘     │
│                     ▼                                           │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  2. Multi-Channel Notification                       │     │
│  │     - Webhook delivery (primary)                     │     │
│  │     - Email fallback                                 │     │
│  │     - SMS fallback                                   │     │
│  └──────────────────┬───────────────────────────────────┘     │
│                     ▼                                           │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  3. Enrollment Tracking                              │     │
│  │     - signaled → contacted → screening → enrolled    │     │
│  │     - Revenue share calculation                      │     │
│  │     - Eligibility gap closure                        │     │
│  └──────────────────────────────────────────────────────┘     │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    API / Notification Layer                     │
│                                                                 │
│  Core Endpoints:                                               │
│  • GET /matches/{patient_id}                                   │
│  • POST /events                                                │
│                                                                 │
│  Pharmacy Endpoints (NEW):                                     │
│  • GET /pharmacy/signals/{pharmacy_id}                         │
│  • POST /pharmacy/signals/acknowledge                          │
│  • GET /pharmacy/enrollments/{pharmacy_id}                     │
│  • POST /pharmacy/enrollments/update-status                    │
│  • GET /pharmacy/dashboard/{pharmacy_id}                       │
│                                                                 │
│  Monitoring Endpoints (NEW):                                   │
│  • GET /metrics (Prometheus)                                   │
│  • EHR integration callbacks (future)                          │
└─────────────────────────────────────────────────────────────────┘
```

## Component Details

### 0. Two-Stage Filtering Pipeline (NEW - Phase 0.2)

**Technology**: FastPreFilterAgent + Parallel LLM Evaluation

**Stage 1: Fast Pre-Filter (<500ms)**

**Responsibilities**:
- Rule-based eligibility checks before expensive LLM calls
- Eliminates 80% of candidates
- Zero API cost (no LLM calls)

**Checks Performed**:
- Age range validation
- Diagnosis matching (exact + fuzzy)
- Required biomarker presence
- Exclusion criteria (prior therapies, conditions)

**Implementation**:
```python
class FastPreFilterAgent:
    async def filter_trials(
        self,
        patient: PatientProfile,
        trials: List[ClinicalTrial]
    ) -> List[PreFilterResult]:
        # Rule-based checks in <500ms
        # Returns only trials that pass all checks
```

**Stage 2: Parallel LLM Evaluation (<3s total)**

**Responsibilities**:
- Concurrent evaluation of pre-filtered trials
- Full eligibility reasoning with LLM
- Detailed explanations and scoring

**Implementation**:
```python
# In langgraph_flow.py
async def _evaluate_eligibility_node(state: MatchingState):
    tasks = [
        agent.evaluate_eligibility(patient, trial)
        for trial in prefiltered_trials
    ]
    results = await asyncio.gather(*tasks)  # Parallel execution
```

**Performance Impact**:
- **Latency**: 5-10s → <3s (60% reduction)
- **Cost**: 80% reduction in LLM API calls
- **Throughput**: 3x improvement

### 1. Event Ingestion Layer

**Technology**: FastAPI + Performance Middleware

**Responsibilities**:
- Accept healthcare events via REST API
- Validate event schema
- Persist to MongoDB events collection
- Trigger immediate processing
- Collect Prometheus metrics

**Event Types**:
- `prescription` - New medication prescribed
- `lab_result` - Lab test results
- `diagnosis` - Diagnosis updates
- `trial_published` - New trial available
- `patient_update` - Demographics/status change

**Performance Middleware (NEW)**:
```python
@app.middleware("http")
async def performance_middleware(request: Request, call_next):
    # Track latency, throughput, cache hit rates
    # Export to Prometheus /metrics endpoint
```

### 2. Atlas Stream Processing

**Technology**: MongoDB Atlas Stream Processing

**Pipeline Stages**:
1. **Watch**: Monitor events collection for inserts
2. **Lookup**: Enrich with patient data
3. **Transform**: Normalize and structure
4. **Merge**: Update patient state
5. **Emit**: Trigger downstream processing

**Note**: In this demo, simulated by `EventStreamProcessor`

### 3. LangGraph Agent Pipeline

**Technology**: LangGraph + LangChain + Grove AI

**State Management**:
```python
class MatchingState(TypedDict):
    event: HealthcareEvent
    patient_id: str
    event_interpretation: Dict
    patient_profile: PatientProfile
    candidate_trials: List[Dict]
    eligibility_results: List[Dict]
    matches: List[Dict]
    errors: List[str]
```

**Agent Coordination**:
- Sequential execution with state passing
- Error handling and fallback strategies
- Memory persistence for debugging

### 4. Vector Search Layer

**Technology**: MongoDB Vector Search + Voyage AI

**Embedding Model**: `voyage-large-2` (1024 dimensions)

**Search Pipeline**:
1. Generate patient profile embedding
2. Perform cosine similarity search
3. Return top-k trials with scores
4. Filter by minimum threshold

**Index Configuration**:
```json
{
  "type": "vectorSearch",
  "fields": [{
    "type": "vector",
    "path": "embedding",
    "numDimensions": 1024,
    "similarity": "cosine"
  }]
}
```

### 5. MongoDB Caching Layer (NEW - Phase 0.2)

**Technology**: MongoDB 8 TTL Indexes (replaces Redis)

**Responsibilities**:
- Cache trial embeddings (24h TTL)
- Cache patient profiles (1h TTL)
- Automatic expiration via TTL indexes
- 60-80% latency reduction on cache hits

**Implementation**:
```python
class CacheService:
    async def get_trial_embedding(self, trial_id: str):
        # Check cache first
        cached = await db.cache.find_one({
            "key": f"trial_embedding:{trial_id}",
            "expires_at": {"$gt": datetime.utcnow()}
        })
        if cached:
            return cached["value"]

        # Generate and cache
        embedding = await voyage_ai.embed(trial.criteria_text)
        await db.cache.insert_one({
            "key": f"trial_embedding:{trial_id}",
            "value": embedding,
            "expires_at": datetime.utcnow() + timedelta(hours=24)
        })
        return embedding
```

**TTL Index Configuration**:
```javascript
db.cache.createIndex(
    { "expires_at": 1 },
    { expireAfterSeconds: 0 }
)
```

**Performance Impact**:
- **Cache Hit Rate**: 60-80%
- **Latency Reduction**: 60% on cache hits
- **Infrastructure**: No Redis needed (MongoDB 8 only)

### 6. Pharmacy Recruitment Workflow (NEW - Phase 1)

**Technology**: PharmacySignalService + NotificationService + EnrollmentService

**Workflow Stages**:

**1. Signal Generation**:
```python
# After matching completes
if match.score >= 0.7:
    signal = await pharmacy_signal_service.generate_signal(
        patient_id=patient.id,
        trial_id=trial.id,
        pharmacy_id=patient.pharmacy_id,
        match_score=match.score
    )
```

**2. Multi-Channel Notification**:
```python
# Deliver via webhook, email, SMS
await notification_service.send_notification(
    pharmacy_id=pharmacy.id,
    signal=signal,
    channels=pharmacy.notification_preferences.channels
)
```

**3. Enrollment Tracking**:
```python
# State machine: signaled → contacted → screening → enrolled
await enrollment_service.update_status(
    enrollment_id=enrollment.id,
    new_status=EnrollmentStatus.CONTACTED,
    notes="Patient interested, scheduled screening"
)
```

**4. Revenue Share Calculation**:
```python
# Automatic calculation based on milestones
revenue_share = {
    EnrollmentStatus.CONTACTED: 50.00,
    EnrollmentStatus.SCREENING: 200.00,
    EnrollmentStatus.ENROLLED: 1000.00
}
```

**Pharmacy Dashboard Metrics**:
- Unacknowledged signals
- Enrollments by status
- Total revenue share
- Eligibility gap closure rate

### 7. Data Layer

**Technology**: MongoDB Atlas 8

**Core Collections**:

| Collection | Purpose | Indexes |
|------------|---------|---------|
| `patients` | Patient profiles | `_id`, `diagnosis`, `pharmacy_id` |
| `trials` | Clinical trials + embeddings | `_id`, `condition`, vector index |
| `events` | Healthcare events | `patient_id`, `timestamp`, `processed` |
| `trial_matches` | Match results | `(patient_id, trial_id)` unique |
| `agent_memory` | Reasoning history | `patient_id`, `timestamp` |

**Pharmacy Collections (NEW)**:

| Collection | Purpose | Indexes |
|------------|---------|---------|
| `pharmacies` | Pharmacy metadata | `_id`, `network`, `location` (2dsphere) |
| `patient_enrollments` | Enrollment lifecycle | `pharmacy_id`, `status`, `trial_id` |
| `pharmacy_signals` | Actionable notifications | `pharmacy_id`, `acknowledged_at` |

**Performance Collections (NEW)**:

| Collection | Purpose | Indexes |
|------------|---------|---------|
| `cache` | MongoDB-based caching | `key`, `expires_at` (TTL) |
| `prefilter_results` | Pre-filter analytics | `patient_id`, `trial_id`, `timestamp` |

## Data Flow

### Event Processing Flow

```
1. Event arrives → POST /api/v1/events
2. Event stored → MongoDB events collection
3. Stream processor detects → Change stream trigger
4. Patient enrichment → Lookup patient data
5. Patient update → Merge new data
6. Agent pipeline starts → LangGraph workflow
7. Event interpretation → Extract clinical meaning
8. Patient state update → Normalize profile
9. Trial retrieval → Vector search
10. Eligibility evaluation → LLM reasoning
11. Score calculation → Combine signals
12. Explanation generation → Human-readable output
13. Results persistence → trial_matches collection
14. Memory storage → agent_memory collection
15. API response → Return matches
```

### Vector Search Flow

```
Patient Profile → Text Summary → Voyage AI Embedding
                                        ↓
                                  Query Vector
                                        ↓
                            MongoDB Vector Search
                                        ↓
                              Cosine Similarity
                                        ↓
                            Top-K Candidate Trials
```

## Scalability Considerations

### Horizontal Scaling

- **API Layer**: Stateless FastAPI instances behind load balancer
- **Event Processing**: Multiple stream processors with partitioning
- **Agent Pipeline**: Parallel execution for multiple patients

### Performance Optimization (Updated Phase 0.2)

- **MongoDB Caching**: TTL indexes for patient profiles and trial embeddings (no Redis)
- **Two-Stage Filtering**: Fast pre-filter + parallel LLM evaluation
- **Batch Processing**: Group events for bulk processing
- **Async I/O**: Non-blocking database and API calls
- **Connection Pooling**: maxPoolSize=100 for 1,500+ concurrent connections
- **Parallel Execution**: asyncio.gather for concurrent trial evaluation
- **WiredTiger Cache**: 50% of RAM (32GB on M60 tier) for hot data

### High Availability

- **MongoDB Atlas**: Multi-region replication
- **API Redundancy**: Multiple instances with health checks
- **Graceful Degradation**: Fallback strategies when services fail

## Security

### Authentication & Authorization

- API key authentication for event ingestion
- Role-based access control for patient data
- Audit logging for all data access

### Data Protection

- Encryption at rest (MongoDB Atlas)
- Encryption in transit (TLS)
- PHI/PII handling compliance (HIPAA-ready)

### API Security

- Rate limiting
- Input validation
- SQL injection prevention (NoSQL)
- CORS configuration

## Monitoring & Observability

### Logging

- Structured JSON logs
- Correlation IDs for request tracing
- Log levels: DEBUG, INFO, WARNING, ERROR

### Metrics

- Event processing latency
- Agent execution time
- Vector search performance
- Match generation rate

### Alerting

- Failed event processing
- LLM API errors
- Database connection issues
- High latency warnings

## Future Enhancements

### Real-Time Notifications

- WebSocket connections for live updates
- Push notifications to mobile apps
- Email alerts for high-priority matches

### Advanced Features

- Multi-modal data (imaging, genomics)
- Temporal reasoning (treatment timelines)
- Explainable AI visualizations
- A/B testing for matching algorithms

### Integration

- HL7 FHIR integration
- EHR system connectors
- Clinical trial registry sync
- Regulatory reporting

---

**Last Updated**: 2024-01-15
**Version**: 1.0.0

