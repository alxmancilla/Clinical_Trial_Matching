"""
Seed patient data for demo
Six patients designed to match the 11 available trials with eligible results.
"""
from datetime import datetime
from typing import List, Dict, Any


def get_demo_patients() -> List[Dict[str, Any]]:
    """
    Return demo patient data.

    Each patient is designed to be eligible for one or more trials after
    the demo events fire. Events update biomarker values / confirm diagnoses
    rather than adding exclusionary therapies.

    Expected eligible matches after all demo events:
      patient_001 → trial_101, trial_104 (NSCLC, PD-L1 high, platinum-treated, no prior IO)
      patient_002 → trial_102, trial_105 (NSCLC, PD-L1 low, checkpoint-naïve)
      patient_003 → trial_103            (NSCLC, progression after prior PD-1 therapy)
      patient_004 → trial_201, trial_202, trial_203 (Melanoma, BRAF V600E, BRAF-treated, MEK-naïve)
      patient_005 → trial_301, trial_302 (Breast cancer, HER2+, prior trastuzumab + pertuzumab)
      patient_006 → trial_101, trial_104 (NSCLC, treatment-naïve, high PD-L1)
    """
    return [
        # ── NSCLC — post-platinum, high PD-L1, no prior immunotherapy ──────────
        {
            "_id": "patient_001",
            "age": 58,
            "diagnosis": "non-small cell lung cancer",
            "stage": "IV",
            "biomarkers": {
                "PD-L1": "50%",
                "EGFR": "negative",
                "ALK": "negative",
                "ECOG": "0"
            },
            "medications": ["cisplatin"],
            "medical_history": [
                "Stage IV non-small cell lung cancer diagnosed 4 months ago",
                "Completed 4 cycles of first-line cisplatin (platinum-based chemotherapy)",
                "No prior PD-1 or PD-L1 inhibitor therapy",
                "No active autoimmune disease",
                "No untreated brain metastases",
                "ECOG performance status 0",
                "Measurable disease by RECIST 1.1",
                "Adequate organ function"
            ],
            "pharmacy_id": "pharmacy_cvs_001",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },

        # ── NSCLC — treatment-naïve, low PD-L1, no prior checkpoint inhibitor ──
        {
            "_id": "patient_002",
            "age": 65,
            "diagnosis": "non-small cell lung cancer",
            "stage": "IV",
            "biomarkers": {
                "PD-L1": "20%",
                "EGFR": "negative",
                "KRAS": "G12C mutation",
                "ECOG": "1"
            },
            "medications": [],
            "medical_history": [
                "Stage IV NSCLC with liver and bone metastases",
                "Treatment-naïve — no prior systemic therapy",
                "No prior immune checkpoint inhibitor therapy",
                "0 prior lines of systemic therapy",
                "ECOG performance status 1",
                "Adequate organ function",
                "Measurable disease by RECIST 1.1",
                "No active infection or autoimmune disease"
            ],
            "pharmacy_id": "pharmacy_walgreens_002",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },

        # ── NSCLC — progression after prior PD-1 + platinum ─────────────────────
        {
            "_id": "patient_003",
            "age": 67,
            "diagnosis": "non-small cell lung cancer",
            "stage": "IV",
            "biomarkers": {
                "PD-L1": "35%",
                "EGFR": "negative",
                "ECOG": "1"
            },
            "medications": ["pembrolizumab", "cisplatin"],
            "medical_history": [
                "Stage IV NSCLC, previously treated with 1 line of therapy",
                "Received pembrolizumab (PD-1 inhibitor) plus cisplatin — 6 cycles",
                "Documented radiographic disease progression on pembrolizumab regimen",
                "Prior PD-1 inhibitor therapy (pembrolizumab)",
                "Fewer than 3 prior lines of systemic therapy",
                "ECOG performance status 1",
                "Life expectancy greater than 3 months",
                "No untreated CNS metastases",
                "No significant cardiac disease",
                "Measurable disease by RECIST 1.1"
            ],
            "pharmacy_id": "pharmacy_cvs_001",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },

        # ── Melanoma — BRAF V600E, prior BRAF inhibitor only, MEK-naïve ─────────
        {
            "_id": "patient_004",
            "age": 52,
            "diagnosis": "melanoma",
            "stage": "IV",
            "biomarkers": {
                "BRAF": "V600E mutation",
                "ECOG": "1",
                "LDH": "normal"
            },
            "medications": ["dabrafenib"],
            "medical_history": [
                "Unresectable metastatic melanoma with BRAF V600E mutation confirmed",
                "Prior dabrafenib (BRAF inhibitor) monotherapy — 8 months",
                "Documented disease progression on dabrafenib",
                "NO prior MEK inhibitor therapy (trametinib-naïve, cobimetinib-naïve)",
                "No prior anti-PD-1 or anti-PD-L1 immunotherapy",
                "ECOG performance status 1",
                "No symptomatic brain metastases",
                "No history of RAS mutation",
                "Measurable disease"
            ],
            "pharmacy_id": "pharmacy_cvs_001",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },

        # ── Breast cancer — HER2+, prior trastuzumab + pertuzumab ───────────────
        {
            "_id": "patient_005",
            "age": 48,
            "diagnosis": "breast cancer",
            "stage": "III",
            "biomarkers": {
                "HER2": "positive (IHC 3+)",
                "ER": "positive",
                "PR": "positive",
                "LVEF": "65%"
            },
            "medications": ["trastuzumab", "pertuzumab"],
            "medical_history": [
                "HER2-positive breast cancer (IHC 3+), Stage III",
                "Prior trastuzumab therapy (18 months)",
                "Prior pertuzumab therapy (12 months)",
                "Hormone receptor positive (ER+, PR+) — documented",
                "LVEF 65% — adequate cardiac function",
                "ECOG performance status 0",
                "2 prior HER2-targeted therapies (within allowed limit of 2-3)",
                "No active cardiac disease",
                "Stage II-IV disease"
            ],
            "pharmacy_id": "pharmacy_walgreens_002",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },

        # ── NSCLC — newly diagnosed, high PD-L1, treatment-naïve ────────────────
        {
            "_id": "patient_006",
            "age": 70,
            "diagnosis": "non-small cell lung cancer",
            "stage": "IV",
            "biomarkers": {
                "PD-L1": "75%",
                "EGFR": "negative",
                "ALK": "negative",
                "ECOG": "1"
            },
            "medications": [],
            "medical_history": [
                "Newly diagnosed Stage IV non-small cell lung cancer",
                "Treatment-naïve — no prior systemic therapy for lung cancer",
                "High PD-L1 expression (75%)",
                "No prior PD-1 or PD-L1 inhibitor therapy",
                "ECOG performance status 1",
                "No active autoimmune disease",
                "No untreated brain metastases",
                "Measurable disease by RECIST 1.1",
                "Adequate organ function"
            ],
            "pharmacy_id": "pharmacy_cvs_001",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
    ]
