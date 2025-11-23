"""
Force re-analyze news with placeholder translations
"""
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient

MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')

async def force_reanalyze():
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    # Find news with placeholder translations
    placeholders = ["Заголовок", "ЗАГОЛОВОК", "Заголовок на русском", "Содержимое", "СОДЕРЖИМОЕ"]
    
    news_to_fix = await db.news_articles.find({
        "$or": [
            {"title_ru": {"$in": placeholders}},
            {"content_ru": {"$in": placeholders}}
        ]
    }).to_list(length=1000)
    
    print(f"Found {len(news_to_fix)} news items with placeholder translations")
    
    # Clear their translations and mark for re-analysis
    fixed = 0
    for news in news_to_fix:
        await db.news_articles.update_one(
            {"id": news['id']},
            {
                "$set": {
                    "title_ru": "",
                    "content_ru": "",
                    "analyzed": False,
                    "is_published": False
                }
            }
        )
        fixed += 1
        print(f"  ✓ Cleared: {news.get('title_en', 'N/A')[:60]}")
    
    print(f"\n✅ Marked {fixed} news for re-analysis with proper translation")

if __name__ == "__main__":
    asyncio.run(force_reanalyze())
