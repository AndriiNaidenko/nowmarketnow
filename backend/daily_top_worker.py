"""
Daily Top Worker - выбирает топ-6 новостей каждые 6 часов
Обновляет список самых важных новостей дня
"""
import asyncio
import logging
import sys
import os
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')

# Worker settings
UPDATE_INTERVAL_HOURS = 6  # Update every 6 hours
TOP_NEWS_COUNT = 6  # Top-6 news per day


async def update_daily_top_news(db):
    """
    Select and mark top-6 news of the current day
    Updates every 6 hours to keep fresh selection
    """
    try:
        logger.info("🔥 Updating daily top news")
        
        # Get news from last 24 hours (more reliable than "today")
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=24)
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        
        # Find all published and analyzed news from last 24h
        recent_news = await db.news_articles.find({
            "is_published": True,
            "analyzed": True,
            "created_at": {
                "$gte": cutoff_time.isoformat()
            }
        }).to_list(length=1000)
        
        # If not enough news in 24h, get all time top news
        if len(recent_news) < TOP_NEWS_COUNT:
            logger.info(f"Only {len(recent_news)} news in last 24h, getting all-time top")
            recent_news = await db.news_articles.find({
                "is_published": True,
                "analyzed": True
            }).sort("top_score", -1).limit(TOP_NEWS_COUNT * 2).to_list(length=TOP_NEWS_COUNT * 2)
        
        if not recent_news:
            logger.info("No news found")
            return 0
        
        logger.info(f"Found {len(recent_news)} news items")
        
        # Sort by top_score (descending)
        recent_news.sort(key=lambda x: x.get('top_score', 0), reverse=True)
        
        # Get top-6
        top_6_ids = [news['id'] for news in recent_news[:TOP_NEWS_COUNT]]
        
        logger.info(f"Selected top-{TOP_NEWS_COUNT} news:")
        for i, news in enumerate(recent_news[:TOP_NEWS_COUNT], 1):
            logger.info(f"  {i}. {news.get('title_en', news.get('title_ru', 'NO TITLE'))[:60]}... (score: {news.get('top_score', 0)})")
        
        # Clear old daily_top flags for today
        await db.news_articles.update_many(
            {"daily_top_date": today_str},
            {"$set": {"is_daily_top": False}}
        )
        
        # Set new top-6
        result = await db.news_articles.update_many(
            {"id": {"$in": top_6_ids}},
            {"$set": {
                "is_daily_top": True,
                "daily_top_date": today_str
            }}
        )
        
        logger.info(f"✅ Updated {result.modified_count} news as daily top")
        
        # Update status in DB
        await db.system_status.update_one(
            {"_id": "daily_top_worker"},
            {"$set": {
                "last_run": datetime.now(timezone.utc).isoformat(),
                "status": "success",
                "top_news_count": len(top_6_ids),
                "date": today_str
            }},
            upsert=True
        )
        
        return len(top_6_ids)
        
    except Exception as e:
        logger.error(f"Error updating daily top: {e}")
        
        await db.system_status.update_one(
            {"_id": "daily_top_worker"},
            {"$set": {
                "last_run": datetime.now(timezone.utc).isoformat(),
                "status": "error",
                "error": str(e)
            }},
            upsert=True
        )
        
        return 0


async def main():
    """Main loop"""
    logger.info("⭐ DAILY TOP WORKER starting...")
    logger.info(f"   Update interval: {UPDATE_INTERVAL_HOURS} hours")
    logger.info(f"   Top news count: {TOP_NEWS_COUNT}")
    
    # Connect to MongoDB
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    try:
        await db.command('ping')
        logger.info("✓ Connected to MongoDB")
    except Exception as e:
        logger.error(f"✗ Failed to connect to MongoDB: {e}")
        sys.exit(1)
    
    # Main loop
    while True:
        try:
            await update_daily_top_news(db)
            
            # Wait for next update
            sleep_seconds = UPDATE_INTERVAL_HOURS * 3600
            logger.info(f"💤 Sleeping for {UPDATE_INTERVAL_HOURS} hours...")
            await asyncio.sleep(sleep_seconds)
            
        except KeyboardInterrupt:
            logger.info("Worker stopped by user")
            break
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            await asyncio.sleep(300)  # 5 minutes on error


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Worker shutdown")
