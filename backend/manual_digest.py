"""
Manual digest generator - force create and post digest now
"""
import asyncio
import sys
from telegram_poster_worker import post_digest
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')


async def generate_digest_now():
    """Generate and post digest immediately"""
    print("📊 Generating digest manually...")
    
    # Connect to MongoDB
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    try:
        await db.command('ping')
        print("✓ Connected to MongoDB")
    except Exception as e:
        print(f"✗ Failed to connect to MongoDB: {e}")
        sys.exit(1)
    
    # Generate digest
    success = await post_digest(db)
    
    if success:
        print("✅ Digest posted successfully to both Telegram channels!")
    else:
        print("❌ Failed to post digest. Check if there are enough news articles.")
    
    # Show what would be in the digest
    from datetime import datetime, timezone, timedelta
    
    six_hours_ago = datetime.now(timezone.utc) - timedelta(hours=6)
    cursor = db.news_articles.find({
        "is_published": True,
        "analyzed": True,
        "created_at": {"$gte": six_hours_ago.isoformat()}
    }).sort("top_score", -1).limit(10)
    
    news_list = await cursor.to_list(length=10)
    
    print(f"\n📰 Available news from last 6 hours: {len(news_list)}")
    print("\nTop articles:")
    for i, news in enumerate(news_list[:5], 1):
        print(f"  {i}. [{news.get('top_score', 0)}] {news.get('title_en', 'No title')[:70]}")
    
    client.close()


if __name__ == "__main__":
    asyncio.run(generate_digest_now())
