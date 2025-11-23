"""
Тестовий скрипт для перевірки ukraine_news_worker
"""
import asyncio
import os
from ukraine_news_worker import extract_full_article, translate_and_summarize, format_telegram_post_simple
from openai import OpenAI

# Test article extraction
test_url = "https://www.bbc.com/news/world-europe-68899990"

print("🧪 Testing article extraction...")
article_text = extract_full_article(test_url)

if article_text:
    print(f"✓ Article extracted: {len(article_text)} characters")
    print(f"First 200 chars: {article_text[:200]}...")
else:
    print("✗ Failed to extract article")

# Test translation
if article_text and os.environ.get('OPENAI_API_KEY'):
    print("\n🧪 Testing translation...")
    openai_client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))
    
    translated = translate_and_summarize(
        "Test article about Ukraine",
        article_text[:500],  # Use first 500 chars for test
        test_url
    )
    
    if translated:
        print(f"✓ Translation successful")
        print(f"Title: {translated['title']}")
        print(f"Text length: {len(translated['text'])} characters")
        print(f"First 200 chars: {translated['text'][:200]}...")
        
        # Test format
        post = format_telegram_post_simple(
            translated['title'],
            translated['text'],
            test_url,
            "BBC"
        )
        print(f"\n✓ Post formatted ({len(post)} characters)")
        print(f"\nPreview:\n{post[:500]}...")
    else:
        print("✗ Translation failed")
else:
    print("\n⚠ Skipping translation test (no OpenAI key or article)")

print("\n✓ Test complete")
