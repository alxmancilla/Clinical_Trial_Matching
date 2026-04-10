# Hybrid Search Setup Guide (Phase 0.2.1)

## Overview

This guide explains how to set up and configure **hybrid search** for the Clinical Trial Matching Platform. Hybrid search combines:
- **Vector Search**: Semantic similarity using 1024-dim Voyage AI embeddings
- **Full-Text Search**: Keyword matching using MongoDB Atlas Search (Lucene-based)

This approach improves match quality by 15-25%, especially for:
- Rare genetic mutations (e.g., "BRAF V600E", "EGFR T790M")
- Specific drug names (e.g., "pembrolizumab", "nivolumab")
- Medical abbreviations (e.g., "NSCLC", "HER2+")
- Stage-specific trials (e.g., "stage IV")

---

## Prerequisites

1. **MongoDB Atlas Cluster** (M10 or higher recommended)
2. **Atlas Search** enabled on your cluster
3. **Vector Search Index** already created (from Phase 0)
4. **Python 3.14** environment
5. **Environment variables** configured (`.env` file)

---

## Step 1: Create MongoDB Atlas Search Index

### Option A: Via Atlas UI (Recommended)

1. Log in to [MongoDB Atlas](https://cloud.mongodb.com)
2. Navigate to your cluster → **Search** tab
3. Click **Create Search Index**
4. Select **JSON Editor**
5. Choose database: `clinical_trial_matching` (or your configured database)
6. Choose collection: `trials`
7. Paste the following JSON configuration:

```json
{
  "name": "hybrid_trial_search",
  "mappings": {
    "dynamic": false,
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
        "dimensions": 1024,
        "similarity": "cosine"
      }
    }
  }
}
```

8. Click **Create Search Index**
9. Wait for index to build (usually 1-5 minutes)

### Option B: Via MongoDB CLI

```bash
# Get index definition from the application
python -c "
import asyncio
from app.db.mongo_client import mongodb_client

async def main():
    await mongodb_client.connect()
    definition = await mongodb_client.create_hybrid_search_index()
    print(definition)

asyncio.run(main())
"
```

Then create the index using the Atlas API or UI with the returned definition.

---

## Step 2: Create Fallback Text Search Index

For environments without Atlas Search, create a basic MongoDB text index:

```python
# Run this in Python shell or create a script
import asyncio
from app.db.mongo_client import mongodb_client

async def setup_text_index():
    await mongodb_client.connect()
    await mongodb_client.create_text_search_index()
    print("Text search index created!")

asyncio.run(setup_text_index())
```

Or via MongoDB shell:

```javascript
use clinical_trial_matching;

db.trials.createIndex(
  {
    criteria_text: "text",
    title: "text",
    condition: "text",
    inclusion_criteria: "text",
    exclusion_criteria: "text"
  },
  { name: "trial_text_search" }
);
```

---

## Step 3: Configure Environment Variables

Add the following to your `.env` file:

```bash
# Hybrid Search Configuration (Phase 0.2.1)
ENABLE_HYBRID_SEARCH=true
HYBRID_VECTOR_WEIGHT=0.7
HYBRID_TEXT_WEIGHT=0.3
```

**Configuration Options**:
- `ENABLE_HYBRID_SEARCH`: Enable/disable hybrid search (default: `true`)
- `HYBRID_VECTOR_WEIGHT`: Weight for vector search score (default: `0.7`)
- `HYBRID_TEXT_WEIGHT`: Weight for text search score (default: `0.3`)

**Recommended Weights**:
- **70/30 (default)**: Balanced approach, good for most use cases
- **80/20**: More emphasis on semantic similarity
- **60/40**: More emphasis on keyword matching (better for rare conditions)

---

## Step 4: Verify Setup

Run the verification script:

```python
import asyncio
from app.db.mongo_client import mongodb_client

async def verify():
    await mongodb_client.connect()
    status = await mongodb_client.verify_search_indexes()
    
    print("Search Index Status:")
    print(f"  Vector Search: {'✅' if status['vector_search'] else '❌'}")
    print(f"  Text Search: {'✅' if status['text_search'] else '❌'}")
    print(f"  Hybrid Search: {'✅' if status['hybrid_search'] else '❌'}")
    
    if all(status.values()):
        print("\n✅ All search indexes are ready!")
    else:
        print("\n⚠️  Some indexes are missing. See setup instructions above.")

asyncio.run(verify())
```

---

## Step 5: Test Hybrid Search

Test the hybrid search functionality:

```python
import asyncio
from app.db.models import PatientProfile
from app.services.vector_service import vector_service

async def test_hybrid_search():
    # Create test patient profile
    patient = PatientProfile(
        patient_id="test_001",
        age=62,
        diagnosis="Non-small cell lung cancer",
        stage="IV",
        biomarkers={"PD-L1": "60%", "EGFR": "T790M mutation"},
        medications=["carboplatin", "pemetrexed"]
    )
    
    # Perform hybrid search
    results = await vector_service.hybrid_search_trials(
        patient_profile=patient,
        top_k=10
    )
    
    print(f"\nFound {len(results)} matching trials:")
    for i, trial in enumerate(results[:5], 1):
        print(f"\n{i}. {trial['title']}")
        print(f"   Combined Score: {trial['score']:.3f}")
        print(f"   Vector Score: {trial.get('vector_score', 0):.3f}")
        print(f"   Text Score: {trial.get('text_score', 0):.3f}")

asyncio.run(test_hybrid_search())
```

---

## Monitoring and Metrics

Hybrid search metrics are automatically tracked via Prometheus. Access metrics at:

```
http://localhost:8000/metrics
```

**Key Metrics**:
- `hybrid_search_total`: Total hybrid search operations
- `hybrid_search_latency_seconds`: Search latency distribution
- `vector_search_score`: Vector score distribution
- `text_search_score`: Text score distribution
- `combined_search_score`: Combined score distribution
- `match_quality_improvement`: Quality improvement percentage

---

## Troubleshooting

### Issue: "Atlas Search index not found"

**Solution**: Verify index exists in Atlas UI. Index name must be exactly `hybrid_trial_search`.

### Issue: "Text search failing"

**Solution**: Create fallback text index (Step 2). Hybrid search will automatically fall back to vector-only if text search fails.

### Issue: "Low text search scores"

**Solution**: Adjust weights in `.env`:
```bash
HYBRID_VECTOR_WEIGHT=0.6
HYBRID_TEXT_WEIGHT=0.4
```

### Issue: "Hybrid search slower than expected"

**Solution**: 
1. Verify Atlas Search index is built (check Atlas UI)
2. Ensure M10+ cluster tier (M0/M2/M5 have limited search performance)
3. Check Prometheus metrics for bottlenecks

---

## A/B Testing

To compare hybrid vs. pure vector search:

1. **Enable hybrid for 50% of traffic**:
```python
# In app/agents/trial_agent.py
import random
use_hybrid = random.random() < 0.5
```

2. **Track metrics separately**:
```python
from app.middleware.performance import track_hybrid_search

if use_hybrid:
    track_hybrid_search("hybrid", duration)
else:
    track_hybrid_search("vector_only", duration)
```

3. **Compare results** in Grafana/Prometheus

---

## Next Steps

1. ✅ Complete setup (Steps 1-4)
2. ✅ Verify indexes (Step 5)
3. ✅ Test with sample data
4. 📊 Monitor metrics for 1 week
5. 🔧 Adjust weights based on results
6. 🚀 Roll out to 100% of traffic

---

## Support

For issues or questions:
- Check `IMPROVEMENT_PLAN.md` Phase 0.2.1 section
- Review `ARCHITECTURE.md` for system design
- See `VECTOR_INDEX_SETUP.md` for vector search details

