"""
Seed clinical trial data for demo
Enhanced with comprehensive searchable text fields for hybrid search (Phase 0.2.1)
"""
from datetime import datetime
from typing import List, Dict, Any


def build_criteria_text(trial: Dict[str, Any]) -> str:
    """
    Build comprehensive searchable text from trial data for hybrid search.
    Combines all relevant fields into a single searchable string.
    """
    text_parts = []

    # Add title
    if trial.get("title"):
        text_parts.append(trial["title"])

    # Add condition
    if trial.get("condition"):
        text_parts.append(trial["condition"])

    # Add phase
    if trial.get("phase"):
        text_parts.append(f"Phase {trial['phase']}")

    # Add intervention/treatment
    if trial.get("intervention"):
        text_parts.append(trial["intervention"])

    # Add sponsor
    if trial.get("sponsor"):
        text_parts.append(trial["sponsor"])

    # Add inclusion criteria
    if trial.get("inclusion_criteria"):
        if isinstance(trial["inclusion_criteria"], list):
            text_parts.extend(trial["inclusion_criteria"])
        else:
            text_parts.append(trial["inclusion_criteria"])

    # Add exclusion criteria
    if trial.get("exclusion_criteria"):
        if isinstance(trial["exclusion_criteria"], list):
            text_parts.extend(trial["exclusion_criteria"])
        else:
            text_parts.append(trial["exclusion_criteria"])

    # Add biomarker requirements
    if trial.get("biomarker_requirements"):
        biomarkers = trial["biomarker_requirements"]
        if isinstance(biomarkers, dict):
            for marker, value in biomarkers.items():
                text_parts.append(f"{marker} {value}")
        elif isinstance(biomarkers, list):
            text_parts.extend(biomarkers)

    # Combine all parts
    return " ".join(text_parts)


def get_demo_trials() -> List[Dict[str, Any]]:
    """Get demo clinical trial data with comprehensive searchable text fields"""
    trials = [
        {
            "_id": "trial_101",
            "trial_id": "trial_101",
            "title": "Checkpoint Inhibitor Trial for Advanced NSCLC",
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
            "intervention": "pembrolizumab",
            "sponsor": "Academic Medical Center",
            "biomarker_requirements": {
                "PD-L1": "≥50%"
            },
            "metadata": {
                "sponsor": "Academic Medical Center",
                "location": "Multiple sites"
            },
            "embedding": [],  # Will be populated during insertion
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_102",
            "trial_id": "trial_102",
            "title": "Combination Immunotherapy for NSCLC",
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
            "intervention": "nivolumab plus ipilimumab",
            "sponsor": "Pharmaceutical Company",
            "biomarker_requirements": {
                "PD-L1": "<50%"
            },
            "metadata": {
                "sponsor": "Pharmaceutical Company",
                "location": "US and Europe"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_103",
            "trial_id": "trial_103",
            "title": "Second-Line Immunotherapy After Checkpoint Inhibitor",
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
            "intervention": "novel immunotherapy combination",
            "sponsor": "Biotech Company",
            "metadata": {
                "sponsor": "Biotech Company",
                "location": "Select US sites"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_201",
            "trial_id": "trial_201",
            "title": "BRAF/MEK Inhibitor Combination for Melanoma",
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
            "intervention": "dabrafenib plus trametinib",
            "sponsor": "Pharmaceutical Company",
            "biomarker_requirements": {
                "BRAF": "V600E or V600K mutation"
            },
            "metadata": {
                "sponsor": "Pharmaceutical Company",
                "location": "Global"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_301",
            "trial_id": "trial_301",
            "title": "HER2-Targeted Therapy for Breast Cancer",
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
            "intervention": "HER2-targeted antibody-drug conjugate",
            "sponsor": "Academic Center",
            "biomarker_requirements": {
                "HER2": "positive"
            },
            "metadata": {
                "sponsor": "Academic Center",
                "location": "US"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_104",
            "trial_id": "trial_104",
            "title": "Pembrolizumab Monotherapy for PD-L1 High NSCLC",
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
            "intervention": "pembrolizumab",
            "sponsor": "Major Pharmaceutical Company",
            "biomarker_requirements": {
                "PD-L1": "≥50%"
            },
            "metadata": {
                "sponsor": "Major Pharmaceutical Company",
                "location": "US, Canada, Europe"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_105",
            "trial_id": "trial_105",
            "title": "Nivolumab Plus Chemotherapy for Advanced NSCLC",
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
            "intervention": "nivolumab plus platinum-doublet chemotherapy",
            "sponsor": "Bristol Myers Squibb",
            "biomarker_requirements": {
                "PD-L1": "<50%"
            },
            "metadata": {
                "sponsor": "Bristol Myers Squibb",
                "location": "Global"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_202",
            "trial_id": "trial_202",
            "title": "Novel BRAF/MEK Combination After Progression",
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
            "intervention": "next-generation BRAF/MEK inhibitor combination",
            "sponsor": "Novartis",
            "biomarker_requirements": {
                "BRAF": "V600E or V600K mutation"
            },
            "metadata": {
                "sponsor": "Novartis",
                "location": "US, Australia, Europe"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_203",
            "trial_id": "trial_203",
            "title": "Immunotherapy for BRAF-Mutant Melanoma Post-Targeted Therapy",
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
            "intervention": "anti-PD-1 immunotherapy",
            "sponsor": "Academic Consortium",
            "biomarker_requirements": {
                "BRAF": "V600 mutation"
            },
            "metadata": {
                "sponsor": "Academic Consortium",
                "location": "US"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_302",
            "trial_id": "trial_302",
            "title": "Next-Generation HER2 ADC for Breast Cancer",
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
            "intervention": "HER2-targeted antibody-drug conjugate",
            "sponsor": "Daiichi Sankyo",
            "biomarker_requirements": {
                "HER2": "positive (IHC 3+ or FISH+)"
            },
            "metadata": {
                "sponsor": "Daiichi Sankyo",
                "location": "Global"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        },
        {
            "_id": "trial_106",
            "trial_id": "trial_106",
            "title": "Platinum-Based Chemotherapy Rechallenge for NSCLC",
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
            "intervention": "platinum-based chemotherapy rechallenge",
            "sponsor": "Academic Medical Center",
            "metadata": {
                "sponsor": "Academic Medical Center",
                "location": "US"
            },
            "embedding": [],
            "created_at": datetime.utcnow()
        }
    ]

    # Generate criteria_text for all trials
    for trial in trials:
        trial["criteria_text"] = build_criteria_text(trial)

    return trials

