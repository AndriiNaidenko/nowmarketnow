"""
Telegram Poster Worker - публикует новости в Telegram каналы
1. Срочные посты: мгновенно при 75 <= top_score < 90 (важные новости)
2. Обзорные посты: каждые 3 часа топ-3 новости
3. Premium: top_score >= 90 идут в Premium Insights (не в Telegram)
"""
import asyncio
import logging
import sys
import os
import requests
import random
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Varied headlines for hot news
HOT_NEWS_HEADLINES_RU = [
    "🔥 Важная новость рынка!",
    "⚡️ Критичное событие!",
    "🚨 Внимание: значимая новость!",
    "💥 Прорыв на рынке!",
    "📢 Экстренная новость!",
    "🎯 Ключевое событие дня!",
    "⭐️ Крупная новость!",
    "🌟 Важное обновление рынка!",
    "🔔 Срочная аналитика!",
    "💡 Критичный сигнал рынка!"
]

HOT_NEWS_HEADLINES_EN = [
    "🔥 Important Market News!",
    "⚡️ Critical Event!",
    "🚨 Attention: Significant News!",
    "💥 Market Breakthrough!",
    "📢 Breaking News!",
    "🎯 Key Event of the Day!",
    "⭐️ Major News!",
    "🌟 Important Market Update!",
    "🔔 Urgent Analytics!",
    "💡 Critical Market Signal!"
]

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')
FRONTEND_URL = os.environ.get('FRONTEND_URL', 'https://ai-news-platform.preview.emergentagent.com')

# Telegram config
TELEGRAM_BOT_TOKEN_EN = os.environ.get('TELEGRAM_BOT_TOKEN_EN')
TELEGRAM_CHANNEL_ID_EN = os.environ.get('TELEGRAM_CHANNEL_ID_EN')
TELEGRAM_BOT_TOKEN_RU = os.environ.get('TELEGRAM_BOT_TOKEN_RU')
TELEGRAM_CHANNEL_ID_RU = os.environ.get('TELEGRAM_CHANNEL_ID_RU')

# Worker settings
DIGEST_INTERVAL_HOURS = 3  # Digest every 3 hours
HOT_NEWS_MIN_THRESHOLD = 75    # Minimum score for Telegram (75-89 range)
HOT_NEWS_MAX_THRESHOLD = 90    # Maximum score for Telegram (90+ goes to Premium)
CHECK_INTERVAL_SECONDS = 60    # Check for new hot news every minute


def send_telegram_message(bot_token, chat_id, text, parse_mode='HTML'):
    """Send message to Telegram channel"""
    try:
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = {
            'chat_id': chat_id,
            'text': text,
            'parse_mode': parse_mode,
            'disable_web_page_preview': True
        }
        
        response = requests.post(url, json=payload, timeout=10)
        
        if response.status_code == 200:
            logger.info(f"✓ Message sent to {chat_id}")
            return True
        else:
            logger.error(f"✗ Failed to send message: {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"✗ Error sending telegram message: {e}")
        return False


def format_hot_news_post(news, language='ru'):
    """Format hot news post (срочные новости) with varied headlines"""
    if language == 'ru':
        # Pick random headline
        headline = random.choice(HOT_NEWS_HEADLINES_RU)
        
        title = news.get('title_ru') or news.get('title_en', 'Без заголовка')
        content = news.get('content_ru') or news.get('content_en', '')
        
        # Truncate content to ~200 chars
        brief = content[:200] + '...' if len(content) > 200 else content
        
        text = f"""<b>{headline}</b>

📰 <b>{title}</b>

{brief}

📊 <b>AI Impact Score:</b> {news.get('top_score', 0)}/100
🎯 <b>Важность:</b> Очень высокая

👉 <a href="{FRONTEND_URL}/news/{news.get('id')}">Читать полностью с AI-анализом</a>

⚡️ Рынок Сейчас | AI-аналитика крипто-рынка"""
    
    else:  # English
        # Pick random headline
        headline = random.choice(HOT_NEWS_HEADLINES_EN)
        
        title = news.get('title_en') or news.get('title_ru', 'No title')
        content = news.get('content_en') or news.get('content_ru', '')
        
        brief = content[:200] + '...' if len(content) > 200 else content
        
        text = f"""<b>{headline}</b>

📰 <b>{title}</b>

{brief}

📊 <b>AI Impact Score:</b> {news.get('top_score', 0)}/100
🎯 <b>Importance:</b> Very High

👉 <a href="{FRONTEND_URL}/news/{news.get('id')}">Read full analysis</a>

⚡️ Market Now | AI-powered crypto analytics"""
    
    return text


def format_digest_post(top_news, language='ru'):
    """Format digest post (обзорные посты топ-3)"""
    if language == 'ru':
        header = "📊 <b>ТОП-3 НОВОСТИ РЫНКА</b>\n\n"
        header += f"<i>Самые важные события за последние 5 часов</i>\n"
        header += "━━━━━━━━━━━━━━━━━\n\n"
        
        medals = ['🥇', '🥈', '🥉']
        posts = []
        
        for i, news in enumerate(top_news[:3]):
            title = news.get('title_ru') or news.get('title_en', 'Без заголовка')
            content = news.get('content_ru') or news.get('content_en', '')
            brief = content[:120] + '...' if len(content) > 120 else content
            
            post = f"""{medals[i]} <b>#{i+1} {title}</b>

💡 {brief}

📊 AI Score: {news.get('top_score', 0)}
👉 <a href="{FRONTEND_URL}/news/{news.get('id')}">Подробнее</a>"""
            
            posts.append(post)
        
        footer = f"""\n━━━━━━━━━━━━━━━━━
⏰ Следующий обзор через 5 часов
⚡️ Рынок Сейчас | @ai_marketnow"""
        
        return header + '\n\n'.join(posts) + footer
    
    else:  # English
        header = "📊 <b>TOP-3 MARKET NEWS</b>\n\n"
        header += f"<i>Most important events in the last 5 hours</i>\n"
        header += "━━━━━━━━━━━━━━━━━\n\n"
        
        medals = ['🥇', '🥈', '🥉']
        posts = []
        
        for i, news in enumerate(top_news[:3]):
            title = news.get('title_en') or news.get('title_ru', 'No title')
            content = news.get('content_en') or news.get('content_ru', '')
            brief = content[:120] + '...' if len(content) > 120 else content
            
            post = f"""{medals[i]} <b>#{i+1} {title}</b>

💡 {brief}

📊 AI Score: {news.get('top_score', 0)}
👉 <a href="{FRONTEND_URL}/news/{news.get('id')}">Read more</a>"""
            
            posts.append(post)
        
        footer = f"""\n━━━━━━━━━━━━━━━━━
⏰ Next digest in 5 hours
⚡️ Market Now | @marketnow_ai"""
        
        return header + '\n\n'.join(posts) + footer


async def post_hot_news(db, news_id):
    """Post hot news to both channels"""
    try:
        news = await db.news_articles.find_one({"id": news_id})
        if not news:
            return False
        
        logger.info(f"🔥 Posting hot news: {news.get('title_en', '')[:50]}...")
        
        # Post to Russian channel
        text_ru = format_hot_news_post(news, 'ru')
        send_telegram_message(TELEGRAM_BOT_TOKEN_RU, TELEGRAM_CHANNEL_ID_RU, text_ru)
        
        # Post to English channel
        text_en = format_hot_news_post(news, 'en')
        send_telegram_message(TELEGRAM_BOT_TOKEN_EN, TELEGRAM_CHANNEL_ID_EN, text_en)
        
        # Mark as posted
        await db.news_articles.update_one(
            {"id": news_id},
            {"$set": {"telegram_posted": True, "telegram_posted_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        return True
        
    except Exception as e:
        logger.error(f"Error posting hot news: {e}")
        return False


async def post_digest(db):
    """Post top-3 digest to both channels"""
    try:
        # Get top-3 news from last 6 hours
        six_hours_ago = datetime.now(timezone.utc) - timedelta(hours=6)
        
        cursor = db.news_articles.find({
            "is_published": True,
            "analyzed": True,
            "created_at": {"$gte": six_hours_ago.isoformat()}
        }).sort("top_score", -1).limit(3)
        
        top_news = await cursor.to_list(length=3)
        
        if len(top_news) < 3:
            logger.info("Not enough news for digest, skipping...")
            return False
        
        logger.info(f"📊 Posting digest with top-{len(top_news)} news")
        
        # Post to Russian channel
        text_ru = format_digest_post(top_news, 'ru')
        send_telegram_message(TELEGRAM_BOT_TOKEN_RU, TELEGRAM_CHANNEL_ID_RU, text_ru)
        
        # Post to English channel
        text_en = format_digest_post(top_news, 'en')
        send_telegram_message(TELEGRAM_BOT_TOKEN_EN, TELEGRAM_CHANNEL_ID_EN, text_en)
        
        # Update status
        await db.system_status.update_one(
            {"_id": "telegram_poster"},
            {"$set": {
                "last_digest_at": datetime.now(timezone.utc).isoformat(),
                "digest_count": len(top_news)
            }},
            upsert=True
        )
        
        return True
        
    except Exception as e:
        logger.error(f"Error posting digest: {e}")
        return False


async def update_heartbeat(db):
    """Update worker heartbeat in system_status collection"""
    try:
        await db.system_status.update_one(
            {"_id": "telegram_poster"},
            {
                "$set": {
                    "last_heartbeat": datetime.now(timezone.utc).isoformat(),
                    "status": "running"
                }
            },
            upsert=True
        )
    except Exception as e:
        logger.error(f"Failed to update heartbeat: {e}")


async def check_hot_news(db):
    """Check for new hot news (75 <= top_score < 90) and post immediately"""
    try:
        # Only post fresh news (last 2 hours)
        two_hours_ago = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
        
        # Find hot news that haven't been posted yet (75-80 range)
        cursor = db.news_articles.find({
            "is_published": True,
            "analyzed": True,
            "top_score": {
                "$gte": HOT_NEWS_MIN_THRESHOLD,
                "$lt": HOT_NEWS_MAX_THRESHOLD
            },
            "telegram_posted": {"$ne": True},
            "created_at": {"$gte": two_hours_ago}  # Only fresh news
        }).sort("created_at", -1)
        
        hot_news = await cursor.to_list(length=5)
        
        for news in hot_news:
            await post_hot_news(db, news['id'])
            await asyncio.sleep(2)  # Small delay between posts
        
        return len(hot_news)
        
    except Exception as e:
        logger.error(f"Error checking hot news: {e}")
        return 0


async def main():
    """Main loop"""
    logger.info("📱 TELEGRAM POSTER WORKER starting...")
    logger.info(f"   Digest interval: {DIGEST_INTERVAL_HOURS} hours")
    logger.info(f"   Hot news range: {HOT_NEWS_MIN_THRESHOLD}-{HOT_NEWS_MAX_THRESHOLD}")
    logger.info(f"   RU Channel: {TELEGRAM_CHANNEL_ID_RU}")
    logger.info(f"   EN Channel: {TELEGRAM_CHANNEL_ID_EN}")
    
    # Validate tokens
    if not all([TELEGRAM_BOT_TOKEN_EN, TELEGRAM_BOT_TOKEN_RU, TELEGRAM_CHANNEL_ID_EN, TELEGRAM_CHANNEL_ID_RU]):
        logger.error("✗ Missing Telegram configuration!")
        sys.exit(1)
    
    # Connect to MongoDB
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    try:
        await db.command('ping')
        logger.info("✓ Connected to MongoDB")
    except Exception as e:
        logger.error(f"✗ Failed to connect to MongoDB: {e}")
        sys.exit(1)
    
    # Main loop - check last digest from DB, not from memory
    while True:
        try:
            # Update heartbeat
            await update_heartbeat(db)
            
            # Check for hot news (every minute)
            hot_count = await check_hot_news(db)
            if hot_count > 0:
                logger.info(f"✓ Posted {hot_count} hot news")
            
            # Check if it's time for digest (check DB for last digest time)
            now = datetime.now(timezone.utc)
            
            # Get last digest time from DB
            status = await db.system_status.find_one({"_id": "telegram_poster"})
            if status and status.get('last_digest_at'):
                last_digest_time = datetime.fromisoformat(status['last_digest_at'])
                time_since_digest = (now - last_digest_time).total_seconds() / 3600
            else:
                # No digest ever posted, post one now
                time_since_digest = DIGEST_INTERVAL_HOURS + 1
            
            if time_since_digest >= DIGEST_INTERVAL_HOURS:
                logger.info(f"⏰ Time for digest! ({time_since_digest:.1f} hours since last)")
                await post_digest(db)
            
            # Wait before next check
            await asyncio.sleep(CHECK_INTERVAL_SECONDS)
            
        except KeyboardInterrupt:
            logger.info("Worker stopped by user")
            break
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            await asyncio.sleep(60)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Worker shutdown")
