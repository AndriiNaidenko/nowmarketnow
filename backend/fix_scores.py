"""
Скрипт для исправления top_score
1. Восстановить корректные значения для старых новостей (с source_reliability=8)
2. Обновить source_reliability с 8 на 3
3. Пересчитать top_score по новой формуле (0-100)
"""
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')


async def fix_all_scores():
    """Исправить все top_score"""
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    print("🔄 Начинаем исправление top_score и source_reliability...")
    
    # Найти все новости с source_reliability != 3
    news_list = await db.news_articles.find(
        {"source_reliability": {"$ne": 3}}
    ).to_list(length=10000)
    
    print(f"📊 Найдено новостей с неправильной надежностью: {len(news_list)}")
    
    # Также обновим те, у кого top_score > 100
    incorrect_scores = await db.news_articles.find(
        {"top_score": {"$gt": 100}}
    ).to_list(length=10000)
    
    print(f"📊 Найдено новостей с неправильным score > 100: {len(incorrect_scores)}")
    
    updated_count = 0
    
    # Обновить source_reliability для всех
    result = await db.news_articles.update_many(
        {"source_reliability": {"$ne": 3}},
        {"$set": {"source_reliability": 3}}
    )
    print(f"✅ Обновлено source_reliability: {result.modified_count} документов")
    
    # Теперь пересчитать все top_score заново
    print("\n🔄 Пересчитываем все top_score...")
    
    all_news = await db.news_articles.find(
        {"analyzed": True}
    ).to_list(length=10000)
    
    print(f"📊 Найдено проанализированных новостей: {len(all_news)}")
    
    for news in all_news:
        news_id = news['id']
        
        # Получить analysis
        analysis = await db.news_analyses.find_one({"news_id": news_id})
        
        if not analysis:
            continue
        
        # Получить параметры
        source_reliability = 3  # Теперь всегда 3
        social_buzz = news.get('social_buzz', 0)
        
        # Получить AI impact и sentiment
        ai_impact = 0
        sentiment_score = 1
        
        if analysis.get('free_content'):
            free_content = analysis['free_content']
            
            if free_content.get('market_impact'):
                ai_impact = free_content['market_impact'].get('score', 0)
                
                sentiment = free_content['market_impact'].get('sentiment_en') or free_content['market_impact'].get('sentiment_ru', '')
                sentiment_lower = sentiment.lower() if sentiment else ''
                
                if 'bull' in sentiment_lower or 'бычь' in sentiment_lower:
                    sentiment_score = 3
                elif 'bear' in sentiment_lower or 'медвеж' in sentiment_lower:
                    sentiment_score = 0
                elif 'mixed' in sentiment_lower or 'смешан' in sentiment_lower:
                    sentiment_score = 2
                else:
                    sentiment_score = 1
        
        # Пересчитать top_score
        raw_score = (ai_impact * 4) + (sentiment_score * 2) + (source_reliability * 3) + (social_buzz * 3)
        new_score = round((raw_score / 36.0) * 100.0, 1)
        
        # Обновить в БД
        await db.news_articles.update_one(
            {"id": news_id},
            {"$set": {"top_score": new_score}}
        )
        
        updated_count += 1
        
        if updated_count % 50 == 0:
            print(f"   Обновлено: {updated_count}/{len(all_news)}")
    
    print(f"\n✅ Успешно пересчитано: {updated_count} новостей")
    print("\nТоп-5 новостей по новой шкале:")
    
    # Показать топ новостей
    top_news = await db.news_articles.find(
        {"top_score": {"$exists": True}}
    ).sort("top_score", -1).limit(5).to_list(5)
    
    for news in top_news:
        title = news.get('title_en', news.get('title_ru', 'No title'))[:60]
        score = news.get('top_score', 0)
        print(f"   {score:.1f}/100 - {title}...")
    
    client.close()


if __name__ == "__main__":
    asyncio.run(fix_all_scores())
