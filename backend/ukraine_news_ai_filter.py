"""
AI Filter для українських новин
Групує статті за подіями, обирає найкраще джерело, фільтрує за важливістю
"""
import json
from typing import List, Dict, Optional
from openai import OpenAI

# Source priority (higher = better)
SOURCE_PRIORITY = {
    'Reuters': 100,
    'Associated Press': 95,
    'AP': 95,
    'BBC': 90,
    'Bloomberg': 85,
    'Politico': 80,
    'Politico Europe': 80,
    'The Economist': 80,
    'Euronews': 75,
    'Deutsche Welle': 75,
    'France24': 75,
    'Sky News': 70,
    'The Guardian': 70,
    'Financial Times': 70,
    'Washington Post': 70,
    'Wall Street Journal': 70,
    'New York Times': 65,
    'CNN International': 65,
    'Al Jazeera': 60,
}

def get_source_priority(source_name: str) -> int:
    """Get priority score for source"""
    return SOURCE_PRIORITY.get(source_name, 50)

def group_articles_by_event(articles: List[Dict], openai_client: OpenAI) -> List[Dict]:
    """
    Group articles by event using AI
    Returns list of events with best article for each
    """
    if not articles or not openai_client:
        return []
    
    # Prepare articles summary for AI
    articles_summary = []
    for i, article in enumerate(articles):
        articles_summary.append({
            'id': i,
            'source': article.get('source', ''),
            'title': article.get('title', '')[:200],
            'description': article.get('description', '')[:300]
        })
    
    prompt = f"""Ти — AI-редактор новин. Проаналізуй ці статті про Україну та згрупуй їх за подіями.

Статті:
{json.dumps(articles_summary, ensure_ascii=False, indent=2)}

Правила групування:
- Статті описують ОДНУ ПОДІЮ, якщо збігаються: учасники (США, Україна, ЄС тощо), ключова дія, час, зміст
- Статті про РІЗНІ ПОДІЇ, якщо описують різні дії/заяви/інциденти

Поверни JSON у форматі:
{{
  "events": [
    {{
      "articles": [0, 2, 5],  // ID статей про цю подію
      "event_summary": "США погрожують припинити допомогу Україні"
    }},
    {{
      "articles": [1],
      "event_summary": "Зеленський відвідав Брюссель"
    }}
  ]
}}

Тільки JSON, без додаткового тексту."""

    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Ти - AI-редактор новин. Відповідай тільки валідним JSON."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1000,
            temperature=0.3
        )
        
        result_text = response.choices[0].message.content.strip()
        
        # Remove markdown code blocks if present
        if result_text.startswith('```'):
            result_text = result_text.split('```')[1]
            if result_text.startswith('json'):
                result_text = result_text[4:]
        
        result = json.loads(result_text)
        
        # Group articles by events
        events = []
        for event_data in result.get('events', []):
            article_ids = event_data.get('articles', [])
            if not article_ids:
                continue
            
            # Get articles for this event
            event_articles = [articles[i] for i in article_ids if i < len(articles)]
            
            # Select best article by source priority
            best_article = max(event_articles, key=lambda a: get_source_priority(a.get('source', '')))
            
            events.append({
                'best_article': best_article,
                'all_articles': event_articles,
                'event_summary': event_data.get('event_summary', '')
            })
        
        return events
        
    except Exception as e:
        print(f"Error grouping articles: {e}")
        # Fallback: treat each article as separate event
        return [{'best_article': article, 'all_articles': [article], 'event_summary': article.get('title', '')} for article in articles]

def is_event_important(article: Dict, openai_client: OpenAI) -> tuple[bool, str]:
    """
    Check if event is important enough to publish
    Returns (is_important: bool, reason: str)
    """
    if not openai_client:
        return True, "No AI filter"
    
    title = article.get('title', '')
    description = article.get('description', '')
    source = article.get('source', '')
    
    prompt = f"""Ти — AI-редактор Telegram-каналу «Незалежні Новини» про Україну.

Подія:
Джерело: {source}
Заголовок: {title}
Опис: {description}

Вирішити: чи ця подія ДОСТАТНЬО ВАЖЛИВА для публікації?

ПУБЛІКУВАТИ, якщо:

🎖 ВІЙСЬКОВІ ПОДІЇ:
- Рішення США/ЄС/Великої Британії/НАТО щодо військової підтримки
- Постачання зброї, озброєння, військової техніки
- Великі зміни на фронті, значні удари, нові типи озброєння
- Військові навчання, угоди про оборону

💰 ЕКОНОМІКА І ФІНАНСИ:
- Фінансова допомога, кредити, гранти для України
- Санкції проти Росії, нові економічні обмеження
- Списання боргів, реструктуризація
- Торгівельні угоди, інвестиції в Україну
- Енергетична підтримка (газ, електроенергія)

🏛 ДИПЛОМАТІЯ І ПОЛІТИКА:
- Заяви світових лідерів (президенти, прем'єри, міністри) про Україну
- Дипломатичні візити, переговори
- Рішення міжнародних організацій (ООН, ЄС, НАТО)
- Мирні ініціативи, переговорні процеси
- Членство України в міжнародних організаціях

🔧 ТЕХНОЛОГІЇ І ВІДБУДОВА:
- Міжнародна підтримка відбудови України
- Технологічні інновації для України
- Великі інфраструктурні проєкти

🌍 МІЖНАРОДНА ПІДТРИМКА:
- Підтримка від нових країн/організацій
- Гуманітарна допомога
- Культурні ініціативи, солідарність

НЕ ПУБЛІКУВАТИ:
- Дрібні, другорядні події
- Внутрішні справи інших країн без прямого зв'язку з Україною
- Повтори вчорашніх новин без нової інформації
- Загальні коментарі без конкретних рішень/дій

ОСОБЛИВА УВАГА (обов'язково публікувати):
- Припинення/скорочення допомоги, зброї, розвідданих
- Нові великі пакети допомоги
- Ультиматуми, погрози, вимоги до України
- Прориви в дипломатії

Поверни JSON:
{{
  "important": true/false,
  "reason": "коротке пояснення"
}}

Тільки JSON."""

    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Ти - AI-редактор. Відповідай тільки валідним JSON."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=200,
            temperature=0.3
        )
        
        result_text = response.choices[0].message.content.strip()
        
        # Remove markdown if present
        if result_text.startswith('```'):
            result_text = result_text.split('```')[1]
            if result_text.startswith('json'):
                result_text = result_text[4:]
        
        result = json.loads(result_text)
        return result.get('important', False), result.get('reason', 'Unknown')
        
    except Exception as e:
        print(f"Error checking importance: {e}")
        # Fallback: publish if uncertain
        return True, f"AI error, publishing by default: {e}"
