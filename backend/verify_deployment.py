#!/usr/bin/env python3
"""
Verification script - перевірка готовності до деплою
"""
import os
import sys

print("🔍 Verifying Ukraine News Worker deployment readiness...\n")

checks_passed = 0
checks_total = 0

# Check 1: Module imports
checks_total += 1
print("1. Checking module imports...")
try:
    import ukraine_news_worker
    import ukraine_news_ai_filter
    from newspaper import Article
    print("   ✅ All modules import successfully")
    checks_passed += 1
except Exception as e:
    print(f"   ❌ Import error: {e}")

# Check 2: Dependencies
checks_total += 1
print("\n2. Checking dependencies...")
try:
    import newspaper
    import lxml_html_clean
    import feedparser
    import openai
    print("   ✅ All dependencies installed")
    checks_passed += 1
except Exception as e:
    print(f"   ❌ Missing dependency: {e}")

# Check 3: Source count
checks_total += 1
print("\n3. Checking RSS sources...")
try:
    from ukraine_news_worker import RSS_SOURCES
    source_count = len(RSS_SOURCES)
    if source_count >= 17:
        print(f"   ✅ {source_count} sources configured (including new ones)")
        checks_passed += 1
    else:
        print(f"   ⚠️  Only {source_count} sources (expected 17+)")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Check 4: AI Filter categories
checks_total += 1
print("\n4. Checking AI filter...")
try:
    from ukraine_news_ai_filter import SOURCE_PRIORITY, is_event_important
    
    # Check new sources in priority
    new_sources = ['Washington Post', 'Wall Street Journal', 'The Economist']
    all_present = all(s in SOURCE_PRIORITY for s in new_sources)
    
    if all_present:
        print(f"   ✅ New sources in priority list")
        print(f"      • Washington Post: {SOURCE_PRIORITY.get('Washington Post')}")
        print(f"      • Wall Street Journal: {SOURCE_PRIORITY.get('Wall Street Journal')}")
        print(f"      • The Economist: {SOURCE_PRIORITY.get('The Economist')}")
        checks_passed += 1
    else:
        print(f"   ⚠️  Some new sources missing from priority list")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Check 5: Function existence
checks_total += 1
print("\n5. Checking key functions...")
try:
    from ukraine_news_worker import extract_full_article, translate_and_summarize, format_telegram_post_simple
    from ukraine_news_ai_filter import group_articles_by_event, is_event_important
    print("   ✅ All key functions exist")
    checks_passed += 1
except Exception as e:
    print(f"   ❌ Missing function: {e}")

# Check 6: Max posts per cycle
checks_total += 1
print("\n6. Checking posting frequency...")
try:
    with open('ukraine_news_worker.py', 'r') as f:
        content = f.read()
        if 'max_posts_per_cycle = 3' in content:
            print("   ✅ Max posts per cycle set to 3")
            checks_passed += 1
        else:
            print("   ⚠️  Max posts per cycle not found or incorrect")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Check 7: Supervisord config
checks_total += 1
print("\n7. Checking supervisord config...")
try:
    with open('../supervisord.conf', 'r') as f:
        content = f.read()
        if '[program:ukraine_news_worker]' in content:
            print("   ✅ ukraine_news_worker in supervisord.conf")
            checks_passed += 1
        else:
            print("   ❌ ukraine_news_worker NOT in supervisord.conf")
except Exception as e:
    print(f"   ⚠️  Could not check supervisord.conf: {e}")

# Check 8: Requirements.txt
checks_total += 1
print("\n8. Checking requirements.txt...")
try:
    with open('requirements.txt', 'r') as f:
        content = f.read()
        has_newspaper = 'newspaper3k' in content
        has_lxml_clean = 'lxml_html_clean' in content or 'lxml-html-clean' in content
        
        if has_newspaper and has_lxml_clean:
            print("   ✅ newspaper3k and lxml_html_clean in requirements.txt")
            checks_passed += 1
        else:
            missing = []
            if not has_newspaper: missing.append('newspaper3k')
            if not has_lxml_clean: missing.append('lxml_html_clean')
            print(f"   ⚠️  Missing in requirements.txt: {', '.join(missing)}")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Summary
print("\n" + "="*70)
print(f"📊 VERIFICATION SUMMARY: {checks_passed}/{checks_total} checks passed")
print("="*70)

if checks_passed == checks_total:
    print("✅ ALL CHECKS PASSED - Ready for deployment!")
    sys.exit(0)
elif checks_passed >= checks_total * 0.8:
    print("⚠️  MOSTLY READY - Minor issues found, but should work")
    sys.exit(0)
else:
    print("❌ NOT READY - Critical issues found, fix before deployment")
    sys.exit(1)
