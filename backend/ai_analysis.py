"""
AI Analysis with multilingual support
"""
import os
import logging
import json
from typing import Optional, List
from datetime import datetime, timezone
from openai import AsyncOpenAI
from models import NewsArticle, NewsAnalysis, FreeContent, PremiumContent, MarketImpact, CryptoPrice

logger = logging.getLogger(__name__)


async def generate_multilingual_analysis(news: NewsArticle, market_data: Optional[List[CryptoPrice]] = None) -> NewsAnalysis:
    """Generate AI analysis in both English and Russian"""
    
    # Prepare market context
    market_context = ""
    if market_data:
        market_context = "\n\nCurrent market data:\n"
        for price in market_data:
            emoji = "📈" if price.price_change_percentage_24h > 0 else "📉"
            market_context += f"- {price.name} ({price.symbol}): ${price.current_price:,.2f} {emoji} {price.price_change_percentage_24h:.2f}% 24h\n"
    
    system_prompt = """You are a professional crypto market analyst for "Рынок Сейчас" / "Market Now" media portal.

Your task: Analyze crypto news and create TWO LANGUAGE VERSIONS (English and Russian) with TWO LEVELS of content:
1) FREE level - brief analysis for everyone
2) PREMIUM level - deep professional analysis for subscribers

IMPORTANT RULES:
- Do not make up facts, use only the news text and provided market data
- Do not give financial advice or trading signals
- If data is insufficient, state it honestly
- Write in simple, clear language
- Always include disclaimer in both languages

Create analysis in BOTH languages naturally (not word-by-word translation)."""

    user_prompt = f"""Analyze this crypto news and create structured bilingual content:

NEWS:
Title (EN): {news.title_en}
Title (RU): {news.title_ru}
Content (EN): {news.content_en}
Content (RU): {news.content_ru}
Tags: {', '.join(news.tags_en or news.tags_ru)}
Source: {news.source_name}
{market_context}

Create JSON analysis with BOTH language versions:

{{
  "free_content": {{
    "headline_en": "improved headline in English",
    "headline_ru": "улучшенный заголовок на русском",
    "brief_description_en": "news summary in English (2-3 sentences)",
    "brief_description_ru": "краткое описание на русском (2-3 предложения)",
    "for_beginners_en": "explanation for beginners in English (1-2 sentences)",
    "for_beginners_ru": "объяснение для новичков на русском (1-2 предложения)",
    "tags_en": ["BTC", "ETF", "topic1"],
    "tags_ru": ["BTC", "ETF", "тема1"],
    "market_impact": {{
      "level_en": "weak/medium/strong",
      "level_ru": "слабое/среднее/сильное",
      "sentiment_en": "bullish/bearish/neutral",
      "sentiment_ru": "бычье/медвежье/нейтральное",
      "score": 1-3
    }}
  }},
  "premium_content": {{
    "context_analysis_en": "deep context in English (2-3 paragraphs)",
    "context_analysis_ru": "глубокий контекст на русском (2-3 абзаца)",
    "market_connection_en": "connection to BTC/ETH/altcoins in English",
    "market_connection_ru": "связь с BTC/ETH/альткоинами на русском",
    "scenarios_en": {{
      "bullish": "bullish scenario in English (what needs to happen for growth)",
      "bearish": "bearish scenario in English (what could cause decline)"
    }},
    "scenarios_ru": {{
      "bullish": "бычий сценарий на русском (что нужно для роста)",
      "bearish": "медвежий сценарий на русском (что может вызвать падение)"
    }},
    "price_analysis_en": "price levels, support/resistance, volumes, trends in English (if data available)",
    "price_analysis_ru": "уровни, поддержка/сопротивление, объёмы, тренд на русском (если есть данные)",
    "timeframes_en": {{
      "short": "short-term outlook 1-7 days (specific expectations)",
      "medium": "medium-term outlook 1-4 weeks (key levels and catalysts)",
      "long": "long-term outlook 1-6 months (fundamental outlook)"
    }},
    "timeframes_ru": {{
      "short": "краткосрочно 1-7 дней (конкретные ожидания)",
      "medium": "среднесрочно 1-4 недели (ключевые уровни и катализаторы)",
      "long": "долгосрочно 1-6 месяцев (фундаментальный прогноз)"
    }},
    "risks_en": ["specific risk 1", "specific risk 2", "specific risk 3"],
    "risks_ru": ["конкретный риск 1", "конкретный риск 2", "конкретный риск 3"],
    "probability_of_growth_24h": 45,
    "market_risk": "medium",
    "best_asset_today": "BTC",
    "disclaimer_en": "This is not financial advice, but analytical opinion based on public data. Always do your own research.",
    "disclaimer_ru": "Это не финансовый совет, а аналитическое мнение на основе публичных данных. Всегда проводите собственное исследование."
  }}
}}

RESPOND ONLY WITH VALID JSON!"""

    try:
        # Get API key at runtime to ensure .env is loaded
        api_key = os.environ.get('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        
        client = AsyncOpenAI(api_key=api_key)
        
        completion = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=4000,
            response_format={"type": "json_object"}
        )
        
        response = completion.choices[0].message.content
        
        # Debug: log response
        logger.info(f"LLM response type: {type(response)}")
        logger.info(f"LLM response length: {len(response) if response else 0}")
        logger.info(f"LLM response first 200 chars: {response[:200] if response else 'EMPTY'}")
        
        if not response or not response.strip():
            logger.error(f"Empty response from LLM for news {news.id}")
            raise ValueError("Empty response from LLM - possibly rate limited or API issue")
        
        # Try to clean markdown formatting
        clean_response = response.strip()
        if clean_response.startswith('```'):
            # Extract JSON from markdown code block
            parts = clean_response.split('```')
            if len(parts) >= 2:
                clean_response = parts[1]
                if clean_response.startswith('json'):
                    clean_response = clean_response[4:]
                clean_response = clean_response.strip()
        
        logger.info(f"Cleaned response first 200 chars: {clean_response[:200]}")
        
        analysis_data = json.loads(clean_response)
        
        return NewsAnalysis(
            news_id=news.id,
            source_info=f"Source: {news.source_name}, URL: {news.source_url}",
            free_content=FreeContent(**analysis_data['free_content']),
            premium_content=PremiumContent(**analysis_data['premium_content'])
        )
    except Exception as e:
        logger.error(f"AI analysis error: {e}")
        # Fallback analysis
        return NewsAnalysis(
            news_id=news.id,
            source_info=f"Source: {news.source_name}",
            free_content=FreeContent(
                headline_en=news.title_en or news.title_ru,
                headline_ru=news.title_ru or news.title_en,
                brief_description_en="Analysis temporarily unavailable. Please try again later.",
                brief_description_ru="Анализ временно недоступен. Попробуйте позже.",
                for_beginners_en="Technical error occurred.",
                for_beginners_ru="Произошла техническая ошибка.",
                tags_en=news.tags_en or ["Crypto"],
                tags_ru=news.tags_ru or ["Крипто"],
                market_impact=MarketImpact(
                    level_en="medium", level_ru="среднее",
                    sentiment_en="neutral", sentiment_ru="нейтральное",
                    score=2
                )
            ),
            premium_content=PremiumContent(
                context_analysis_en="Analysis unavailable.",
                context_analysis_ru="Анализ недоступен.",
                market_connection_en="Data missing.",
                market_connection_ru="Данные отсутствуют.",
                scenarios_en={"bullish": "N/A", "bearish": "N/A"},
                scenarios_ru={"bullish": "Н/Д", "bearish": "Н/Д"},
                timeframes_en={"short": "N/A", "medium": "N/A", "long": "N/A"},
                timeframes_ru={"short": "Н/Д", "medium": "Н/Д", "long": "Н/Д"},
                risks_en=["Technical error"],
                risks_ru=["Техническая ошибка"],
                disclaimer_en="This is not financial advice.",
                disclaimer_ru="Это не финансовый совет."
            )
        )


async def translate_to_russian(title_en: str, content_en: str) -> dict:
    """
    Translate news title and content from English to Russian
    Returns dict with title_ru and content_ru
    """
    try:
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found")
        
        client = AsyncOpenAI(api_key=api_key)
        
        prompt = f"""Translate this crypto news to Russian. Keep technical terms, coin names, and company names in English.

TITLE: {title_en}
CONTENT: {content_en}

Respond ONLY with JSON:
{{"title_ru": "Russian title", "content_ru": "Russian content"}}"""
        
        completion = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a professional translator for cryptocurrency news."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=2000,
            response_format={"type": "json_object"}
        )
        
        response = completion.choices[0].message.content
        
        if not response:
            raise ValueError("Empty response")
        
        result_text = response.strip()
        if result_text.startswith('```'):
            result_text = result_text.split('```')[1].replace('json', '').strip()
        
        translation = json.loads(result_text)
        logger.info(f"Translation successful: {title_en[:50]}...")
        
        return {
            'title_ru': translation.get('title_ru', title_en),
            'content_ru': translation.get('content_ru', content_en)
        }
        
    except Exception as e:
        logger.error(f"Translation error: {e}")
        return {
            'title_ru': title_en,
            'content_ru': content_en
        }

