"""
Скрипт для пересчета top_score для всех существующих новостей
Обновляет шкалу с 0-36 на 0-100
"""
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')


async def update_all_scores():
    """Пересчитать все top_score для существующих новостей"""
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    print("🔄 Начинаем пересчет top_score для всех новостей...")
    
    # Найти все новости с top_score
    news_list = await db.news_articles.find(
        {"top_score": {"$exists": True, "$gt": 0}}
    ).to_list(length=10000)
    
    print(f"📊 Найдено новостей для обновления: {len(news_list)}")
    
    updated_count = 0
    
    for news in news_list:
        old_score = news.get('top_score', 0)
        
        # Конвертировать из шкалы 0-36 в 0-100
        # Формула: (old_score / 36) * 100
        new_score = round((old_score / 36.0) * 100.0, 1)
        
        # Обновить в БД
        await db.news_articles.update_one(
            {"id": news['id']},
            {"$set": {"top_score": new_score}}
        )
        
        updated_count += 1
        
        if updated_count % 50 == 0:
            print(f"   Обновлено: {updated_count}/{len(news_list)}")
    
    print(f"✅ Успешно обновлено: {updated_count} новостей")
    print("\nПримеры обновлений:")
    
    # Показать несколько примеров
    sample_news = await db.news_articles.find(
        {"top_score": {"$exists": True}}
    ).sort("top_score", -1).limit(5).to_list(5)
    
    for news in sample_news:
        title = news.get('title_en', news.get('title_ru', 'No title'))[:60]
        score = news.get('top_score', 0)
        print(f"   {score:.1f}/100 - {title}...")
    
    client.close()


if __name__ == "__main__":
    asyncio.run(update_all_scores())
