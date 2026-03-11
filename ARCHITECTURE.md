# System Architecture

## Overview

The Real-Time AI Clinical Trial Matching Platform implements an event-driven streaming architecture that continuously evaluates patient eligibility for clinical trials.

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
│  │  3. Trial Retrieval Agent                            │     │
│  │     - Generate search query                          │     │
│  │     - Vector similarity search                       │     │
│  │     - Retrieve top candidates                        │     │
│  └──────────────────┬───────────────────────────────────┘     │
│                     ▼                                           │
│  ┌──────────────────────────────────────────────────────┐     │
│  │  4. Eligibility Reasoning Agent                      │     │
│  │     - Evaluate inclusion criteria                    │     │
│  │     - Check exclusion criteria                       │     │
│  │     - LLM-based reasoning                            │     │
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
│  • trial_matches - Match results                               │
│  • agent_memory - Reasoning history                            │
│  • patients - Updated profiles                                 │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    API / Notification Layer                     │
│                                                                 │
│  • GET /matches/{patient_id}                                   │
│  • WebSocket notifications (future)                            │
│  • EHR integration callbacks (future)                          │
└─────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Event Ingestion Layer

**Technology**: FastAPI

**Responsibilities**:
- Accept healthcare events via REST API
- Validate event schema
- Persist to MongoDB events collection
- Trigger immediate processing

**Event Types**:
- `prescription` - New medication prescribed
- `lab_result` - Lab test results
- `diagnosis` - Diagnosis updates
- `trial_published` - New trial available
- `patient_update` - Demographics/status change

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

### 5. Data Layer

**Technology**: MongoDB Atlas

**Collections**:

| Collection | Purpose | Indexes |
|------------|---------|---------|
| `patients` | Patient profiles | `_id`, `diagnosis` |
| `trials` | Clinical trials + embeddings | `_id`, `condition`, vector index |
| `events` | Healthcare events | `patient_id`, `timestamp`, `processed` |
| `trial_matches` | Match results | `(patient_id, trial_id)` unique |
| `agent_memory` | Reasoning history | `patient_id`, `timestamp` |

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

### Performance Optimization

- **Caching**: Redis for patient profiles and trial embeddings
- **Batch Processing**: Group events for bulk processing
- **Async I/O**: Non-blocking database and API calls
- **Connection Pooling**: Reuse MongoDB connections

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

