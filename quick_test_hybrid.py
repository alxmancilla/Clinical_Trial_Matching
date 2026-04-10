"""
Quick test to verify hybrid search returns results
"""
import asyncio
from app.db.mongo_client import mongodb_client
from app.services.vector_service import vector_service
from app.db.models import PatientProfile
import structlog

logger = structlog.get_logger()


async def quick_test():
    """Quick test of hybrid search"""
    print("\n" + "="*80)
    print("QUICK HYBRID SEARCH TEST")
    print("="*80)
    
    try:
        await mongodb_client.connect()
        print("\n✅ Connected to MongoDB")
        
        # Create a test patient profile
        patient = PatientProfile(
            patient_id="test_patient",
            age=58,
            diagnosis="Stage IV non-small cell lung cancer",
            stage="IV",
            biomarkers={"PD-L1": "60%"},
            current_medications=["pembrolizumab"]
        )
        
        print(f"\n🔍 Testing hybrid search for patient:")
        print(f"   Diagnosis: {patient.diagnosis}")
        print(f"   Biomarkers: {patient.biomarkers}")
        
        # Test hybrid search
        results = await vector_service.hybrid_search_trials(
            patient_profile=patient,
            top_k=5,
            vector_weight=0.7,
            text_weight=0.3,
            min_score=0.5  # This was causing the issue
        )
        
        print(f"\n📊 Results: {len(results)} trials found")
        
        if results:
            print("\n✅ SUCCESS! Hybrid search is working!")
            print("\nTop 3 trials:")
            for i, trial in enumerate(results[:3], 1):
                print(f"\n{i}. {trial.get('title', 'N/A')}")
                print(f"   Combined Score: {trial.get('score', 0):.3f}")
                print(f"   Vector Score: {trial.get('vector_score', 0):.3f}")
                print(f"   Text Score: {trial.get('text_score', 0):.3f}")
        else:
            print("\n❌ FAILED! No results returned")
            print("   This indicates the min_score threshold is still too high")
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        await mongodb_client.disconnect()
        print("\n✅ Disconnected from MongoDB")


if __name__ == "__main__":
    asyncio.run(quick_test())

