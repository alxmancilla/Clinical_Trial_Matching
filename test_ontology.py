"""
Test the medical ontology service and demonstrate semantic expansion
"""
import asyncio
from app.services.ontology_service import ontology_service
from app.services.vector_service import vector_service
from app.db.models import PatientProfile
from app.db.mongo_client import mongodb_client


def print_section(title: str):
    """Print a section header"""
    print("\n" + "="*80)
    print(f"{title}")
    print("="*80)


def print_expansion(original: str, expanded: set, label: str):
    """Print expansion results"""
    print(f"\n{label}: \"{original}\"")
    print(f"Expanded to {len(expanded)} terms:")
    for i, term in enumerate(sorted(expanded)[:10], 1):
        print(f"  {i}. {term}")
    if len(expanded) > 10:
        print(f"  ... and {len(expanded) - 10} more")


async def test_ontology():
    """Test ontology expansion capabilities"""
    
    print_section("MEDICAL ONTOLOGY SERVICE DEMO")
    
    # 1. Ontology statistics
    stats = ontology_service.get_ontology_stats()
    print("\n📊 Ontology Statistics:")
    print(f"  Diseases: {stats['diseases']}")
    print(f"  Drugs: {stats['drugs']}")
    print(f"  Biomarkers: {stats['biomarkers']}")
    print(f"  Drug-Condition relationships: {stats['drug_condition_relationships']}")
    print(f"  Biomarker-Drug relationships: {stats['biomarker_drug_relationships']}")
    
    # 2. Test diagnosis expansion
    print_section("DIAGNOSIS EXPANSION")
    
    test_diagnoses = ["NSCLC", "melanoma", "breast cancer"]
    for diagnosis in test_diagnoses:
        expanded = ontology_service.expand_diagnosis(diagnosis)
        print_expansion(diagnosis, expanded, "Diagnosis")
    
    # 3. Test medication expansion
    print_section("MEDICATION EXPANSION")
    
    test_meds = ["pembrolizumab", "Keytruda", "dabrafenib"]
    for med in test_meds:
        expanded = ontology_service.expand_medication(med)
        print_expansion(med, expanded, "Medication")
    
    # 4. Test biomarker expansion
    print_section("BIOMARKER EXPANSION")
    
    test_biomarkers = ["PD-L1", "EGFR", "HER2", "BRAF"]
    for biomarker in test_biomarkers:
        expanded = ontology_service.expand_biomarker(biomarker)
        print_expansion(biomarker, expanded, "Biomarker")
    
    # 5. Test predictive biomarkers
    print_section("PREDICTIVE BIOMARKERS")
    
    test_drugs = ["pembrolizumab", "trastuzumab", "dabrafenib"]
    for drug in test_drugs:
        biomarkers = ontology_service.get_predictive_biomarkers(drug)
        print(f"\n{drug} → Predictive biomarkers: {', '.join(biomarkers) if biomarkers else 'None'}")
    
    # 6. Test full patient profile expansion
    print_section("PATIENT PROFILE EXPANSION")
    
    patient_terms = ontology_service.expand_patient_profile(
        diagnosis="NSCLC",
        medications=["pembrolizumab", "carboplatin"],
        biomarkers={"PD-L1": "60%", "EGFR": "negative"}
    )
    
    print(f"\nOriginal patient data:")
    print(f"  Diagnosis: NSCLC")
    print(f"  Medications: pembrolizumab, carboplatin")
    print(f"  Biomarkers: PD-L1 60%, EGFR negative")
    print(f"\nExpanded to {len(patient_terms)} unique terms:")
    for i, term in enumerate(sorted(patient_terms)[:20], 1):
        print(f"  {i}. {term}")
    if len(patient_terms) > 20:
        print(f"  ... and {len(patient_terms) - 20} more")
    
    # 7. Compare keyword extraction: Before vs After
    print_section("KEYWORD EXTRACTION: ONTOLOGY-ENHANCED")
    
    patient = PatientProfile(
        patient_id="demo_patient",
        age=62,
        diagnosis="NSCLC",
        stage="IV",
        biomarkers={"PD-L1": "60%", "EGFR": "T790M"},
        current_medications=["pembrolizumab"]
    )
    
    # Extract keywords with ontology
    keywords = vector_service._extract_keywords(patient)
    keyword_list = keywords.split()
    
    print(f"\nPatient: 62-year-old with Stage IV NSCLC")
    print(f"  PD-L1: 60%, EGFR: T790M")
    print(f"  Current medication: pembrolizumab")
    print(f"\nExtracted {len(keyword_list)} keywords:")
    for i, kw in enumerate(sorted(keyword_list)[:25], 1):
        print(f"  {i}. {kw}")
    if len(keyword_list) > 25:
        print(f"  ... and {len(keyword_list) - 25} more")
    
    # 8. Test with database (if available)
    print_section("HYBRID SEARCH WITH ONTOLOGY")
    
    try:
        await mongodb_client.connect()
        
        # Check if we have trials
        trial_count = await mongodb_client.trials.count_documents({})
        print(f"\n✅ Connected to MongoDB ({trial_count} trials)")
        
        if trial_count > 0:
            # Perform hybrid search
            results = await vector_service.hybrid_search_trials(
                patient_profile=patient,
                top_k=5
            )
            
            print(f"\nHybrid search results: {len(results)} trials found")
            for i, trial in enumerate(results, 1):
                print(f"\n{i}. {trial.get('title', 'N/A')}")
                print(f"   Score: {trial.get('score', 0):.3f} (Vector: {trial.get('vector_score', 0):.3f}, Text: {trial.get('text_score', 0):.3f})")
                print(f"   Condition: {trial.get('condition', 'N/A')}")
        
        await mongodb_client.disconnect()
    except Exception as e:
        print(f"\n⚠️  Database not available: {e}")
    
    print_section("DEMO COMPLETE")
    print("\n✨ The ontology significantly expands medical terms for better matching!")
    print("   This improves recall by finding related trials that use different terminology.\n")


if __name__ == "__main__":
    asyncio.run(test_ontology())
