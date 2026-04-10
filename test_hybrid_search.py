"""
Test script for hybrid search functionality (Phase 0.2.1)
Tests vector search, text search, and hybrid search capabilities
"""
import asyncio
import sys
from datetime import datetime
from typing import List, Dict, Any

from app.db.mongo_client import mongodb_client
from app.db.models import PatientProfile
from app.services.vector_service import vector_service
from app.agents.trial_agent import TrialRetrievalAgent
from app.config import settings
import structlog

logger = structlog.get_logger()


async def test_search_index_verification():
    """Test 1: Verify search indexes exist"""
    print("\n" + "="*80)
    print("TEST 1: Search Index Verification")
    print("="*80)
    
    status = await mongodb_client.verify_search_indexes()
    
    print(f"\n✓ Vector Search Index: {'✅ Available' if status['vector_search'] else '❌ Missing'}")
    print(f"✓ Text Search Index: {'✅ Available' if status['text_search'] else '❌ Missing'}")
    print(f"✓ Hybrid Search Index: {'✅ Available' if status['hybrid_search'] else '❌ Missing'}")
    
    if not status['vector_search']:
        print("\n⚠️  WARNING: Vector search index missing. See VECTOR_INDEX_SETUP.md")
    
    if not status['hybrid_search']:
        print("\n⚠️  NOTE: Hybrid search index missing. Will use vector + basic text search.")
        print("   For full hybrid search, see HYBRID_SEARCH_SETUP.md")
    
    return status


async def test_keyword_extraction():
    """Test 2: Keyword extraction from patient profiles"""
    print("\n" + "="*80)
    print("TEST 2: Keyword Extraction")
    print("="*80)
    
    # Test patient with complex profile
    patient = PatientProfile(
        patient_id="test_001",
        age=62,
        diagnosis="Non-small cell lung cancer",
        stage="IV",
        biomarkers={
            "PD-L1": "60%",
            "EGFR": "T790M mutation",
            "HER2": "negative"
        },
        medications=["pembrolizumab", "carboplatin", "pemetrexed"]
    )
    
    keywords = vector_service._extract_keywords(patient)
    
    print(f"\nPatient Profile:")
    print(f"  Diagnosis: {patient.diagnosis}")
    print(f"  Stage: {patient.stage}")
    print(f"  Biomarkers: {patient.biomarkers}")
    print(f"  Medications: {patient.medications}")
    
    print(f"\nExtracted Keywords ({len(keywords.split())} terms):")
    print(f"  {keywords[:200]}...")
    
    # Check for expected keywords
    expected_keywords = ["NSCLC", "stage IV", "PD-L1", "EGFR", "pembrolizumab", "Keytruda"]
    found = [kw for kw in expected_keywords if kw in keywords]
    
    print(f"\nExpected Keywords Found: {len(found)}/{len(expected_keywords)}")
    for kw in found:
        print(f"  ✅ {kw}")
    
    return keywords


async def test_pure_vector_search():
    """Test 3: Pure vector search (baseline)"""
    print("\n" + "="*80)
    print("TEST 3: Pure Vector Search (Baseline)")
    print("="*80)
    
    patient = PatientProfile(
        patient_id="test_002",
        age=58,
        diagnosis="Stage IV non-small cell lung cancer",
        stage="IV",
        biomarkers={"PD-L1": "50%"},
        medications=[]
    )
    
    # Generate embedding and search
    query_text = patient.to_text()
    print(f"\nQuery: {query_text[:150]}...")
    
    start_time = datetime.now()
    embedding = await vector_service.generate_embedding(query_text)
    results = await vector_service.vector_search_trials(
        query_embedding=embedding,
        limit=5,
        min_score=0.0
    )
    duration = (datetime.now() - start_time).total_seconds()
    
    print(f"\n✓ Vector Search Completed in {duration:.3f}s")
    print(f"✓ Found {len(results)} trials")
    
    if results:
        print(f"\nTop 3 Results:")
        for i, trial in enumerate(results[:3], 1):
            print(f"\n{i}. {trial.get('title', 'N/A')[:80]}")
            print(f"   Score: {trial.get('score', 0):.3f}")
            print(f"   Condition: {trial.get('condition', 'N/A')}")
    
    return results, duration


async def test_hybrid_search():
    """Test 4: Hybrid search (vector + text)"""
    print("\n" + "="*80)
    print("TEST 4: Hybrid Search (Vector + Text)")
    print("="*80)
    
    # Test with patient that has specific biomarker
    patient = PatientProfile(
        patient_id="test_003",
        age=58,
        diagnosis="Stage IV non-small cell lung cancer",
        stage="IV",
        biomarkers={"PD-L1": "50%", "EGFR": "T790M mutation"},
        medications=[]
    )
    
    print(f"\nPatient Profile:")
    print(f"  Diagnosis: {patient.diagnosis}")
    print(f"  Biomarkers: {patient.biomarkers}")
    print(f"  Hybrid Search Enabled: {settings.enable_hybrid_search}")
    print(f"  Weights: {settings.hybrid_vector_weight:.0%} vector, {settings.hybrid_text_weight:.0%} text")
    
    start_time = datetime.now()
    results = await vector_service.hybrid_search_trials(
        patient_profile=patient,
        top_k=5,
        vector_weight=settings.hybrid_vector_weight,
        text_weight=settings.hybrid_text_weight
    )
    duration = (datetime.now() - start_time).total_seconds()
    
    print(f"\n✓ Hybrid Search Completed in {duration:.3f}s")
    print(f"✓ Found {len(results)} trials")
    
    if results:
        print(f"\nTop 3 Results:")
        for i, trial in enumerate(results[:3], 1):
            print(f"\n{i}. {trial.get('title', 'N/A')[:80]}")
            print(f"   Combined Score: {trial.get('score', 0):.3f}")
            print(f"   Vector Score: {trial.get('vector_score', 0):.3f}")
            print(f"   Text Score: {trial.get('text_score', 0):.3f}")
            print(f"   Condition: {trial.get('condition', 'N/A')}")
    
    return results, duration


async def test_trial_retrieval_agent():
    """Test 5: TrialRetrievalAgent with hybrid search"""
    print("\n" + "="*80)
    print("TEST 5: TrialRetrievalAgent Integration")
    print("="*80)
    
    agent = TrialRetrievalAgent()
    
    patient = PatientProfile(
        patient_id="test_004",
        age=65,
        diagnosis="Melanoma",
        stage="IV",
        biomarkers={"BRAF": "V600E mutation"},
        medications=["nivolumab"]
    )
    
    print(f"\nPatient Profile:")
    print(f"  Diagnosis: {patient.diagnosis}")
    print(f"  Biomarkers: {patient.biomarkers}")
    print(f"  Prior Therapy: {patient.medications}")
    
    start_time = datetime.now()
    trials = await agent.retrieve_trials(
        patient_profile=patient,
        limit=5,
        min_score=0.0
    )
    duration = (datetime.now() - start_time).total_seconds()
    
    print(f"\n✓ Agent Retrieved {len(trials)} trials in {duration:.3f}s")
    
    if trials:
        print(f"\nTop 3 Trials:")
        for i, trial in enumerate(trials[:3], 1):
            print(f"\n{i}. {trial.get('title', 'N/A')[:80]}")
            print(f"   Score: {trial.get('score', 0):.3f}")
    
    return trials, duration


async def run_all_tests():
    """Run all hybrid search tests"""
    print("\n" + "="*80)
    print("HYBRID SEARCH TEST SUITE (Phase 0.2.1)")
    print("="*80)
    print(f"Timestamp: {datetime.now().isoformat()}")
    print(f"Hybrid Search Enabled: {settings.enable_hybrid_search}")
    
    try:
        # Connect to MongoDB
        await mongodb_client.connect()
        print("\n✅ Connected to MongoDB")
        
        # Run tests
        test_results = {}
        
        # Test 1: Index verification
        test_results['indexes'] = await test_search_index_verification()
        
        # Test 2: Keyword extraction
        test_results['keywords'] = await test_keyword_extraction()
        
        # Test 3: Pure vector search
        test_results['vector_results'], test_results['vector_time'] = await test_pure_vector_search()
        
        # Test 4: Hybrid search
        test_results['hybrid_results'], test_results['hybrid_time'] = await test_hybrid_search()
        
        # Test 5: Agent integration
        test_results['agent_results'], test_results['agent_time'] = await test_trial_retrieval_agent()
        
        # Summary
        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)
        print(f"\n✅ All tests completed successfully!")
        print(f"\nPerformance:")
        print(f"  Vector Search: {test_results['vector_time']:.3f}s")
        print(f"  Hybrid Search: {test_results['hybrid_time']:.3f}s")
        print(f"  Agent (with hybrid): {test_results['agent_time']:.3f}s")
        print(f"\nResults:")
        print(f"  Vector Search: {len(test_results['vector_results'])} trials")
        print(f"  Hybrid Search: {len(test_results['hybrid_results'])} trials")
        print(f"  Agent: {len(test_results['agent_results'])} trials")
        
        return test_results
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        await mongodb_client.disconnect()
        print("\n✅ Disconnected from MongoDB")


if __name__ == "__main__":
    asyncio.run(run_all_tests())

