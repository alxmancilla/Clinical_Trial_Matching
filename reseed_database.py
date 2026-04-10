"""
Reseed database with enhanced trial data including comprehensive searchable text fields
"""
import asyncio
from app.db.mongo_client import mongodb_client
from app.data.seed_patients import get_demo_patients
from app.data.seed_trials import get_demo_trials
from app.services.vector_service import vector_service
import structlog

logger = structlog.get_logger()


async def reseed_database():
    """Clear and reseed database with enhanced data"""
    print("\n" + "="*80)
    print("RESEEDING DATABASE WITH ENHANCED TRIAL DATA")
    print("="*80)
    
    try:
        await mongodb_client.connect()
        print("\n✅ Connected to MongoDB")
        
        db = mongodb_client.db
        
        # Clear existing data
        print("\n🗑️  Clearing existing data...")
        await db.patients.delete_many({})
        await db.trials.delete_many({})
        print("  ✓ Cleared patients and trials collections")
        
        # Insert patients
        print("\n👥 Inserting patients...")
        patients = get_demo_patients()
        await db.patients.insert_many(patients)
        print(f"  ✓ Inserted {len(patients)} patients")
        
        # Insert trials with embeddings
        print("\n🧪 Inserting trials with embeddings...")
        trials = get_demo_trials()
        
        for i, trial in enumerate(trials, 1):
            # Generate embedding from criteria_text
            print(f"  [{i}/{len(trials)}] Generating embedding for {trial['trial_id']}...")
            embedding = await vector_service.generate_embedding(trial["criteria_text"])
            trial["embedding"] = embedding
        
        await db.trials.insert_many(trials)
        print(f"\n  ✓ Inserted {len(trials)} trials with embeddings")
        
        # Verify criteria_text
        print("\n🔍 Verifying enhanced criteria_text fields...")
        sample_trials = await db.trials.find({}).limit(3).to_list(None)
        
        for trial in sample_trials:
            print(f"\n  Trial: {trial.get('trial_id', 'N/A')}")
            print(f"    Title: {trial.get('title', 'N/A')[:60]}...")
            print(f"    Intervention: {trial.get('intervention', 'N/A')}")
            print(f"    Biomarkers: {trial.get('biomarker_requirements', {})}")
            print(f"    Criteria text length: {len(trial.get('criteria_text', ''))} chars")
            print(f"    Preview: {trial.get('criteria_text', '')[:100]}...")
        
        print("\n" + "="*80)
        print("✅ DATABASE RESEEDED SUCCESSFULLY!")
        print("="*80)
        print(f"\n📊 Summary:")
        print(f"  Patients: {len(patients)}")
        print(f"  Trials: {len(trials)}")
        print(f"\n✨ All trials now have comprehensive searchable text fields!")
        print("   Including: title, condition, phase, intervention, sponsor, biomarkers,")
        print("   inclusion/exclusion criteria")
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        await mongodb_client.disconnect()
        print("\n✅ Disconnected from MongoDB")


if __name__ == "__main__":
    asyncio.run(reseed_database())

