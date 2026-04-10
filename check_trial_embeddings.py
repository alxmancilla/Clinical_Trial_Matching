"""
Check if trials have embeddings
"""
import asyncio
from app.db.mongo_client import mongodb_client


async def check_embeddings():
    """Check trial embeddings"""
    print("\n" + "="*80)
    print("CHECKING TRIAL EMBEDDINGS")
    print("="*80)
    
    try:
        await mongodb_client.connect()
        print("\n✅ Connected to MongoDB")
        
        db = mongodb_client.db
        
        # Count total trials
        total_trials = await db.trials.count_documents({})
        print(f"\n📊 Total trials: {total_trials}")
        
        # Count trials with embeddings
        trials_with_embeddings = await db.trials.count_documents({
            "embedding": {"$exists": True, "$ne": []}
        })
        print(f"✅ Trials with embeddings: {trials_with_embeddings}")
        
        # Sample a trial
        sample_trial = await db.trials.find_one({})
        if sample_trial:
            print(f"\n🔍 Sample trial:")
            print(f"   ID: {sample_trial.get('_id')}")
            print(f"   Title: {sample_trial.get('title', 'N/A')[:60]}...")
            print(f"   Has embedding: {'embedding' in sample_trial}")
            if 'embedding' in sample_trial:
                print(f"   Embedding length: {len(sample_trial['embedding'])}")
                print(f"   Embedding type: {type(sample_trial['embedding'])}")
                if sample_trial['embedding']:
                    print(f"   First value: {sample_trial['embedding'][0]}")
            print(f"   Has criteria_text: {'criteria_text' in sample_trial}")
            if 'criteria_text' in sample_trial:
                print(f"   Criteria text length: {len(sample_trial.get('criteria_text', ''))}")
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        await mongodb_client.disconnect()
        print("\n✅ Disconnected from MongoDB")


if __name__ == "__main__":
    asyncio.run(check_embeddings())

