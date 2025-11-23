"""
Auto-translation for news articles
"""
import logging
import json
import os
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


async def translate_news_to_russian(title_en: str, content_en: str) -> dict:
    """
    Translate news title and content from English to Russian using LLM
    
    Args:
        title_en: English title
        content_en: English content
    
    Returns:
        dict with title_ru and content_ru
    """
    try:
        # Get API key from environment
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment")
        
        # Create OpenAI client
        client = AsyncOpenAI(api_key=api_key)
        
        prompt = f"""You are translating cryptocurrency news from English to Russian. 
Translate the following news article from English to Russian.

Requirements:
- Keep all cryptocurrency names, technical terms, and company names in original (Bitcoin, Ethereum, SEC, ETF, etc.)
- Maintain the same tone and style
- Be accurate and natural in Russian
- Don't add any extra information

ENGLISH TITLE:
{title_en}

ENGLISH CONTENT:
{content_en}

Respond ONLY with a valid JSON object in this exact format:
{{
  "title_ru": "Russian translation of title",
  "content_ru": "Russian translation of content"
}}"""
        
        # Send message and get response
        completion = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a professional translator specializing in cryptocurrency news."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=2000,
            response_format={"type": "json_object"}
        )
        
        response = completion.choices[0].message.content
        
        # Parse response text
        if not response:
            raise ValueError("Empty response from LLM")
        
        result_text = response.strip()
        
        # Remove markdown code blocks if present
        if result_text and result_text.startswith('```'):
            result_text = result_text.split('```')[1]
            if result_text.startswith('json'):
                result_text = result_text[4:].strip()
        
        translation = json.loads(result_text)
        
        logger.info(f"Successfully translated news: {title_en[:50]}...")
        return {
            'title_ru': translation.get('title_ru', title_en),
            'content_ru': translation.get('content_ru', content_en)
        }
        
    except Exception as e:
        logger.error(f"Error translating news: {e}")
        # Return original English text as fallback
        return {
            'title_ru': title_en,
            'content_ru': content_en
        }
