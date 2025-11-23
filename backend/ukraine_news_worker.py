"""
Ukraine News Worker - збирає новини про Україну з іноземних джерел
Моніторинг кожні 10 хвилин, переклад українською, публікація в Telegram
"""
import asyncio
import os
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional
import feedparser
import requests
from motor.motor_asyncio import AsyncIOMotorClient
from openai import OpenAI
from newspaper import Article

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Environment variables
MONGO_URL = os.environ.get('MONGO_URL')
DB_NAME = os.environ.get('DB_NAME', 'news-pipeline-test_database')
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN_RU')  # Використовуємо той самий токен
TELEGRAM_CHANNEL_ID = '@nownewnow'  # Username каналу

# OpenAI client
openai_client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

# RSS Feeds іноземних джерел про Україну
RSS_SOURCES = [
    # Новинні агенції
    {'url': 'https://www.reuters.com/world/europe/', 'name': 'Reuters', 'language': 'en'},
    {'url': 'https://apnews.com/hub/russia-ukraine', 'name': 'Associated Press', 'language': 'en'},
    {'url': 'https://www.bloomberg.com/europe', 'name': 'Bloomberg', 'language': 'en'},
    
    # Британські ЗМІ
    {'url': 'https://feeds.bbci.co.uk/news/world/europe/rss.xml', 'name': 'BBC', 'language': 'en'},
    {'url': 'https://www.theguardian.com/world/ukraine/rss', 'name': 'The Guardian', 'language': 'en'},
    {'url': 'https://www.ft.com/world/europe', 'name': 'Financial Times', 'language': 'en'},
    {'url': 'https://feeds.skynews.com/feeds/rss/world.xml', 'name': 'Sky News', 'language': 'en'},
    
    # Американські ЗМІ
    {'url': 'https://rss.nytimes.com/services/xml/rss/nyt/Europe.xml', 'name': 'New York Times', 'language': 'en'},
    {'url': 'https://edition.cnn.com/services/rss/', 'name': 'CNN International', 'language': 'en'},
    {'url': 'https://www.washingtonpost.com/world/?outputType=rss', 'name': 'Washington Post', 'language': 'en'},
    {'url': 'https://www.wsj.com/xml/rss/3_7085.xml', 'name': 'Wall Street Journal', 'language': 'en'},
    
    # Міжнародні
    {'url': 'https://www.aljazeera.com/xml/rss/all.xml', 'name': 'Al Jazeera', 'language': 'en'},
    {'url': 'https://www.politico.eu/feed/', 'name': 'Politico Europe', 'language': 'en'},
    {'url': 'https://www.euronews.com/rss', 'name': 'Euronews', 'language': 'en'},
    {'url': 'https://rss.dw.com/xml/rss-en-all', 'name': 'Deutsche Welle', 'language': 'en'},
    {'url': 'https://www.france24.com/en/rss', 'name': 'France24', 'language': 'en'},
    {'url': 'https://www.economist.com/europe/rss.xml', 'name': 'The Economist', 'language': 'en'},
]

# MongoDB connection
mongo_client = None
db = None

async def init_db():
    """Initialize database connection"""
    global mongo_client, db
    mongo_client = AsyncIOMotorClient(MONGO_URL)
    db = mongo_client[DB_NAME]
    logger.info("✓ MongoDB connected")

def send_telegram_message(text: str) -> bool:
    """Send message to Telegram channel"""
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            'chat_id': TELEGRAM_CHANNEL_ID,
            'text': text,
            'parse_mode': 'HTML',
            'disable_web_page_preview': False
        }
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        logger.info(f"✓ Message sent to Telegram")
        return True
    except Exception as e:
        logger.error(f"✗ Telegram error: {e}")
        return False

def extract_full_article(url: str) -> Optional[str]:
    """Extract full article text from URL using newspaper3k"""
    try:
        # Configure article with headers to avoid blocking
        article = Article(url)
        article.config.browser_user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        article.config.request_timeout = 10
        
        article.download()
        article.parse()
        
        full_text = article.text
        
        # Validate we got meaningful content
        if full_text and len(full_text) > 200:
            logger.info(f"✓ Extracted {len(full_text)} characters from article")
            return full_text
        else:
            logger.warning(f"⚠ Article too short: {len(full_text) if full_text else 0} chars")
            return None
            
    except Exception as e:
        logger.error(f"✗ Article extraction failed: {e}")
        return None

def translate_and_summarize(title: str, description: str, url: str) -> Optional[dict]:
    """Translate article to Ukrainian - full text from source"""
    if not openai_client:
        return None
    
    try:
        # First, try to extract full article
        full_article = extract_full_article(url)
        
        # If extraction failed, use description as fallback
        if not full_article:
            logger.warning(f"Using RSS description as fallback")
            full_article = description
        
        # Combine title and article
        full_text = f"{title}\n\n{full_article}"
        
        # Limit text length for translation (OpenAI token limits)
        max_chars = 3000
        if len(full_text) > max_chars:
            full_text = full_text[:max_chars] + "..."
        
        # Create prompt for translation
        prompt = f"""Переклади цю новину англійською українською мовою повністю. Не скорочуй, переклади все.

Текст:
{full_text}

Поверни результат у форматі:
ЗАГОЛОВОК: [переклад заголовку]
ТЕКСТ: [повний переклад всього тексту новини]"""

        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Ти професійний перекладач новин. Перекладай точно і повністю українською мовою, нічого не скорочуй."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=2000,
            temperature=0.3
        )
        
        result = response.choices[0].message.content.strip()
        
        # Parse result
        lines = result.split('\n')
        translated_title = ""
        translated_text = ""
        current_section = ""
        
        for line in lines:
            if line.startswith('ЗАГОЛОВОК:'):
                translated_title = line.replace('ЗАГОЛОВОК:', '').strip()
                current_section = "title"
            elif line.startswith('ТЕКСТ:'):
                translated_text = line.replace('ТЕКСТ:', '').strip()
                current_section = "text"
            elif line.strip() and current_section == "text":
                translated_text += '\n' + line.strip()
        
        if not translated_title:
            translated_title = title
        if not translated_text:
            translated_text = description
        
        return {
            'title': translated_title,
            'text': translated_text.strip()
        }
        
    except Exception as e:
        logger.error(f"Translation error: {e}")
        return None

def format_telegram_post(article: dict, source_name: str) -> str:
    """Format article for Telegram post - if long, add spoiler with full text"""
    title = article.get('title', 'Без заголовка')
    text = article.get('text', '')
    url = article.get('url', '')
    
    # Check if text is too long (more than 600 characters)
    if len(text) > 600:
        # Show first part + "Read more" in spoiler with full text
        short_text = text[:550] + '...'
        
        post = f"🇺🇦 <b>{title}</b>\n\n"
        post += f"{short_text}\n\n"
        post += f"<b>📖 Читати повністю:</b>\n"
        post += f"<tg-spoiler>{text}</tg-spoiler>\n\n"
    else:
        # Short text - show as is
        post = f"🇺🇦 <b>{title}</b>\n\n"
        post += f"{text}\n\n"
    
    post += f"📰 <i>Джерело: {source_name}</i>\n"
    post += f"🔗 <a href='{url}'>Читати оригінал</a>"
    
    return post

def format_telegram_post_simple(title: str, text: str, url: str, source_name: str) -> str:
    """Format article for Telegram - simple, full text, no spoilers"""
    post = f"🇺🇦 <b>{title}</b>\n\n"
    post += f"{text}\n\n"
    post += f"📰 <i>Джерело: {source_name}</i>\n"
    post += f"🔗 <a href='{url}'>Читати оригінал</a>"
    return post


def check_ukraine_relevance(title: str, description: str) -> bool:
    """Check if article is about Ukraine"""
    text = (title + ' ' + description).lower()
    keywords = ['ukraine', 'ukrainian', 'kyiv', 'kiev', 'zelenskiy', 'zelensky', 'russia', 'russian']
    return any(keyword in text for keyword in keywords)

async def fetch_and_post_news():
    """Main function to fetch and post Ukraine news with AI filtering"""
    logger.info("🇺🇦 Starting Ukraine news fetch cycle with AI filter...")
    
    from ukraine_news_ai_filter import group_articles_by_event, is_event_important
    
    # Step 1: Collect all articles from all sources
    all_articles = []
    
    for source in RSS_SOURCES:
        try:
            logger.info(f"Fetching from {source['name']}...")
            
            feed = feedparser.parse(source['url'])
            
            for entry in feed.entries[:5]:  # Top 5 from each source
                title = entry.get('title', '')
                description = entry.get('summary', entry.get('description', ''))
                link = entry.get('link', '')
                published = entry.get('published_parsed', None)
                
                # Check news age - only last 3 hours
                if published:
                    from time import mktime
                    published_dt = datetime.fromtimestamp(mktime(published), tz=timezone.utc)
                    news_age = datetime.now(timezone.utc) - published_dt
                    if news_age > timedelta(hours=3):
                        continue
                
                # Check if about Ukraine
                if not check_ukraine_relevance(title, description):
                    continue
                
                # Check if already posted
                posted_recently = await db.ukraine_news.find_one({
                    'url': link,
                    'posted_at': {'$gt': datetime.now(timezone.utc) - timedelta(hours=24)}
                })
                
                if posted_recently:
                    continue
                
                # Add to collection for AI processing
                all_articles.append({
                    'title': title,
                    'description': description,
                    'url': link,
                    'source': source['name']
                })
                
        except Exception as e:
            logger.error(f"Error fetching {source['name']}: {e}")
            continue
    
    # Step 2: Group articles by events using AI
    logger.info(f"📊 Collected {len(all_articles)} articles, grouping by events...")
    
    if not all_articles:
        logger.info("✓ No new articles found")
        return
    
    events = group_articles_by_event(all_articles, openai_client)
    logger.info(f"📊 Grouped into {len(events)} unique events")
    
    # Step 3: Filter and post important events (limit to 2-3 per cycle)
    posted_count = 0
    filtered_count = 0
    max_posts_per_cycle = 3
    
    for event in events:
        # Stop if we've reached the limit
        if posted_count >= max_posts_per_cycle:
            logger.info(f"⚠ Reached limit of {max_posts_per_cycle} posts per cycle")
            break
        
        best_article = event['best_article']
        event_summary = event.get('event_summary', '')
        
        # Check if event is important
        is_important, reason = is_event_important(best_article, openai_client)
        
        if not is_important:
            logger.info(f"⊘ Filtered: {event_summary[:60]}... - {reason}")
            filtered_count += 1
            continue
        
        logger.info(f"✓ Important event: {event_summary[:60]}... - {reason}")
        
        # Translate and post
        translated = translate_and_summarize(
            best_article['title'], 
            best_article['description'],
            best_article['url']
        )
        
        if not translated:
            logger.warning(f"Failed to translate: {best_article['title']}")
            continue
        
        # Format post (full text, no spoilers)
        telegram_post = format_telegram_post_simple(
            translated['title'],
            translated['text'],
            best_article['url'],
            best_article['source']
        )
        
        # Send to Telegram
        if send_telegram_message(telegram_post):
            posted_count += 1
            
            # Save all article URLs from this event to avoid duplicates
            for article in event['all_articles']:
                await db.ukraine_news.insert_one({
                    'url': article['url'],
                    'source': article['source'],
                    'event_summary': event_summary,
                    'posted_at': datetime.now(timezone.utc),
                    'telegram_channel': TELEGRAM_CHANNEL_ID
                })
            
            logger.info(f"✓ Posted {posted_count}/{max_posts_per_cycle}: {translated['title'][:50]}...")
            await asyncio.sleep(5)  # Small delay between posts
    
    logger.info(f"✓ Cycle complete: {len(all_articles)} articles, {len(events)} events, {posted_count} posted, {filtered_count} filtered")

async def send_welcome_message():
    """Send welcome message to channel"""
    welcome = """🇺🇦 <b>Вітаємо в каналі новин про Україну!</b>

Цей канал автоматично збирає та перекладає найважливіші новини про Україну з провідних світових ЗМІ:

📰 <b>Джерела:</b>
• Reuters, Associated Press, Bloomberg
• BBC, The Guardian, Financial Times
• New York Times, CNN International
• Al Jazeera, Politico Europe
• Euronews, Deutsche Welle, France24

🤖 <b>Як це працює:</b>
• Моніторинг новин кожні 10 хвилин
• Автоматичний переклад українською
• Тільки перевірені іноземні джерела
• Скорочення великих статей для зручності

🔍 <b>Незалежність:</b>
Канал повністю автоматизований, без людського втручання. Всі новини - з офіційних іноземних джерел з високою репутацією.

📢 Слідкуйте за світовими новинами про Україну!"""

    send_telegram_message(welcome)
    logger.info("✓ Welcome message sent")

async def main():
    """Main worker loop"""
    await init_db()
    
    logger.info("🇺🇦 Ukraine News Worker started - checking every 5 minutes")
    
    while True:
        try:
            await fetch_and_post_news()
            logger.info("💤 Sleeping for 5 minutes...")
            await asyncio.sleep(300)  # 5 minutes
            
        except Exception as e:
            logger.error(f"Worker error: {e}")
            await asyncio.sleep(60)

if __name__ == "__main__":
    asyncio.run(main())
