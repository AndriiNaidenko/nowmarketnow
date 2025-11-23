from fastapi import FastAPI, APIRouter, HTTPException, Depends, Header, Query, BackgroundTasks
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import random
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone, timedelta
from openai import AsyncOpenAI
import aiohttp
import asyncio
import json
from models import NewsArticle, NewsAnalysis, FreeContent, PremiumContent, MarketImpact, CryptoPrice, User, UserLogin, UserRegister, EmailVerification, ResendVerificationCode, PasswordResetRequest, PasswordResetWithCode
from translation import detect_language, translate_news_article
from ai_analysis import generate_multilingual_analysis
from scheduler import start_scheduler, stop_scheduler, get_refresh_status
from twitter_collector import fetch_and_save_twitter_news
from ranking import update_news_top_score

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# ========================= MODELS =========================
# Models imported from models.py

class NewsArticleCreate(BaseModel):
    title: str
    content: str
    source_name: str
    source_url: str
    coins: List[str] = Field(default_factory=list)
    image_url: Optional[str] = None


# ========================= HELPER FUNCTIONS =========================

async def fetch_crypto_news_from_cryptocompare(limit: int = 10) -> List[Dict]:
    """Fetch news from CryptoCompare API and translate to both languages"""
    url = "https://min-api.cryptocompare.com/data/v2/news/?lang=EN"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    news_list = []
                    for item in data.get('Data', [])[:limit]:
                        title = item.get('title', '')
                        content = item.get('body', '')
                        coins = item.get('categories', '').split('|') if item.get('categories') else []
                        
                        # Detect language and translate
                        detected_lang = await detect_language(title)
                        translated = await translate_news_article({
                            'title': title,
                            'content': content,
                            'coins': coins
                        }, detected_lang)
                        
                        news_list.append({
                            'title_en': translated['title_en'],
                            'title_ru': translated['title_ru'],
                            'content_en': translated['content_en'],
                            'content_ru': translated['content_ru'],
                            'tags_en': translated['tags_en'],
                            'tags_ru': translated['tags_ru'],
                            'source_name': item.get('source', 'CryptoCompare'),
                            'source_url': item.get('url', ''),
                            'image_url': item.get('imageurl', ''),
                            'published_at': datetime.fromtimestamp(item.get('published_on', 0), tz=timezone.utc)
                        })
                    return news_list
    except Exception as e:
        logger.error(f"Error fetching news: {e}")
        return []

async def fetch_crypto_prices(coins: List[str] = None) -> List[CryptoPrice]:
    """Fetch crypto prices from CoinGecko"""
    if not coins:
        coins = ['bitcoin', 'ethereum', 'solana', 'cardano', 'ripple']
    coins_param = ','.join(coins)
    url = f"https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids={coins_param}&order=market_cap_desc&sparkline=false"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return [CryptoPrice(
                        symbol=coin.get('symbol', '').upper(),
                        name=coin.get('name', ''),
                        current_price=coin.get('current_price', 0),
                        price_change_24h=coin.get('price_change_24h', 0),
                        price_change_percentage_24h=coin.get('price_change_percentage_24h', 0),
                        market_cap=coin.get('market_cap', 0),
                        volume_24h=coin.get('total_volume', 0)
                    ) for coin in data]
    except Exception as e:
        logger.error(f"Error fetching prices: {e}")
        return []

# AI analysis function moved to ai_analysis.py


# ========================= API ENDPOINTS =========================

@api_router.get("/")
async def root():
    return {"message": "Рынок Сейчас - Crypto News AI Analyzer API"}

async def collect_and_save_news(database, limit: int = 10, auto_analyze: bool = True) -> dict:
    """
    Reusable function to collect and save news
    Used by both manual endpoint and auto-scheduler
    
    Args:
        database: MongoDB database instance
        limit: Number of news to fetch
        auto_analyze: If True, automatically generate analysis for new news in background
    """
    news_items = await fetch_crypto_news_from_cryptocompare(limit)
    saved_count = 0
    new_news_ids = []
    
    for item in news_items:
        existing = await database.news_articles.find_one({"source_url": item['source_url']})
        if not existing:
            news = NewsArticle(**item)
            doc = news.model_dump()
            doc['published_at'] = doc['published_at'].isoformat()
            doc['created_at'] = doc['created_at'].isoformat()
            # Save as unpublished - will be published after analysis
            doc['is_published'] = False
            await database.news_articles.insert_one(doc)
            saved_count += 1
            new_news_ids.append(news.id)
    
    # Auto-generate analysis for new news in background
    if auto_analyze and new_news_ids:
        import asyncio
        for news_id in new_news_ids:
            asyncio.create_task(generate_analysis_background(news_id))
        logger.info(f"Started background analysis for {len(new_news_ids)} new articles")
    
    return {"message": f"Собрано: {len(news_items)}, новых: {saved_count}", "total": len(news_items), "new": saved_count}


@api_router.post("/news/fetch")
async def fetch_news(limit: int = 10):
    """Manual endpoint to fetch news with auto-analysis"""
    try:
        result = await collect_and_save_news(db, limit, auto_analyze=False)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/news/analyze-pending")
async def analyze_pending_news_endpoint(max_count: int = 50):
    """Manual endpoint to trigger analysis of pending news (for testing)"""
    try:
        from scheduler import auto_analyze_pending_news
        result = await auto_analyze_pending_news(db, generate_analysis_background)
        return {
            "message": f"Started analysis for {result.get('analyzed', 0)} pending news",
            "analyzed": result.get('analyzed', 0),
            "skipped": result.get('skipped', 0)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/news/translate-untranslated")
async def translate_untranslated_news_endpoint(max_count: int = 50):
    """Translate news that don't have Russian translation"""
    try:
        from ai_analysis import translate_to_russian
        
        # Find news without Russian translation
        untranslated = await db.news_articles.find(
            {
                "$or": [
                    {"title_ru": {"$exists": False}},
                    {"title_ru": ""},
                    {"$expr": {"$eq": ["$title_ru", "$title_en"]}}
                ]
            },
            {"_id": 0}
        ).limit(max_count).to_list(length=max_count)
        
        translated_count = 0
        for news in untranslated:
            try:
                translation = await translate_to_russian(
                    news.get('title_en', ''),
                    news.get('content_en', '')
                )
                
                await db.news_articles.update_one(
                    {"id": news['id']},
                    {"$set": {
                        "title_ru": translation['title_ru'],
                        "content_ru": translation['content_ru']
                    }}
                )
                translated_count += 1
                logger.info(f"Translated news {news['id']}")
            except Exception as e:
                logger.error(f"Translation failed for {news['id']}: {e}")
        
        return {
            "message": f"Translated {translated_count} news items",
            "translated": translated_count,
            "total_found": len(untranslated)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/news/refresh-status")
async def get_news_refresh_status():
    """Get status of automatic news refresh"""
    try:
        # Get scheduler status
        scheduler_status = get_refresh_status()
        
        # Get last refresh from database
        db_status = await db.system_status.find_one({"_id": "news_refresh"})
        
        if db_status:
            return {
                "last_refresh_at": db_status.get("last_refresh_at"),
                "refresh_interval_minutes": scheduler_status["refresh_interval_minutes"],
                "status": db_status.get("status", "unknown"),
                "news_count": db_status.get("news_count", 0),
                "scheduler_running": scheduler_status["scheduler_running"]
            }
        else:
            return {
                "last_refresh_at": None,
                "refresh_interval_minutes": scheduler_status["refresh_interval_minutes"],
                "status": "never_run",
                "news_count": 0,
                "scheduler_running": scheduler_status["scheduler_running"]
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/news/manual", response_model=NewsArticle)
async def create_news_manual(news_data: NewsArticleCreate):
    try:
        # Detect language and translate
        detected_lang = await detect_language(news_data.title)
        translated = await translate_news_article({
            'title': news_data.title,
            'content': news_data.content,
            'coins': news_data.coins
        }, detected_lang)
        
        news = NewsArticle(
            **translated,
            source_name=news_data.source_name,
            source_url=news_data.source_url,
            image_url=news_data.image_url
        )
        doc = news.model_dump()
        doc['published_at'] = doc['published_at'].isoformat()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.news_articles.insert_one(doc)
        return news
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/news", response_model=List[NewsArticle])
async def get_all_news(
    limit: int = 50, 
    skip: int = 0, 
    tag: Optional[str] = None,
    lang: Optional[str] = Query(None, description="Language: en or ru")
):
    try:
        # Show published news OR news without the field (backward compatibility)
        query = {
            "$or": [
                {"is_published": True},
                {"is_published": {"$exists": False}}
            ]
        }
        if tag:
            # Search in both language tags
            query["$or"] = [
                {"tags_en": {"$in": [tag.upper()]}},
                {"tags_ru": {"$in": [tag.upper()]}}
            ]
        cursor = db.news_articles.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit)
        news_list = await cursor.to_list(length=limit)
        for news in news_list:
            if isinstance(news.get('published_at'), str):
                news['published_at'] = datetime.fromisoformat(news['published_at'])
            if isinstance(news.get('created_at'), str):
                news['created_at'] = datetime.fromisoformat(news['created_at'])
        return news_list
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/news/top", response_model=List[NewsArticle])
async def get_top_news(limit: int = 3):
    """
    Get top news of the day based on TopScore algorithm
    Only shows news that have been automatically analyzed by the system
    Independent of user clicks - purely algorithm-driven
    """
    try:
        from datetime import timedelta
        
        # Get news from last 24 hours that are analyzed and have top_score
        last_24h = datetime.now(timezone.utc) - timedelta(hours=24)
        
        news_cursor = db.news_articles.find(
            {
                "$or": [
                    {"is_published": True},
                    {"is_published": {"$exists": False}}
                ],
                "analyzed": True,
                "top_score": {"$gt": 0},
                "created_at": {"$gte": last_24h.isoformat()}
            }, 
            {"_id": 0}
        ).sort([
            ("top_score", -1),      # Primary sort: highest score first
            ("created_at", -1)       # Secondary sort: newer first if score is equal
        ]).limit(limit)
        
        news_list = await news_cursor.to_list(length=limit)
        
        # Parse datetime fields
        for news in news_list:
            if isinstance(news.get('published_at'), str):
                news['published_at'] = datetime.fromisoformat(news['published_at'])
            if isinstance(news.get('created_at'), str):
                news['created_at'] = datetime.fromisoformat(news['created_at'])
        
        logger.info(f"Top news: Returned {len(news_list)} news items from last 24h by top_score")
        return news_list
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/news/premium-insights")
async def get_premium_insights(limit: int = 3):
    """
    Get top critical news for Premium Insights block
    Updated every hour by premium_insights_worker
    Sorted by top_score DESC, then created_at DESC
    """
    try:
        # Get insights from premium_insights collection (updated hourly)
        news_cursor = db.premium_insights.find(
            {},
            {"_id": 0}
        ).sort("insight_rank", 1).limit(limit)
        
        news_list = await news_cursor.to_list(length=limit)
        
        # Fallback: if no insights in collection, get from news_articles
        if not news_list:
            logger.warning("No premium_insights found, falling back to news_articles")
            from datetime import timedelta
            last_48h = datetime.now(timezone.utc) - timedelta(hours=48)
            
            news_cursor = db.news_articles.find(
                {
                    "is_published": True,
                    "analyzed": True, 
                    "top_score": {"$gte": 30},
                    "created_at": {"$gte": last_48h.isoformat()}
                }, 
                {"_id": 0}
            ).sort([("top_score", -1), ("created_at", -1)]).limit(limit)
            
            news_list = await news_cursor.to_list(length=limit)
        
        # Enrich with analysis previews
        insights = []
        for news in news_list:
            # Parse datetime fields
            if isinstance(news.get('published_at'), str):
                news['published_at'] = datetime.fromisoformat(news['published_at'])
            if isinstance(news.get('created_at'), str):
                news['created_at'] = datetime.fromisoformat(news['created_at'])
            
            # Get analysis for preview
            analysis = await db.news_analyses.find_one({"news_id": news['id']}, {"_id": 0})
            
            preview = {
                "news": news,
                "analysis_preview": None
            }
            
            if analysis:
                # Create a short preview from premium content
                premium = analysis.get('premium_content', {})
                free = analysis.get('free_content', {})
                
                preview["analysis_preview"] = {
                    "impact_level": free.get('market_impact', {}).get('level_en', 'medium'),
                    "sentiment": free.get('market_impact', {}).get('sentiment_en', 'neutral'),
                    "brief": premium.get('context_analysis_en', '')[:150] + "..." if premium.get('context_analysis_en') else "",
                    "probability_growth": premium.get('probability_of_growth_24h'),
                    "market_risk": premium.get('market_risk')
                }
            
            insights.append(preview)
        
        return {
            "insights": insights,
            "count": len(insights)
        }
    except Exception as e:
        logger.error(f"Error getting premium insights: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/news/daily-top")
async def get_daily_top_news():
    """
    Get top-6 news of the current day
    Updated every 6 hours by daily_top_worker
    Available for all users
    """
    try:
        today = datetime.now(timezone.utc).date().isoformat()
        
        news_cursor = db.news_articles.find(
            {
                "is_daily_top": True,
                "daily_top_date": today
            },
            {"_id": 0}
        ).sort("top_score", -1).limit(6)
        
        news_list = await news_cursor.to_list(length=6)
        
        # Parse datetime fields
        for news in news_list:
            if isinstance(news.get('published_at'), str):
                news['published_at'] = datetime.fromisoformat(news['published_at'])
            if isinstance(news.get('created_at'), str):
                news['created_at'] = datetime.fromisoformat(news['created_at'])
        
        logger.info(f"Daily top: Returned {len(news_list)} news for {today}")
        return {
            "date": today,
            "count": len(news_list),
            "news": news_list
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/news/previous-days-top")
async def get_previous_days_top(authorization: Optional[str] = Header(None)):
    """
    Get top-6 news for each of the last 7 days
    PREMIUM ONLY - requires active subscription
    """
    try:
        # Check authorization
        if not authorization or not authorization.startswith('Bearer '):
            raise HTTPException(status_code=401, detail="Требуется авторизация")
        
        token = authorization.replace('Bearer ', '')
        
        # Verify token and get user
        from auth import decode_token
        payload = decode_token(token)
        if not payload:
            raise HTTPException(status_code=401, detail="Неверный токен")
        
        # Get user from database
        user = await db.users.find_one({"email": payload.get('sub')})
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        
        # Check premium status
        if not user.get('is_premium'):
            raise HTTPException(
                status_code=403, 
                detail="Эта функция доступна только для Premium подписчиков"
            )
        
        # Get last 7 days - OPTIMIZED: single query
        today = datetime.now(timezone.utc).date()
        
        # Calculate date range
        days_dates = [(today - timedelta(days=i)).isoformat() for i in range(1, 8)]
        
        # Single query for all 7 days
        all_news_cursor = db.news_articles.find(
            {
                "is_daily_top": True,
                "daily_top_date": {"$in": days_dates}
            },
            {"_id": 0}
        ).sort("daily_top_date", -1)
        
        all_news = await all_news_cursor.to_list(length=100)
        
        # Group by date
        news_by_date = {}
        for news in all_news:
            date = news.get('daily_top_date')
            if date not in news_by_date:
                news_by_date[date] = []
            
            # Parse datetime fields
            if isinstance(news.get('published_at'), str):
                news['published_at'] = datetime.fromisoformat(news['published_at'])
            if isinstance(news.get('created_at'), str):
                news['created_at'] = datetime.fromisoformat(news['created_at'])
            
            news_by_date[date].append(news)
        
        # Build result maintaining order
        result = []
        for days_ago in range(1, 8):
            target_date = today - timedelta(days=days_ago)
            date_str = target_date.isoformat()
            
            news_list = news_by_date.get(date_str, [])
            # Sort by top_score and limit to 6
            news_list = sorted(news_list, key=lambda x: x.get('top_score', 0), reverse=True)[:6]
            
            if news_list:
                result.append({
                    "date": date_str,
                    "day_name": target_date.strftime("%A"),
                    "count": len(news_list),
                    "news": news_list
                })
        
        logger.info(f"Previous days top: Returned {len(result)} days for user {user.get('email')}")
        return {
            "days": result,
            "total_days": len(result)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/news/{news_id}", response_model=NewsArticle)
async def get_news_by_id(news_id: str):
    try:
        news = await db.news_articles.find_one({"id": news_id}, {"_id": 0})
        if not news:
            raise HTTPException(status_code=404, detail="Новость не найдена")
        if isinstance(news.get('published_at'), str):
            news['published_at'] = datetime.fromisoformat(news['published_at'])
        if isinstance(news.get('created_at'), str):
            news['created_at'] = datetime.fromisoformat(news['created_at'])
        return news
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

async def generate_analysis_background(news_id: str):
    """Background task to generate analysis and translation"""
    try:
        # Get news
        news_doc = await db.news_articles.find_one({"id": news_id}, {"_id": 0})
        if not news_doc:
            return
        
        if isinstance(news_doc.get('published_at'), str):
            news_doc['published_at'] = datetime.fromisoformat(news_doc['published_at'])
        if isinstance(news_doc.get('created_at'), str):
            news_doc['created_at'] = datetime.fromisoformat(news_doc['created_at'])
        news = NewsArticle(**news_doc)
        
        # Translate to Russian if not already translated or has placeholder text
        placeholder_texts = ["Заголовок", "ЗАГОЛОВОК", "Заголовок на русском", "Содержимое", "СОДЕРЖИМОЕ", ""]
        needs_translation = (
            not news_doc.get('title_ru') or 
            news_doc.get('title_ru') == news_doc.get('title_en') or
            news_doc.get('title_ru') in placeholder_texts or
            news_doc.get('content_ru') in placeholder_texts
        )
        
        if needs_translation:
            from ai_analysis import translate_to_russian
            translation = await translate_to_russian(
                news_doc.get('title_en', ''),
                news_doc.get('content_en', '')
            )
            
            await db.news_articles.update_one(
                {"id": news_id},
                {"$set": {
                    "title_ru": translation['title_ru'],
                    "content_ru": translation['content_ru']
                }}
            )
            logger.info(f"Translated news {news_id} to Russian")
        
        # Get market data
        market_data = None
        if news.coins:
            coin_map = {'BTC': 'bitcoin', 'ETH': 'ethereum', 'SOL': 'solana', 'ADA': 'cardano', 'XRP': 'ripple', 'DOT': 'polkadot', 'DOGE': 'dogecoin'}
            coin_ids = [coin_map.get(coin.upper(), coin.lower()) for coin in news.coins[:5]]
            market_data = await fetch_crypto_prices(coin_ids)
        
        # Generate analysis
        analysis = await generate_multilingual_analysis(news, market_data)
        
        # Update with status and timestamp
        analysis.analysis_status = "ready"
        analysis.analysis_updated_at = datetime.now(timezone.utc)
        
        # Save to database
        analysis_doc = analysis.model_dump()
        analysis_doc['created_at'] = analysis_doc['created_at'].isoformat()
        if analysis_doc.get('analysis_updated_at'):
            analysis_doc['analysis_updated_at'] = analysis_doc['analysis_updated_at'].isoformat()
        
        # Update or insert
        await db.news_analyses.update_one(
            {"news_id": news_id},
            {"$set": analysis_doc},
            upsert=True
        )
        
        # Calculate and update TopScore based on analysis
        updated_top_score = update_news_top_score(news_doc, analysis_doc)
        
        # Publish news after successful analysis and translation
        await db.news_articles.update_one(
            {"id": news_id}, 
            {
                "$set": {
                    "analyzed": True,
                    "top_score": updated_top_score,
                    "is_published": True  # Publish after analysis complete
                }
            }
        )
        
        logger.info(f"✅ News {news_id} analyzed and PUBLISHED, top_score={updated_top_score}")
        
    except Exception as e:
        logger.error(f"Error generating analysis for {news_id}: {e}")
        # Update status to error
        await db.news_analyses.update_one(
            {"news_id": news_id},
            {
                "$set": {
                    "analysis_status": "error",
                    "error_message": str(e)[:200],
                    "analysis_updated_at": datetime.now(timezone.utc).isoformat()
                }
            },
            upsert=True
        )
        
        # Fallback: Publish news anyway after error (so it's not stuck unpublished)
        # But mark as not analyzed
        await db.news_articles.update_one(
            {"id": news_id},
            {
                "$set": {
                    "is_published": True,  # Publish even without analysis
                    "analyzed": False
                }
            }
        )
        logger.warning(f"⚠️ Published news {news_id} without analysis due to error")


@api_router.post("/news/{news_id}/analyze")
async def analyze_news(news_id: str, background_tasks: BackgroundTasks, force: bool = False):
    """
    Generate or retrieve cached AI analysis
    - If analysis exists and force=False: return cached
    - If analysis in progress: return status
    - Otherwise: start generation
    """
    try:
        # Check if analysis already exists
        existing_analysis = await db.news_analyses.find_one({"news_id": news_id}, {"_id": 0})
        
        # If analysis ready and not forcing regeneration
        if existing_analysis and existing_analysis.get("analysis_status") == "ready" and not force:
            # Parse datetime fields
            if isinstance(existing_analysis.get('created_at'), str):
                existing_analysis['created_at'] = datetime.fromisoformat(existing_analysis['created_at'])
            if isinstance(existing_analysis.get('analysis_updated_at'), str):
                existing_analysis['analysis_updated_at'] = datetime.fromisoformat(existing_analysis['analysis_updated_at'])
            
            return {
                "status": "ready",
                "analysis": existing_analysis,
                "cached": True
            }
        
        # If analysis in progress
        if existing_analysis and existing_analysis.get("analysis_status") == "in_progress":
            return {
                "status": "in_progress",
                "message": "Analysis is being generated. Please try again in a few seconds."
            }
        
        # Start new analysis
        # Set status to in_progress
        await db.news_analyses.update_one(
            {"news_id": news_id},
            {
                "$set": {
                    "news_id": news_id,
                    "analysis_status": "in_progress",
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
            },
            upsert=True
        )
        
        # Start background task
        background_tasks.add_task(generate_analysis_background, news_id)
        
        return {
            "status": "in_progress",
            "message": "Analysis generation started"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/news/{news_id}/analysis", response_model=NewsAnalysis)
async def get_news_analysis(news_id: str):
    try:
        analysis = await db.news_analyses.find_one({"news_id": news_id}, {"_id": 0})
        if not analysis:
            raise HTTPException(status_code=404, detail="Анализ не найден")
        if isinstance(analysis.get('created_at'), str):
            analysis['created_at'] = datetime.fromisoformat(analysis['created_at'])
        return analysis
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/crypto/prices", response_model=List[CryptoPrice])
async def get_crypto_prices(coins: Optional[str] = None):
    try:
        coin_list = coins.split(',') if coins else None
        return await fetch_crypto_prices(coin_list)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ========================= AUTHENTICATION ENDPOINTS =========================

from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    generate_reset_token,
    check_user_premium
)

@api_router.post("/auth/register")
async def register(user_data: UserRegister):
    """Register new user and send verification code"""
    try:
        import secrets
        from email_service import send_verification_code_email
        
        # Check if email already exists
        existing_user = await db.users.find_one({"email": user_data.email})
        if existing_user:
            # If user exists but email is not verified, resend verification code
            if not existing_user.get('email_verified', False):
                # Update password and generate new verification code
                password_hash = hash_password(user_data.password)
                verification_code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
                code_expires = datetime.now(timezone.utc) + timedelta(minutes=15)
                
                await db.users.update_one(
                    {"email": user_data.email},
                    {
                        "$set": {
                            "password_hash": password_hash,
                            "verification_code": verification_code,
                            "verification_code_expires": code_expires.isoformat()
                        }
                    }
                )
                
                # Send verification email
                email_sent = send_verification_code_email(user_data.email, verification_code)
                
                logger.info(f"Resent verification code to unverified user: {user_data.email}")
                
                return {
                    "success": True,
                    "message": "Email уже зарегистрирован. Новый код верификации отправлен на ваш email.",
                    "email": user_data.email,
                    "email_sent": email_sent
                }
            else:
                # Email already verified - cannot register again
                raise HTTPException(status_code=400, detail="Email уже зарегистрирован и подтвержден")
        
        # Hash password
        password_hash = hash_password(user_data.password)
        
        # Generate 6-digit verification code
        verification_code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
        code_expires = datetime.now(timezone.utc) + timedelta(minutes=15)
        
        # Create user (not verified yet)
        user = User(
            email=user_data.email,
            password_hash=password_hash,
            email_verified=False,
            verification_code=verification_code,
            verification_code_expires=code_expires
        )
        
        # Save to database
        user_dict = user.model_dump()
        user_dict['created_at'] = user.created_at.isoformat()
        if user_dict.get('verification_code_expires'):
            user_dict['verification_code_expires'] = user_dict['verification_code_expires'].isoformat()
        await db.users.insert_one(user_dict)
        
        # Send verification email
        email_sent = send_verification_code_email(user.email, verification_code)
        
        if not email_sent:
            logger.warning(f"Failed to send verification email to {user.email}")
        
        logger.info(f"New user registered: {user.email} (verification code sent: {email_sent})")
        
        return {
            "success": True,
            "message": "Регистрация успешна! Проверьте email для кода верификации.",
            "email": user.email,
            "email_sent": email_sent
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.post("/auth/verify-email")
async def verify_email(verification: EmailVerification):
    """Verify email with code"""
    try:
        # Find user by email
        user = await db.users.find_one({"email": verification.email})
        
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        
        if user.get('email_verified'):
            return {"success": True, "message": "Email уже подтвержден"}
        
        # Check if code is valid
        if not user.get('verification_code'):
            raise HTTPException(status_code=400, detail="Код верификации не найден. Запросите новый код.")
        
        # Check if code expired
        code_expires = user.get('verification_code_expires')
        if code_expires:
            if isinstance(code_expires, str):
                code_expires = datetime.fromisoformat(code_expires)
            if datetime.now(timezone.utc) > code_expires:
                raise HTTPException(status_code=400, detail="Код верификации истек. Запросите новый код.")
        
        # Verify code
        if user['verification_code'] != verification.code:
            raise HTTPException(status_code=400, detail="Неверный код верификации")
        
        # Mark email as verified and clear verification code
        await db.users.update_one(
            {"email": verification.email},
            {
                "$set": {
                    "email_verified": True,
                    "last_login": datetime.now(timezone.utc).isoformat()
                },
                "$unset": {
                    "verification_code": "",
                    "verification_code_expires": ""
                }
            }
        )
        
        # Create access token
        access_token = create_access_token(user['id'], user['email'])
        
        logger.info(f"Email verified for user: {user['email']}")
        
        return {
            "success": True,
            "message": "Email успешно подтвержден!",
            "access_token": access_token,
            "user": {
                "id": user['id'],
                "email": user['email'],
                "is_premium": user.get('is_premium', False),
                "premium_until": user.get('premium_until')
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Email verification error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.post("/auth/resend-verification")
async def resend_verification_code(request: ResendVerificationCode):
    """Resend verification code to email"""
    try:
        import secrets
        from email_service import send_verification_code_email
        
        # Find user
        user = await db.users.find_one({"email": request.email})
        
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        
        if user.get('email_verified'):
            return {"success": True, "message": "Email уже подтвержден"}
        
        # Generate new code
        verification_code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
        code_expires = datetime.now(timezone.utc) + timedelta(minutes=15)
        
        # Update user with new code
        await db.users.update_one(
            {"email": request.email},
            {
                "$set": {
                    "verification_code": verification_code,
                    "verification_code_expires": code_expires.isoformat()
                }
            }
        )
        
        # Send email
        email_sent = send_verification_code_email(user['email'], verification_code)
        
        if not email_sent:
            raise HTTPException(status_code=500, detail="Не удалось отправить email")
        
        logger.info(f"Verification code resent to: {user['email']}")
        
        return {
            "success": True,
            "message": "Новый код отправлен на ваш email"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Resend verification error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    """Login user (requires verified email)"""
    try:
        # Find user by email
        user = await db.users.find_one({"email": credentials.email})
        
        if not user:
            raise HTTPException(status_code=401, detail="Неверный email или пароль")
        
        # Verify password
        if not verify_password(credentials.password, user['password_hash']):
            raise HTTPException(status_code=401, detail="Неверный email или пароль")
        
        # Check if email is verified
        if not user.get('email_verified', False):
            raise HTTPException(
                status_code=403,
                detail="Email не подтвержден. Проверьте почту или запросите новый код верификации."
            )
        
        # Update last login
        await db.users.update_one(
            {"id": user['id']},
            {"$set": {"last_login": datetime.now(timezone.utc).isoformat()}}
        )
        
        # Create access token
        access_token = create_access_token(user['id'], user['email'])
        
        logger.info(f"User logged in: {user['email']}")
        
        return {
            "success": True,
            "access_token": access_token,
            "user": {
                "id": user['id'],
                "email": user['email'],
                "email_verified": user.get('email_verified', False),
                "is_admin": user.get('is_admin', False),
                "is_premium": user.get('is_premium', False),
                "premium_until": user.get('premium_until')
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/auth/me")
async def get_current_user_info(authorization: Optional[str] = Header(None)):
    """Get current user info from token"""
    try:
        user_payload = get_current_user(authorization)
        
        if not user_payload:
            raise HTTPException(status_code=401, detail="Не авторизован")
        
        # Get user from database
        user = await db.users.find_one({"id": user_payload['user_id']})
        
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        
        # Check if premium is still active
        is_premium = await check_user_premium(db, user['id'])
        
        return {
            "id": user['id'],
            "email": user['email'],
            "email_verified": user.get('email_verified', False),
            "is_admin": user.get('is_admin', False),
            "is_premium": is_premium,
            "premium_until": user.get('premium_until'),
            "created_at": user.get('created_at')
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get user error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.post("/auth/request-reset")
async def request_password_reset(request: PasswordResetRequest):
    """Request password reset code"""
    try:
        import secrets
        from email_service import send_password_reset_code_email
        
        # Find user
        user = await db.users.find_one({"email": request.email})
        
        if not user:
            # Don't reveal if email exists
            return {"success": True, "message": "Если email существует, код отправлен"}
        
        # Generate 6-digit reset code
        reset_code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
        code_expires = datetime.now(timezone.utc) + timedelta(minutes=15)
        
        # Save code
        await db.users.update_one(
            {"id": user['id']},
            {
                "$set": {
                    "reset_code": reset_code,
                    "reset_code_expires": code_expires.isoformat()
                }
            }
        )
        
        # Send email with code
        email_sent = send_password_reset_code_email(user['email'], reset_code)
        
        if not email_sent:
            logger.warning(f"Failed to send reset code to {user['email']}")
        
        logger.info(f"Password reset code sent to {request.email}")
        
        return {
            "success": True,
            "message": "Код для сброса пароля отправлен на email"
        }
        
    except Exception as e:
        logger.error(f"Password reset request error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@api_router.post("/auth/request-password-reset")
async def request_password_reset(request: dict):
    """Request password reset code"""
    try:
        email = request.get('email')
        
        if not email:
            raise HTTPException(status_code=400, detail="Email обязателен")
        
        # Find user
        user = await db.users.find_one({"email": email})
        
        if not user:
            # Don't reveal if user exists for security
            return {
                "success": True,
                "message": "Если этот email зарегистрирован, код восстановления был отправлен."
            }
        
        # Generate reset code
        reset_code = ''.join([str(random.randint(0, 9)) for _ in range(6)])
        reset_code_expires = datetime.now(timezone.utc) + timedelta(minutes=15)
        
        # Save reset code
        await db.users.update_one(
            {"id": user['id']},
            {
                "$set": {
                    "reset_code": reset_code,
                    "reset_code_expires": reset_code_expires.isoformat()
                }
            }
        )
        
        # Send reset code email
        from email_service import send_password_reset_code_email
        email_sent = send_password_reset_code_email(email, reset_code)
        
        logger.info(f"Password reset code sent to {email} (email_sent: {email_sent})")
        
        return {
            "success": True,
            "message": "Код восстановления отправлен на ваш email",
            "email_sent": email_sent
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Request password reset error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.post("/auth/reset-password")
async def reset_password(reset: PasswordResetWithCode):
    """Reset password with code"""
    try:
        # Find user
        user = await db.users.find_one({"email": reset.email})
        
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        
        # Check if code exists
        if not user.get('reset_code'):
            raise HTTPException(status_code=400, detail="Код сброса не найден. Запросите новый код.")
        
        # Check if code expired
        code_expires = user.get('reset_code_expires')
        if code_expires:
            if isinstance(code_expires, str):
                code_expires = datetime.fromisoformat(code_expires)
            if datetime.now(timezone.utc) > code_expires:
                raise HTTPException(status_code=400, detail="Код истек. Запросите новый код.")
        
        # Verify code
        if user['reset_code'] != reset.code:
            raise HTTPException(status_code=400, detail="Неверный код сброса")
        
        # Hash new password
        password_hash = hash_password(reset.new_password)
        
        # Update password and clear reset code
        await db.users.update_one(
            {"id": user['id']},
            {
                "$set": {"password_hash": password_hash},
                "$unset": {"reset_code": "", "reset_code_expires": ""}
            }
        )
        
        logger.info(f"Password reset successful for user {user['email']}")
        
        return {"success": True, "message": "Пароль успешно изменен"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Password reset error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ========================= ADMIN ENDPOINTS =========================

async def verify_admin(authorization: Optional[str]):
    """Helper to verify admin access"""
    user_payload = get_current_user(authorization)
    
    if not user_payload:
        raise HTTPException(status_code=401, detail="Требуется авторизация")
    
    current_user = await db.users.find_one({"id": user_payload['user_id']})
    
    if not current_user or not current_user.get('is_admin', False):
        raise HTTPException(status_code=403, detail="Доступ запрещен. Только для администраторов.")
    
    return current_user



@api_router.post("/auth/make-admin-secret")
async def make_admin_secret(request: dict):
    """Make user admin with secret key (for initial setup only)"""
    email = request.get('email')
    secret_key = request.get('secret_key')
    
    if not email or not secret_key:
        raise HTTPException(status_code=400, detail="Email and secret_key required")
    
    # Secret key for initial admin creation
    ADMIN_SECRET = os.environ.get('ADMIN_SECRET_KEY', 'railway_admin_setup_2025')
    
    if secret_key != ADMIN_SECRET:
        raise HTTPException(status_code=403, detail="Invalid secret key")
    
    user = await db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    await db.users.update_one(
        {"email": email},
        {"$set": {"is_admin": True}}
    )
    
    logger.info(f"User {email} is now admin")
    return {"success": True, "message": f"User {email} is now admin", "email": email}


@api_router.post("/admin/telegram/post-digest")
async def force_post_digest(authorization: Optional[str] = Header(None)):
    """Force post digest to Telegram channels (admin only)"""
    try:
        # Verify admin
        admin_user = await verify_admin(authorization)
        
        # Import telegram functions
        from telegram_poster_worker import post_digest
        
        # Post digest
        success = await post_digest(db)
        
        if success:
            logger.info(f"Admin {admin_user['email']} manually triggered digest")
            return {
                "success": True,
                "message": "Digest posted successfully to both channels"
            }
        else:
            return {
                "success": False,
                "message": "Failed to post digest. Check if there are enough news articles."
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error posting digest: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/admin/users")
async def get_all_users(authorization: Optional[str] = Header(None)):
    """Get all users (admin only)"""
    try:
        # Verify admin
        admin_user = await verify_admin(authorization)
        
        # Get all users
        users = await db.users.find({}, {"_id": 0, "password_hash": 0, "verification_code": 0, "reset_code": 0}).to_list(length=None)
        
        # Sort by created_at
        users.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        # Count stats
        total_users = len(users)
        verified_users = len([u for u in users if u.get('email_verified', False)])
        premium_users = len([u for u in users if u.get('is_premium', False)])
        
        logger.info(f"Admin {admin_user['email']} accessed user list")
        
        return {
            "success": True,
            "total_users": total_users,
            "verified_users": verified_users,
            "premium_users": premium_users,
            "users": users
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting users: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.post("/admin/users/{user_id}/toggle-premium")
async def toggle_user_premium(
    user_id: str,
    authorization: Optional[str] = Header(None)
):
    """Toggle premium status for user (admin only)"""
    try:
        # Check admin access
        user_payload = get_current_user(authorization)
        
        if not user_payload:
            raise HTTPException(status_code=401, detail="Требуется авторизация")
        
        current_user = await db.users.find_one({"id": user_payload['user_id']})
        
        if not current_user or not current_user.get('is_admin', False):
            raise HTTPException(status_code=403, detail="Доступ запрещен")
        
        # Get target user
        target_user = await db.users.find_one({"id": user_id})
        
        if not target_user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        
        # Toggle premium
        new_premium_status = not target_user.get('is_premium', False)
        
        update_data = {"is_premium": new_premium_status}
        
        if new_premium_status:
            # Activate premium for 30 days
            premium_until = datetime.now(timezone.utc) + timedelta(days=30)
            update_data["premium_until"] = premium_until.isoformat()
        else:
            # Deactivate premium
            update_data["premium_until"] = None
        
        await db.users.update_one(
            {"id": user_id},
            {"$set": update_data}
        )
        
        logger.info(f"Admin {current_user['email']} {'activated' if new_premium_status else 'deactivated'} premium for {target_user['email']}")
        
        return {
            "success": True,
            "message": f"Premium {'активирован' if new_premium_status else 'деактивирован'}",
            "is_premium": new_premium_status
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error toggling premium: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ========================= PAYMENT ENDPOINTS =========================

from crypto_payment import (
    create_crypto_payment,
    check_payment_status as check_crypto_payment_status
)
from fastapi import Request, Cookie

@api_router.post("/payment/create-crypto")
async def create_crypto_payment_invoice(
    authorization: Optional[str] = Header(None)
):
    """Create crypto payment (USDT TRC-20) for premium subscription"""
    try:
        # Get user from JWT token - authentication required!
        user_payload = get_current_user(authorization)
        
        if not user_payload:
            raise HTTPException(
                status_code=401,
                detail="Для покупки premium необходимо войти в аккаунт"
            )
        
        user_id = user_payload['user_id']
        
        # Check if user exists and email is verified
        user = await db.users.find_one({"id": user_id})
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        
        if not user.get('email_verified', False):
            raise HTTPException(
                status_code=403,
                detail="Сначала подтвердите email адрес"
            )
        
        # Create crypto payment
        payment_data = await create_crypto_payment(db, user_id, user['email'])
        
        return payment_data
        
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Error creating crypto payment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/payment/check-crypto/{payment_id}")
async def check_crypto_payment(payment_id: str):
    """Check status of crypto payment"""
    try:
        status = await check_crypto_payment_status(db, payment_id)
        return status
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Error checking crypto payment: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Monobank webhook removed - using crypto payments only

@api_router.get("/user/status")
async def get_user_status(
    user_id: str = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    """Get user premium status (supports both cookie and JWT)"""
    try:
        # Try JWT first
        user_payload = get_current_user(authorization)
        
        if user_payload:
            # Check premium by user ID from JWT
            is_premium = await check_user_premium(db, user_payload['user_id'])
            user = await db.users.find_one({"id": user_payload['user_id']})
            return {
                "is_premium": is_premium,
                "premium_until": user.get('premium_until') if user else None
            }
        elif user_id:
            # Legacy cookie-based check
            status = await check_premium_status(db, user_id)
            return status
        else:
            return {"is_premium": False, "premium_until": None}
            
    except Exception as e:
        logger.error(f"Error getting user status: {e}")
        return {"is_premium": False, "premium_until": None}

@api_router.get("/user/premium")
async def check_premium(
    user_id: str = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    """Check if user has premium access (legacy endpoint)"""
    return await get_user_status(user_id, authorization)

@api_router.get("/debug/users")
async def debug_list_users():
    """Debug endpoint to list all users (for development only)"""
    try:
        users = await db.users.find({}, {"_id": 0}).to_list(length=100)
        return {
            "total": len(users),
            "users": users
        }
    except Exception as e:
        logger.error(f"Error listing users: {e}")
        return {"error": str(e)}

@api_router.post("/debug/activate-premium")
async def debug_activate_premium(user_id: str, days: int = 30):
    """Debug endpoint to manually activate premium (for development only)"""
    try:
        from datetime import timedelta
        premium_until = datetime.now(timezone.utc) + timedelta(days=days)
        
        result = await db.users.update_one(
            {"user_id": user_id},
            {
                "$set": {
                    "user_id": user_id,
                    "is_premium": True,
                    "premium_until": premium_until.isoformat(),
                    "last_payment_date": datetime.now(timezone.utc).isoformat(),
                }
            },
            upsert=True
        )
        
        return {
            "success": True,
            "user_id": user_id,
            "premium_until": premium_until.isoformat()
        }
    except Exception as e:
        logger.error(f"Error activating premium: {e}")
        return {"error": str(e)}

# ========================= SITEMAP =========================
from fastapi.responses import Response

@app.get("/sitemap.xml", response_class=Response)
async def sitemap():
    """Generate dynamic sitemap.xml"""
    base_url = os.environ.get('FRONTEND_URL', 'https://cryptomarket-news.emergent.host')
    
    # Fetch all published news articles
    # Show published news OR news without the field (backward compatibility)
    news_list = await db.news_articles.find(
        {
            "$or": [
                {"is_published": True},
                {"is_published": {"$exists": False}}
            ]
        }, 
        {"id": 1, "published_at": 1, "created_at": 1}
    ).to_list(length=None)
    
    # Build sitemap XML
    xml_content = '<?xml version="1.0" encoding="UTF-8"?>\n'
    xml_content += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    
    # Homepage
    xml_content += '  <url>\n'
    xml_content += f'    <loc>{base_url}/</loc>\n'
    xml_content += '    <changefreq>daily</changefreq>\n'
    xml_content += '    <priority>1.0</priority>\n'
    xml_content += '  </url>\n'
    
    # Premium page
    xml_content += '  <url>\n'
    xml_content += f'    <loc>{base_url}/premium</loc>\n'
    xml_content += '    <changefreq>monthly</changefreq>\n'
    xml_content += '    <priority>0.8</priority>\n'
    xml_content += '  </url>\n'
    
    # News articles
    for news in news_list:
        xml_content += '  <url>\n'
        xml_content += f'    <loc>{base_url}/news/{news["id"]}</loc>\n'
        
        # Add lastmod - try published_at first, then created_at
        date_field = news.get("published_at") or news.get("created_at")
        if date_field:
            try:
                if isinstance(date_field, str):
                    lastmod = date_field.split('T')[0]
                else:
                    lastmod = date_field.strftime('%Y-%m-%d')
                xml_content += f'    <lastmod>{lastmod}</lastmod>\n'
            except:
                pass
        
        xml_content += '    <changefreq>weekly</changefreq>\n'
        xml_content += '    <priority>0.6</priority>\n'
        xml_content += '  </url>\n'
    
    xml_content += '</urlset>'
    
    return Response(content=xml_content, media_type="application/xml")

app.include_router(api_router)
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    """Simple health check endpoint for Railway - fast startup"""
    try:
        # Quick MongoDB ping (no complex queries during startup)
        await db.command('ping')
        
        return {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "database": "connected"
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": str(e)
        }


@app.get("/api/health/detailed")
async def get_detailed_health():
    """Detailed health check with worker monitoring"""
    try:
        # Check MongoDB connection
        await db.command('ping')
        
        # Check worker status
        workers_status = {}
        
        # Check background worker heartbeat
        bg_worker = await db.system_status.find_one({"_id": "background_worker_heartbeat"})
        if bg_worker:
            last_heartbeat = datetime.fromisoformat(bg_worker.get('last_heartbeat', ''))
            seconds_since_heartbeat = (datetime.now(timezone.utc) - last_heartbeat).total_seconds()
            workers_status['background_worker'] = {
                "status": "healthy" if seconds_since_heartbeat < 900 else "unhealthy",
                "last_heartbeat": bg_worker.get('last_heartbeat'),
                "seconds_since_heartbeat": seconds_since_heartbeat
            }
        else:
            workers_status['background_worker'] = {"status": "unknown", "message": "No heartbeat data"}
        
        # Check last successful cycle
        bg_status = await db.system_status.find_one({"_id": "background_worker"})
        if bg_status:
            workers_status['last_cycle'] = {
                "last_run": bg_status.get('last_run'),
                "status": bg_status.get('status'),
                "new_articles": bg_status.get('new_articles'),
                "analyzed": bg_status.get('analyzed')
            }
        
        # Overall health
        all_healthy = all(
            w.get('status') == 'healthy' 
            for w in workers_status.values() 
            if isinstance(w, dict) and 'status' in w
        )
        
        return {
            "status": "healthy" if all_healthy else "degraded",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "database": "connected",
            "workers": workers_status
        }
        
    except Exception as e:
        logger.error(f"Detailed health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": str(e)
        }


@app.get("/api/workers/health")
async def workers_health_check():
    """
    Проверка статуса всех фоновых воркеров
    Возвращает heartbeat данные из коллекции system_status
    """
    try:
        # Список всех активных воркеров с их DB IDs
        expected_workers = [
            ("background_worker", "background_worker"),
            ("analyzer_worker", "analyzer_worker"),
            ("telegram_poster_worker", "telegram_poster"),  # Different DB ID!
            ("daily_top_worker", "daily_top_worker"),
            ("premium_insights_worker", "premium_insights_worker"),
            ("crypto_monitor_worker", "crypto_monitor_worker")
        ]
        
        # Получить статус каждого воркера
        workers_status = []
        current_time = datetime.now(timezone.utc)
        
        for worker_name, db_id in expected_workers:
            status_doc = await db.system_status.find_one({"_id": db_id})
            
            if status_doc:
                # Проверить, когда был последний heartbeat или last_run
                last_heartbeat = status_doc.get("last_heartbeat") or status_doc.get("last_run")
                if last_heartbeat:
                    if isinstance(last_heartbeat, str):
                        try:
                            last_heartbeat_dt = datetime.fromisoformat(last_heartbeat.replace('Z', '+00:00'))
                        except:
                            last_heartbeat_dt = current_time
                    else:
                        last_heartbeat_dt = last_heartbeat
                    time_since_heartbeat = (current_time - last_heartbeat_dt).total_seconds()
                    is_alive = time_since_heartbeat < 600  # 10 минут
                else:
                    time_since_heartbeat = None
                    is_alive = False
                
                workers_status.append({
                    "worker_id": worker_name,
                    "status": "running" if is_alive else "stale",
                    "last_heartbeat": status_doc.get("last_heartbeat") or status_doc.get("last_run"),
                    "last_cycle": status_doc.get("last_cycle"),
                    "consecutive_errors": status_doc.get("consecutive_errors", 0),
                    "last_error": status_doc.get("last_error"),
                    "time_since_heartbeat_seconds": time_since_heartbeat
                })
            else:
                workers_status.append({
                    "worker_id": worker_name,
                    "status": "not_reporting",
                    "last_heartbeat": None,
                    "last_cycle": None,
                    "consecutive_errors": 0,
                    "last_error": None,
                    "time_since_heartbeat_seconds": None
                })
        
        # Определить общий статус
        all_healthy = all(w["status"] == "running" for w in workers_status)
        running_count = sum(1 for w in workers_status if w["status"] == "running")
        
        return {
            "healthy": all_healthy,
            "total_workers": len(expected_workers),
            "running_workers": running_count,
            "workers": workers_status,
            "checked_at": current_time.isoformat()
        }
        
    except Exception as e:
        logger.error(f"Workers health check failed: {e}")
        return {
            "healthy": False,
            "error": str(e),
            "checked_at": datetime.now(timezone.utc).isoformat()
        }


@app.get("/api/system/status")
async def get_system_status():
    """Detailed system status for admin dashboard"""
    try:
        # Get all worker statuses
        workers = {}
        for worker_name in ['background_worker', 'telegram_poster_worker', 'daily_top_worker', 'analyzer_worker']:
            status = await db.system_status.find_one({"_id": worker_name})
            if status:
                status.pop('_id', None)
                workers[worker_name] = status
        
        # Get heartbeat
        heartbeat = await db.system_status.find_one({"_id": "background_worker_heartbeat"})
        if heartbeat:
            heartbeat.pop('_id', None)
            workers['heartbeat'] = heartbeat
        
        # Get news stats
        total_news = await db.news_articles.count_documents({})
        analyzed_news = await db.news_articles.count_documents({"analyzed": True})
        published_news = await db.news_articles.count_documents({"is_published": True})
        
        return {
            "status": "success",
            "workers": workers,
            "statistics": {
                "total_news": total_news,
                "analyzed_news": analyzed_news,
                "published_news": published_news
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.on_event("startup")
async def startup_events():
    """Startup events - scheduler disabled, running in separate worker process"""
    logger.info("✓ Main server started with health monitoring enabled")
    logger.info("  Health check: GET /health")
    logger.info("  System status: GET /api/system/status")

@app.on_event("shutdown")
async def shutdown_events():
    """Cleanup on shutdown"""
    client.close()