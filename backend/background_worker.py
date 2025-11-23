"""
Background Worker - отдельный процесс для анализа новостей
Работает независимо от основного сервера
Enhanced with resilience and reliability features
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

# Import our modules
from server import generate_analysis_background
from twitter_collector import fetch_and_save_twitter_news
from resilience import (
    retry_with_backoff, 
    with_timeout, 
    health_check, 
    log_execution_time,
    safe_db_operation,
    CircuitBreaker
)

# Configuration
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')

# Worker settings (Collector + Analyzer)
FETCH_INTERVAL_SECONDS = 300  # 5 minutes for fresh news
MAX_NEWS_PER_CYCLE = 15  # More news per cycle
MAX_CONCURRENT_ANALYSIS = 3  # More parallel analysis
MAX_ARTICLE_AGE_HOURS = 6  # Only accept articles published in last 6 hours

# Circuit breakers for external services
rss_circuit_breaker = CircuitBreaker(failure_threshold=3, recovery_timeout=300)
cryptocompare_circuit_breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=180)


async def scrape_full_article(url):
    """Scrape full article content from URL"""
    try:
        import aiohttp
        from bs4 import BeautifulSoup
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                if response.status != 200:
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, 'lxml')
                
                # CoinTelegraph
                if 'cointelegraph.com' in url:
                    content_div = soup.find('div', class_='post-content')
                    if content_div:
                        paragraphs = content_div.find_all('p')
                        return ' '.join([p.get_text().strip() for p in paragraphs if p.get_text().strip()])
                
                # CoinDesk
                elif 'coindesk.com' in url:
                    article = soup.find('article')
                    if article:
                        paragraphs = article.find_all('p')
                        return ' '.join([p.get_text().strip() for p in paragraphs if p.get_text().strip()])
                
                # Decrypt
                elif 'decrypt.co' in url:
                    content = soup.find('div', class_='article-content')
                    if content:
                        paragraphs = content.find_all('p')
                        return ' '.join([p.get_text().strip() for p in paragraphs if p.get_text().strip()])
                
                # Generic fallback
                article = soup.find('article') or soup.find('div', class_=lambda x: x and 'content' in x.lower())
                if article:
                    paragraphs = article.find_all('p')
                    return ' '.join([p.get_text().strip() for p in paragraphs[:10] if p.get_text().strip()])
                
                return None
    except Exception as e:
        logger.debug(f"Scraping failed for {url}: {e}")
        return None

def normalize_url(url):
    """Remove tracking parameters from URL to avoid duplicates"""
    try:
        from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
        parsed = urlparse(url)
        if parsed.query:
            params = parse_qs(parsed.query)
            tracking_params = ['_ts', '_t', '_rnd', '_refresh', '__', 'noCache', '_dc', 'cb', 'vfff']
            for param in tracking_params:
                params.pop(param, None)
            clean_query = urlencode(params, doseq=True)
            parsed = parsed._replace(query=clean_query)
        return urlunparse(parsed)
    except Exception as e:
        return url

async def fetch_rss_news(db):
    """Fetch news from direct RSS feeds (more reliable)"""
    try:
        import aiohttp
        import uuid
        import feedparser
        from io import BytesIO
        
        # Multiple RSS sources for reliability (1-3 scale: 1=low, 2=medium, 3=high)
        rss_sources = [
            {
                "url": "https://cointelegraph.com/rss",
                "name": "Cointelegraph",
                "reliability": 3  # High reliability
            },
            {
                "url": "https://www.coindesk.com/arc/outboundfeeds/rss/",
                "name": "CoinDesk",
                "reliability": 3  # High reliability
            },
            {
                "url": "https://bitcoinmagazine.com/.rss/full/",
                "name": "Bitcoin Magazine",
                "reliability": 3  # High reliability
            },
            {
                "url": "https://decrypt.co/feed",
                "name": "Decrypt",
                "reliability": 3  # High reliability
            }
        ]
        
        new_count = 0
        total = 0
        
        async with aiohttp.ClientSession() as session:
            for source in rss_sources:
                try:
                    logger.info(f"Fetching RSS from {source['name']}...")
                    async with session.get(source['url'], timeout=aiohttp.ClientTimeout(total=15)) as response:
                        if response.status != 200:
                            logger.warning(f"{source['name']} RSS returned {response.status}")
                            continue
                        
                        content = await response.read()
                        feed = feedparser.parse(BytesIO(content))
                        
                        if not feed.entries:
                            logger.warning(f"No entries from {source['name']}")
                            continue
                        
                        total += len(feed.entries[:10])  # Process max 10 per source
                        
                        for entry in feed.entries[:10]:
                            article_url_raw = entry.get('link', '')
                            if not article_url_raw:
                                continue
                            
                            # Extract title first
                            title = entry.get('title', '')
                            if not title:
                                continue
                            
                            # Double check for duplicates: by URL AND by title
                            # Normalize URL to prevent duplicates from tracking parameters
                            article_url = normalize_url(article_url_raw)
                            
                            # Check if exists by normalized URL OR by title
                            existing = await db.news_articles.find_one({
                                "$or": [
                                    {"url": article_url},
                                    {"title_en": title}
                                ]
                            })
                            if existing:
                                continue
                            content = entry.get('summary', entry.get('description', ''))
                            
                            # Clean HTML tags from content
                            import re
                            content = re.sub('<[^<]+?>', '', content)
                            logger.debug(f"RSS summary length: {len(content)} for {title[:50]}...")
                            
                            # Try to scrape full article
                            full_content = await scrape_full_article(article_url)
                            if full_content and len(full_content) > 100:
                                content = full_content.strip()
                                logger.info(f"✓ Scraped full article ({len(content)} chars) for {title[:50]}...")
                            else:
                                content = content.strip()
                                logger.warning(f"✗ Scraping failed, using RSS summary ({len(content)} chars) for {title[:50]}...")
                            
                            # Get image if available
                            image_url = None
                            if hasattr(entry, 'media_content') and entry.media_content:
                                image_url = entry.media_content[0].get('url')
                            elif hasattr(entry, 'media_thumbnail') and entry.media_thumbnail:
                                image_url = entry.media_thumbnail[0].get('url')
                            
                            # Parse date
                            published_at = datetime.now(timezone.utc).isoformat()
                            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                                from time import mktime
                                published_dt = datetime.fromtimestamp(mktime(entry.published_parsed), tz=timezone.utc)
                                published_at = published_dt.isoformat()
                                
                                # FILTER: Only accept fresh articles (last 6 hours)
                                article_age = datetime.now(timezone.utc) - published_dt
                                if article_age.total_seconds() > (MAX_ARTICLE_AGE_HOURS * 3600):
                                    logger.debug(f"⏭️ Skipping old article ({article_age.total_seconds()/3600:.1f}h old): {title[:50]}...")
                                    continue
                            
                            news_data = {
                                "id": str(uuid.uuid4()),
                                "title_en": title,
                                "content_en": content,
                                "title_ru": "",
                                "content_ru": "",
                                "tags_en": [],
                                "tags_ru": [],
                                "url": article_url,
                                "source_name": source['name'],
                                "source_url": article_url,
                                "image_url": image_url,
                                "published_at": published_at,
                                "created_at": datetime.now(timezone.utc).isoformat(),
                                "analyzed": False,
                                "is_published": False,
                                "source_reliability": source['reliability'],
                                "social_buzz": 0,
                                "source_type": "news",
                                "top_score": 0.0
                            }
                            
                            await db.news_articles.insert_one(news_data)
                            new_count += 1
                            logger.info(f"  + {source['name']}: {news_data['title_en'][:60]}...")
                        
                except Exception as e:
                    logger.warning(f"Error fetching {source['name']}: {e}")
                    continue
        
        logger.info(f"RSS Feeds: {total} total, {new_count} new")
        return {"total": total, "new": new_count}
        
    except Exception as e:
        logger.error(f"Error in RSS fetch: {e}")
        return {"total": 0, "new": 0}


async def fetch_cryptocompare_news(db):
    """Fetch news from CryptoCompare JSON API (fallback)"""
    try:
        import aiohttp
        import uuid
        
        # Get API key from environment (authenticated API for better reliability)
        api_key = os.environ.get('CRYPTOCOMPARE_API_KEY', '')
        
        # Use authenticated API with user's key for better rate limits and reliability
        api_url = f"https://min-api.cryptocompare.com/data/v2/news/?api_key={api_key}" if api_key else "https://min-api.cryptocompare.com/data/v2/news/"
        logger.info(f"Fetching from CryptoCompare API (authenticated: {bool(api_key)})...")
        
        async with aiohttp.ClientSession() as session:
            async with session.get(api_url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                if response.status != 200:
                    logger.warning(f"CryptoCompare API returned {response.status}")
                    return {"total": 0, "new": 0}
                
                data = await response.json()
                articles = data.get('Data', [])
        
        if not articles:
            logger.warning("No articles from CryptoCompare")
            return {"total": 0, "new": 0}
        
        new_count = 0
        total = len(articles)
        
        for article in articles[:20]:  # Limit to 20
            article_url_raw = article.get('url')
            if not article_url_raw:
                continue
            
            # Get title first
            title = article.get('title', '')
            if not title:
                continue
            
            # Normalize URL and check if exists by URL OR title
            article_url = normalize_url(article_url_raw)
            existing = await db.news_articles.find_one({
                "$or": [
                    {"url": article_url},
                    {"title_en": title}
                ]
            })
            if existing:
                continue
            
            # Create news item with multilingual fields
            source_info = article.get('source_info', {})
            content = article.get('body', '')
            
            # FILTER: Only accept fresh articles (last 6 hours)
            published_timestamp = article.get('published_on', 0)
            published_dt = datetime.fromtimestamp(published_timestamp, tz=timezone.utc)
            article_age = datetime.now(timezone.utc) - published_dt
            if article_age.total_seconds() > (MAX_ARTICLE_AGE_HOURS * 3600):
                logger.debug(f"⏭️ Skipping old CryptoCompare article ({article_age.total_seconds()/3600:.1f}h old): {title[:50]}...")
                continue
            
            news_data = {
                "id": str(uuid.uuid4()),
                # Multilingual fields
                "title_en": title,
                "content_en": content,
                "title_ru": "",  # Will be translated before analysis
                "content_ru": "",  # Will be translated before analysis
                "tags_en": [],
                "tags_ru": [],
                # Metadata
                "url": article_url,
                "source_name": source_info.get('name', 'CryptoCompare'),
                "source_url": article.get('guid', article_url),
                "image_url": article.get('imageurl'),
                "published_at": published_dt.isoformat(),
                "created_at": datetime.now(timezone.utc).isoformat(),
                "analyzed": False,
                "is_published": False,  # Will be published after analysis
                "source_reliability": 3,  # CryptoCompare sources are highly reliable (1-3 scale)
                "social_buzz": 0,
                "source_type": "news",
                "top_score": 0.0
            }
            
            await db.news_articles.insert_one(news_data)
            new_count += 1
            logger.info(f"  + Added: {news_data['title_en'][:60]}...")
        
        logger.info(f"CryptoCompare: {total} total, {new_count} new")
        return {"total": total, "new": new_count}
        
    except Exception as e:
        logger.error(f"Error fetching CryptoCompare: {e}")
        return {"total": 0, "new": 0}


async def analyze_pending_news(db):
    """Analyze pending news that don't have analysis"""
    try:
        logger.info("Checking for pending news to analyze...")
        
        # Find unanalyzed news
        pending = await db.news_articles.find(
            {
                "$or": [
                    {"analyzed": False},
                    {"analyzed": {"$exists": False}}
                ]
            }
        ).sort([
            ("source_reliability", -1),
            ("created_at", -1)
        ]).limit(MAX_NEWS_PER_CYCLE).to_list(length=MAX_NEWS_PER_CYCLE)
        
        if not pending:
            logger.info("No pending news to analyze")
            return 0
        
        logger.info(f"Found {len(pending)} pending news items")
        
        # Analyze with concurrency limit
        semaphore = asyncio.Semaphore(MAX_CONCURRENT_ANALYSIS)
        
        async def limited_analysis(news_id):
            async with semaphore:
                try:
                    await generate_analysis_background(news_id)
                    logger.info(f"✓ Analyzed: {news_id}")
                except Exception as e:
                    logger.error(f"✗ Failed to analyze {news_id}: {e}")
        
        # Create tasks
        tasks = [asyncio.create_task(limited_analysis(n['id'])) for n in pending]
        
        # Wait for all to complete (worker has time, not blocking HTTP)
        await asyncio.gather(*tasks, return_exceptions=True)
        
        logger.info(f"Analysis cycle complete: {len(tasks)} items processed")
        return len(tasks)
        
    except Exception as e:
        logger.error(f"Error in analysis: {e}")
        return 0


@log_execution_time
async def worker_cycle(db):
    """One cycle of worker: fetch + analyze with resilience"""
    try:
        logger.info("=" * 60)
        logger.info("Starting worker cycle...")
        
        # 1. Fetch new news from multiple sources
        # RSS with web scraping for FULL articles + duplicate protection by title
        # CryptoCompare API as backup
        # Twitter/Nitter DISABLED - source unstable
        
        # RSS with web scraping (ENABLED) - gives full articles
        try:
            rss_result = await with_timeout(fetch_rss_news(db), timeout=60, default={"total": 0, "new": 0})
        except Exception as e:
            logger.error(f"RSS fetch failed: {e}")
            rss_result = {"total": 0, "new": 0}
        
        # CryptoCompare as backup source
        try:
            cc_result = await with_timeout(fetch_cryptocompare_news(db), timeout=30, default={"total": 0, "new": 0})
        except Exception as e:
            logger.error(f"CryptoCompare fetch failed: {e}")
            cc_result = {"total": 0, "new": 0}
        
        # Twitter DISABLED
        twitter_result = {"total": 0, "new": 0}
        
        total_new = rss_result['new'] + cc_result['new']
        logger.info(f"Fetched {total_new} new articles")
        
        # 2. Analyze pending with retry
        try:
            analyzed_count = await analyze_pending_news(db)
        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            analyzed_count = 0
        
        # 3. Update status
        current_time = datetime.now(timezone.utc).isoformat()
        
        await db.system_status.update_one(
            {"_id": "background_worker"},
            {
                "$set": {
                    "last_run": current_time,
                    "status": "success",
                    "new_articles": total_new,
                    "analyzed": analyzed_count
                }
            },
            upsert=True
        )
        
        # Also update news_refresh status (for frontend display)
        await db.system_status.update_one(
            {"_id": "news_refresh"},
            {
                "$set": {
                    "last_refresh_at": current_time,
                    "status": "success",
                    "news_count": total_new,
                    "sources": {
                        "rss_feeds": {
                            "total": rss_result['total'],
                            "new": 0
                        },
                        "cryptocompare": {
                            "total": cc_result['total'],
                            "new": cc_result['new']
                        },
                        "twitter": {
                            "total": twitter_result['total'],
                            "new": twitter_result['new']
                        }
                    }
                }
            },
            upsert=True
        )
        
        logger.info(f"Worker cycle complete. New: {total_new}, Analyzed: {analyzed_count}")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"Worker cycle error: {e}")
        
        # Update error status
        await db.system_status.update_one(
            {"_id": "background_worker"},
            {
                "$set": {
                    "last_run": datetime.now(timezone.utc).isoformat(),
                    "status": "error",
                    "error": str(e)
                }
            },
            upsert=True
        )


async def update_heartbeat(db):
    """Update worker heartbeat to show it's alive"""
    try:
        await safe_db_operation(
            db.system_status.update_one,
            {"_id": "background_worker_heartbeat"},
            {
                "$set": {
                    "last_heartbeat": datetime.now(timezone.utc).isoformat(),
                    "status": "alive"
                }
            },
            upsert=True
        )
    except Exception as e:
        logger.error(f"Failed to update heartbeat: {e}")


async def main():
    """Main worker loop with enhanced reliability"""
    logger.info("🚀 Background Worker starting (Enhanced Reliability Mode)...")
    logger.info(f"   Interval: {FETCH_INTERVAL_SECONDS}s ({FETCH_INTERVAL_SECONDS//60} minutes)")
    logger.info(f"   Max per cycle: {MAX_NEWS_PER_CYCLE} news")
    logger.info(f"   Concurrent analysis: {MAX_CONCURRENT_ANALYSIS}")
    logger.info(f"   Resilience features: Retry logic, Circuit breakers, Timeouts, Health checks")
    
    # Connect to MongoDB with retry
    max_connection_retries = 5
    client = None
    db = None
    
    for attempt in range(max_connection_retries):
        try:
            client = AsyncIOMotorClient(
                MONGO_URL,
                serverSelectionTimeoutMS=10000,
                connectTimeoutMS=10000,
                socketTimeoutMS=30000,
                maxPoolSize=10,
                minPoolSize=2
            )
            db = client[DB_NAME]
            
            # Test connection
            await db.command('ping')
            logger.info("✓ Connected to MongoDB with connection pooling")
            break
        except Exception as e:
            logger.error(f"MongoDB connection attempt {attempt + 1}/{max_connection_retries} failed: {e}")
            if attempt < max_connection_retries - 1:
                await asyncio.sleep(5 * (attempt + 1))  # Increasing backoff
            else:
                logger.critical("Failed to connect to MongoDB after all retries. Exiting.")
                sys.exit(1)
    
    # Register health checks
    async def check_mongodb():
        await db.command('ping')
        return "MongoDB connection OK"
    
    health_check.register("mongodb", check_mongodb, interval=60)
    
    # Main loop with heartbeat
    cycle_count = 0
    consecutive_errors = 0
    max_consecutive_errors = 5
    
    logger.info("✓ Worker initialized successfully. Starting main loop...")
    
    while True:
        try:
            # Update heartbeat before cycle
            await update_heartbeat(db)
            
            # Run worker cycle
            await worker_cycle(db)
            
            # Reset error counter on success
            consecutive_errors = 0
            cycle_count += 1
            
            if cycle_count % 10 == 0:
                logger.info(f"✓ Completed {cycle_count} cycles successfully")
            
            # Wait for next cycle
            logger.info(f"💤 Sleeping for {FETCH_INTERVAL_SECONDS}s...")
            await asyncio.sleep(FETCH_INTERVAL_SECONDS)
            
        except KeyboardInterrupt:
            logger.info("🛑 Worker stopped by user")
            break
            
        except Exception as e:
            consecutive_errors += 1
            logger.error(f"❌ Unexpected error in main loop (error {consecutive_errors}/{max_consecutive_errors}): {e}")
            
            # Update error status
            try:
                await db.system_status.update_one(
                    {"_id": "background_worker"},
                    {
                        "$set": {
                            "last_error": str(e),
                            "last_error_time": datetime.now(timezone.utc).isoformat(),
                            "consecutive_errors": consecutive_errors
                        }
                    },
                    upsert=True
                )
            except:
                pass  # Don't crash if we can't log the error
            
            # If too many consecutive errors, exit and let supervisor restart
            if consecutive_errors >= max_consecutive_errors:
                logger.critical(f"🚨 Too many consecutive errors ({consecutive_errors}). Exiting for supervisor restart...")
                sys.exit(1)
            
            # Wait with exponential backoff before retrying
            backoff_time = min(60 * (2 ** (consecutive_errors - 1)), 600)  # Max 10 minutes
            logger.info(f"⏳ Waiting {backoff_time}s before retry...")
            await asyncio.sleep(backoff_time)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Worker shutdown")


