"""
Тестовий скрипт для перевірки AI фільтра
"""
import os
from ukraine_news_ai_filter import group_articles_by_event, is_event_important, get_source_priority
from openai import OpenAI

print("🧪 Testing AI Filter...")

# Test source priority
print("\n1. Testing source priority:")
print(f"  Reuters: {get_source_priority('Reuters')}")
print(f"  BBC: {get_source_priority('BBC')}")
print(f"  The Economist: {get_source_priority('The Economist')}")
print(f"  Unknown: {get_source_priority('Unknown Source')}")

# Test articles grouping (mock data)
test_articles = [
    {
        'title': 'US announces new $2 billion military aid package for Ukraine',
        'description': 'The United States announced a new military aid package worth $2 billion for Ukraine on Monday.',
        'url': 'https://example.com/1',
        'source': 'Reuters'
    },
    {
        'title': 'Biden approves $2bn in military support to Kyiv',
        'description': 'President Biden has approved $2 billion in military assistance to Ukraine.',
        'url': 'https://example.com/2',
        'source': 'BBC'
    },
    {
        'title': 'Zelensky visits Brussels for EU talks',
        'description': 'Ukrainian President Volodymyr Zelensky traveled to Brussels for meetings with EU leaders.',
        'url': 'https://example.com/3',
        'source': 'The Guardian'
    }
]

if os.environ.get('OPENAI_API_KEY'):
    openai_client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))
    
    print("\n2. Testing article grouping:")
    events = group_articles_by_event(test_articles, openai_client)
    print(f"  ✓ Grouped into {len(events)} events")
    
    for i, event in enumerate(events, 1):
        print(f"\n  Event {i}: {event['event_summary']}")
        print(f"    Best source: {event['best_article']['source']}")
        print(f"    Articles in group: {len(event['all_articles'])}")
    
    print("\n3. Testing importance filter:")
    for i, event in enumerate(events, 1):
        is_important, reason = is_event_important(event['best_article'], openai_client)
        status = "✓ PUBLISH" if is_important else "✗ FILTER"
        print(f"  {status} - Event {i}: {reason}")
else:
    print("\n⚠ Skipping AI tests (no OpenAI key)")

print("\n✓ Test complete")
