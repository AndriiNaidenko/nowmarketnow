"""
Twitter (X) news collector via Nitter RSS
Collects tweets from crypto influencers and news accounts
"""
import logging
import feedparser
import re
from datetime import datetime, timezone
from typing import List, Dict
import asyncio

logger = logging.getLogger(__name__)

# Nitter instances (fallback if one is down)
NITTER_INSTANCES = [
    "https://nitter.net",
    "https://nitter.it",
    "https://nitter.privacydev.net"
]

# Crypto Twitter accounts to monitor
CRYPTO_ACCOUNTS = [
    # Общие крипто- и биткоин-инфлюенсеры
    "BitcoinMagazine",
    "coinbureau",
    "WatcherGuru",
    "CryptoHayes",
    "TheCryptoDog",
    "CryptoCobain",
    
    # Фаундеры / большие фигуры
    "VitalikButerin",
    "cz_binance",
    "justinsuntron",
    
    # Биржи и платформы
    "binance",
    "binanceUS",
    "Bybit_Official",
    "coinbase",
    "krakenfx",
    "okx",
    
    # Ончейн / аналитика / алерты
    "glassnode",
    "santimentfeed",
    "nansen_ai",
    "whale_alert",
    "PeckShield",
    "WuBlockchain",
    
    # Крипто-медиа
    "CoinDesk",
    "Cointelegraph",
    "TheBlock__",
    "decryptmedia"
]

# Keywords to filter important tweets (Extended list)
IMPORTANT_KEYWORDS = [
    # Cryptocurrencies
    'btc', 'bitcoin', 'eth', 'ethereum', 'sol', 'solana', 'xrp', 'ripple', 'bnb', 'binance coin',
    
    # ETF related
    'etf', 'spot etf', 'futures etf', 'etf approval', 'etf filed',
    
    # Listings and exchanges
    'listing', 'listed', 'listed on', 'new listing', 'listing on binance', 'listing on coinbase',
    'trading pair', 'new token', 'token launch',
    
    # Security incidents
    'hack', 'hacked', 'exploit', 'bridge exploit', 'vulnerability', 
    'breach', 'stolen', 'drained', 'attack', 'security breach',
    
    # Regulation and legal
    'sec', 'lawsuit', 'lawsuit against', 'regulation', 'ban', 'restriction',
    'legal action', 'court', 'regulatory', 'banned',
    
    # Airdrops and launches
    'airdrop', 'token generation event', 'tge', 'token distribution',
    
    # Network events
    'mainnet', 'testnet', 'upgrade', 'hard fork', 'soft fork', 
    'network upgrade', 'protocol upgrade',
    
    # Market events
    'liquidation', 'liquidated', 'rekt', 'leveraged positions', 'margin call',
    
    # Whale activity
    'whale', 'whale alert', 'large transfer', 'massive transfer',
    'moved from', 'moved to', 'exchange inflow', 'exchange outflow',
    
    # Breaking news
    'breaking', 'announce', 'announced', 'partnership', 'collaboration',
    'launch', 'launched', 'release', 'released', 'update',
    
    # Price movements
    'ath', 'all-time high', 'new high', 'resistance', 'support',
    'pump', 'dump', 'rally', 'crash', 'surge', 'plunge',
    
    # Market terms
    'bull', 'bear', 'bullish', 'bearish', 'moon', 'crash'
]

# Tweet category classification
TWEET_CATEGORIES = {
    'listing': ['listing', 'listed on', 'new listing', 'trading pair'],
    'hack': ['hack', 'exploit', 'breach', 'stolen', 'drained', 'attack'],
    'regulation': ['sec', 'lawsuit', 'regulation', 'ban', 'court', 'legal'],
    'macro': ['etf', 'fed', 'inflation', 'interest rate', 'economy'],
    'onchain': ['whale', 'transfer', 'moved', 'inflow', 'outflow'],
    'narrative': ['airdrop', 'mainnet', 'upgrade', 'partnership', 'launch']
}


def get_tweet_category(text: str) -> str:
    """
    Determine the category of the tweet based on keywords
    """
    text_lower = text.lower()
    
    for category, keywords in TWEET_CATEGORIES.items():
        if any(keyword in text_lower for keyword in keywords):
            return category
    
    return "general"


def is_important_tweet(text: str) -> bool:
    """
    Check if tweet contains important keywords and is not spam/meme
    """
    text_lower = text.lower()
    
    # Filter out obvious spam/giveaways
    spam_keywords = ['giveaway', 'win', 'contest', 'free nft', 'drop your address', 'follow and rt']
    if any(spam in text_lower for spam in spam_keywords):
        return False
    
    # Check if contains important keywords
    has_keyword = any(keyword in text_lower for keyword in IMPORTANT_KEYWORDS)
    
    # Check if mentions at least one crypto
    has_crypto = any(crypto in text_lower for crypto in ['btc', 'bitcoin', 'eth', 'ethereum', 'crypto', 'sol', 'xrp', 'bnb'])
    
    return has_keyword and has_crypto


def extract_coins_from_text(text: str) -> List[str]:
    """
    Extract cryptocurrency symbols from text
    """
    coins = set()
    
    # Common crypto patterns
    patterns = [
        r'\$([A-Z]{2,10})',  # $BTC, $ETH
        r'\b(BTC|ETH|SOL|XRP|ADA|DOT|DOGE|MATIC|AVAX|LINK|UNI|ATOM|LTC|XLM|ALGO|VET|FIL|EOS|AAVE|SNX|CAKE|SUSHI)\b'
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text)
        coins.update(matches)
    
    return list(coins)


async def fetch_tweets_from_account(username: str, nitter_instance: str = None) -> List[Dict]:
    """
    Fetch recent tweets from a single account via Nitter RSS
    """
    if not nitter_instance:
        nitter_instance = NITTER_INSTANCES[0]
    
    try:
        rss_url = f"{nitter_instance}/{username}/rss"
        logger.info(f"Fetching tweets from {username} via {rss_url}")
        
        # Parse RSS feed
        feed = await asyncio.to_thread(feedparser.parse, rss_url)
        
        tweets = []
        for entry in feed.entries[:10]:  # Last 10 tweets
            # Check if important
            tweet_text = entry.get('title', '') + ' ' + entry.get('summary', '')
            
            if not is_important_tweet(tweet_text):
                continue
            
            # Extract data
            tweet_data = {
                'username': username,
                'text': entry.get('title', ''),
                'url': entry.get('link', ''),
                'published': entry.get('published_parsed'),
                'coins': extract_coins_from_text(tweet_text),
                'category': get_tweet_category(tweet_text)
            }
            
            tweets.append(tweet_data)
        
        logger.info(f"Found {len(tweets)} important tweets from @{username}")
        return tweets
        
    except Exception as e:
        logger.error(f"Error fetching tweets from @{username}: {e}")
        return []


async def collect_crypto_tweets() -> List[Dict]:
    """
    Collect important tweets from all monitored accounts
    """
    all_tweets = []
    
    # Try each Nitter instance until one works
    for nitter_instance in NITTER_INSTANCES:
        try:
            logger.info(f"Using Nitter instance: {nitter_instance}")
            
            # Fetch tweets from all accounts
            tasks = [fetch_tweets_from_account(username, nitter_instance) for username in CRYPTO_ACCOUNTS]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for tweets in results:
                if isinstance(tweets, list):
                    all_tweets.extend(tweets)
            
            if all_tweets:
                logger.info(f"Collected {len(all_tweets)} important tweets total")
                return all_tweets
                
        except Exception as e:
            logger.error(f"Error with Nitter instance {nitter_instance}: {e}")
            continue
    
    logger.warning("Failed to collect tweets from all Nitter instances")
    return all_tweets


async def convert_tweets_to_news(tweets: List[Dict]) -> List[Dict]:
    """
    Convert tweet data to news article format
    """
    import uuid
    news_items = []
    
    for tweet in tweets:
        try:
            # Parse published date
            published_time = tweet.get('published')
            if published_time:
                published_dt = datetime(*published_time[:6], tzinfo=timezone.utc)
            else:
                published_dt = datetime.now(timezone.utc)
            
            # Prepare tags with coins and category
            coins = tweet.get('coins', [])
            category = tweet.get('category', 'general')
            tags_en = coins + [category]
            tags_ru = coins + [category]
            
            # Create news item with ID
            news_item = {
                'id': str(uuid.uuid4()),
                'title_en': f"@{tweet['username']}: {tweet['text'][:100]}",
                'title_ru': f"@{tweet['username']}: {tweet['text'][:100]}",
                'content_en': tweet['text'],
                'content_ru': tweet['text'],
                'tags_en': tags_en,
                'tags_ru': tags_ru,
                'source_name': f"Twitter @{tweet['username']}",
                'source_url': tweet['url'],
                'image_url': None,  # Twitter images not available via RSS
                'published_at': published_dt.isoformat(),
                'created_at': datetime.now(timezone.utc).isoformat(),
                'source_type': 'tweet',
                'source_reliability': get_source_reliability(tweet['username']),
                'social_buzz': 2,  # Tweets from monitored accounts have medium buzz
                'analyzed': False,
                'is_top': False,
                'top_score': 0.0
            }
            
            news_items.append(news_item)
            
        except Exception as e:
            logger.error(f"Error converting tweet to news: {e}")
            continue
    
    return news_items


def get_source_reliability(username: str) -> int:
    """
    Get source reliability score based on account
    """
    # High reliability accounts (3) - Founders, established analysts, verified data providers
    high_reliability = [
        'cz_binance', 'VitalikButerin', 'PeckShield', 'nansen_ai', 
        'whale_alert', 'glassnode', 'santimentfeed'
    ]
    
    # Medium reliability accounts (2) - Major exchanges, media, known influencers
    medium_reliability = [
        'binance', 'binanceUS', 'Bybit_Official', 'coinbase', 'krakenfx', 'okx',
        'BitcoinMagazine', 'Cointelegraph', 'CoinDesk', 'TheBlock__', 'decryptmedia',
        'coinbureau', 'WatcherGuru', 'WuBlockchain'
    ]
    
    # Low reliability (1) - Other accounts
    if username in high_reliability:
        return 3
    elif username in medium_reliability:
        return 2
    else:
        return 1


async def fetch_and_save_twitter_news(db, auto_analyze: bool = True):
    """
    Main function to fetch Twitter news and save to database
    
    Args:
        db: MongoDB database instance
        auto_analyze: If True, automatically generate analysis for new tweets in background
    """
    try:
        logger.info("Starting Twitter news collection...")
        
        # Collect tweets
        tweets = await collect_crypto_tweets()
        
        if not tweets:
            logger.info("No important tweets found")
            return {"total": 0, "new": 0}
        
        # Convert to news format
        news_items = await convert_tweets_to_news(tweets)
        
        # Save to database and collect IDs of new items
        saved_count = 0
        new_news_ids = []
        
        for news_data in news_items:
            # Check if already exists
            existing = await db.news_articles.find_one({"source_url": news_data['source_url']})
            if not existing:
                # Generate ID if not present
                if 'id' not in news_data:
                    import uuid
                    news_data['id'] = str(uuid.uuid4())
                
                await db.news_articles.insert_one(news_data)
                saved_count += 1
                new_news_ids.append(news_data['id'])
        
        # Return new IDs for external analysis triggering
        result = {
            "total": len(news_items), 
            "new": saved_count,
            "new_ids": new_news_ids if auto_analyze else []
        }
        
        logger.info(f"Twitter collection complete: {len(news_items)} tweets, {saved_count} new saved")
        
        return result
        
    except Exception as e:
        logger.error(f"Error in Twitter news collection: {e}")
        return {"total": 0, "new": 0}
