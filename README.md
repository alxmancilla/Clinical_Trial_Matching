# Real-Time AI Clinical Trial Matching Platform

[![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-red.svg)](https://streamlit.io/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-brightgreen.svg)](https://www.mongodb.com/atlas)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-orange.svg)](https://github.com/langchain-ai/langgraph)
[![Voyage AI](https://img.shields.io/badge/Voyage-4--large-purple.svg)](https://www.voyageai.com/)

An event-driven demo platform for real-time clinical trial matching using AI agents, vector search, and MongoDB Atlas.

## Overview

This platform evaluates patient eligibility for clinical trials whenever healthcare events arrive (lab results, diagnoses, prescriptions). It demonstrates:

- **Event-Driven Processing**: Healthcare events trigger the full matching pipeline
- **Two-Stage Filtering**: Rule-based pre-filter → parallel LLM evaluation
- **AI Agent Orchestration**: LangGraph multi-agent workflow
- **Hybrid Search**: Vector (semantic) + full-text search via MongoDB Atlas
- **Medical Ontology**: Semantic expansion of diagnoses, drugs, and biomarkers (3-8x keyword expansion)
- **LLM Reasoning**: Grove AI (OpenAI-compatible) for eligibility evaluation
- **Pharmacy Recruitment**: Signal generation, enrollment tracking, revenue share
- **Streamlit UI**: Interactive demo interface

## Architecture

```
Healthcare Events (Lab Results, Diagnoses, Prescriptions)
           ↓
   FastAPI Event Ingestion
           ↓
   Event Stream Processor
           ↓
   ┌─────────────────────────────────────┐
   │   LangGraph Agent Pipeline          │
   │                                     │
   │  1. Event Interpretation Agent      │
   │  2. Patient State Agent             │
   │  3. Trial Retrieval Agent           │
   │     (Hybrid: vector + text search)  │
   │  4. Fast Pre-Filter                 │
   │     (rule-based, <500ms)            │
   │  5. Eligibility Reasoning Agent     │
   │     (parallel LLM evaluation)       │
   │  6. Scoring Agent                   │
   │  7. Explanation Agent               │
   └─────────────────────────────────────┘
           ↓
   Match Store (MongoDB trial_matches)
           ↓
   Pharmacy Recruitment Workflow
    • Signal generation (score ≥ 0.7)
    • Multi-channel notification
    • Enrollment lifecycle tracking
    • Revenue share calculation
           ↓
   Streamlit UI / REST API
```

## Quick Start

### 1. Install dependencies

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:

```env
# MongoDB Atlas
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/
MONGODB_DB_NAME=demo_ctm

# Grove AI — set the base URL (not the full /chat/completions path)
# The app automatically strips /chat/completions if accidentally included.
GROVE_API_KEY=your-grove-api-key
GROVE_ENDPOINT=https://grove-gateway-prod.azure-api.net/grove-foundry-prod/openai/v1
OPENAI_MODEL=gpt-4o

# Voyage AI (via MongoDB AI endpoint)
VOYAGE_API_KEY=pa-your-voyage-api-key
VOYAGE_ENDPOINT=https://ai.mongodb.com/v1/embeddings
```

### 3. Create MongoDB vector search index

In Atlas UI → your cluster → Search → Create Index on the `trials` collection:

- **Index name**: `trial_criteria_vector_index`
- **Field**: `embedding`, dimensions `1024`, similarity `cosine`

See `VECTOR_INDEX_SETUP.md` for detailed steps.

### 4. Run the Streamlit demo (recommended)

```bash
streamlit run streamlit_app.py
```

Opens at `http://localhost:8501`. Follow the tabs:

1. **Setup** — seed demo patients and trials (generates embeddings)
2. **Patients** — browse the 6 demo patient profiles
3. **Trials** — browse all 11 clinical trials with criteria
4. **Events** — fire events one at a time or all at once
5. **Matches** — view eligibility results per patient

### 5. CLI demo (alternative)

```bash
python run_demo.py
```

## Demo Data

### Patients (6)

Each patient is pre-positioned to be eligible for one or more trials after their event fires.

| ID | Diagnosis | Stage | Key Profile |
|---|---|---|---|
| patient_001 | NSCLC | IV | PD-L1 50%, post-cisplatin, no prior IO |
| patient_002 | NSCLC | IV | PD-L1 20%, treatment-naïve |
| patient_003 | NSCLC | IV | Prior pembrolizumab + progression |
| patient_004 | Melanoma | IV | BRAF V600E, prior dabrafenib only (MEK-naïve) |
| patient_005 | Breast Cancer | III | HER2+ IHC 3+, prior trastuzumab + pertuzumab |
| patient_006 | NSCLC | IV | PD-L1 75%, treatment-naïve |

### Clinical Trials (11)

| ID | Title | Condition | Phase |
|---|---|---|---|
| trial_101 | Checkpoint Inhibitor (PD-L1 ≥50%) | NSCLC | III |
| trial_102 | Combination Immunotherapy (PD-L1 <50%) | NSCLC | II |
| trial_103 | Second-Line After Checkpoint Inhibitor | NSCLC | I/II |
| trial_104 | Pembrolizumab Monotherapy (PD-L1 ≥50%) | NSCLC | III |
| trial_105 | Nivolumab + Chemotherapy (PD-L1 <50%) | NSCLC | III |
| trial_106 | Platinum Rechallenge | NSCLC | II |
| trial_201 | BRAF/MEK Combination (MEK-naïve) | Melanoma | III |
| trial_202 | Next-Gen BRAF/MEK After Progression | Melanoma | II |
| trial_203 | Anti-PD-1 Post-BRAF Inhibitor | Melanoma | III |
| trial_301 | HER2-Targeted ADC | Breast Cancer | II |
| trial_302 | Next-Generation HER2 ADC | Breast Cancer | II |

### Demo Event Sequence (9)

Events use all three EventType values: LAB_RESULT, DIAGNOSIS, and PRESCRIPTION. Prescriptions are supportive-care drugs that do not appear as exclusion criteria in any trial.

| # | Type | Patient | What it does |
|---|---|---|---|
| 1 | LAB_RESULT | patient_001 | PD-L1 updated to 65% → eligible for trial_101, trial_104 |
| 2 | PRESCRIPTION | patient_001 | Dexamethasone 4mg (supportive care) — safe for IO trials |
| 3 | DIAGNOSIS | patient_002 | Stage IV NSCLC with metastases → eligible for trial_102, trial_105 |
| 4 | LAB_RESULT | patient_003 | Progression confirmed after pembrolizumab → eligible for trial_103 |
| 5 | LAB_RESULT | patient_004 | BRAF V600E reconfirmed, progression on dabrafenib → eligible for trial_201, trial_202, trial_203 |
| 6 | PRESCRIPTION | patient_004 | Zoledronic acid 4mg IV (bone protection) — safe for melanoma trials |
| 7 | LAB_RESULT | patient_005 | HER2 IHC 3+, LVEF 65% → eligible for trial_301, trial_302 |
| 8 | PRESCRIPTION | patient_005 | Fulvestrant 500mg IM (hormone therapy) — not a HER2 agent, safe for ADC trials |
| 9 | DIAGNOSIS | patient_006 | Stage IV NSCLC, PD-L1 75%, treatment-naïve → eligible for trial_101, trial_104 |

### Expected Match Summary

After all 6 events, the expected eligible matches are:

```
patient_001 → trial_101 ✅  trial_104 ✅
patient_002 → trial_102 ✅  trial_105 ✅
patient_003 → trial_103 ✅
patient_004 → trial_201 ✅  trial_202 ✅  trial_203 ✅
patient_005 → trial_301 ✅  trial_302 ✅
patient_006 → trial_101 ✅  trial_104 ✅
```

## API Server

### Start

```bash
python -m app.main
```

API available at `http://localhost:8000` — interactive docs at `/docs`.

### Core Endpoints

**POST /api/v1/events** — fire a healthcare event (triggers matching pipeline)

```bash
curl -X POST http://localhost:8000/api/v1/events \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "lab_result",
    "patient_id": "patient_001",
    "data": {"PD-L1": "65%"}
  }'
```

**GET /api/v1/matches/{patient_id}** — retrieve match results

```bash
curl http://localhost:8000/api/v1/matches/patient_001?min_score=0.5
```

Response:
```json
[
  {
    "patient_id": "patient_001",
    "trial_id": "trial_101",
    "trial_title": "Checkpoint Inhibitor Trial for Advanced NSCLC",
    "score": 0.88,
    "status": "eligible",
    "explanation": "Patient meets all inclusion criteria...",
    "inclusion_met": ["Stage IV NSCLC", "PD-L1 ≥50%", "Prior platinum chemotherapy"],
    "exclusion_violated": []
  }
]
```

**POST /api/v1/patients** — create a patient  
**POST /api/v1/trials** — create a trial (embedding generated automatically)  
**GET /api/v1/trials** — list all trials  
**GET /metrics** — Prometheus metrics

### Pharmacy Endpoints

```bash
GET  /api/v1/pharmacy/signals/{pharmacy_id}
POST /api/v1/pharmacy/signals/acknowledge
GET  /api/v1/pharmacy/enrollments/{pharmacy_id}
POST /api/v1/pharmacy/enrollments/update-status
GET  /api/v1/pharmacy/dashboard/{pharmacy_id}
```

See `PHARMACY_API_GUIDE.md` for full reference.

## MongoDB Collections

| Collection | Purpose |
|---|---|
| `patients` | Patient demographics, biomarkers, medications |
| `trials` | Clinical trials with 1024-dim vector embeddings |
| `events` | Healthcare events (processed flag tracks pipeline runs) |
| `trial_matches` | Computed match results with scores and reasoning |
| `agent_memory` | Per-agent reasoning history |
| `pharmacies` | Pharmacy metadata and notification preferences |
| `patient_enrollments` | Enrollment lifecycle (signaled → contacted → screening → enrolled) |
| `pharmacy_signals` | Actionable notifications sent to pharmacies |
| `cache` | MongoDB TTL cache for trial embeddings and patient profiles |
| `prefilter_results` | Pre-filter pass/fail analytics |

## LangGraph Agent Pipeline

```
Event Interpretation Agent
  └── Structured events (LAB_RESULT / DIAGNOSIS / PRESCRIPTION):
      fast rule-based path — no LLM call
        ↓
Patient State Agent
        ↓
Trial Retrieval Agent  ←── Hybrid search (vector + full-text)
        ↓
Fast Pre-Filter        ←── Rule-based checks, no LLM cost
        ↓
Eligibility Reasoning Agent
  └── Parallel LLM evaluation (asyncio.gather)
  └── Returns eligibility decision + physician explanation
      in a single call per trial
        ↓
Match Generation       ←── Parallel scoring + status; reuses
                           explanation from eligibility call
```

**LLM calls per event**: 0 (event interp, fast path) + N parallel (eligibility, N = trials that pass pre-filter) + 0 (explanations, embedded in eligibility call)

**Scoring formula**: `score = 0.7 × (eligibility_base × confidence) + 0.3 × vector_score`

Eligible base = 0.8, excluded base = 0.2. Bonus +0.1 if all inclusion criteria met; penalty −0.2 per exclusion violation.

## Configuration

Key settings in `app/config.py` (overridable via `.env`):

| Setting | Default | Description |
|---|---|---|
| `vector_index_name` | `trial_criteria_vector_index` | Atlas Search index name |
| `embedding_dimension` | `1024` | Voyage AI embedding dimensions |
| `enable_hybrid_search` | `True` | Enable vector + text hybrid search |
| `hybrid_vector_weight` | `0.7` | Weight for vector search component |
| `hybrid_text_weight` | `0.3` | Weight for full-text search component |
| `agent_temperature` | `0.0` | LLM temperature (deterministic) |

## Project Structure

```
Clinical_Trial_Matching/
├── streamlit_app.py          # Streamlit demo UI
├── run_demo.py               # CLI demo runner
├── app/
│   ├── agents/
│   │   ├── event_agent.py
│   │   ├── patient_agent.py
│   │   ├── trial_agent.py          # Hybrid search integration
│   │   ├── eligibility_agent.py    # Parallel LLM evaluation
│   │   ├── scoring_agent.py
│   │   ├── explanation_agent.py
│   │   └── fast_prefilter.py       # Rule-based pre-filter
│   ├── api/
│   │   ├── routes.py
│   │   └── pharmacy_routes.py
│   ├── db/
│   │   ├── models.py
│   │   └── mongo_client.py
│   ├── graph/
│   │   └── langgraph_flow.py       # 7-node LangGraph workflow
│   ├── middleware/
│   │   └── performance.py          # Prometheus metrics
│   ├── services/
│   │   ├── matching_service.py
│   │   ├── vector_service.py       # Shared httpx client, hybrid search
│   │   ├── cache_service.py        # MongoDB TTL cache
│   │   ├── pharmacy_signal_service.py
│   │   ├── notification_service.py
│   │   └── enrollment_service.py
│   ├── streams/
│   │   ├── event_processor.py
│   │   └── atlas_stream_pipeline.json
│   ├── data/
│   │   ├── seed_patients.py        # 6 demo patients
│   │   └── seed_trials.py          # 11 trials with embedding generation
│   ├── scripts/
│   │   └── simulate_events.py
│   ├── config.py
│   └── main.py
├── requirements.txt
├── .env.example
├── ARCHITECTURE.md
├── SETUP_GUIDE.md
├── GROVE_API_INTEGRATION.md
├── VECTOR_INDEX_SETUP.md
├── HYBRID_SEARCH_SETUP.md
├── PHARMACY_API_GUIDE.md
└── PYTHON_314_NOTES.md
```

## Additional Documentation

- **`ARCHITECTURE.md`** — detailed system design and data flow
- **`SETUP_GUIDE.md`** — step-by-step setup including MongoDB index creation
- **`GROVE_API_INTEGRATION.md`** — Grove AI endpoint configuration
- **`VECTOR_INDEX_SETUP.md`** — MongoDB Atlas vector index setup
- **`HYBRID_SEARCH_SETUP.md`** — optional hybrid search index setup
- **`PHARMACY_API_GUIDE.md`** — pharmacy API reference with examples
- **`PYTHON_314_NOTES.md`** — Python 3.14 compatibility notes

## Acknowledgments

- **MongoDB Atlas** — vector search and streaming infrastructure
- **LangChain/LangGraph** — agent orchestration framework
- **Grove AI** — LLM reasoning and eligibility evaluation
- **Voyage AI** — semantic embeddings (voyage-4-large, 1024 dimensions)
- **FastAPI** — async Python web framework
- **Streamlit** — demo UI framework
