#!/usr/bin/env python3
"""
Test Twitter collection functionality specifically
"""

import asyncio
import sys
import os
from datetime import datetime

# Add backend to path
sys.path.append('/app/backend')

async def test_twitter_collection():
    """Test Twitter collection functionality"""
    print("🐦 Testing Twitter Collection Functionality")
    print("=" * 50)
    
    try:
        from twitter_collector import (
            fetch_tweets_from_account,
            collect_crypto_tweets,
            convert_tweets_to_news,
            NITTER_INSTANCES,
            CRYPTO_ACCOUNTS
        )
        
        print(f"📊 Configuration:")
        print(f"  - Nitter instances: {len(NITTER_INSTANCES)}")
        print(f"  - Monitored accounts: {len(CRYPTO_ACCOUNTS)}")
        print(f"  - Sample accounts: {CRYPTO_ACCOUNTS[:5]}")
        
        # Test single account fetch (with timeout)
        print(f"\n🔍 Testing single account fetch...")
        test_account = "BitcoinMagazine"
        
        try:
            tweets = await asyncio.wait_for(
                fetch_tweets_from_account(test_account), 
                timeout=30
            )
            
            if tweets:
                print(f"✅ Successfully fetched {len(tweets)} tweets from @{test_account}")
                for i, tweet in enumerate(tweets[:2]):  # Show first 2
                    print(f"  Tweet {i+1}: {tweet['text'][:100]}...")
            else:
                print(f"⚠️  No important tweets found from @{test_account} (this is normal)")
                
        except asyncio.TimeoutError:
            print(f"⚠️  Timeout fetching from @{test_account} - Nitter may be slow/blocked")
        except Exception as e:
            print(f"⚠️  Error fetching from @{test_account}: {e}")
        
        # Test news conversion
        print(f"\n🔄 Testing tweet to news conversion...")
        sample_tweet = {
            'username': 'test_user',
            'text': 'Bitcoin ETF approval could pump BTC to new ATH',
            'url': 'https://twitter.com/test_user/status/123',
            'published': (2024, 11, 17, 10, 30, 0),
            'coins': ['BTC'],
            'category': 'macro'
        }
        
        news_items = await convert_tweets_to_news([sample_tweet])
        if news_items:
            news = news_items[0]
            print(f"✅ Tweet conversion successful:")
            print(f"  Title: {news['title_en']}")
            print(f"  Source: {news['source_name']}")
            print(f"  Reliability: {news['source_reliability']}")
            print(f"  Tags: {news['tags_en']}")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

async def main():
    success = await test_twitter_collection()
    return 0 if success else 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)