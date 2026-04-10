"""
Setup script to create text search index for hybrid search fallback
This creates a basic MongoDB text index when Atlas Search is not available
"""
import asyncio
from app.db.mongo_client import mongodb_client
import structlog

logger = structlog.get_logger()


async def setup_text_index():
    """Create text search index on trials collection"""
    print("\n" + "="*80)
    print("SETTING UP TEXT SEARCH INDEX")
    print("="*80)
    
    try:
        await mongodb_client.connect()
        print("\n✅ Connected to MongoDB")
        
        # Create text search index
        print("\n📝 Creating text search index on trials collection...")
        await mongodb_client.create_text_search_index()
        
        # Verify it was created
        print("\n🔍 Verifying indexes...")
        status = await mongodb_client.verify_search_indexes()
        
        print(f"\nIndex Status:")
        print(f"  Vector Search: {'✅' if status['vector_search'] else '❌'}")
        print(f"  Text Search: {'✅' if status['text_search'] else '❌'}")
        print(f"  Hybrid Search (Atlas): {'✅' if status['hybrid_search'] else '❌'}")
        
        if status['text_search']:
            print("\n✅ Text search index created successfully!")
            print("\nYou can now use hybrid search with text fallback.")
            print("For full Atlas Search hybrid search, see HYBRID_SEARCH_SETUP.md")
        else:
            print("\n⚠️  Text search index creation may have failed.")
            print("Check MongoDB logs for details.")
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        await mongodb_client.disconnect()
        print("\n✅ Disconnected from MongoDB")


if __name__ == "__main__":
    asyncio.run(setup_text_index())

