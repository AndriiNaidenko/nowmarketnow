from fastapi import FastAPI, APIRouter, HTTPException, Depends, Header
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone
from emergentintegrations.llm.chat import LlmChat, UserMessage
import aiohttp
import asyncio
import json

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

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: Optional[str] = None
    telegram_id: Optional[str] = None
    is_premium: bool = False
    premium_until: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class NewsArticle(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    content: str
    source_name: str
    source_url: str
    coins: List[str] = Field(default_factory=list)
    image_url: Optional[str] = None
    published_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    analyzed: bool = False
    is_top: bool = False  # For top news of the day

class NewsArticleCreate(BaseModel):
    title: str
    content: str
    source_name: str
    source_url: str
    coins: List[str] = Field(default_factory=list)
    image_url: Optional[str] = None

class MarketImpact(BaseModel):
    level: str  # "слабое", "среднее", "сильное"
    sentiment: str  # "бычье", "медвежье", "нейтральное"
    score: int = Field(ge=1, le=3)  # 1-3 fire emojis

class FreeContent(BaseModel):
    headline: str
    brief_description: str
    for_beginners: str
    tags: List[str]
    market_impact: MarketImpact

class PremiumContent(BaseModel):
    context_analysis: str
    market_connection: str  # связь с BTC/ETH/альтами
    scenarios: Dict[str, str]  # bullish, bearish
    price_analysis: Optional[str] = None
    timeframes: Dict[str, str]  # short, medium, long term
    risks: List[str]
    disclaimer: str

class NewsAnalysis(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    news_id: str
    source_info: str
    free_content: FreeContent
    premium_content: PremiumContent
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CryptoPrice(BaseModel):
    symbol: str
    name: str
    current_price: float
    price_change_24h: float
    price_change_percentage_24h: float
    market_cap: float
    volume_24h: float


# ========================= HELPER FUNCTIONS =========================

async def fetch_crypto_news_from_cryptocompare(limit: int = 10) -> List[Dict]:
    """Fetch news from CryptoCompare API"""
    url = "https://min-api.cryptocompare.com/data/v2/news/?lang=EN"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    news_list = []
                    for item in data.get('Data', [])[:limit]:
                        news_list.append({
                            'title': item.get('title', ''),
                            'content': item.get('body', ''),
                            'source_name': item.get('source', 'CryptoCompare'),
                            'source_url': item.get('url', ''),
                            'image_url': item.get('imageurl', ''),
                            'coins': item.get('categories', '').split('|') if item.get('categories') else [],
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

async def generate_ai_analysis(news: NewsArticle, market_data: Optional[List[CryptoPrice]] = None) -> NewsAnalysis:
    """Generate enhanced AI analysis"""
    market_context = ""
    if market_data:
        market_context = "\n\nТекущие рыночные данные:\n"
        for price in market_data:
            emoji = "📈" if price.price_change_percentage_24h > 0 else "📉"
            market_context += f"- {price.name} ({price.symbol}): ${price.current_price:,.2f} {emoji} {price.price_change_percentage_24h:.2f}% за 24ч\n"

    system_prompt = """Ты — профессиональный AI-аналитик крипторынка для медиа-портала «Рынок Сейчас».

Твоя задача: создать ДВА УРОВНЯ контента из новости:

1) БЕСПЛАТНЫЙ - краткий анализ для всех
2) ПРЕМИУМ - глубокий профессиональный анализ

Пиши по-русски, простым языком. Часть аудитории — новички.
Не придумывай факты. Не давай финансовых советов."""

    user_prompt = f"""Проанализируй крипто-новость:

ЗАГОЛОВОК: {news.title}
ИСТОЧНИК: {news.source_name}
СОДЕРЖАНИЕ: {news.content}
МОНЕТЫ: {', '.join(news.coins) if news.coins else 'не указаны'}
{market_context}

Создай JSON:

{{
  "free_content": {{
    "headline": "улучшенный заголовок",
    "brief_description": "суть новости 2-3 предложения",
    "for_beginners": "объяснение для новичков 1-2 предложения",
    "tags": ["BTC", "ETF", "тема"],
    "market_impact": {{
      "level": "слабое/среднее/сильное",
      "sentiment": "бычье/медвежье/нейтральное",
      "score": 1-3
    }}
  }},
  "premium_content": {{
    "context_analysis": "глубокий контекст 2-3 абзаца",
    "market_connection": "как связано с BTC/ETH/альтами",
    "scenarios": {{
      "bullish": "бычий сценарий",
      "bearish": "медвежий сценарий"
    }},
    "price_analysis": "анализ уровней, объемов, тренда если есть данные",
    "timeframes": {{
      "short": "краткосрочно (дни)",
      "medium": "среднесрочно (недели)",
      "long": "долгосрочно (месяцы)"
    }},
    "risks": ["риск 1", "риск 2", "риск 3"],
    "disclaimer": "Это не финансовый совет, а аналитическое мнение."
  }}
}}

ОТВЕЧАЙ ТОЛЬКО JSON!"""

    try:
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        chat = LlmChat(api_key=api_key, session_id=f"news_{news.id}", system_message=system_prompt).with_model("openai", "gpt-4o-mini")
        response = await chat.send_message(UserMessage(text=user_prompt))
        analysis_data = json.loads(response)
        
        return NewsAnalysis(
            news_id=news.id,
            source_info=f"Источник: {news.source_name}, ссылка: {news.source_url}",
            free_content=FreeContent(**analysis_data['free_content']),
            premium_content=PremiumContent(**analysis_data['premium_content'])
        )
    except Exception as e:
        logger.error(f"AI analysis error: {e}")
        return NewsAnalysis(
            news_id=news.id,
            source_info=f"Источник: {news.source_name}",
            free_content=FreeContent(
                headline=news.title,
                brief_description="Анализ временно недоступен",
                for_beginners="Попробуйте позже",
                tags=news.coins if news.coins else ["Crypto"],
                market_impact=MarketImpact(level="среднее", sentiment="нейтральное", score=2)
            ),
            premium_content=PremiumContent(
                context_analysis="Анализ недоступен",
                market_connection="Данные отсутствуют",
                scenarios={"bullish": "N/A", "bearish": "N/A"},
                timeframes={"short": "N/A", "medium": "N/A", "long": "N/A"},
                risks=["Техническая ошибка"],
                disclaimer="Это не финансовый совет"
            )
        )


# ========================= API ENDPOINTS =========================

@api_router.get("/")
async def root():
    return {"message": "Рынок Сейчас - Crypto News AI Analyzer API"}

@api_router.post("/news/fetch")
async def fetch_news(limit: int = 10):
    try:
        news_items = await fetch_crypto_news_from_cryptocompare(limit)
        saved_count = 0
        for item in news_items:
            existing = await db.news_articles.find_one({"source_url": item['source_url']})
            if not existing:
                news = NewsArticle(**item)
                doc = news.model_dump()
                doc['published_at'] = doc['published_at'].isoformat()
                doc['created_at'] = doc['created_at'].isoformat()
                await db.news_articles.insert_one(doc)
                saved_count += 1
        return {"message": f"Собрано: {len(news_items)}, новых: {saved_count}", "total_fetched": len(news_items), "new_saved": saved_count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/news/manual", response_model=NewsArticle)
async def create_news_manual(news_data: NewsArticleCreate):
    try:
        news = NewsArticle(**news_data.model_dump())
        doc = news.model_dump()
        doc['published_at'] = doc['published_at'].isoformat()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.news_articles.insert_one(doc)
        return news
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/news", response_model=List[NewsArticle])
async def get_all_news(limit: int = 50, skip: int = 0, tag: Optional[str] = None):
    try:
        query = {}
        if tag:
            query["coins"] = {"$in": [tag.upper()]}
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
    """Get top news of the day based on impact score"""
    try:
        # Get analyzed news from today
        news_cursor = db.news_articles.find({"analyzed": True}, {"_id": 0}).sort("created_at", -1).limit(20)
        news_list = await news_cursor.to_list(length=20)
        
        # Get their analyses
        top_news = []
        for news in news_list:
            analysis = await db.news_analyses.find_one({"news_id": news['id']}, {"_id": 0})
            if analysis:
                score = analysis.get('free_content', {}).get('market_impact', {}).get('score', 1)
                news['impact_score'] = score
                top_news.append(news)
        
        # Sort by impact score
        top_news.sort(key=lambda x: x.get('impact_score', 0), reverse=True)
        top_news = top_news[:limit]
        
        for news in top_news:
            if isinstance(news.get('published_at'), str):
                news['published_at'] = datetime.fromisoformat(news['published_at'])
            if isinstance(news.get('created_at'), str):
                news['created_at'] = datetime.fromisoformat(news['created_at'])
        
        return top_news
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

@api_router.post("/news/{news_id}/analyze", response_model=NewsAnalysis)
async def analyze_news(news_id: str):
    try:
        news_doc = await db.news_articles.find_one({"id": news_id}, {"_id": 0})
        if not news_doc:
            raise HTTPException(status_code=404, detail="Новость не найдена")
        
        if isinstance(news_doc.get('published_at'), str):
            news_doc['published_at'] = datetime.fromisoformat(news_doc['published_at'])
        if isinstance(news_doc.get('created_at'), str):
            news_doc['created_at'] = datetime.fromisoformat(news_doc['created_at'])
        news = NewsArticle(**news_doc)
        
        market_data = None
        if news.coins:
            coin_map = {'BTC': 'bitcoin', 'ETH': 'ethereum', 'SOL': 'solana', 'ADA': 'cardano', 'XRP': 'ripple', 'DOT': 'polkadot', 'DOGE': 'dogecoin'}
            coin_ids = [coin_map.get(coin.upper(), coin.lower()) for coin in news.coins[:5]]
            market_data = await fetch_crypto_prices(coin_ids)
        
        analysis = await generate_ai_analysis(news, market_data)
        analysis_doc = analysis.model_dump()
        analysis_doc['created_at'] = analysis_doc['created_at'].isoformat()
        await db.news_analyses.insert_one(analysis_doc)
        await db.news_articles.update_one({"id": news_id}, {"$set": {"analyzed": True}})
        
        return analysis
    except HTTPException:
        raise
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

# ========================= PAYMENT ENDPOINTS =========================

from payment import (
    create_monobank_invoice,
    activate_premium_subscription,
    check_premium_status,
    verify_monobank_signature
)
from fastapi import Request, Cookie

@api_router.post("/payment/create-invoice")
async def create_payment_invoice(user_id: str = Cookie(None)):
    """Create Monobank invoice for premium subscription"""
    try:
        # Generate user_id if not exists
        if not user_id:
            user_id = str(uuid.uuid4())
        
        # Frontend URL from environment
        frontend_url = os.environ.get('REACT_APP_BACKEND_URL', 'https://ai-news-platform.preview.emergentagent.com')
        redirect_url = f"{frontend_url}/premium/success?user_id={user_id}"
        webhook_url = f"{frontend_url}/api/monobank/webhook"
        
        invoice_data = await create_monobank_invoice(user_id, redirect_url, webhook_url)
        
        return {
            "success": True,
            "invoice": invoice_data,
            "user_id": user_id
        }
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Error creating invoice: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/monobank/webhook")
async def monobank_webhook(request: Request):
    """Handle Monobank payment webhook"""
    try:
        # Get signature from header
        signature = request.headers.get("X-Sign", "")
        body = await request.body()
        
        # Verify signature (in production)
        # is_valid = await verify_monobank_signature(body, signature)
        # if not is_valid:
        #     raise HTTPException(status_code=403, detail="Invalid signature")
        
        # Parse webhook data
        data = await request.json()
        
        logger.info(f"Monobank webhook received: {data}")
        
        # Extract data
        status = data.get("status")
        invoice_id = data.get("invoiceId")
        amount = data.get("amount")
        reference = data.get("reference")  # user_id
        
        # Check status
        if status == "success" and amount and reference:
            # Activate premium
            success = await activate_premium_subscription(db, reference, invoice_id, amount)
            
            if success:
                return {"ok": True, "message": "Premium activated"}
            else:
                return {"ok": False, "message": "Failed to activate premium"}
        
        return {"ok": True, "message": "Webhook received"}
        
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"ok": False, "message": str(e)}

@api_router.get("/user/status")
async def get_user_status(user_id: str = Cookie(None)):
    """Get user premium status"""
    try:
        if not user_id:
            return {"is_premium": False, "premium_until": None}
        
        status = await check_premium_status(db, user_id)
        return status
    except Exception as e:
        logger.error(f"Error getting user status: {e}")
        return {"is_premium": False, "premium_until": None}

@api_router.get("/user/premium")
async def check_premium(user_id: str = Cookie(None)):
    """Check if user has premium access (legacy endpoint)"""
    return await get_user_status(user_id)

app.include_router(api_router)
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()