# Setup Guide

Complete step-by-step guide to get the Clinical Trial Matching Platform running.

## Prerequisites Checklist

- [ ] Python 3.14 installed (see `PYTHON_314_NOTES.md` for compatibility)
- [ ] MongoDB Atlas account (free tier available)
- [ ] Grove AI API key (OpenAI-compatible endpoint)
- [ ] Voyage AI API key (for embeddings via MongoDB AI endpoint)
- [ ] Git installed
- [ ] Terminal/Command line access

## Step 1: MongoDB Atlas Setup

### Create Free Cluster

1. Go to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)
2. Sign up or log in
3. Click "Build a Database"
4. Select "FREE" tier (M0)
5. Choose your cloud provider and region
6. Click "Create Cluster"

### Configure Network Access

1. Go to "Network Access" in left sidebar
2. Click "Add IP Address"
3. Click "Allow Access from Anywhere" (for development)
4. Click "Confirm"

### Create Database User

1. Go to "Database Access" in left sidebar
2. Click "Add New Database User"
3. Choose "Password" authentication
4. Set username and password (save these!)
5. Set role to "Atlas Admin" (for development)
6. Click "Add User"

### Get Connection String

1. Go to "Database" in left sidebar
2. Click "Connect" on your cluster
3. Choose "Connect your application"
4. Copy the connection string
5. Replace `<password>` with your database user password

Example:
```
mongodb+srv://myuser:mypassword@cluster0.xxxxx.mongodb.net/
```

## Step 2: API Keys

### Grove AI API Key

Grove AI provides an OpenAI-compatible endpoint for LLM access.

1. Contact your Grove AI administrator for API credentials
2. You'll receive:
   - `GROVE_API_KEY` - Your API key
   - `GROVE_ENDPOINT` - The API endpoint URL
   - `OPENAI_MODEL` - The model name to use (e.g., `gpt-4o`)
3. Save these credentials securely

**Important**: Grove uses a custom `api-key` header instead of the standard `Authorization: Bearer` header. See `GROVE_API_INTEGRATION.md` for details.

**Note**: Grove AI is typically used in enterprise environments with centralized LLM access.

### Voyage AI API Key (Embeddings)

1. Go to [MongoDB Atlas](https://cloud.mongodb.com/)
2. Navigate to your project
3. Go to **Data Services** → **AI**
4. Enable MongoDB AI services
5. Create an API key for embeddings
6. Copy and save the key (starts with `pa-`)
7. The endpoint is: `https://ai.mongodb.com/v1/embeddings`

**Model**: This project uses `voyage-4-large` which generates 1024-dimension embeddings.

**Note**: Voyage AI is accessed through MongoDB's AI endpoint with standard `Authorization: Bearer` header.

## Step 3: Project Setup

### Clone Repository

```bash
git clone <repository-url>
cd Clinical_Trial_Matching
```

### Create Virtual Environment

**macOS/Linux**:
```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows**:
```bash
python -m venv venv
venv\Scripts\activate
```

You should see `(venv)` in your terminal prompt.

### Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This will install:
- FastAPI and Uvicorn (API framework)
- MongoDB drivers (pymongo, motor)
- LangChain and LangGraph (AI agents)
- OpenAI and Voyage AI clients
- Other utilities

## Step 4: Environment Configuration

### Create .env File

```bash
cp .env.example .env
```

### Edit .env File

Open `.env` in your text editor and fill in your credentials:

```env
# MongoDB Atlas
MONGODB_URI=mongodb+srv://username:password@cluster0.xxxxx.mongodb.net/
MONGODB_DB_NAME=demo_ctm

# Grove AI (OpenAI-compatible endpoint)
# Note: Uses custom 'api-key' header (see GROVE_API_INTEGRATION.md)
GROVE_API_KEY=your-actual-grove-api-key-here
GROVE_ENDPOINT=https://grove-gateway-prod.azure-api.net/grove-foundry-prod/openai/v1/chat/completions
OPENAI_MODEL=gpt-4o

# Voyage AI (via MongoDB AI endpoint)
# Note: Uses standard 'Authorization: Bearer' header
# Model: voyage-4-large (1024 dimensions)
VOYAGE_API_KEY=pa-your-actual-voyage-key-here
VOYAGE_ENDPOINT=https://ai.mongodb.com/v1/embeddings

# Application
LOG_LEVEL=INFO
ENVIRONMENT=development

# API
API_HOST=0.0.0.0
API_PORT=8000
```

**Important**: 
- Replace all placeholder values with your actual credentials
- Never commit the `.env` file to version control
- Keep your API keys secret

## Step 5: Verify Installation

### Test MongoDB Connection

```bash
python -c "
from motor.motor_asyncio import AsyncIOMotorClient
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

async def test():
    client = AsyncIOMotorClient(os.getenv('MONGODB_URI'))
    await client.admin.command('ping')
    print('✓ MongoDB connection successful!')
    client.close()

asyncio.run(test())
"
```

Expected output: `✓ MongoDB connection successful!`

### Test Grove AI API

```bash
python -c "
import httpx
import os
import json
from dotenv import load_dotenv

load_dotenv()

headers = {
    'Content-Type': 'application/json',
    'api-key': os.getenv('GROVE_API_KEY')
}

payload = {
    'model': os.getenv('OPENAI_MODEL'),
    'messages': [
        {'role': 'system', 'content': 'You are a helpful assistant.'},
        {'role': 'user', 'content': 'Say Hello if you can read this.'}
    ],
    'max_completion_tokens': 50
}

response = httpx.post(
    os.getenv('GROVE_ENDPOINT'),
    headers=headers,
    json=payload,
    timeout=30.0
)

if response.status_code == 200:
    print('✓ Grove AI API connection successful!')
    result = response.json()
    print('Response:', result['choices'][0]['message']['content'])
else:
    print('✗ Error:', response.status_code, response.text)
"
```

Expected output: `✓ Grove AI API connection successful!`

### Test MongoDB AI (Voyage Embeddings)

```bash
python -c "
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

headers = {
    'Content-Type': 'application/json',
    'Authorization': f"Bearer {os.getenv('VOYAGE_API_KEY')}"
}

payload = {
    'input': 'test',
    'model': 'voyage-4-large'
}

response = httpx.post(
    os.getenv('VOYAGE_ENDPOINT', 'https://ai.mongodb.com/v1/embeddings'),
    headers=headers,
    json=payload,
    timeout=30.0
)

if response.status_code == 200:
    result = response.json()
    embedding = result['data'][0]['embedding']
    print('✓ Voyage AI (via MongoDB AI) connection successful!')
    print('Embedding dimension:', len(embedding))
    print('Expected: 1024 dimensions for voyage-4-large')
else:
    print('✗ Error:', response.status_code, response.text)
"
```

Expected output:
```
✓ Voyage AI (via MongoDB AI) connection successful!
Embedding dimension: 1024
Expected: 1024 dimensions for voyage-4-large
```

## Step 6: Database Indexes Setup (NEW - Phase 0.2 & 1)

### Create Required Indexes

The platform now requires additional indexes for performance optimization and pharmacy workflow. Run this script to create all necessary indexes:

```bash
python -c "
import asyncio
from app.db.mongo_client import mongodb_client

async def setup_indexes():
    await mongodb_client.connect()

    # Core collections
    await mongodb_client.patients.create_index('pharmacy_id')
    await mongodb_client.trials.create_index('condition')
    await mongodb_client.events.create_index([('patient_id', 1), ('timestamp', -1)])
    await mongodb_client.trial_matches.create_index([('patient_id', 1), ('trial_id', 1)], unique=True)

    # Pharmacy collections (NEW)
    await mongodb_client.pharmacies.create_index('network')
    await mongodb_client.pharmacies.create_index([('location', '2dsphere')])  # Geospatial
    await mongodb_client.patient_enrollments.create_index([('pharmacy_id', 1), ('status', 1)])
    await mongodb_client.patient_enrollments.create_index('trial_id')
    await mongodb_client.pharmacy_signals.create_index([('pharmacy_id', 1), ('acknowledged_at', 1)])

    # Performance collections (NEW)
    await mongodb_client.cache.create_index('key')
    await mongodb_client.cache.create_index({'expires_at': 1}, expireAfterSeconds=0)  # TTL index
    await mongodb_client.prefilter_results.create_index([('patient_id', 1), ('trial_id', 1)])

    print('✓ All indexes created successfully!')
    await mongodb_client.disconnect()

asyncio.run(setup_indexes())
"
```

### Index Descriptions

**Core Indexes**:
- `patients.pharmacy_id` - Fast lookup of patients by pharmacy
- `trials.condition` - Filter trials by medical condition
- `events.(patient_id, timestamp)` - Chronological event retrieval
- `trial_matches.(patient_id, trial_id)` - Unique constraint on matches

**Pharmacy Indexes (NEW)**:
- `pharmacies.network` - Filter by pharmacy network (CVS, Walmart, etc.)
- `pharmacies.location` - Geospatial queries for nearby pharmacies
- `patient_enrollments.(pharmacy_id, status)` - Dashboard queries
- `pharmacy_signals.(pharmacy_id, acknowledged_at)` - Unacknowledged signals

**Performance Indexes (NEW)**:
- `cache.key` - Fast cache lookups
- `cache.expires_at` - TTL index for automatic expiration
- `prefilter_results.(patient_id, trial_id)` - Analytics queries

## Step 7: Run the Demo

### Execute Demo Script

```bash
python run_demo.py
```

This will:
1. Connect to MongoDB Atlas
2. Clear existing data
3. Insert demo patients (4 patients with detailed clinical profiles)
4. Insert demo trials (11 trials) with 1024-dimension embeddings
5. Simulate 5 healthcare events (prescriptions, labs, diagnoses)
6. Show real-time matching results with LLM reasoning
7. **NEW**: Generate pharmacy signals for high-score matches (≥0.7)
8. Display final summary of all patient matches

### Expected Output

```
Setting up database...
✓ Inserted 4 patients
✓ Inserted 11 trials with embeddings (voyage-4-large, 1024 dimensions)

Press Enter to start event simulation...

Event 1/5: PRESCRIPTION for patient_002
┌─ Incoming Event ─────────────────┐
│ Type: prescription               │
│ Patient: patient_002             │
│ Drug: nivolumab 240mg            │
└──────────────────────────────────┘

→ Interpreting event with Grove AI...
→ Updating patient medications...
→ Retrieving relevant trials (vector search)...
→ Evaluating eligibility with LLM reasoning...

Matches found: 5
  ❌ trial_104: excluded (score: 0.35)
  ❌ trial_103: excluded (score: 0.32)
  ...

Final Summary - All Patient Matches

patient_001: 5 matches
  • trial_103: excluded (score: 0.30)
  • trial_101: excluded (score: 0.26)
  ...

patient_003: 3 matches
  • trial_203: eligible (score: 0.76) ✅
  • trial_202: excluded (score: 0.32)
  • trial_201: excluded (score: 0.28)

✓ Demo completed successfully!
```

## Step 8: Start API Server

### Run the Server

```bash
python -m app.main
```

Expected output:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Access API Documentation

Open your browser and go to:
```
http://localhost:8000/docs
```

You'll see the interactive Swagger UI with all API endpoints, including the new pharmacy endpoints.

### Test Core API Endpoints

**Health Check**:
```bash
curl http://localhost:8000/health
```

**Create Event**:
```bash
curl -X POST http://localhost:8000/api/v1/events \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "prescription",
    "patient_id": "patient_001",
    "data": {"drug": "pembrolizumab"}
  }'
```

**Get Matches**:
```bash
curl http://localhost:8000/api/v1/matches/patient_001
```

### Test Pharmacy API Endpoints (NEW)

**Get Pharmacy Signals**:
```bash
curl http://localhost:8000/api/v1/pharmacy/signals/pharmacy_cvs_001?acknowledged=false
```

**Get Pharmacy Dashboard**:
```bash
curl http://localhost:8000/api/v1/pharmacy/dashboard/pharmacy_cvs_001
```

**Get Pharmacy Enrollments**:
```bash
curl http://localhost:8000/api/v1/pharmacy/enrollments/pharmacy_cvs_001?status=signaled
```

### Test Monitoring Endpoints (NEW)

**Prometheus Metrics**:
```bash
curl http://localhost:8000/metrics
```

Expected output includes:
- `matching_latency_seconds` - Matching pipeline latency
- `prefilter_latency_seconds` - Pre-filter latency
- `llm_evaluation_latency_seconds` - LLM evaluation latency
- `cache_hit_total` - Cache hit count
- `cache_miss_total` - Cache miss count
- `pharmacy_signals_sent_total` - Signals sent to pharmacies

## Troubleshooting

### MongoDB Connection Error

**Error**: `ServerSelectionTimeoutError`

**Solutions**:
- Check your connection string is correct
- Verify network access allows your IP
- Ensure database user credentials are correct
- Check if MongoDB Atlas cluster is running

### Grove AI API Error

**Error**: `AuthenticationError`

**Solutions**:
- Verify `GROVE_API_KEY` is correct
- Check `GROVE_ENDPOINT` URL is correct
- Ensure no extra spaces in `.env` file
- Verify you have access to the Grove AI endpoint
- Contact your Grove AI administrator if issues persist

### Voyage AI Error

**Error**: `Invalid API key`

**Solutions**:
- Verify API key is correct (starts with `pa-`)
- Check Voyage AI account is active
- Ensure you're within free tier limits

### Import Errors

**Error**: `ModuleNotFoundError`

**Solutions**:
- Ensure virtual environment is activated
- Run `pip install -r requirements.txt` again
- Check Python version is 3.10+

### Port Already in Use

**Error**: `Address already in use`

**Solutions**:
- Change port in `.env`: `API_PORT=8001`
- Kill process using port 8000:
  ```bash
  # macOS/Linux
  lsof -ti:8000 | xargs kill -9
  
  # Windows
  netstat -ano | findstr :8000
  taskkill /PID <PID> /F
  ```

## Next Steps

Once everything is running:

1. ✅ Explore the API documentation at `/docs`
2. ✅ Create custom patients and trials
3. ✅ Simulate different event types
4. ✅ Review agent reasoning in `agent_memory` collection
5. ✅ Modify agent prompts for your use case
6. ✅ Integrate with your systems

## Getting Help

- Check `ARCHITECTURE.md` for system design details
- Review code comments in `app/` directory
- Check MongoDB Atlas documentation
- Review LangGraph documentation

## Production Deployment

For production deployment:

1. Use environment-specific `.env` files
2. Enable MongoDB Atlas vector search index
3. Set up proper authentication and authorization
4. Configure rate limiting
5. Enable monitoring and logging
6. Use production-grade WSGI server
7. Set up CI/CD pipeline

---

**Congratulations!** 🎉 You now have a working AI Clinical Trial Matching Platform.

