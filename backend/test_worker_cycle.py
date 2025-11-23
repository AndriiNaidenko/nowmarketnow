"""
Тестовий запуск одного циклу ukraine_news_worker
Без постингу в Telegram, тільки збір і обробка
"""
import asyncio
import os
import sys
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from openai import OpenAI
import feedparser

# Import worker functions
from ukraine_news_worker import check_ukraine_relevance, extract_full_article, translate_and_summarize
from ukraine_news_ai_filter import group_articles_by_event, is_event_important

# Environment
MONGO_URL = os.environ.get('MONGO_URL')
DB_NAME = os.environ.get('DB_NAME', 'test_database')
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')

# Test with limited sources
TEST_SOURCES = [
    {'url': 'https://feeds.bbci.co.uk/news/world/europe/rss.xml', 'name': 'BBC', 'language': 'en'},
    {'url': 'https://www.theguardian.com/world/ukraine/rss', 'name': 'The Guardian', 'language': 'en'},
    {'url': 'https://www.aljazeera.com/xml/rss/all.xml', 'name': 'Al Jazeera', 'language': 'en'},
]

async def test_cycle():
    """Test one cycle of news collection and filtering"""
    
    print("🇺🇦 Starting test cycle...")
    print(f"⏰ Time: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}\n")
    
    # Initialize OpenAI
    openai_client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None
    if not openai_client:
        print("⚠️  No OpenAI API key - AI filtering will be skipped")
        return
    
    # Step 1: Collect articles
    print("📊 Step 1: Collecting articles from RSS feeds...")
    all_articles = []
    
    for source in TEST_SOURCES:
        try:
            print(f"\n  Fetching from {source['name']}...")
            feed = feedparser.parse(source['url'])
            
            articles_found = 0
            for entry in feed.entries[:3]:  # Top 3 from each source
                title = entry.get('title', '')
                description = entry.get('summary', entry.get('description', ''))
                link = entry.get('link', '')
                
                # Check if about Ukraine
                if not check_ukraine_relevance(title, description):
                    continue
                
                articles_found += 1
                all_articles.append({
                    'title': title,
                    'description': description[:200] + "..." if len(description) > 200 else description,
                    'url': link,
                    'source': source['name']
                })
            
            print(f"    ✓ Found {articles_found} Ukraine-related articles")
            
        except Exception as e:
            print(f"    ✗ Error: {e}")
            continue
    
    print(f"\n  📝 Total collected: {len(all_articles)} articles\n")
    
    if not all_articles:
        print("❌ No articles found. Test complete.")
        return
    
    # Show collected articles
    print("📋 Collected articles:")
    for i, article in enumerate(all_articles, 1):
        print(f"  {i}. [{article['source']}] {article['title'][:80]}...")
    
    # Step 2: Group by events
    print(f"\n🤖 Step 2: Grouping articles by events using AI...")
    events = group_articles_by_event(all_articles, openai_client)
    print(f"  ✓ Grouped into {len(events)} unique events\n")
    
    # Step 3: Filter and show results
    print("🔍 Step 3: Filtering by importance...\n")
    
    important_count = 0
    filtered_count = 0
    
    for i, event in enumerate(events, 1):
        best_article = event['best_article']
        event_summary = event.get('event_summary', 'No summary')
        
        print(f"Event {i}: {event_summary}")
        print(f"  Source: {best_article['source']}")
        print(f"  Articles in group: {len(event['all_articles'])}")
        
        # Check importance
        is_important, reason = is_event_important(best_article, openai_client)
        
        if is_important:
            print(f"  ✅ IMPORTANT: {reason}")
            important_count += 1
            
            # Test article extraction (only for first important event)
            if important_count == 1:
                print(f"\n  🔍 Testing full article extraction...")
                full_text = extract_full_article(best_article['url'])
                if full_text:
                    print(f"    ✓ Extracted {len(full_text)} characters")
                    print(f"    First 150 chars: {full_text[:150]}...")
                else:
                    print(f"    ⚠️  Extraction failed, will use description")
        else:
            print(f"  ⊘ FILTERED: {reason}")
            filtered_count += 1
        
        print()
    
    # Summary
    print("=" * 70)
    print(f"📊 CYCLE SUMMARY:")
    print(f"  • Articles collected: {len(all_articles)}")
    print(f"  • Events identified: {len(events)}")
    print(f"  • Important events: {important_count}")
    print(f"  • Filtered events: {filtered_count}")
    print(f"  • Would post: {min(important_count, 3)} articles (limit: 3 per cycle)")
    print("=" * 70)
    
    print("\n✅ Test cycle complete!")

if __name__ == "__main__":
    asyncio.run(test_cycle())
