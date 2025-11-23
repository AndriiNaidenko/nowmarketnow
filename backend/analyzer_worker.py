"""
Analyzer Worker - специализированный процесс только для анализа pending новостей
Работает быстрее и чаще чем main worker
"""
import asyncio
import logging
import sys
import os
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import
from server import generate_analysis_background

# Configuration
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')

# Analyzer settings - FASTER than collector
ANALYSIS_INTERVAL_SECONDS = 300  # 5 minutes (3x faster!)
MAX_ANALYSIS_PER_CYCLE = 20  # More at once
MAX_CONCURRENT_ANALYSIS = 5  # Maximum parallelism


async def analyze_pending_news_smart(db):
    """
    Smart analysis: prioritize by source reliability and freshness
    """
    try:
        logger.info("🔍 Checking for pending news (smart sort)...")
        
        # Find unanalyzed news, sorted by priority
        pending = await db.news_articles.find(
            {
                "$or": [
                    {"analyzed": False},
                    {"analyzed": {"$exists": False}}
                ]
            }
        ).sort([
            ("source_reliability", -1),  # Best sources first
            ("created_at", -1)           # Then newest
        ]).limit(MAX_ANALYSIS_PER_CYCLE).to_list(length=MAX_ANALYSIS_PER_CYCLE)
        
        if not pending:
            logger.info("✓ No pending news - all analyzed!")
            return 0
        
        logger.info(f"📊 Found {len(pending)} pending news (prioritized by quality)")
        
        # Show priority info
        for i, news in enumerate(pending[:3]):
            logger.info(f"  #{i+1} Priority: {news.get('source_reliability', 0):.1f} - {news.get('source', 'N/A')}")
        
        # Analyze with concurrency limit
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_ANALYSIS)
        
        async def limited_analysis(news_id, index):
            async with semaphore:
                try:
                    await generate_analysis_background(news_id)
                    logger.info(f"✓ [{index+1}/{len(pending)}] Analyzed: {news_id[:8]}...")
                except Exception as e:
                    logger.error(f"✗ [{index+1}/{len(pending)}] Failed {news_id[:8]}: {e}")
        
        # Create tasks with index for progress tracking
        tasks = [
            asyncio.create_task(limited_analysis(n['id'], i)) 
            for i, n in enumerate(pending)
        ]
        
        # Wait for completion
        await asyncio.gather(*tasks, return_exceptions=True)
        
        logger.info(f"✅ Analysis cycle complete: {len(tasks)} items processed")
        return len(tasks)
        
    except Exception as e:
        logger.error(f"Error in analysis: {e}")
        return 0


async def analyzer_cycle(db):
    """One cycle: analyze pending news"""
    try:
        logger.info("=" * 60)
        logger.info("⚡ ANALYZER WORKER - Fast cycle starting...")
        
        analyzed_count = await analyze_pending_news_smart(db)
        
        # Update status
        await db.system_status.update_one(
            {"_id": "analyzer_worker"},
            {
                "$set": {
                    "last_run": datetime.now(timezone.utc).isoformat(),
                    "status": "success",
                    "analyzed": analyzed_count
                }
            },
            upsert=True
        )
        
        logger.info(f"⚡ Analyzer cycle complete: {analyzed_count} analyzed")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"Analyzer cycle error: {e}")
        
        await db.system_status.update_one(
            {"_id": "analyzer_worker"},
            {
                "$set": {
                    "last_run": datetime.now(timezone.utc).isoformat(),
                    "status": "error",
                    "error": str(e)
                }
            },
            upsert=True
        )


async def main():
    """Main analyzer loop"""
    logger.info("⚡ ANALYZER WORKER starting...")
    logger.info(f"   Speed: Every {ANALYSIS_INTERVAL_SECONDS}s ({ANALYSIS_INTERVAL_SECONDS//60} minutes)")
    logger.info(f"   Capacity: {MAX_ANALYSIS_PER_CYCLE} news per cycle")
    logger.info(f"   Parallel: {MAX_CONCURRENT_ANALYSIS} simultaneous")
    logger.info(f"   Focus: ONLY analyzing pending news (no collection)")
    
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
            await analyzer_cycle(db)
            
            # Wait for next cycle
            logger.info(f"💤 Sleeping for {ANALYSIS_INTERVAL_SECONDS}s...")
            await asyncio.sleep(ANALYSIS_INTERVAL_SECONDS)
            
        except KeyboardInterrupt:
            logger.info("Analyzer stopped by user")
            break
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            await asyncio.sleep(60)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Analyzer shutdown")
