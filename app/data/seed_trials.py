"""
Seed clinical trial data for demo
"""
from datetime import datetime
from typing import List, Dict, Any


def get_demo_trials() -> List[Dict[str, Any]]:
    """Get demo clinical trial data"""
    return [
        {
            "_id": "trial_101",
            "title": "Checkpoint Inhibitor Trial for Advanced NSCLC",
            "criteria_text": "Phase III trial evaluating pembrolizumab in stage IV non-small cell lung cancer patients with PD-L1 expression >50% who have not received prior PD-1/PD-L1 therapy. Patients must have completed platinum-based chemotherapy.",
            "inclusion_criteria": [
                "Stage IV non-small cell lung cancer",
                "PD-L1 expression ≥50%",
                "Prior platinum-based chemotherapy",
                "Age 18-75 years",
                "ECOG performance status 0-1"
            ],
            "exclusion_criteria": [
                "Prior PD-1 or PD-L1 inhibitor therapy",
                "Active autoimmune disease",
                "Brain metastases (unless treated and stable)",
                "Concurrent systemic immunosuppression"
            ],
            "phase": "III",
            "condition": "non-small cell lung cancer",
            "metadata": {
                "sponsor": "Academic Medical Center",
                "location": "Multiple sites"
            },
            "embedding": [],  # Will be populated during insertion
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_102",
            "title": "Combination Immunotherapy for NSCLC",
            "criteria_text": "Phase II study of nivolumab plus ipilimumab in stage IIIB-IV NSCLC patients with PD-L1 <50%. Patients may have received up to one prior line of systemic therapy.",
            "inclusion_criteria": [
                "Stage IIIB or IV non-small cell lung cancer",
                "PD-L1 expression <50%",
                "0-1 prior lines of therapy",
                "Age ≥18 years",
                "Adequate organ function"
            ],
            "exclusion_criteria": [
                "Prior immune checkpoint inhibitor",
                "Active infection requiring therapy",
                "History of severe immune-related adverse events"
            ],
            "phase": "II",
            "condition": "non-small cell lung cancer",
            "metadata": {
                "sponsor": "Pharmaceutical Company",
                "location": "US and Europe"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_103",
            "title": "Second-Line Immunotherapy After Checkpoint Inhibitor",
            "criteria_text": "Phase I/II trial for advanced NSCLC patients who have progressed on prior PD-1/PD-L1 therapy. Evaluating novel combination with targeted therapy.",
            "inclusion_criteria": [
                "Advanced non-small cell lung cancer",
                "Prior PD-1 or PD-L1 inhibitor therapy",
                "Documented disease progression",
                "Measurable disease by RECIST 1.1",
                "Life expectancy >3 months"
            ],
            "exclusion_criteria": [
                "More than 3 prior lines of therapy",
                "Untreated CNS metastases",
                "Significant cardiac disease"
            ],
            "phase": "I/II",
            "condition": "non-small cell lung cancer",
            "metadata": {
                "sponsor": "Biotech Company",
                "location": "Select US sites"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_201",
            "title": "BRAF/MEK Inhibitor Combination for Melanoma",
            "criteria_text": "Phase III study of dabrafenib plus trametinib in BRAF V600-mutant melanoma patients who have progressed on prior BRAF-targeted therapy.",
            "inclusion_criteria": [
                "Unresectable or metastatic melanoma",
                "BRAF V600E or V600K mutation",
                "Prior BRAF inhibitor therapy",
                "Progression on most recent therapy",
                "ECOG 0-2"
            ],
            "exclusion_criteria": [
                "Prior MEK inhibitor therapy",
                "History of RAS mutation",
                "Symptomatic brain metastases"
            ],
            "phase": "III",
            "condition": "melanoma",
            "metadata": {
                "sponsor": "Pharmaceutical Company",
                "location": "Global"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_301",
            "title": "HER2-Targeted Therapy for Breast Cancer",
            "criteria_text": "Phase II trial of novel HER2-targeted antibody-drug conjugate in HER2-positive breast cancer patients with prior trastuzumab exposure.",
            "inclusion_criteria": [
                "HER2-positive breast cancer",
                "Prior trastuzumab therapy",
                "Stage II-IV disease",
                "Hormone receptor status documented",
                "Adequate cardiac function"
            ],
            "exclusion_criteria": [
                "More than 2 prior HER2-targeted therapies",
                "LVEF <50%",
                "Active cardiac disease"
            ],
            "phase": "II",
            "condition": "breast cancer",
            "metadata": {
                "sponsor": "Academic Center",
                "location": "US"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_104",
            "title": "Pembrolizumab Monotherapy for PD-L1 High NSCLC",
            "criteria_text": "Phase III study of pembrolizumab monotherapy in treatment-naive stage IV NSCLC patients with PD-L1 ≥50%. This trial is designed for patients who have completed platinum-based chemotherapy and are now eligible for immunotherapy.",
            "inclusion_criteria": [
                "Stage IV non-small cell lung cancer",
                "PD-L1 expression ≥50%",
                "Age 18-75 years",
                "ECOG performance status 0-1",
                "Prior platinum-based chemotherapy completed",
                "No prior PD-1/PD-L1 therapy",
                "Measurable disease by RECIST 1.1"
            ],
            "exclusion_criteria": [
                "Active autoimmune disease requiring systemic therapy",
                "Untreated brain metastases",
                "Concurrent malignancy"
            ],
            "phase": "III",
            "condition": "non-small cell lung cancer",
            "metadata": {
                "sponsor": "Major Pharmaceutical Company",
                "location": "US, Canada, Europe"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_105",
            "title": "Nivolumab Plus Chemotherapy for Advanced NSCLC",
            "criteria_text": "Phase III trial combining nivolumab with platinum-doublet chemotherapy in stage IIIB-IV NSCLC patients with PD-L1 <50%. Designed for patients with 0-1 prior systemic therapies.",
            "inclusion_criteria": [
                "Stage IIIB or IV non-small cell lung cancer",
                "PD-L1 expression <50%",
                "ECOG performance status 0-1",
                "Age ≥18 years",
                "0-1 prior lines of systemic therapy",
                "Adequate organ function (liver, kidney, bone marrow)",
                "No prior immune checkpoint inhibitor"
            ],
            "exclusion_criteria": [
                "Prior immunotherapy",
                "Active infection",
                "Symptomatic interstitial lung disease"
            ],
            "phase": "III",
            "condition": "non-small cell lung cancer",
            "metadata": {
                "sponsor": "Bristol Myers Squibb",
                "location": "Global"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_202",
            "title": "Novel BRAF/MEK Combination After Progression",
            "criteria_text": "Phase II study evaluating next-generation BRAF/MEK inhibitor combination in BRAF V600-mutant melanoma patients who have progressed on prior BRAF-targeted therapy. Designed for patients with unresectable stage IV disease.",
            "inclusion_criteria": [
                "Unresectable or metastatic melanoma",
                "BRAF V600E or V600K mutation confirmed",
                "Prior BRAF inhibitor therapy (dabrafenib, vemurafenib, or encorafenib)",
                "Documented disease progression on most recent therapy",
                "ECOG performance status 0-2",
                "Age ≥18 years",
                "Measurable disease"
            ],
            "exclusion_criteria": [
                "More than 2 prior systemic therapies for metastatic disease",
                "Symptomatic brain metastases requiring steroids",
                "History of RAS mutation"
            ],
            "phase": "II",
            "condition": "melanoma",
            "metadata": {
                "sponsor": "Novartis",
                "location": "US, Australia, Europe"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_203",
            "title": "Immunotherapy for BRAF-Mutant Melanoma Post-Targeted Therapy",
            "criteria_text": "Phase III trial of anti-PD-1 therapy in BRAF V600-mutant melanoma patients who have progressed on BRAF/MEK inhibitor combination therapy.",
            "inclusion_criteria": [
                "Stage IV melanoma with BRAF V600 mutation",
                "Prior treatment with BRAF inhibitor",
                "Disease progression documented",
                "ECOG 0-1",
                "No prior anti-PD-1 or anti-PD-L1 therapy"
            ],
            "exclusion_criteria": [
                "Prior immunotherapy",
                "Active autoimmune disease",
                "Brain metastases (unless treated and stable for 3 months)"
            ],
            "phase": "III",
            "condition": "melanoma",
            "metadata": {
                "sponsor": "Academic Consortium",
                "location": "US"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_302",
            "title": "Next-Generation HER2 ADC for Breast Cancer",
            "criteria_text": "Phase II trial of novel HER2-targeted antibody-drug conjugate in HER2-positive breast cancer patients who have received prior trastuzumab and pertuzumab.",
            "inclusion_criteria": [
                "HER2-positive breast cancer (IHC 3+ or FISH+)",
                "Prior trastuzumab therapy",
                "Prior pertuzumab therapy",
                "Stage II-IV disease",
                "ECOG 0-1",
                "LVEF ≥50%",
                "Hormone receptor status documented"
            ],
            "exclusion_criteria": [
                "More than 3 prior HER2-targeted therapies",
                "LVEF <50%",
                "Active cardiac disease",
                "Uncontrolled brain metastases"
            ],
            "phase": "II",
            "condition": "breast cancer",
            "metadata": {
                "sponsor": "Daiichi Sankyo",
                "location": "Global"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_106",
            "title": "Platinum-Based Chemotherapy Rechallenge for NSCLC",
            "criteria_text": "Phase II study of platinum rechallenge in stage IV NSCLC patients who responded to initial platinum-based chemotherapy and now have disease progression.",
            "inclusion_criteria": [
                "Stage IV non-small cell lung cancer",
                "Prior response to platinum-based chemotherapy (cisplatin or carboplatin)",
                "Disease progression after initial response",
                "ECOG 0-1",
                "Age ≥18 years",
                "Adequate organ function"
            ],
            "exclusion_criteria": [
                "Progression during initial platinum therapy",
                "More than 2 prior lines of therapy",
                "Severe neuropathy"
            ],
            "phase": "II",
            "condition": "non-small cell lung cancer",
            "metadata": {
                "sponsor": "Academic Medical Center",
                "location": "US"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        }
    ]

