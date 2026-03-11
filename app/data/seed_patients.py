"""
Seed patient data for demo
"""
from datetime import datetime
from typing import List, Dict, Any


def get_demo_patients() -> List[Dict[str, Any]]:
    """Get demo patient data"""
    return [
        {
            "_id": "patient_001",
            "age": 60,
            "diagnosis": "non-small cell lung cancer",
            "stage": "IV",
            "biomarkers": {
                "PD-L1": "55%",
                "ECOG": "1"
            },
            "medications": ["cisplatin"],
            "medical_history": [
                "diagnosed 6 months ago",
                "completed first-line chemotherapy",
                "ECOG performance status 1",
                "no prior immunotherapy"
            ],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },
        {
            "_id": "patient_002",
            "age": 58,
            "diagnosis": "non-small cell lung cancer",
            "stage": "IIIB",
            "biomarkers": {
                "PD-L1": "30%",
                "EGFR": "negative",
                "ECOG": "0"
            },
            "medications": ["carboplatin", "pemetrexed"],
            "medical_history": [
                "diagnosed 3 months ago",
                "ongoing chemotherapy",
                "ECOG performance status 0",
                "no prior immunotherapy",
                "adequate organ function"
            ],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },
        {
            "_id": "patient_003",
            "age": 65,
            "diagnosis": "melanoma",
            "stage": "IV",
            "biomarkers": {
                "BRAF": "V600E mutation",
                "ECOG": "1"
            },
            "medications": ["dabrafenib", "trametinib"],
            "medical_history": [
                "diagnosed 1 year ago",
                "progression on targeted therapy",
                "ECOG performance status 1",
                "prior BRAF inhibitor (dabrafenib)",
                "unresectable metastatic disease"
            ],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        },
        {
            "_id": "patient_004",
            "age": 52,
            "diagnosis": "breast cancer",
            "stage": "II",
            "biomarkers": {
                "HER2": "positive",
                "ER": "positive",
                "PR": "positive"
            },
            "medications": ["trastuzumab", "pertuzumab"],
            "medical_history": [
                "diagnosed 2 months ago",
                "starting targeted therapy"
            ],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
    ]

