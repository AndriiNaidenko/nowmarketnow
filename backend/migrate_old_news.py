"""
Migrate old news with 'title' field to new structure with 'title_en'
"""
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient

MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')

async def migrate():
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    # Find news with old structure
    old_news = await db.news_articles.find({
        "title": {"$exists": True},
        "title_en": {"$exists": False}
    }).to_list(length=1000)
    
    print(f"Found {len(old_news)} news items to migrate")
    
    migrated = 0
    for news in old_news:
        try:
            # Migrate fields
            update = {
                "$set": {
                    "title_en": news.get('title', ''),
                    "content_en": news.get('content', ''),
                    "tags_en": news.get('coins', [])
                },
                "$unset": {
                    "title": "",
                    "content": "",
                    "coins": ""
                }
            }
            
            await db.news_articles.update_one(
                {"id": news['id']},
                update
            )
            migrated += 1
            print(f"  ✓ Migrated: {news.get('title', 'N/A')[:60]}")
            
        except Exception as e:
            print(f"  ✗ Failed to migrate {news.get('id')}: {e}")
    
    print(f"\n✅ Migration complete: {migrated}/{len(old_news)} migrated")
    
    # Now trigger re-translation for all news with placeholder translations
    placeholder_news = await db.news_articles.find({
        "$or": [
            {"title_ru": "Заголовок"},
            {"title_ru": "Заголовок на русском"},
            {"title_ru": {"$exists": False}},
            {"title_ru": ""}
        ]
    }).to_list(length=1000)
    
    print(f"\nFound {len(placeholder_news)} news items needing re-translation")
    print("These will be re-translated automatically by the analyzer_worker")
    
    # Mark them for re-analysis
    for news in placeholder_news:
        await db.news_articles.update_one(
            {"id": news['id']},
            {"$set": {"analyzed": False, "is_published": False}}
        )
    
    print(f"✅ Marked {len(placeholder_news)} news for re-analysis")

if __name__ == "__main__":
    asyncio.run(migrate())
