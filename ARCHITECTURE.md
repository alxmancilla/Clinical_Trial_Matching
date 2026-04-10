# System Architecture

## Overview

The Real-Time AI Clinical Trial Matching Platform implements an event-driven streaming architecture that continuously evaluates patient eligibility for clinical trials. **Now with pharmacy-based recruitment workflow and <3s real-time latency through two-stage filtering and MongoDB 8-based caching.**

## Key Architectural Features (Updated April 2026)

- **Two-Stage Filtering**: Fast pre-filter (<500ms) + parallel LLM evaluation (<3s total)
- **Reduced LLM Round-Trips**: Event interpretation skipped for structured events; eligibility + explanation combined into one LLM call per trial
- **Fully Parallel Match Generation**: Eligibility evaluation and explanation generation both run via `asyncio.gather`
- **MongoDB 8 Only**: No Redis dependency — all caching via TTL indexes
- **Pharmacy Recruitment**: Complete workflow from signal → enrollment → revenue tracking
- **Streamlit UI**: Interactive 5-tab demo interface (primary demo path)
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
│  │     - Structured events (LAB_RESULT, DIAGNOSIS,      │     │
│  │       PRESCRIPTION): fast rule-based path (no LLM)  │     │
│  │     - Freetext events only: LLM interpretation       │     │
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
│  │     - Hybrid search (vector + full-text)             │     │
│  │     - Retrieve top candidates                        │     │
│  │     - Cache trial embeddings (24h TTL)               │     │
│  └──────────────────┬───────────────────────────────────┘     │
│                     ▼                                           │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  4. Eligibility Reasoning Agent (Parallel)           │     │
│  │     - Evaluate inclusion/exclusion criteria          │     │
│  │     - Returns eligibility + physician explanation    │     │
│  │       in a single LLM call per trial                 │     │
│  │     - All trials evaluated concurrently              │     │
│  └──────────────────┬───────────────────────────────────┘     │
│                     ▼                                           │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  5. Match Generation (Parallel)                      │     │
│  │     - Score calculation (rule-based, no LLM)         │     │
│  │     - Status determination                           │     │
│  │     - Reuses explanation from step 4                 │     │
│  │     - All matches built concurrently                 │     │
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

### 0. LLM Cost Reduction Pipeline

**Technology**: FastPreFilterAgent + structured-event fast path + combined eligibility/explanation prompt

**Fast Path: Structured Event Interpretation**

All three demo event types (LAB_RESULT, DIAGNOSIS, PRESCRIPTION) have structured key/value data fields. The EventInterpretationAgent detects these and uses a rule-based fallback instead of calling the LLM:

```python
_STRUCTURED_TYPES = {EventType.LAB_RESULT, EventType.DIAGNOSIS, EventType.PRESCRIPTION}

async def interpret_event(self, event):
    if event.event_type in _STRUCTURED_TYPES:
        return self._fallback_interpretation(event)  # no LLM call
    ...
```

**Stage 1: Fast Pre-Filter (<500ms)**

Rule-based eligibility checks before any LLM call:
- Age range validation
- Diagnosis matching (exact + fuzzy)
- Required biomarker presence
- Exclusion criteria (prior therapies, conditions)

Eliminates non-matching trials at zero API cost.

**Stage 2: Parallel LLM Evaluation — eligibility + explanation in one call**

Each trial requires only one LLM call. The eligibility prompt returns an `"explanation"` field alongside the decision, eliminating the separate ExplanationAgent round-trip:

```python
# eligibility_agent.py prompt asks for:
# { "eligible": ..., "inclusion_met": [...], "exclusion_violated": [...],
#   "reasoning": ..., "confidence": ...,
#   "explanation": "2-3 sentence physician-facing summary" }

# _generate_matches_node uses explanation from eligibility result:
explanation = eligibility_result.get("explanation") or await explanation_agent.generate_explanation(...)
```

All trials are evaluated concurrently:
```python
results = await asyncio.gather(*tasks)
```

**Net LLM call reduction per event** (vs. original):

| Step | Before | After |
|---|---|---|
| Event interpretation | 1 LLM call | 0 (fast path) |
| Eligibility per trial | 1 LLM call | 1 LLM call (unchanged) |
| Explanation per trial | 1 LLM call | 0 (embedded in eligibility) |
| **Total for 5 trials** | **11 calls sequential** | **5 calls parallel** |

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
1.  Event arrives → POST /api/v1/events  (or Streamlit UI)
2.  Event stored → MongoDB events collection
3.  Stream processor detects → immediate processing
4.  Agent pipeline starts → LangGraph 6-node workflow
5.  Event interpretation → fast rule-based path for structured events
6.  Patient state update → fetch + normalize profile from MongoDB
7.  Trial retrieval → hybrid search (vector + full-text)
8.  Pre-filter → rule-based exclusion of non-matching trials (no LLM)
9.  Eligibility evaluation → parallel LLM calls, one per trial
                              (returns eligibility + explanation in same call)
10. Match generation → parallel scoring + status determination
11. Results persistence → trial_matches collection (upsert)
12. Pharmacy signals → generated for matches with score ≥ 0.7
13. Event marked processed → events.processed = true
14. API / Streamlit response → return matches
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

### Performance Optimization (Updated April 2026)

- **Skip event interpretation LLM**: Structured event types (LAB_RESULT, DIAGNOSIS, PRESCRIPTION) bypass the LLM entirely — saves one round-trip per event
- **Combined eligibility + explanation**: Single LLM call per trial returns both the eligibility decision and the physician-facing explanation; the ExplanationAgent is only invoked as a fallback
- **Fully parallel match generation**: `asyncio.gather` used in both the eligibility node and the match-generation node
- **Two-Stage Filtering**: Fast rule-based pre-filter eliminates non-matching trials before any LLM call
- **MongoDB Caching**: TTL indexes for trial embeddings (24h) and patient profiles (1h); no Redis dependency
- **Async I/O**: Non-blocking database and API calls throughout
- **Connection Pooling**: Persistent `httpx.AsyncClient` shared across embedding requests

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

**Last Updated**: 2026-04-10
**Version**: 1.2.0

