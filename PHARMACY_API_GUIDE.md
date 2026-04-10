# Pharmacy API Quick Reference Guide

## Overview

The Pharmacy API enables pharmacies to receive patient-trial match signals, manage enrollments, and track revenue share. All endpoints are available under `/api/v1/pharmacy`.

---

## Authentication

**TODO**: Implement OAuth 2.0 / JWT authentication (Phase 0.1)

For now, pharmacy_id is passed in request body for authorization.

---

## Endpoints

### 1. Get Pharmacy Signals

Retrieve patient-trial match signals sent to your pharmacy.

**Endpoint**: `GET /api/v1/pharmacy/signals/{pharmacy_id}`

**Query Parameters**:
- `acknowledged` (optional): Filter by acknowledgment status (true/false)
- `limit` (optional): Max results (default: 50, max: 200)

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/v1/pharmacy/signals/pharmacy_cvs_001?acknowledged=false&limit=20"
```

**Example Response**:
```json
{
  "pharmacy_id": "pharmacy_cvs_001",
  "count": 3,
  "signals": [
    {
      "_id": "signal_abc123",
      "pharmacy_id": "pharmacy_cvs_001",
      "patient_id": "patient_001",
      "trial_id": "NCT12345678",
      "enrollment_id": "enroll_xyz789",
      "match_score": 0.92,
      "confidence": 0.88,
      "eligibility_gaps": [
        "Need EGFR biomarker test result",
        "Need patient consent for clinical trial participation"
      ],
      "priority": "high",
      "sent_at": "2026-03-12T10:30:00Z",
      "acknowledged_at": null,
      "notification_channels": ["webhook", "email"],
      "delivery_status": {
        "webhook": "delivered",
        "email": "delivered"
      }
    }
  ]
}
```

---

### 2. Acknowledge Signal

Mark a signal as acknowledged (seen by pharmacist).

**Endpoint**: `POST /api/v1/pharmacy/signals/acknowledge`

**Request Body**:
```json
{
  "signal_id": "signal_abc123",
  "pharmacy_id": "pharmacy_cvs_001"
}
```

**Example Response**:
```json
{
  "success": true,
  "signal_id": "signal_abc123",
  "acknowledged": true
}
```

---

### 3. Get Pharmacy Enrollments

Retrieve all enrollments managed by your pharmacy.

**Endpoint**: `GET /api/v1/pharmacy/enrollments/{pharmacy_id}`

**Query Parameters**:
- `status` (optional): Filter by enrollment status (signaled, contacted, screening, enrolled, declined, screen_failed)
- `limit` (optional): Max results (default: 100, max: 500)

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/v1/pharmacy/enrollments/pharmacy_cvs_001?status=signaled"
```

**Example Response**:
```json
{
  "pharmacy_id": "pharmacy_cvs_001",
  "count": 5,
  "enrollments": [
    {
      "_id": "enroll_xyz789",
      "patient_id": "patient_001",
      "trial_id": "NCT12345678",
      "pharmacy_id": "pharmacy_cvs_001",
      "status": "signaled",
      "match_score": 0.92,
      "eligibility_gaps": ["Need EGFR biomarker test result"],
      "gaps_closed": {},
      "revenue_share": 0.0,
      "signaled_at": "2026-03-12T10:30:00Z",
      "created_at": "2026-03-12T10:30:00Z",
      "updated_at": "2026-03-12T10:30:00Z"
    }
  ]
}
```

---

### 4. Get Enrollment Detail

Get detailed information about a specific enrollment.

**Endpoint**: `GET /api/v1/pharmacy/enrollments/detail/{enrollment_id}`

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/v1/pharmacy/enrollments/detail/enroll_xyz789"
```

---

### 5. Update Enrollment Status

Transition enrollment to a new status (e.g., contacted, screening, enrolled).

**Endpoint**: `POST /api/v1/pharmacy/enrollments/update-status`

**Request Body**:
```json
{
  "enrollment_id": "enroll_xyz789",
  "pharmacy_id": "pharmacy_cvs_001",
  "new_status": "contacted",
  "notes": "Patient expressed interest, scheduled screening appointment"
}
```

**Valid Status Transitions**:
- `signaled` → `contacted` or `declined`
- `contacted` → `screening` or `declined`
- `screening` → `enrolled`, `screen_failed`, or `declined`

**Revenue Share**:
- `contacted`: +$50
- `screening`: +$200
- `enrolled`: +$1,000

**Example Response**:
```json
{
  "success": true,
  "enrollment": {
    "_id": "enroll_xyz789",
    "status": "contacted",
    "revenue_share": 50.0,
    "contacted_at": "2026-03-12T14:00:00Z",
    "updated_at": "2026-03-12T14:00:00Z"
  }
}
```

---

### 6. Close Eligibility Gap

Record data collected by pharmacist to address eligibility gaps.

**Endpoint**: `POST /api/v1/pharmacy/enrollments/close-gap`

**Request Body**:
```json
{
  "enrollment_id": "enroll_xyz789",
  "pharmacy_id": "pharmacy_cvs_001",
  "gap_name": "EGFR biomarker test result",
  "gap_data": {
    "test_date": "2026-03-10",
    "result": "EGFR Exon 19 deletion detected",
    "lab": "Quest Diagnostics"
  }
}
```

**Example Response**:
```json
{
  "success": true,
  "enrollment": {
    "_id": "enroll_xyz789",
    "gaps_closed": {
      "EGFR biomarker test result": {
        "data": {
          "test_date": "2026-03-10",
          "result": "EGFR Exon 19 deletion detected",
          "lab": "Quest Diagnostics"
        },
        "closed_at": "2026-03-12T14:15:00Z"
      }
    }
  }
}
```

---

### 7. Get Pharmacy Dashboard

Get summary metrics and recent activity for your pharmacy.

**Endpoint**: `GET /api/v1/pharmacy/dashboard/{pharmacy_id}`

**Example Request**:
```bash
curl -X GET "http://localhost:8000/api/v1/pharmacy/dashboard/pharmacy_cvs_001"
```

**Example Response**:
```json
{
  "pharmacy_id": "pharmacy_cvs_001",
  "pharmacy_name": "CVS Pharmacy #1234",
  "network": "CVS",
  "metrics": {
    "unacknowledged_signals": 3,
    "total_enrollments": 25,
    "enrollments_by_status": {
      "signaled": 3,
      "contacted": 8,
      "screening": 5,
      "enrolled": 7,
      "declined": 2
    },
    "total_revenue_share": 8650.00
  },
  "active_trials": ["NCT12345678", "NCT87654321"]
}
```

---

## Webhook Notifications

Pharmacies can configure a webhook URL to receive real-time notifications when new signals are generated.

**Webhook Payload**:
```json
{
  "signal_id": "signal_abc123",
  "timestamp": "2026-03-12T10:30:00Z",
  "priority": "high",
  "match_score": 0.92,
  "confidence": 0.88,
  "patient": {
    "id": "patient_001",
    "age": 58,
    "diagnosis": "Non-Small Cell Lung Cancer",
    "stage": "Stage IV"
  },
  "trial": {
    "id": "NCT12345678",
    "title": "Phase III Study of Targeted Therapy in EGFR+ NSCLC",
    "phase": "III",
    "sponsor": "Pharma Corp"
  },
  "eligibility_gaps": [
    "Need EGFR biomarker test result",
    "Need patient consent for clinical trial participation"
  ],
  "enrollment_id": "enroll_xyz789",
  "action_url": "https://platform.example.com/pharmacy/signals/signal_abc123"
}
```

**Webhook Configuration**:
Set in pharmacy document's `notification_preferences`:
```json
{
  "notification_preferences": {
    "webhook_url": "https://your-pharmacy-system.com/api/trial-signals",
    "channels": ["webhook", "email"]
  }
}
```

---

## Error Responses

**400 Bad Request**:
```json
{
  "detail": "Invalid status transition: enrolled -> contacted"
}
```

**404 Not Found**:
```json
{
  "detail": "Enrollment not found"
}
```

**500 Internal Server Error**:
```json
{
  "detail": "Database connection failed"
}
```

---

## Monitoring

**Metrics Endpoint**: `GET /metrics`

Prometheus-formatted metrics for monitoring pharmacy operations:
- `pharmacy_signals_sent_total{pharmacy_id}` - Total signals sent
- `http_request_duration_seconds{endpoint="/pharmacy/..."}` - API latency
- `events_processed_total{event_type="enrollment_status_change"}` - Enrollment events

---

## Support

For questions or issues, contact the platform team or refer to:
- `IMPLEMENTATION_SUMMARY.md` - Technical implementation details
- `IMPROVEMENT_PLAN.md` - Overall platform roadmap
- `README.md` - General platform documentation

