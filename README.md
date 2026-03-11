# Real-Time AI Clinical Trial Matching Platform

[![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green.svg)](https://fastapi.tiangolo.com/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-brightgreen.svg)](https://www.mongodb.com/atlas)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-orange.svg)](https://github.com/langchain-ai/langgraph)
[![Voyage AI](https://img.shields.io/badge/Voyage-4--large-purple.svg)](https://www.voyageai.com/)

An advanced **event-driven streaming architecture** for real-time clinical trial matching using AI agents, vector search, and MongoDB Atlas.

## 🎯 Overview

This platform continuously evaluates patient eligibility for clinical trials whenever new healthcare events arrive. It demonstrates a production-ready architecture combining:

- **Event-Driven Processing**: Real-time event streaming with MongoDB Change Streams
- **AI Agent Orchestration**: LangGraph multi-agent workflow for intelligent matching
- **Vector Search**: Semantic trial retrieval using MongoDB AI (Voyage embeddings)
- **LLM Reasoning**: Grove AI (OpenAI-compatible) for eligibility evaluation
- **Async Python**: High-performance async/await architecture with FastAPI

## 🏗️ Architecture

```
Healthcare Events (Prescriptions, Labs, Diagnoses)
           ↓
   Atlas Stream Processing
           ↓
      Event Router
           ↓
   LangGraph Agent Pipeline
    ├─ Event Interpretation Agent
    ├─ Patient State Agent
    ├─ Trial Retrieval Agent (Vector Search)
    ├─ Eligibility Reasoning Agent (LLM)
    ├─ Scoring Agent
    └─ Explanation Agent
           ↓
   Match Store (MongoDB)
           ↓
   Notification / API Layer
```

## 🚀 Key Features

### Real-Time Event Processing
- **Continuous Monitoring**: Automatically processes new healthcare events
- **State Updates**: Maintains up-to-date patient profiles
- **Instant Matching**: Triggers trial re-evaluation on every event

### AI-Powered Matching
- **Semantic Search**: Vector embeddings for intelligent trial retrieval
- **LLM Reasoning**: Structured eligibility evaluation with explanations
- **Multi-Agent System**: Specialized agents for each matching step
- **Confidence Scoring**: Probabilistic match scores with reasoning

### Production-Ready
- **Async Architecture**: Non-blocking I/O for high throughput
- **Structured Logging**: JSON logs with correlation IDs
- **Error Handling**: Graceful degradation and fallback strategies
- **API-First**: RESTful API with OpenAPI documentation

## 📋 Prerequisites

- Python 3.14 (see `PYTHON_314_NOTES.md` for compatibility notes)
- MongoDB Atlas account (free tier works)
- Grove AI API key (OpenAI-compatible endpoint)
- Voyage AI API key (for embeddings via MongoDB AI endpoint)

## 🛠️ Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd Clinical_Trial_Matching
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

Create a `.env` file from the example:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
# MongoDB Atlas
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/
MONGODB_DB_NAME=demo_ctm

# Grove AI (OpenAI-compatible endpoint)
# Note: Grove uses 'api-key' header instead of standard 'Authorization: Bearer'
# See GROVE_API_INTEGRATION.md for details
GROVE_API_KEY=your-grove-api-key
GROVE_ENDPOINT=https://grove-gateway-prod.azure-api.net/grove-foundry-prod/openai/v1/chat/completions
OPENAI_MODEL=gpt-4o

# Voyage AI (via MongoDB AI endpoint)
# Note: Voyage uses 'Authorization: Bearer' header
# Model: voyage-4-large (1024 dimensions)
VOYAGE_API_KEY=pa-your-voyage-api-key
VOYAGE_ENDPOINT=https://ai.mongodb.com/v1/embeddings

# Application
LOG_LEVEL=INFO
ENVIRONMENT=development
```

### 5. Setup MongoDB Vector Search Index

**Required for vector search functionality**. Create a vector search index in MongoDB Atlas:

1. Go to Atlas UI → Database → Search
2. Create Search Index on the `trials` collection
3. Use the following configuration:
   - **Index Name**: `trial_criteria_vector_index`
   - **Field Path**: `embedding`
   - **Dimensions**: `1024`
   - **Similarity**: `cosine`

See `VECTOR_INDEX_SETUP.md` for detailed instructions.

## 🎮 Quick Start Demo

Run the complete demo scenario:

```bash
python run_demo.py
```

This will:
1. ✅ Connect to MongoDB Atlas
2. ✅ Seed 4 demo patients with detailed clinical profiles
3. ✅ Seed 11 clinical trials across NSCLC, Melanoma, and Breast Cancer
4. ✅ Generate 1024-dimension vector embeddings (Voyage AI)
5. ✅ Simulate 5 healthcare events (prescriptions, labs, diagnoses)
6. ✅ Show real-time matching results with eligibility reasoning
7. ✅ Display final summary of all patient matches

### Demo Event Sequence

The demo processes **5 realistic healthcare events**:

1. **Event 1/5**: PRESCRIPTION - patient_002 receives nivolumab (PD-1 inhibitor)
2. **Event 2/5**: LAB_RESULT - patient_001 PD-L1 = 60%
3. **Event 3/5**: PRESCRIPTION - patient_001 receives pembrolizumab
4. **Event 4/5**: LAB_RESULT - patient_002 PD-L1 = 25%, EGFR negative
5. **Event 5/5**: DIAGNOSIS - patient_003 melanoma stage IV progression

### Expected Output

```
Event 1/5: PRESCRIPTION for patient_002
→ Interpreting event with Grove AI...
→ Updating patient medications...
→ Retrieving relevant trials (vector search)...
→ Evaluating eligibility with LLM reasoning...

Matches found: 5
  ❌ trial_104: excluded (score: 0.35)
     Reason: Prior PD-1 therapy violates exclusion criteria
  ❌ trial_103: excluded (score: 0.32)
     Reason: Requires documented radiographic progression

...

Final Summary - All Patient Matches

patient_001: 5 matches
  • trial_103: excluded (score: 0.30)
  • trial_101: excluded (score: 0.26)
  • trial_104: excluded (score: 0.16)
  • trial_105: excluded (score: 0.15)
  • trial_102: excluded (score: 0.14)

patient_002: 5 matches
  • trial_103: excluded (score: 0.32)
  • trial_105: excluded (score: 0.16)
  • trial_102: excluded (score: 0.16)
  • trial_101: excluded (score: 0.15)
  • trial_104: excluded (score: 0.15)

patient_003: 3 matches
  • trial_203: eligible (score: 0.76) ✅
  • trial_202: excluded (score: 0.32)
  • trial_201: excluded (score: 0.28)
```

### Demo Database Contents

**Patients**: 4 patients with detailed clinical profiles
- patient_001: NSCLC Stage IV, PD-L1 60%, ECOG 0-1
- patient_002: NSCLC Stage IIIB, PD-L1 25%, ECOG 0
- patient_003: Melanoma Stage IV, BRAF V600E, ECOG 1
- patient_004: Breast Cancer HER2+, ECOG 0

**Trials**: 11 clinical trials
- 6 NSCLC trials (trial_101-106)
- 3 Melanoma trials (trial_201-203)
- 2 Breast Cancer trials (trial_301-302)

## 🌐 API Server

### Start the Server

```bash
python -m app.main
```

The API will be available at `http://localhost:8000`

### API Documentation

Interactive API docs: `http://localhost:8000/docs`

### API Endpoints

#### Create Patient
```bash
POST /api/v1/patients
Content-Type: application/json

{
  "_id": "patient_005",
  "age": 62,
  "diagnosis": "non-small cell lung cancer",
  "stage": "IV",
  "biomarkers": {"PD-L1": "45%"},
  "medications": ["carboplatin"]
}
```

#### Create Clinical Trial
```bash
POST /api/v1/trials
Content-Type: application/json

{
  "_id": "trial_999",
  "title": "Novel Immunotherapy Trial",
  "criteria_text": "Phase II trial for stage IV NSCLC with PD-L1 >40%",
  "inclusion_criteria": ["Stage IV NSCLC", "PD-L1 >40%"],
  "exclusion_criteria": ["Prior immunotherapy"],
  "phase": "II",
  "condition": "non-small cell lung cancer"
}
```

#### Create Healthcare Event
```bash
POST /api/v1/events
Content-Type: application/json

{
  "event_type": "prescription",
  "patient_id": "patient_005",
  "data": {
    "drug": "pembrolizumab",
    "dose": "200mg"
  }
}
```

**Response**: Triggers the matching pipeline immediately

#### Get Patient Matches
```bash
GET /api/v1/matches/patient_005?min_score=0.5
```

**Response**:
```json
[
  {
    "patient_id": "patient_005",
    "trial_id": "trial_101",
    "trial_title": "Checkpoint Inhibitor Trial",
    "score": 0.87,
    "status": "eligible",
    "explanation": "Patient meets PD-L1 threshold...",
    "inclusion_met": ["Stage IV NSCLC", "PD-L1 ≥50%"],
    "exclusion_violated": []
  }
]
```

## 📊 MongoDB Collections

### `patients`
Stores patient demographics and clinical data
```json
{
  "_id": "patient_001",
  "age": 60,
  "diagnosis": "non-small cell lung cancer",
  "stage": "IV",
  "biomarkers": {"PD-L1": "55%"},
  "medications": ["cisplatin"],
  "medical_history": []
}
```

### `trials`
Clinical trials with vector embeddings
```json
{
  "_id": "trial_101",
  "title": "Checkpoint Inhibitor Trial",
  "criteria_text": "Phase III trial...",
  "inclusion_criteria": [...],
  "exclusion_criteria": [...],
  "embedding": [0.123, -0.456, ...]  // 1024-dim vector
}
```

### `events`
Healthcare events triggering matching
```json
{
  "event_type": "prescription",
  "patient_id": "patient_001",
  "data": {"drug": "pembrolizumab"},
  "timestamp": "2024-01-15T10:30:00Z",
  "processed": false
}
```

### `trial_matches`
Computed trial matches
```json
{
  "patient_id": "patient_001",
  "trial_id": "trial_101",
  "score": 0.88,
  "status": "eligible",
  "explanation": "Patient meets all criteria...",
  "reasoning_steps": [...],
  "inclusion_met": [...],
  "exclusion_violated": []
}
```

### `agent_memory`
Agent reasoning history
```json
{
  "patient_id": "patient_001",
  "trial_id": "trial_101",
  "agent_name": "EligibilityReasoningAgent",
  "reasoning": "Detailed analysis...",
  "decision": {"eligible": true, "confidence": 0.9}
}
```

## 🤖 LangGraph Agent Pipeline

### Agent Flow

```mermaid
graph TD
    A[Event Interpretation Agent] --> B[Patient State Agent]
    B --> C[Trial Retrieval Agent]
    C --> D[Eligibility Reasoning Agent]
    D --> E[Scoring Agent]
    E --> F[Explanation Agent]
```

### Agent Descriptions

1. **Event Interpretation Agent**
   - Analyzes healthcare events
   - Extracts clinical implications
   - Identifies trial eligibility impacts

2. **Patient State Agent**
   - Updates patient profiles
   - Maintains normalized state
   - Tracks medication and biomarker changes

3. **Trial Retrieval Agent**
   - Generates search queries from patient profiles
   - Performs vector similarity search
   - Returns top candidate trials

4. **Eligibility Reasoning Agent**
   - Evaluates inclusion/exclusion criteria
   - Uses GPT-4 for structured reasoning
   - Provides confidence scores

5. **Scoring Agent**
   - Combines eligibility + vector similarity
   - Calculates match probability
   - Determines match status

6. **Explanation Agent**
   - Generates physician-friendly explanations
   - Summarizes key decision factors
   - Provides actionable insights

## 🔧 Advanced Configuration

### Vector Search Settings

Edit `app/config.py`:

```python
vector_index_name = "trial_criteria_vector_index"
embedding_dimension = 1024  # Voyage-4-large model
voyage_model = "voyage-4-large"
```

### Agent Model Settings

```python
agent_model = "gpt-4o"  # Grove AI endpoint
agent_temperature = 0.0  # Deterministic reasoning
```

### Event Processing

```python
# Enable background event processor
await event_processor.start()

# Process events immediately via API
await event_processor.process_event_immediately(event)
```

## 📁 Project Structure

```
Clinical_Trial_Matching/
├── app/
│   ├── agents/              # LangGraph agents
│   │   ├── event_agent.py
│   │   ├── patient_agent.py
│   │   ├── trial_agent.py
│   │   ├── eligibility_agent.py
│   │   ├── scoring_agent.py
│   │   └── explanation_agent.py
│   ├── api/                 # FastAPI routes
│   │   └── routes.py
│   ├── db/                  # Database layer
│   │   ├── models.py
│   │   └── mongo_client.py
│   ├── graph/               # LangGraph workflow
│   │   └── langgraph_flow.py
│   ├── services/            # Business logic
│   │   ├── matching_service.py
│   │   └── vector_service.py
│   ├── streams/             # Event processing
│   │   ├── event_processor.py
│   │   └── atlas_stream_pipeline.json
│   ├── data/                # Demo data
│   │   ├── seed_patients.py
│   │   └── seed_trials.py
│   ├── scripts/             # Utilities
│   │   └── simulate_events.py
│   ├── config.py
│   └── main.py
├── run_demo.py              # Demo runner
├── requirements.txt
├── .env.example
└── README.md
```

## 🧪 Testing

### Run Demo Scenario
```bash
python run_demo.py
```

### Test Individual Components
```python
# Test vector search
from app.services.vector_service import vector_service
embedding = await vector_service.generate_embedding("Stage IV lung cancer")

# Test agent
from app.agents.eligibility_agent import EligibilityReasoningAgent
agent = EligibilityReasoningAgent()
result = await agent.evaluate_eligibility(patient_profile, trial)
```

## 🔍 Monitoring & Debugging

### Structured Logs

All logs are in JSON format:
```json
{
  "event": "Eligibility evaluated",
  "patient_id": "patient_001",
  "trial_id": "trial_101",
  "eligible": true,
  "timestamp": "2024-01-15T10:30:00Z",
  "level": "info"
}
```

### Agent Memory

Query agent reasoning:
```python
memories = await mongodb_client.agent_memory.find({
    "patient_id": "patient_001"
}).sort("timestamp", -1).to_list(10)
```

## 🚀 Production Deployment

### Atlas Stream Processing

Replace simulated event processor with real Atlas Stream Processing:

1. Create stream processor in Atlas UI
2. Use pipeline from `app/streams/atlas_stream_pipeline.json`
3. Configure triggers to call matching API

### Scaling Considerations

- **Horizontal Scaling**: Deploy multiple API instances behind load balancer
- **Event Queue**: Use MongoDB Change Streams or Kafka for event distribution
- **Caching**: Cache trial embeddings and patient profiles
- **Rate Limiting**: Implement rate limits for LLM API calls

## 📚 Use Cases

### Continuous Eligibility Monitoring
- Monitor patients for trial eligibility changes
- Alert when new matching trials become available
- Track eligibility over treatment course

### Trial Recruitment
- Automatically identify eligible patients
- Prioritize outreach based on match scores
- Generate recruitment reports

### Clinical Decision Support
- Provide trial options at point of care
- Explain eligibility decisions to physicians
- Support shared decision-making

## 🤝 Contributing

This is a demo project showcasing advanced AI architecture patterns. Feel free to:
- Extend with additional agents
- Add new event types
- Implement custom matching logic
- Integrate with EHR systems

## 📄 License

MIT License - See LICENSE file for details

## 📖 Additional Documentation

- **`SETUP_GUIDE.md`** - Complete step-by-step setup instructions
- **`ARCHITECTURE.md`** - Detailed system architecture and design patterns
- **`EXAMPLES.md`** - API usage examples and code snippets
- **`PYTHON_314_NOTES.md`** - Python 3.14 compatibility notes
- **`GROVE_API_INTEGRATION.md`** - Grove AI API integration guide
- **`VECTOR_INDEX_SETUP.md`** - MongoDB vector index setup instructions
- **`PROJECT_SUMMARY.md`** - High-level project overview

## 🔧 Recent Improvements

### Version 2.0 Updates (March 2026)

✅ **Enhanced Trial Database**
- Expanded from 5 to 11 clinical trials
- Added trials for NSCLC, Melanoma, and Breast Cancer
- Improved match quality with targeted trial designs

✅ **Expanded Event Stream**
- Increased from 4 to 5 demo events
- Added initial prescription event to demonstrate prior therapy impact
- Shows realistic eligibility changes over time

✅ **Improved Data Quality**
- Added ECOG performance status to all patients
- Enhanced medical histories with detailed prior therapies
- Better biomarker tracking (PD-L1, BRAF, HER2, EGFR)

✅ **Fixed Critical Issues**
- MongoDB update conflicts resolved
- Event interpretation error handling improved
- Final summary now displays all matches (not just top 2)
- Safe string handling in logging statements

✅ **Better Clinical Realism**
- Demonstrates how prior therapies affect eligibility
- Shows exclusion criteria in action (e.g., prior PD-1 therapy)
- Realistic progression scenarios

## 🙏 Acknowledgments

- **MongoDB Atlas**: Vector search and streaming infrastructure
- **LangChain/LangGraph**: Agent orchestration framework
- **Grove AI**: LLM reasoning and eligibility evaluation
- **Voyage AI**: High-quality semantic embeddings (voyage-4-large)
- **FastAPI**: Modern async Python web framework

---

**Built with ❤️ for the healthcare AI community**


