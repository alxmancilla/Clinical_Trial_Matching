"""
Script to populate criteria_text field in existing trials for hybrid search
This ensures all trials have searchable text fields for the text search component
"""
import asyncio
from app.db.mongo_client import mongodb_client
import structlog

logger = structlog.get_logger()


async def populate_criteria_text():
    """Populate criteria_text field for all trials in the database"""
    print("\n" + "="*80)
    print("POPULATING TRIAL TEXT FIELDS FOR HYBRID SEARCH")
    print("="*80)
    
    try:
        await mongodb_client.connect()
        print("\n✅ Connected to MongoDB")
        
        db = mongodb_client.db
        trials_collection = db.trials
        
        # Get all trials
        print("\n📊 Fetching all trials...")
        trials = await trials_collection.find({}).to_list(None)
        print(f"✓ Found {len(trials)} trials")
        
        if not trials:
            print("\n⚠️  No trials found in database. Run demo seeding first.")
            return
        
        # Update each trial with criteria_text
        print("\n📝 Populating criteria_text fields...")
        updated_count = 0
        skipped_count = 0
        
        for trial in trials:
            trial_id = trial.get("trial_id", trial.get("_id"))
            
            # Check if criteria_text already exists and is non-empty
            existing_text = trial.get("criteria_text", "").strip()
            if existing_text:
                print(f"  ⏭️  Skipping {trial_id} (already has criteria_text)")
                skipped_count += 1
                continue
            
            # Build comprehensive searchable text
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
            
            # Add intervention/treatment
            if trial.get("intervention"):
                text_parts.append(trial["intervention"])
            
            # Add sponsor
            if trial.get("sponsor"):
                text_parts.append(trial["sponsor"])
            
            # Add biomarker requirements
            if trial.get("biomarker_requirements"):
                biomarkers = trial["biomarker_requirements"]
                if isinstance(biomarkers, dict):
                    for marker, value in biomarkers.items():
                        text_parts.append(f"{marker} {value}")
                elif isinstance(biomarkers, list):
                    text_parts.extend(biomarkers)
            
            # Combine all text parts
            criteria_text = " ".join(text_parts)
            
            # Update the trial
            result = await trials_collection.update_one(
                {"_id": trial["_id"]},
                {"$set": {"criteria_text": criteria_text}}
            )
            
            if result.modified_count > 0:
                print(f"  ✅ Updated {trial_id}: {len(criteria_text)} chars")
                updated_count += 1
            else:
                print(f"  ⚠️  Failed to update {trial_id}")
        
        # Summary
        print("\n" + "="*80)
        print("SUMMARY")
        print("="*80)
        print(f"\n✅ Successfully updated {updated_count} trials")
        print(f"⏭️  Skipped {skipped_count} trials (already populated)")
        print(f"📊 Total trials: {len(trials)}")
        
        # Verify a sample
        print("\n🔍 Verifying sample trial...")
        sample = await trials_collection.find_one({"criteria_text": {"$exists": True}})
        if sample:
            print(f"\n✓ Sample trial: {sample.get('trial_id', 'N/A')}")
            print(f"  Title: {sample.get('title', 'N/A')[:60]}...")
            print(f"  Criteria text length: {len(sample.get('criteria_text', ''))} chars")
            print(f"  Preview: {sample.get('criteria_text', '')[:150]}...")
        
        print("\n✅ All trials now have searchable text fields!")
        print("You can now run hybrid search tests with text matching enabled.")
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        await mongodb_client.disconnect()
        print("\n✅ Disconnected from MongoDB")


if __name__ == "__main__":
    asyncio.run(populate_criteria_text())

