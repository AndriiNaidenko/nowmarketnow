"""
Background scheduler for automatic news updates
"""
import asyncio
import logging
from datetime import datetime, timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)

# Scheduler instance
scheduler = AsyncIOScheduler()

# Configuration
refresh_interval_minutes = 15  # Auto-fetch every 15 minutes (increased to reduce load)
MAX_AUTO_ANALYSIS_PER_RUN = 10  # Maximum news to analyze in one run (reduced from 50)
MAX_CONCURRENT_ANALYSIS = 2  # Maximum concurrent analysis tasks (reduced from 5)
last_refresh_time = None

# Semaphore to limit concurrent analysis
analysis_semaphore = asyncio.Semaphore(MAX_CONCURRENT_ANALYSIS)


async def auto_analyze_pending_news(db, generate_analysis_func):
    """
    Automatically analyze pending news that don't have analysis yet
    Runs after news collection to ensure all news are analyzed
    """
    try:
        logger.info("Auto-analysis: Starting analysis of pending news...")
        
        # Find news without analysis or with status "none"
        # Prioritize by: 1) source_reliability, 2) social_buzz, 3) recency
        pending_news = await db.news_articles.find(
            {
                "$or": [
                    {"analyzed": False},
                    {"analyzed": {"$exists": False}},
                    {"analysis_status": "none"}
                ]
            },
            {"_id": 0}
        ).sort([
            ("source_reliability", -1),  # Higher reliability first
            ("social_buzz", -1),         # Higher buzz first
            ("created_at", -1)           # Newer first
        ]).limit(MAX_AUTO_ANALYSIS_PER_RUN).to_list(length=MAX_AUTO_ANALYSIS_PER_RUN)
        
        if not pending_news:
            logger.info("Auto-analysis: No pending news found")
            return {"analyzed": 0, "skipped": 0}
        
        logger.info(f"Auto-analysis: Found {len(pending_news)} pending news to analyze")
        
        # Start analysis tasks in background with semaphore limit
        async def limited_analysis(news_id):
            async with analysis_semaphore:
                await generate_analysis_func(news_id)
        
        analysis_tasks = []
        for i, news in enumerate(pending_news):
            news_id = news.get('id')
            if news_id:
                # Create background task with semaphore limit
                task = asyncio.create_task(limited_analysis(news_id))
                analysis_tasks.append(task)
                
                # Add small delay between task creation to prevent event loop blocking
                if (i + 1) % 3 == 0:  # Every 3 tasks
                    await asyncio.sleep(0.1)  # 100ms pause
        
        # Don't wait for all to complete - let them run in background
        logger.info(f"Auto-analysis: Started background analysis for {len(analysis_tasks)} news items (max {MAX_CONCURRENT_ANALYSIS} concurrent)")
        
        return {"analyzed": len(analysis_tasks), "skipped": len(pending_news) - len(analysis_tasks)}
        
    except Exception as e:
        logger.error(f"Auto-analysis error: {e}")
        return {"analyzed": 0, "skipped": 0}


async def auto_fetch_news(fetch_news_function, fetch_twitter_function, db, generate_analysis_func):
    """
    Background task to automatically fetch news every 10-15 minutes
    Fetches from both CryptoCompare and Twitter, then analyzes all pending news
    """
    global last_refresh_time
    
    try:
        logger.info("Auto-fetch: Starting news collection...")
        
        # Fetch from CryptoCompare (without auto_analyze since we'll do batch analysis)
        news_result = await fetch_news_function(db, auto_analyze=False)
        logger.info(f"Auto-fetch: CryptoCompare returned {news_result.get('total', 0)} items, {news_result.get('new', 0)} new")
        
        # Fetch from Twitter (without auto_analyze)
        twitter_result = await fetch_twitter_function(db, auto_analyze=False)
        logger.info(f"Auto-fetch: Twitter returned {twitter_result.get('total', 0)} items, {twitter_result.get('new', 0)} new")
        
        # Calculate total
        total_items = news_result.get("total", 0) + twitter_result.get("total", 0)
        total_new = news_result.get("new", 0) + twitter_result.get("new", 0)
        
        # Now analyze ALL pending news (not just new ones) in batch
        analysis_result = await auto_analyze_pending_news(db, generate_analysis_func)
        logger.info(f"Auto-fetch: Started analysis for {analysis_result.get('analyzed', 0)} pending news items")
        
        # Update last refresh time
        last_refresh_time = datetime.now(timezone.utc)
        
        # Store in database
        await db.system_status.update_one(
            {"_id": "news_refresh"},
            {
                "$set": {
                    "last_refresh_at": last_refresh_time.isoformat(),
                    "status": "success",
                    "news_count": total_items,
                    "new_count": total_new,
                    "analysis_started": analysis_result.get('analyzed', 0),
                    "sources": {
                        "cryptocompare": news_result,
                        "twitter": twitter_result
                    }
                }
            },
            upsert=True
        )
        
        logger.info(f"Auto-fetch: Successfully collected {total_items} items ({total_new} new), analyzing {analysis_result.get('analyzed', 0)} pending")
        
    except Exception as e:
        logger.error(f"Auto-fetch error: {e}")
        
        # Store error in database
        await db.system_status.update_one(
            {"_id": "news_refresh"},
            {
                "$set": {
                    "last_refresh_at": datetime.now(timezone.utc).isoformat(),
                    "status": "error",
                    "error_message": str(e)
                }
            },
            upsert=True
        )


async def safe_auto_fetch_news(fetch_news_function, fetch_twitter_function, db, generate_analysis_func):
    """
    Wrapper that runs auto_fetch_news in a way that doesn't block the main event loop
    """
    try:
        # Run in background without blocking
        asyncio.create_task(auto_fetch_news(fetch_news_function, fetch_twitter_function, db, generate_analysis_func))
    except Exception as e:
        logger.error(f"Error starting auto-fetch task: {e}")


def start_scheduler(fetch_news_function, fetch_twitter_function, db, generate_analysis_func):
    """
    Start the background scheduler
    
    Args:
        fetch_news_function: Function to fetch news from CryptoCompare
        fetch_twitter_function: Function to fetch tweets
        db: Database instance
        generate_analysis_func: Function to generate AI analysis for a news item
    """
    global scheduler
    
    # Add job to fetch news every 15 minutes
    # Use safe wrapper to prevent blocking
    scheduler.add_job(
        safe_auto_fetch_news,
        trigger=IntervalTrigger(minutes=refresh_interval_minutes),
        args=[fetch_news_function, fetch_twitter_function, db, generate_analysis_func],
        id='auto_fetch_news',
        name='Auto fetch and analyze news',
        replace_existing=True,
        misfire_grace_time=300,  # 5 minutes grace time if server is busy
        coalesce=True  # Combine multiple missed runs into one
    )
    
    scheduler.start()
    logger.info(f"Scheduler started: Auto-fetch and analyze news every {refresh_interval_minutes} minutes (max {MAX_AUTO_ANALYSIS_PER_RUN} per run)")


def stop_scheduler():
    """
    Stop the background scheduler
    """
    global scheduler
    if scheduler.running:
        scheduler.shutdown()
        logger.info("Scheduler stopped")


def get_refresh_status():
    """
    Get current refresh status
    """
    global last_refresh_time, refresh_interval_minutes
    
    return {
        "last_refresh_at": last_refresh_time.isoformat() if last_refresh_time else None,
        "refresh_interval_minutes": refresh_interval_minutes,
        "scheduler_running": scheduler.running if scheduler else False
    }
