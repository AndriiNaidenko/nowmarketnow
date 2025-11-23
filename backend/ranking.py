"""
News ranking algorithm
TopScore = (AI_Impact * 4) + (Sentiment * 2) + (SourceReliability * 3) + (SocialBuzz * 3)
"""
import logging

logger = logging.getLogger(__name__)


def calculate_top_score(
    ai_impact: int = 0,  # 0-3 (from analysis.free_content.market_impact.score)
    sentiment_score: int = 0,  # 0-3 (0=bearish, 1=neutral, 2=mixed, 3=bullish)
    source_reliability: int = 2,  # 1-3
    social_buzz: int = 0  # 0-3
) -> float:
    """
    Calculate top score for news ranking (0-100 scale)
    
    Args:
        ai_impact: AI impact score (0-3)
        sentiment_score: Sentiment score (0-3)
        source_reliability: Source reliability (1-3)
        social_buzz: Social buzz score (0-3)
    
    Returns:
        float: Top score (0-100)
    """
    # Weighted sum (max = 36)
    raw_score = (ai_impact * 4) + (sentiment_score * 2) + (source_reliability * 3) + (social_buzz * 3)
    
    # Convert to 0-100 scale
    # Max possible: (3*4) + (3*2) + (3*3) + (3*3) = 12 + 6 + 9 + 9 = 36
    # Formula: (raw_score / 36) * 100
    top_score = (raw_score / 36.0) * 100.0
    
    return round(top_score, 1)


def parse_sentiment_to_score(sentiment: str) -> int:
    """
    Convert sentiment string to score
    
    Args:
        sentiment: Sentiment string (e.g., "bullish", "bearish", "neutral")
    
    Returns:
        int: Sentiment score (0-3)
    """
    if not sentiment:
        return 1
    
    sentiment_lower = sentiment.lower()
    
    if 'bull' in sentiment_lower or 'бычь' in sentiment_lower:
        return 3
    elif 'bear' in sentiment_lower or 'медвеж' in sentiment_lower:
        return 0
    elif 'mixed' in sentiment_lower or 'смешан' in sentiment_lower:
        return 2
    else:
        return 1  # neutral


def update_news_top_score(news_doc: dict, analysis_doc: dict = None) -> float:
    """
    Update top score for a news article based on its analysis
    
    Args:
        news_doc: News document
        analysis_doc: Analysis document (optional)
    
    Returns:
        float: Updated top score
    """
    try:
        # Get values
        source_reliability = news_doc.get('source_reliability', 2)
        social_buzz = news_doc.get('social_buzz', 0)
        
        # Get AI impact and sentiment from analysis
        ai_impact = 0
        sentiment_score = 1
        
        if analysis_doc and analysis_doc.get('free_content'):
            free_content = analysis_doc['free_content']
            
            # Get market impact score
            if free_content.get('market_impact'):
                ai_impact = free_content['market_impact'].get('score', 0)
                
                # Get sentiment
                sentiment = free_content['market_impact'].get('sentiment_en') or free_content['market_impact'].get('sentiment_ru', '')
                sentiment_score = parse_sentiment_to_score(sentiment)
        
        # Calculate top score
        top_score = calculate_top_score(
            ai_impact=ai_impact,
            sentiment_score=sentiment_score,
            source_reliability=source_reliability,
            social_buzz=social_buzz
        )
        
        logger.info(f"Calculated top_score={top_score} for news (impact={ai_impact}, sentiment={sentiment_score}, reliability={source_reliability}, buzz={social_buzz})")
        
        return top_score
        
    except Exception as e:
        logger.error(f"Error calculating top score: {e}")
        return 0.0
