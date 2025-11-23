"""
News Pipeline Worker v4.0 - State Machine Architecture
Жёсткие этапы обработки: raw_fetched → content_fetched → analyzed → ready_for_front
"""
import asyncio
import logging
import os
import re
import json
import traceback
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
import uuid

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', '')
CRYPTOCOMPARE_API_KEY = os.environ.get('CRYPTOCOMPARE_API_KEY', '')
TELEGRAM_BOT_TOKEN_RU = os.environ.get('TELEGRAM_BOT_TOKEN_RU', '')
TELEGRAM_CHANNEL_RU = os.environ.get('TELEGRAM_CHANNEL_ID_RU', '')
FRONTEND_BASE_URL = "https://nowmarketnow.com"

CYCLE_INTERVAL_SECONDS = 300  # 5 минут
MAX_ARTICLE_AGE_HOURS = 3
MIN_CONTENT_LENGTH = 800  # Минимальная длина полного текста

cycle_counter = 0

# GPT-5.1 SYSTEM PROMPT
SYSTEM_PROMPT = """Ты — финансовый аналитик крипторынка и профессиональный переводчик EN→RU.

Твоя задача для каждой новости:
1) Проанализировать её влияние на крипторынок.
2) Выполнить качественный ПОЛНЫЙ перевод текста с английского на русский.
3) Вернуть результат ТОЛЬКО в виде валидного JSON строго по схеме ниже.

Схема JSON:
{
  "title_ru": "полный заголовок на русском",
  "content_ru": "ПОЛНЫЙ текст статьи на русском (НЕ КРАТКОЕ ИЗЛОЖЕНИЕ!)",
  "summary_ru": "краткое резюме (2-3 предложения) на русском",
  "sentiment": "bullish | bearish | neutral",
  "ai_score": 0-100,
  "risk_level": "low | medium | high",
  "topic_tags": ["BTC", "DeFi"],
  "source_language": "en",
  "reason_short_ru": "краткое объяснение по-русски"
}

КРИТИЧЕСКИ ВАЖНО:
- content_ru ДОЛЖЕН быть ПОЛНЫМ переводом всего текста статьи, НЕ краткое изложение!
- Все поля с _ru ДОЛЖНЫ быть на чистом русском языке (кириллица обязательна)
- Сохраняй тикеры, числа как есть
- НЕ добавляй HTML, только текст
- Отвечай ТОЛЬКО JSON, без лишнего текста"""


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

async def get_last_fetched_at(db, source_name):
    """Получить время последнего сбора"""
    metadata = await db.fetch_metadata.find_one({"source_name": source_name})
    if metadata and metadata.get('last_fetched_at'):
        return datetime.fromisoformat(metadata['last_fetched_at'])
    return datetime.now(timezone.utc) - timedelta(hours=3)


async def update_last_fetched_at(db, source_name):
    """Обновить время последнего сбора"""
    await db.fetch_metadata.update_one(
        {"source_name": source_name},
        {"$set": {
            "last_fetched_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }},
        upsert=True
    )


async def check_duplicate(db, source_url):
    """Проверка дубликата по URL"""
    if source_url:
        existing = await db.news_articles.find_one({"source_url": source_url})
        return existing is not None
    return False


def has_cyrillic(text):
    """Проверка наличия кириллицы"""
    return bool(re.search(r"[А-Яа-я]", text or ""))


# ============================================================================
# STEP 1: FETCH NEW ARTICLES (только заголовки + ссылки)
# ============================================================================

async def fetch_new_articles(db):
    """Сбор новых статей - только заголовки и ссылки, status=raw_fetched"""
    rss_count = await fetch_rss_news(db)
    cc_count = await fetch_cryptocompare_news(db)
    return rss_count + cc_count


async def fetch_rss_news(db):
    """Сбор из RSS источников"""
    import feedparser
    import aiohttp
    from io import BytesIO
    
    rss_sources = [
        {"url": "https://cointelegraph.com/rss", "name": "Cointelegraph"},
        {"url": "https://www.coindesk.com/arc/outboundfeeds/rss/", "name": "CoinDesk"},
        {"url": "https://bitcoinmagazine.com/.rss/full/", "name": "Bitcoin Magazine"},
        {"url": "https://decrypt.co/feed", "name": "Decrypt"}
    ]
    
    new_count = 0
    max_age_cutoff = datetime.now(timezone.utc) - timedelta(hours=MAX_ARTICLE_AGE_HOURS)
    
    for source in rss_sources:
        try:
            last_fetched = await get_last_fetched_at(db, source['name'])
            
            async with aiohttp.ClientSession() as session:
                async with session.get(source['url'], timeout=aiohttp.ClientTimeout(total=15)) as response:
                    if response.status != 200:
                        continue
                    
                    content = await response.read()
                    feed = feedparser.parse(BytesIO(content))
                    
                    for entry in feed.entries[:20]:
                        try:
                            title = entry.get('title', '').strip()
                            source_url = entry.get('link', '').strip()
                            
                            if not title or not source_url:
                                continue
                            
                            # Парсинг даты
                            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                                from time import mktime
                                published_at = datetime.fromtimestamp(mktime(entry.published_parsed), tz=timezone.utc)
                            else:
                                published_at = datetime.now(timezone.utc)
                            
                            # Фильтр: не старше 3 часов
                            if published_at < max_age_cutoff or published_at <= last_fetched:
                                continue
                            
                            # Дедупликация
                            if await check_duplicate(db, source_url):
                                continue
                            
                            # Получить краткое описание (если есть)
                            preview = entry.get('summary', '')[:500]
                            image_url = ''
                            if 'media_content' in entry and entry.media_content:
                                image_url = entry.media_content[0].get('url', '')
                            
                            # Сохранить как raw_fetched (БЕЗ полного контента)
                            news_data = {
                                "id": str(uuid.uuid4()),
                                "title_en": title,
                                "content_en": preview,  # Пока только превью
                                "source_name": source['name'],
                                "source_url": source_url,
                                "image_url": image_url,
                                "published_at": published_at.isoformat(),
                                "fetched_at": datetime.now(timezone.utc).isoformat(),
                                "created_at": datetime.now(timezone.utc).isoformat(),
                                # Новые поля для state machine
                                "status": "raw_fetched",
                                "has_full_content": False,
                                "content_length_ru": 0,
                                # RU поля - пустые
                                "title_ru": "",
                                "content_ru": "",
                                "summary_ru": "",
                                "sentiment": "neutral",
                                "ai_score": 0,
                                "risk_level": "low",
                                "topic_tags": [],
                                "source_language": "en",
                                "reason_short_ru": "",
                                "analyzed": False,
                                "analyzed_at": "",
                                "sent_to_telegram": False,
                                "is_premium_insight": False,
                                "translation_failed": False
                            }
                            
                            await db.news_articles.insert_one(news_data)
                            new_count += 1
                            
                        except Exception as e:
                            logger.error(f"Error processing RSS entry: {e}")
                            continue
            
            await update_last_fetched_at(db, source['name'])
            
        except Exception as e:
            logger.error(f"Failed to fetch RSS from {source['name']}: {e}")
            continue
    
    return new_count


async def fetch_cryptocompare_news(db):
    """Сбор из CryptoCompare API"""
    import aiohttp
    
    if not CRYPTOCOMPARE_API_KEY:
        return 0
    
    try:
        last_fetched = await get_last_fetched_at(db, "CryptoCompare")
        last_fetched_timestamp = int(last_fetched.timestamp())
        
        url = "https://min-api.cryptocompare.com/data/v2/news/"
        params = {
            "api_key": CRYPTOCOMPARE_API_KEY,
            "lTs": last_fetched_timestamp,
            "sortOrder": "latest"
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=15)) as response:
                if response.status != 200:
                    return 0
                
                data = await response.json()
                articles_list = data.get('Data', [])
                
                if not isinstance(articles_list, list):
                    logger.warning(f"CryptoCompare returned non-list Data: {type(articles_list)}")
                    return 0
                
                new_count = 0
                max_age_cutoff = datetime.now(timezone.utc) - timedelta(hours=MAX_ARTICLE_AGE_HOURS)
                
                for article in articles_list[:30]:
                    try:
                        title = article.get('title', '').strip()
                        source_url = article.get('url', '').strip()
                        
                        if not title or not source_url:
                            continue
                        
                        published_timestamp = article.get('published_on', 0)
                        if published_timestamp == 0:
                            continue
                            
                        published_at = datetime.fromtimestamp(published_timestamp, tz=timezone.utc)
                        
                        if published_at < max_age_cutoff:
                            continue
                        
                        if await check_duplicate(db, source_url):
                            continue
                        
                        preview = article.get('body', '').strip()[:500]
                        image_url = article.get('imageurl', '')
                        
                        source_info = article.get('source_info')
                        source_name = source_info.get('name', 'CryptoCompare') if isinstance(source_info, dict) else 'CryptoCompare'
                        
                        news_data = {
                            "id": str(uuid.uuid4()),
                            "title_en": title,
                            "content_en": preview,
                            "source_name": source_name,
                            "source_url": source_url,
                            "image_url": image_url,
                            "published_at": published_at.isoformat(),
                            "fetched_at": datetime.now(timezone.utc).isoformat(),
                            "created_at": datetime.now(timezone.utc).isoformat(),
                            "status": "raw_fetched",
                            "has_full_content": False,
                            "content_length_ru": 0,
                            "title_ru": "",
                            "content_ru": "",
                            "summary_ru": "",
                            "sentiment": "neutral",
                            "ai_score": 0,
                            "risk_level": "low",
                            "topic_tags": [],
                            "source_language": "en",
                            "reason_short_ru": "",
                            "analyzed": False,
                            "analyzed_at": "",
                            "sent_to_telegram": False,
                            "is_premium_insight": False,
                            "translation_failed": False
                        }
                        
                        await db.news_articles.insert_one(news_data)
                        new_count += 1
                        
                    except Exception as e:
                        logger.error(f"Error processing CryptoCompare article: {e}")
                        continue
                
                await update_last_fetched_at(db, "CryptoCompare")
                return new_count
                
    except Exception as e:
        logger.error(f"CryptoCompare fetch failed: {e}")
        return 0


# ============================================================================
# STEP 2: FETCH FULL CONTENT (скрейпинг полного текста)
# ============================================================================

async def scrape_full_article(url):
    """Скрейпинг полного текста статьи"""
    try:
        import aiohttp
        from bs4 import BeautifulSoup
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as response:
                if response.status != 200:
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, 'lxml')
                
                # Удалить мусор
                for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe']):
                    tag.decompose()
                
                # Попытка найти основной контент
                article = soup.find('article') or soup.find('div', class_=lambda x: x and ('article' in x.lower() or 'content' in x.lower() or 'post' in x.lower()))
                
                if article:
                    paragraphs = article.find_all('p')
                    if len(paragraphs) >= 3:
                        text = '\n\n'.join([p.get_text().strip() for p in paragraphs if len(p.get_text().strip()) > 30])
                        if len(text) >= MIN_CONTENT_LENGTH:
                            return text[:15000]  # Ограничение для токенов
                
                # Fallback: все параграфы на странице
                all_p = soup.find_all('p')
                text = '\n\n'.join([p.get_text().strip() for p in all_p if len(p.get_text().strip()) > 30])
                if len(text) >= MIN_CONTENT_LENGTH:
                    return text[:15000]
                
                return None
                
    except Exception as e:
        logger.debug(f"Scraping failed for {url}: {e}")
        return None


async def fetch_full_content_batch(db):
    """Вытащить полный текст для статей со status=raw_fetched"""
    cursor = db.news_articles.find({"status": "raw_fetched"}).limit(10)
    articles = await cursor.to_list(length=10)
    
    if not articles:
        return 0
    
    logger.info(f"📄 Fetching full content for {len(articles)} articles...")
    
    success_count = 0
    
    for article in articles:
        try:
            source_url = article.get('source_url', '')
            if not source_url:
                await db.news_articles.update_one(
                    {"id": article['id']},
                    {"$set": {"status": "failed", "translation_failed": True}}
                )
                continue
            
            # Скрейпинг полного текста
            full_text = await scrape_full_article(source_url)
            
            if full_text and len(full_text) >= MIN_CONTENT_LENGTH:
                # Успешно получили полный текст
                await db.news_articles.update_one(
                    {"id": article['id']},
                    {"$set": {
                        "content_en": full_text,
                        "status": "content_fetched",
                        "has_full_content": True
                    }}
                )
                success_count += 1
                logger.info(f"✅ Full content fetched for: {article.get('title_en', '')[:60]}...")
            else:
                # Не удалось получить полный текст или он слишком короткий
                await db.news_articles.update_one(
                    {"id": article['id']},
                    {"$set": {
                        "status": "failed",
                        "has_full_content": False,
                        "translation_failed": True
                    }}
                )
                logger.warning(f"❌ Short content (<{MIN_CONTENT_LENGTH}) for: {article.get('title_en', '')[:60]}...")
                
        except Exception as e:
            logger.error(f"Error fetching content for {article.get('id')}: {e}")
            await db.news_articles.update_one(
                {"id": article['id']},
                {"$set": {"status": "failed", "translation_failed": True}}
            )
    
    return success_count


# ============================================================================
# STEP 3: ANALYZE WITH GPT-5.1 (только для content_fetched)
# ============================================================================

async def call_gpt51(system_prompt, user_payload, retry_note=""):
    """Вызов GPT-5.1"""
    from openai import OpenAI
    
    client = OpenAI(api_key=OPENAI_API_KEY)
    
    user_text = json.dumps(user_payload, ensure_ascii=False, indent=2)
    if retry_note:
        user_text += f"\n\n{retry_note}"
    
    response = client.chat.completions.create(
        model="gpt-5.1",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text}
        ],
        temperature=0.7,
        max_completion_tokens=3000
    )
    
    return response.choices[0].message.content


async def analyze_with_gpt51_batch(db):
    """Анализ статей со status=content_fetched"""
    cursor = db.news_articles.find({
        "status": "content_fetched",
        "has_full_content": True
    }).limit(5)
    
    articles = await cursor.to_list(length=5)
    
    if not articles:
        return 0
    
    logger.info(f"🤖 Analyzing {len(articles)} articles with GPT-5.1...")
    
    analyzed_count = 0
    
    for article in articles:
        try:
            title_en = article.get('title_en', '')
            content_en = article.get('content_en', '')
            
            if not title_en or len(content_en) < MIN_CONTENT_LENGTH:
                await db.news_articles.update_one(
                    {"id": article['id']},
                    {"$set": {"status": "failed", "translation_failed": True}}
                )
                continue
            
            # Подготовка запроса
            user_payload = {
                "title": title_en,
                "content": content_en,
                "source": article.get('source_name', '')
            }
            
            # Попытка 1
            raw_response = await call_gpt51(SYSTEM_PROMPT, user_payload)
            raw_response = raw_response.strip()
            if raw_response.startswith("```json"):
                raw_response = raw_response[7:]
            if raw_response.startswith("```"):
                raw_response = raw_response[3:]
            if raw_response.endswith("```"):
                raw_response = raw_response[:-3]
            raw_response = raw_response.strip()
            
            try:
                analysis = json.loads(raw_response)
            except json.JSONDecodeError:
                # Попытка 2 с подсказкой
                logger.warning(f"JSON parse error, retrying with hint...")
                retry_note = "⚠️ ПРЕДЫДУЩИЙ ОТВЕТ БЫЛ НЕВАЛИДНЫМ JSON! Верни ТОЛЬКО валидный JSON без лишнего текста!"
                raw_response = await call_gpt51(SYSTEM_PROMPT, user_payload, retry_note)
                raw_response = raw_response.strip()
                if raw_response.startswith("```json"):
                    raw_response = raw_response[7:]
                if raw_response.startswith("```"):
                    raw_response = raw_response[3:]
                if raw_response.endswith("```"):
                    raw_response = raw_response[:-3]
                raw_response = raw_response.strip()
                analysis = json.loads(raw_response)
            
            # Валидация перевода
            title_ru = analysis.get('title_ru', '')
            content_ru = analysis.get('content_ru', '')
            summary_ru = analysis.get('summary_ru', '')
            
            if not has_cyrillic(title_ru) or not has_cyrillic(content_ru) or len(content_ru) < MIN_CONTENT_LENGTH:
                # Попытка 2 с явным требованием перевода
                logger.warning(f"Translation validation failed, retrying...")
                retry_note = "⚠️ КРИТИЧЕСКИ ВАЖНО: Все поля с _ru ДОЛЖНЫ содержать ПОЛНЫЙ РУССКИЙ ТЕКСТ! Переведи ВЕСЬ content на русский, НЕ краткое изложение!"
                raw_response = await call_gpt51(SYSTEM_PROMPT, user_payload, retry_note)
                raw_response = raw_response.strip()
                if raw_response.startswith("```json"):
                    raw_response = raw_response[7:]
                if raw_response.startswith("```"):
                    raw_response = raw_response[3:]
                if raw_response.endswith("```"):
                    raw_response = raw_response[:-3]
                raw_response = raw_response.strip()
                analysis = json.loads(raw_response)
                
                title_ru = analysis.get('title_ru', '')
                content_ru = analysis.get('content_ru', '')
                summary_ru = analysis.get('summary_ru', '')
            
            # Финальная проверка
            if not has_cyrillic(title_ru) or not has_cyrillic(content_ru) or len(content_ru) < MIN_CONTENT_LENGTH:
                # Провал после 2 попыток
                await db.news_articles.update_one(
                    {"id": article['id']},
                    {"$set": {"status": "failed", "translation_failed": True}}
                )
                logger.error(f"❌ Translation failed after 2 attempts: {title_en[:60]}...")
                continue
            
            # Успешный анализ и перевод
            await db.news_articles.update_one(
                {"id": article['id']},
                {"$set": {
                    "title_ru": title_ru,
                    "content_ru": content_ru,
                    "summary_ru": summary_ru,
                    "content_length_ru": len(content_ru),
                    "sentiment": analysis.get('sentiment', 'neutral'),
                    "ai_score": analysis.get('ai_score', 0),
                    "risk_level": analysis.get('risk_level', 'medium'),
                    "topic_tags": analysis.get('topic_tags', []),
                    "source_language": analysis.get('source_language', 'en'),
                    "reason_short_ru": analysis.get('reason_short_ru', ''),
                    "status": "analyzed",
                    "analyzed": True,
                    "analyzed_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            
            analyzed_count += 1
            sentiment = analysis.get('sentiment', 'neutral')
            ai_score = analysis.get('ai_score', 0)
            logger.info(f"✅ [{sentiment}] score={ai_score} | {title_en[:50]}...")
            
        except Exception as e:
            logger.error(f"Failed to analyze {article.get('id')}: {e}")
            traceback.print_exc()
            await db.news_articles.update_one(
                {"id": article['id']},
                {"$set": {"status": "failed", "translation_failed": True}}
            )
    
    return analyzed_count


# ============================================================================
# STEP 4: MARK AS READY FOR FRONT
# ============================================================================

async def mark_ready_for_front(db):
    """Пометить статьи как ready_for_front если прошли все проверки"""
    cursor = db.news_articles.find({"status": "analyzed"})
    articles = await cursor.to_list(length=100)
    
    marked_count = 0
    
    for article in articles:
        content_length_ru = article.get('content_length_ru', 0)
        ai_score = article.get('ai_score', 0)
        
        if content_length_ru >= MIN_CONTENT_LENGTH and ai_score is not None:
            await db.news_articles.update_one(
                {"id": article['id']},
                {"$set": {"status": "ready_for_front"}}
            )
            marked_count += 1
    
    if marked_count > 0:
        logger.info(f"✅ Marked {marked_count} articles as ready_for_front")
    
    return marked_count


# ============================================================================
# STEP 5: PUBLISH TO TELEGRAM (ссылки на домен)
# ============================================================================

async def publish_to_telegram(db):
    """Отправка в Telegram со ссылками на nowmarketnow.com"""
    if not TELEGRAM_BOT_TOKEN_RU or not TELEGRAM_CHANNEL_RU:
        return 0
    
    import aiohttp
    
    # Только ready_for_front со score >= 40
    cursor = db.news_articles.find({
        "status": "ready_for_front",
        "sent_to_telegram": False,
        "ai_score": {"$gte": 40}
    }).limit(5)
    
    articles = await cursor.to_list(length=5)
    
    posted_count = 0
    
    for article in articles:
        try:
            article_id = article.get('id')
            title_ru = article.get('title_ru', '')
            summary_ru = article.get('summary_ru', '')
            sentiment = article.get('sentiment', 'neutral')
            ai_score = article.get('ai_score', 0)
            risk_level = article.get('risk_level', 'medium')
            
            # Ссылка на НАШ сайт, а не на источник!
            article_url = f"{FRONTEND_BASE_URL}/news/{article_id}"
            
            # Эмодзи
            sentiment_emoji = {"bullish": "🟢", "bearish": "🔴", "neutral": "🟡"}.get(sentiment, "⚪")
            risk_emoji = {"high": "🚨", "medium": "⚠️", "low": "✅"}.get(risk_level, "⚠️")
            
            # Формирование сообщения
            message = f"{sentiment_emoji} **{title_ru}**\n\n"
            message += f"{summary_ru}\n\n"
            message += f"📊 AI Score: {ai_score}/100\n"
            message += f"{risk_emoji} Risk: {risk_level}\n\n"
            message += f"🔗 [Читать полностью]({article_url})"
            
            # Отправка
            url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN_RU}/sendMessage"
            payload = {
                "chat_id": TELEGRAM_CHANNEL_RU,
                "text": message,
                "parse_mode": "Markdown",
                "disable_web_page_preview": False
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    if response.status == 200:
                        await db.news_articles.update_one(
                            {"id": article_id},
                            {"$set": {"sent_to_telegram": True}}
                        )
                        posted_count += 1
                        logger.info(f"📱 Posted to Telegram: {title_ru[:50]}...")
                    else:
                        error_text = await response.text()
                        logger.error(f"Telegram API error {response.status}: {error_text}")
                        
        except Exception as e:
            logger.error(f"Failed to send to Telegram: {e}")
            continue
    
    return posted_count


# ============================================================================
# STEP 6: UPDATE PREMIUM INSIGHTS (только ai_score)
# ============================================================================

async def update_premium_insights(db):
    """Обновление Premium Insights - топ-6 по ai_score за 24 часа"""
    try:
        # Сбросить предыдущие
        await db.news_articles.update_many(
            {"is_premium_insight": True},
            {"$set": {"is_premium_insight": False}}
        )
        
        # Топ-6 за 24 часа (только ready_for_front)
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
        
        cursor = db.news_articles.find({
            "status": "ready_for_front",
            "published_at": {"$gte": cutoff},
            "ai_score": {"$ne": None}
        }).sort([("ai_score", -1), ("published_at", -1)]).limit(6)
        
        top_articles = await cursor.to_list(length=6)
        
        for article in top_articles:
            await db.news_articles.update_one(
                {"id": article['id']},
                {"$set": {"is_premium_insight": True}}
            )
        
        logger.info(f"💎 Premium Insights updated: {len(top_articles)} articles")
        
    except Exception as e:
        logger.error(f"Failed to update premium insights: {e}")


# ============================================================================
# MAIN PIPELINE CYCLE
# ============================================================================

async def pipeline_cycle(db):
    """Один цикл пайплайна"""
    global cycle_counter
    cycle_counter += 1
    
    logger.info("=" * 60)
    logger.info(f"🔄 CYCLE #{cycle_counter} START")
    
    # Step 1: Fetch new articles (только заголовки)
    logger.info("📰 Step 1: Fetching new articles (headers only)...")
    new_articles = await fetch_new_articles(db)
    logger.info(f"✅ Fetched {new_articles} new articles (status=raw_fetched)")
    
    # Step 2: Fetch full content (скрейпинг)
    logger.info("📄 Step 2: Fetching full content...")
    full_content_count = await fetch_full_content_batch(db)
    logger.info(f"✅ Fetched full content: {full_content_count} articles (status=content_fetched)")
    
    # Step 3: Analyze with GPT-5.1
    logger.info("🤖 Step 3: Analyzing with GPT-5.1...")
    analyzed_count = await analyze_with_gpt51_batch(db)
    logger.info(f"✅ Analyzed: {analyzed_count} articles (status=analyzed)")
    
    # Step 4: Mark as ready_for_front
    logger.info("✔️ Step 4: Marking as ready_for_front...")
    ready_count = await mark_ready_for_front(db)
    logger.info(f"✅ Ready for front: {ready_count} articles")
    
    # Step 5: Publish to Telegram
    logger.info("📱 Step 5: Publishing to Telegram...")
    posted_count = await publish_to_telegram(db)
    logger.info(f"✅ Posted to Telegram: {posted_count} articles")
    
    # Step 6: Premium Insights (раз в час)
    if cycle_counter % 12 == 0:
        logger.info("💎 Step 6: Updating Premium Insights...")
        await update_premium_insights(db)
    
    logger.info(f"📊 CYCLE #{cycle_counter} COMPLETE")
    logger.info(f"💤 Sleeping for {CYCLE_INTERVAL_SECONDS}s...")


async def main():
    """Главная функция"""
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    logger.info("🚀 News Pipeline Worker v4.0 (State Machine) starting...")
    logger.info(f"⏰ Cycle interval: {CYCLE_INTERVAL_SECONDS}s")
    logger.info(f"📅 Max article age: {MAX_ARTICLE_AGE_HOURS}h")
    logger.info(f"📏 Min content length: {MIN_CONTENT_LENGTH} chars")
    logger.info(f"🌐 Frontend URL: {FRONTEND_BASE_URL}")
    
    while True:
        try:
            await pipeline_cycle(db)
            await asyncio.sleep(CYCLE_INTERVAL_SECONDS)
        except KeyboardInterrupt:
            logger.info("⛔ Shutting down...")
            break
        except Exception as e:
            logger.error(f"❌ Cycle failed: {e}")
            traceback.print_exc()
            await asyncio.sleep(60)


if __name__ == "__main__":
    asyncio.run(main())
