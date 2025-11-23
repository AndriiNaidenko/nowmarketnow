"""
Translation module for multilingual support
"""
import os
import logging
from typing import Dict, List
from openai import AsyncOpenAI
import json

logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')


async def translate_text(text: str, source_lang: str, target_lang: str) -> str:
    """
    Translate text from source language to target language
    
    Args:
        text: Text to translate
        source_lang: Source language code (ru/en)
        target_lang: Target language code (ru/en)
    
    Returns:
        Translated text
    """
    if source_lang == target_lang:
        return text
    
    lang_names = {
        'ru': 'Russian',
        'en': 'English'
    }
    
    system_prompt = f"""You are a professional translator specializing in cryptocurrency and financial news.
Translate the text naturally and accurately from {lang_names[source_lang]} to {lang_names[target_lang]}.
Keep the meaning and tone, but make it sound natural in the target language.
For cryptocurrency terms, use standard terminology.
Return ONLY the translated text, nothing else."""

    try:
        client = AsyncOpenAI(api_key=OPENAI_API_KEY)
        
        completion = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text}
            ],
            temperature=0.3,
            max_tokens=1000
        )
        
        response = completion.choices[0].message.content
        return response.strip()
    except Exception as e:
        logger.error(f"Translation error: {e}")
        return text  # Fallback to original


async def translate_tags(tags: List[str], source_lang: str, target_lang: str) -> List[str]:
    """Translate list of tags"""
    if source_lang == target_lang:
        return tags
    
    translated = []
    for tag in tags:
        translated_tag = await translate_text(tag, source_lang, target_lang)
        translated.append(translated_tag)
    return translated


async def detect_language(text: str) -> str:
    """
    Detect language of text
    
    Returns:
        'ru' or 'en'
    """
    # Simple heuristic: check for Cyrillic characters
    cyrillic_count = sum(1 for char in text if '\u0400' <= char <= '\u04FF')
    total_letters = sum(1 for char in text if char.isalpha())
    
    if total_letters == 0:
        return 'en'
    
    cyrillic_ratio = cyrillic_count / total_letters
    return 'ru' if cyrillic_ratio > 0.3 else 'en'


async def translate_news_article(article_data: Dict, detected_lang: str) -> Dict:
    """
    Translate news article to both languages
    
    Args:
        article_data: Dict with title, content, tags
        detected_lang: Detected language of original text
    
    Returns:
        Dict with both language versions
    """
    result = {}
    
    # Original language
    if detected_lang == 'en':
        result['title_en'] = article_data.get('title', '')
        result['content_en'] = article_data.get('content', '')
        result['tags_en'] = article_data.get('coins', [])
        
        # Translate to Russian
        result['title_ru'] = await translate_text(result['title_en'], 'en', 'ru')
        result['content_ru'] = await translate_text(result['content_en'], 'en', 'ru')
        result['tags_ru'] = await translate_tags(result['tags_en'], 'en', 'ru')
    else:
        result['title_ru'] = article_data.get('title', '')
        result['content_ru'] = article_data.get('content', '')
        result['tags_ru'] = article_data.get('coins', [])
        
        # Translate to English
        result['title_en'] = await translate_text(result['title_ru'], 'ru', 'en')
        result['content_en'] = await translate_text(result['content_ru'], 'ru', 'en')
        result['tags_en'] = await translate_tags(result['tags_ru'], 'ru', 'en')
    
    return result
