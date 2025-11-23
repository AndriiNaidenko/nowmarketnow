"""
Premium Insights Worker - оновлює топ новини кожну годину
Логіка:
1. Знаходить всі новини з top_score >= 90 (топові аналітичні матеріали)
2. Сортує за top_score (найвищий першим)
3. Якщо top_score однаковий - бере новіші новини
4. Зберігає топ-6 в окрему колекцію premium_insights
"""
import asyncio
import logging
import os
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Load environment
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(env_path)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')
UPDATE_INTERVAL_SECONDS = 900  # 15 хвилин (більш динамічно)
TOP_INSIGHTS_COUNT = 6  # Топ-6 для Premium Insights Page
PREMIUM_SCORE_THRESHOLD = 90  # Мінімальний score для Premium Insights


async def update_heartbeat(db):
    """Update worker heartbeat in system_status collection"""
    try:
        await db.system_status.update_one(
            {"_id": "premium_insights_worker"},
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


async def update_premium_insights(db):
    """
    Оновлює список Premium Insights
    Логіка відбору:
    - Тільки новини з top_score >= 90 (топові аналітичні матеріали)
    - Сортування за top_score (від найвищого до найнижчого)
    - Якщо top_score однаковий - бере новіші (created_at DESC)
    - Зберігає топ-6 в окрему колекцію
    """
    try:
        logger.info("🔄 Оновлення Premium Insights...")
        
        # Знайти всі проаналізовані та опубліковані новини за останні 48 годин
        last_48h = (datetime.now(timezone.utc) - timedelta(hours=48)).isoformat()
        
        # Сортування: спочатку за top_score (DESC), потім за created_at (DESC)
        top_news = await db.news_articles.find(
            {
                "is_published": True,
                "analyzed": True,
                "top_score": {"$gte": PREMIUM_SCORE_THRESHOLD},  # Тільки score >= 80
                "created_at": {"$gte": last_48h}
            }
        ).sort([
            ("top_score", -1),    # Найвищий score першим
            ("created_at", -1)    # Якщо score однаковий - новіші першими
        ]).limit(TOP_INSIGHTS_COUNT).to_list(TOP_INSIGHTS_COUNT)
        
        if not top_news:
            logger.warning("⚠️ Не знайдено новин для Premium Insights")
            return
        
        # Очистити стару колекцію
        await db.premium_insights.delete_many({})
        
        # Скинути флаг is_premium_insight для всіх старих новин
        await db.news_articles.update_many(
            {"is_premium_insight": True},
            {"$set": {"is_premium_insight": False}}
        )
        
        # Додати нові insights з додатковою інформацією
        insights_to_insert = []
        for i, news in enumerate(top_news, 1):
            insight = {
                **news,
                "insight_rank": i,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            insights_to_insert.append(insight)
        
        if insights_to_insert:
            await db.premium_insights.insert_many(insights_to_insert)
            
            # Помітити ці новини як Premium Insights в основній колекції
            premium_ids = [insight['id'] for insight in insights_to_insert]
            await db.news_articles.update_many(
                {"id": {"$in": premium_ids}},
                {"$set": {"is_premium_insight": True}}
            )
            
            logger.info(f"✅ Premium Insights оновлено: {len(insights_to_insert)} новин")
            
            # Лог топ новин
            for insight in insights_to_insert:
                title = insight.get('title', insight.get('title_en', 'No title'))[:50]
                score = insight.get('top_score')
                logger.info(f"   #{insight['insight_rank']} [score={score}] {title}...")
        
    except Exception as e:
        logger.error(f"❌ Помилка оновлення Premium Insights: {e}", exc_info=True)


async def main():
    """Головний цикл worker'а"""
    logger.info("🚀 Premium Insights Worker запущено")
    logger.info(f"   Інтервал оновлення: {UPDATE_INTERVAL_SECONDS}s ({UPDATE_INTERVAL_SECONDS/3600}h)")
    logger.info(f"   Кількість insights: {TOP_INSIGHTS_COUNT}")
    
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    # Перевірка підключення
    try:
        await client.admin.command('ping')
        logger.info("✓ Підключено до MongoDB")
    except Exception as e:
        logger.error(f"❌ Не вдалося підключитися до MongoDB: {e}")
        return
    
    # Перше оновлення відразу
    await update_premium_insights(db)
    
    # Основний цикл
    while True:
        try:
            # Update heartbeat
            await update_heartbeat(db)
            
            logger.info(f"💤 Очікування {UPDATE_INTERVAL_SECONDS}s до наступного оновлення...")
            await asyncio.sleep(UPDATE_INTERVAL_SECONDS)
            
            # Update heartbeat before processing
            await update_heartbeat(db)
            
            await update_premium_insights(db)
            
        except Exception as e:
            logger.error(f"❌ Помилка в циклі worker'а: {e}", exc_info=True)
            await asyncio.sleep(60)  # Почекати 1 хвилину перед повторною спробою


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Premium Insights Worker зупинено")
