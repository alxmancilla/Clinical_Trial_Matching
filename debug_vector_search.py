#!/usr/bin/env python3
"""
Debug script to investigate vector search issues
"""
import asyncio
from app.db.mongo_client import mongodb_client
from app.services.vector_service import vector_service
from app.config import settings

async def debug_vector_search():
    """Debug vector search to find why it returns 0 results"""
    
    print("=" * 60)
    print("VECTOR SEARCH DEBUGGING")
    print("=" * 60)
    
    # Connect to MongoDB
    await mongodb_client.connect()
    
    try:
        # 1. Check if trials exist
        print("\n1. Checking trials in database...")
        trial_count = await mongodb_client.trials.count_documents({})
        print(f"   Total trials: {trial_count}")
        
        if trial_count > 0:
            # Get one trial to inspect
            trial = await mongodb_client.trials.find_one()
            print(f"   Sample trial ID: {trial.get('_id')}")
            print(f"   Has embedding: {'embedding' in trial}")
            if 'embedding' in trial:
                print(f"   Embedding dimension: {len(trial['embedding'])}")
                print(f"   First 5 values: {trial['embedding'][:5]}")
        
        # 2. Check vector index
        print("\n2. Checking vector search index...")
        print(f"   Index name: {settings.vector_index_name}")
        print(f"   Expected dimension: {settings.embedding_dimension}")
        
        # Try to list indexes
        indexes = await mongodb_client.trials.list_indexes().to_list(length=100)
        print(f"   Existing indexes:")
        for idx in indexes:
            print(f"     - {idx.get('name')}: {idx.get('key', 'N/A')}")
        
        # Check if vector index exists
        vector_index_exists = any(idx.get('name') == settings.vector_index_name for idx in indexes)
        print(f"   Vector index exists: {vector_index_exists}")
        
        if not vector_index_exists:
            print("\n   ⚠️  ISSUE FOUND: Vector search index does not exist!")
            print("   You need to create it in MongoDB Atlas:")
            index_def = await mongodb_client.create_vector_search_index()
            print(f"\n   Index definition:")
            import json
            print(json.dumps(index_def, indent=2))
        
        # 3. Test embedding generation
        print("\n3. Testing embedding generation...")
        test_text = "lung cancer stage IV"
        embedding = await vector_service.generate_embedding(test_text)
        print(f"   Generated embedding dimension: {len(embedding)}")
        print(f"   First 5 values: {embedding[:5]}")
        
        # 4. Try vector search without score filter
        print("\n4. Testing vector search (without score filter)...")
        
        # Manual pipeline without score filter
        pipeline = [
            {
                "$vectorSearch": {
                    "index": settings.vector_index_name,
                    "path": "embedding",
                    "queryVector": embedding,
                    "numCandidates": 100,
                    "limit": 10
                }
            },
            {
                "$addFields": {
                    "score": {"$meta": "vectorSearchScore"}
                }
            },
            {
                "$project": {
                    "_id": 1,
                    "title": 1,
                    "score": 1
                }
            }
        ]
        
        try:
            results = []
            async for doc in mongodb_client.trials.aggregate(pipeline):
                results.append(doc)
            
            print(f"   Results found: {len(results)}")
            if results:
                print("\n   Top results:")
                for i, result in enumerate(results[:3], 1):
                    print(f"     {i}. {result.get('title', 'N/A')} (score: {result.get('score', 'N/A'):.4f})")
            else:
                print("   ⚠️  No results returned from vector search")
                
        except Exception as e:
            print(f"   ❌ Vector search failed: {str(e)}")
            print("\n   This confirms the vector index is not set up.")
        
        # 5. Try fallback search
        print("\n5. Testing fallback search (simple find)...")
        fallback_results = []
        async for doc in mongodb_client.trials.find().limit(5):
            fallback_results.append(doc)
        print(f"   Fallback results: {len(fallback_results)}")
        if fallback_results:
            for i, result in enumerate(fallback_results[:3], 1):
                print(f"     {i}. {result.get('title', 'N/A')}")
        
        # 6. Summary
        print("\n" + "=" * 60)
        print("SUMMARY")
        print("=" * 60)
        
        if not vector_index_exists:
            print("❌ Vector search index is NOT created")
            print("\n📋 ACTION REQUIRED:")
            print("   1. Go to MongoDB Atlas UI")
            print("   2. Navigate to your cluster → Search")
            print("   3. Create a new Search Index")
            print("   4. Use JSON Editor and paste:")
            print("\n   {")
            print(f'     "name": "{settings.vector_index_name}",')
            print('     "type": "vectorSearch",')
            print('     "definition": {')
            print('       "fields": [')
            print('         {')
            print('           "type": "vector",')
            print('           "path": "embedding",')
            print(f'           "numDimensions": {settings.embedding_dimension},')
            print('           "similarity": "cosine"')
            print('         }')
            print('       ]')
            print('     }')
            print('   }')
            print("\n   5. Select database:", settings.mongodb_db_name)
            print("   6. Select collection: trials")
            print("   7. Create Index")
            print("\n   Wait 5-10 minutes for index to build, then re-run demo.")
        else:
            print("✅ Vector search index exists")
            if len(results) == 0:
                print("⚠️  But returning 0 results - check index status in Atlas")
            else:
                print(f"✅ Vector search working! Found {len(results)} results")
        
    finally:
        await mongodb_client.disconnect()

if __name__ == "__main__":
    asyncio.run(debug_vector_search())

