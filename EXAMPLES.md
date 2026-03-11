# Usage Examples

Complete examples for using the Clinical Trial Matching Platform.

## Example 1: Basic Event Processing

### Create a Patient

```bash
curl -X POST http://localhost:8000/api/v1/patients \
  -H "Content-Type: application/json" \
  -d '{
    "_id": "patient_100",
    "age": 58,
    "diagnosis": "non-small cell lung cancer",
    "stage": "IV",
    "biomarkers": {
      "PD-L1": "65%",
      "EGFR": "negative"
    },
    "medications": ["carboplatin", "pemetrexed"],
    "medical_history": [
      "diagnosed 4 months ago",
      "completed 4 cycles of chemotherapy"
    ]
  }'
```

### Create a Clinical Trial

```bash
curl -X POST http://localhost:8000/api/v1/trials \
  -H "Content-Type: application/json" \
  -d '{
    "_id": "trial_500",
    "title": "Pembrolizumab Monotherapy for Advanced NSCLC",
    "criteria_text": "Phase III study of pembrolizumab in treatment-naive stage IV NSCLC patients with PD-L1 ≥50%. Patients must have completed platinum-based chemotherapy and have no prior immunotherapy.",
    "inclusion_criteria": [
      "Stage IV non-small cell lung cancer",
      "PD-L1 expression ≥50%",
      "Prior platinum-based chemotherapy",
      "ECOG performance status 0-1",
      "Age 18-75 years"
    ],
    "exclusion_criteria": [
      "Prior PD-1 or PD-L1 inhibitor therapy",
      "Active autoimmune disease",
      "Untreated brain metastases"
    ],
    "phase": "III",
    "condition": "non-small cell lung cancer"
  }'
```

### Trigger Matching with an Event

```bash
curl -X POST http://localhost:8000/api/v1/events \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "lab_result",
    "patient_id": "patient_100",
    "data": {
      "PD-L1": "65%",
      "test_date": "2024-01-15",
      "lab": "immunohistochemistry"
    }
  }'
```

**Response**:
```json
{
  "message": "Event created and processing started",
  "event_id": "65a5c8f9e4b0a1234567890",
  "patient_id": "patient_100"
}
```

### Get Patient Matches

```bash
curl http://localhost:8000/api/v1/matches/patient_100
```

**Response**:
```json
[
  {
    "patient_id": "patient_100",
    "trial_id": "trial_500",
    "trial_title": "Pembrolizumab Monotherapy for Advanced NSCLC",
    "score": 0.89,
    "status": "eligible",
    "explanation": "Patient meets all inclusion criteria including PD-L1 ≥50% and prior platinum therapy. No exclusion criteria violated.",
    "inclusion_met": [
      "Stage IV non-small cell lung cancer",
      "PD-L1 expression ≥50%",
      "Prior platinum-based chemotherapy"
    ],
    "exclusion_violated": [],
    "vector_score": 0.87,
    "confidence": 0.92
  }
]
```

## Example 2: Event Sequence Simulation

### Python Script

```python
import asyncio
import httpx
from datetime import datetime

async def simulate_patient_journey():
    """Simulate a patient's clinical journey"""
    
    base_url = "http://localhost:8000/api/v1"
    
    async with httpx.AsyncClient() as client:
        # Event 1: Initial diagnosis
        print("Event 1: Diagnosis")
        await client.post(f"{base_url}/events", json={
            "event_type": "diagnosis",
            "patient_id": "patient_100",
            "data": {
                "diagnosis": "non-small cell lung cancer",
                "stage": "IV",
                "date": "2023-09-01"
            }
        })
        await asyncio.sleep(2)
        
        # Event 2: Biomarker test
        print("Event 2: Biomarker results")
        await client.post(f"{base_url}/events", json={
            "event_type": "lab_result",
            "patient_id": "patient_100",
            "data": {
                "PD-L1": "65%",
                "EGFR": "negative",
                "ALK": "negative"
            }
        })
        await asyncio.sleep(2)
        
        # Event 3: Start chemotherapy
        print("Event 3: Chemotherapy started")
        await client.post(f"{base_url}/events", json={
            "event_type": "prescription",
            "patient_id": "patient_100",
            "data": {
                "drug": "carboplatin",
                "regimen": "carboplatin + pemetrexed"
            }
        })
        await asyncio.sleep(2)
        
        # Event 4: Complete chemotherapy
        print("Event 4: Chemotherapy completed")
        await client.post(f"{base_url}/events", json={
            "event_type": "patient_update",
            "patient_id": "patient_100",
            "data": {
                "treatment_status": "completed first-line chemotherapy",
                "cycles_completed": 4
            }
        })
        await asyncio.sleep(2)
        
        # Get final matches
        print("\nFinal matches:")
        response = await client.get(f"{base_url}/matches/patient_100")
        matches = response.json()
        
        for match in matches:
            print(f"\nTrial: {match['trial_title']}")
            print(f"Status: {match['status']}")
            print(f"Score: {match['score']:.2f}")
            print(f"Explanation: {match['explanation']}")

if __name__ == "__main__":
    asyncio.run(simulate_patient_journey())
```

## Example 3: Batch Patient Processing

### Python Script

```python
import asyncio
from app.db.mongo_client import mongodb_client
from app.db.models import HealthcareEvent, EventType
from app.services.matching_service import matching_service

async def batch_process_patients():
    """Process multiple patients in batch"""
    
    await mongodb_client.connect()
    
    # Get all patients
    patients = []
    async for patient in mongodb_client.patients.find():
        patients.append(patient)
    
    print(f"Processing {len(patients)} patients...")
    
    # Create lab result event for each patient
    for patient in patients:
        event = HealthcareEvent(
            event_type=EventType.LAB_RESULT,
            patient_id=patient["_id"],
            data={
                "routine_check": True,
                "date": "2024-01-15"
            }
        )
        
        print(f"\nProcessing {patient['_id']}...")
        matches = await matching_service.process_event(event)
        
        print(f"  Found {len(matches)} matches")
        for match in matches[:3]:  # Top 3
            print(f"    - {match.trial_id}: {match.status} ({match.score:.2f})")
    
    await mongodb_client.disconnect()

if __name__ == "__main__":
    asyncio.run(batch_process_patients())
```

## Example 4: Custom Agent Logic

### Modify Scoring Agent

```python
# app/agents/custom_scoring_agent.py

from app.agents.scoring_agent import ScoringAgent

class CustomScoringAgent(ScoringAgent):
    """Custom scoring with domain-specific rules"""
    
    def calculate_score(self, eligibility_result, vector_score):
        """Custom scoring logic"""
        
        # Base score from parent
        base_score = super().calculate_score(eligibility_result, vector_score)
        
        # Custom boost for high-priority trials
        if eligibility_result.get("trial_phase") == "III":
            base_score *= 1.1  # 10% boost for Phase III
        
        # Penalty for low confidence
        confidence = eligibility_result.get("confidence", 0.5)
        if confidence < 0.6:
            base_score *= 0.8  # 20% penalty
        
        # Ensure valid range
        return max(0.0, min(1.0, base_score))
```

## Example 5: Query Agent Memory

### Python Script

```python
import asyncio
from app.db.mongo_client import mongodb_client

async def analyze_agent_decisions():
    """Analyze agent reasoning for a patient"""
    
    await mongodb_client.connect()
    
    patient_id = "patient_100"
    
    # Get all agent memories for patient
    memories = []
    async for memory in mongodb_client.agent_memory.find({
        "patient_id": patient_id
    }).sort("timestamp", -1):
        memories.append(memory)
    
    print(f"Agent Decisions for {patient_id}\n")
    print("="*60)
    
    for memory in memories:
        print(f"\nAgent: {memory['agent_name']}")
        print(f"Time: {memory['timestamp']}")
        print(f"Reasoning: {memory['reasoning'][:200]}...")
        print(f"Decision: {memory['decision']}")
        print("-"*60)
    
    await mongodb_client.disconnect()

if __name__ == "__main__":
    asyncio.run(analyze_agent_decisions())
```

## Example 6: Real-Time Monitoring

### WebSocket-Style Monitoring (Future Enhancement)

```python
# Future implementation example
import asyncio
from app.db.mongo_client import mongodb_client

async def monitor_matches_realtime():
    """Monitor trial matches in real-time"""
    
    await mongodb_client.connect()
    
    print("Monitoring trial matches (Ctrl+C to stop)...\n")
    
    # Watch for changes in trial_matches collection
    async with mongodb_client.trial_matches.watch() as stream:
        async for change in stream:
            if change['operationType'] == 'insert':
                match = change['fullDocument']
                print(f"\n🔔 New Match!")
                print(f"Patient: {match['patient_id']}")
                print(f"Trial: {match['trial_id']}")
                print(f"Status: {match['status']}")
                print(f"Score: {match['score']:.2f}")
                print(f"Explanation: {match['explanation'][:100]}...")

if __name__ == "__main__":
    try:
        asyncio.run(monitor_matches_realtime())
    except KeyboardInterrupt:
        print("\nMonitoring stopped")
```

## Example 7: Export Matches Report

### Python Script

```python
import asyncio
import pandas as pd
from app.db.mongo_client import mongodb_client

async def export_matches_report():
    """Export all matches to CSV"""
    
    await mongodb_client.connect()
    
    # Get all matches
    matches = []
    async for match in mongodb_client.trial_matches.find():
        matches.append({
            'patient_id': match['patient_id'],
            'trial_id': match['trial_id'],
            'score': match['score'],
            'status': match['status'],
            'explanation': match['explanation'],
            'created_at': match['created_at']
        })
    
    # Create DataFrame
    df = pd.DataFrame(matches)
    
    # Export to CSV
    df.to_csv('trial_matches_report.csv', index=False)
    print(f"Exported {len(matches)} matches to trial_matches_report.csv")
    
    # Summary statistics
    print("\nSummary:")
    print(f"Total matches: {len(matches)}")
    print(f"Eligible: {len(df[df['status'] == 'eligible'])}")
    print(f"Excluded: {len(df[df['status'] == 'excluded'])}")
    print(f"Average score: {df['score'].mean():.2f}")
    
    await mongodb_client.disconnect()

if __name__ == "__main__":
    asyncio.run(export_matches_report())
```

## Example 8: Integration with External System

### Webhook Callback Example

```python
from fastapi import APIRouter, BackgroundTasks
import httpx

router = APIRouter()

async def notify_external_system(match_data: dict):
    """Send match notification to external system"""
    
    webhook_url = "https://your-ehr-system.com/api/trial-matches"
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                webhook_url,
                json=match_data,
                headers={"Authorization": "Bearer YOUR_TOKEN"}
            )
            print(f"Notification sent: {response.status_code}")
        except Exception as e:
            print(f"Notification failed: {e}")

@router.post("/events-with-notification")
async def create_event_with_notification(
    event: HealthcareEvent,
    background_tasks: BackgroundTasks
):
    """Create event and notify external system"""
    
    # Process event
    matches = await matching_service.process_event(event)
    
    # Schedule notifications
    for match in matches:
        if match.status == "eligible" and match.score > 0.8:
            background_tasks.add_task(
                notify_external_system,
                match.dict()
            )
    
    return {"message": "Event processed", "matches": len(matches)}
```

---

## Tips for Production Use

1. **Rate Limiting**: Implement rate limits for LLM API calls
2. **Caching**: Cache trial embeddings and patient profiles
3. **Batch Processing**: Group events for efficiency
4. **Error Handling**: Implement retry logic with exponential backoff
5. **Monitoring**: Set up alerts for failed matches
6. **Logging**: Use correlation IDs to trace requests
7. **Testing**: Write unit tests for custom agents
8. **Documentation**: Document custom matching rules

---

For more examples, see the `app/scripts/` directory and API documentation at `/docs`.

