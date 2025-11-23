# 📊 ПРОЦЕСС ОПРЕДЕЛЕНИЯ AI SCORE

## Полный цикл от сбора новости до расчета оценки

---

## 🔄 ШАГ 1: СБОР НОВОСТИ (background_worker.py)

### Время: Каждые 5 минут

**Что происходит:**
1. `background_worker` собирает новости из RSS источников
2. Для каждой новости создается запись в БД со следующими параметрами:

```python
{
    "id": "uuid",
    "title_en": "Article title",
    "content_en": "Article content",
    "source_name": "Cointelegraph",
    "source_reliability": 3,  # ← Первый параметр для AI Score!
    "social_buzz": 0,         # ← Второй параметр для AI Score!
    "analyzed": False,
    "top_score": 0.0          # ← Пока 0, будет рассчитан позже
}
```

**Откуда берутся начальные параметры:**
- `source_reliability`: берется из массива `rss_sources` в коде
  ```python
  rss_sources = [
      {"name": "Cointelegraph", "reliability": 3},  # High reliability
      {"name": "CoinDesk", "reliability": 3},
      {"name": "Bitcoin Magazine", "reliability": 3}
  ]
  ```
- `social_buzz`: пока всегда 0 (в будущем можно добавить подсчет лайков/репостов)

---

## 🤖 ШАГ 2: АНАЛИЗ С ПОМОЩЬЮ GPT (analyzer_worker.py → server.py)

### Время: Каждые 5 минут (обрабатывает pending новости)

**Что происходит:**
1. `analyzer_worker` находит новости с `analyzed: false`
2. Вызывает функцию `generate_analysis_background()` в `server.py`
3. Отправляет запрос к GPT-4o-mini с промптом:

```python
# Промпт для GPT в ai_analysis.py (строка 60-70):
"market_impact": {
  "level_en": "weak/medium/strong",
  "level_ru": "слабое/среднее/сильное",
  "sentiment_en": "bullish/bearish/neutral",
  "sentiment_ru": "бычье/медвежье/нейтральное",
  "score": 1-3  # ← GPT генерирует этот score!
}
```

**GPT анализирует новость и возвращает:**
- `market_impact.score`: **1, 2 или 3** (слабое/среднее/сильное влияние)
- `market_impact.sentiment`: **bullish/bearish/neutral/mixed**

**Пример ответа GPT:**
```json
{
  "free_content": {
    "market_impact": {
      "score": 2,           // ← AI Impact (0-3)
      "sentiment_en": "bullish"  // ← Sentiment
    }
  }
}
```

---

## 📐 ШАГ 3: РАСЧЕТ TOP_SCORE (ranking.py)

### Время: Сразу после получения анализа от GPT

**Где происходит:** `server.py`, строка 649
```python
updated_top_score = update_news_top_score(news_doc, analysis_doc)
```

**Функция `update_news_top_score()` в `ranking.py`:**

### 3.1 Извлечение параметров:

```python
# Из новости:
source_reliability = news_doc.get('source_reliability', 2)  # 1-3
social_buzz = news_doc.get('social_buzz', 0)               # 0-3

# Из анализа GPT:
ai_impact = analysis_doc['free_content']['market_impact']['score']  # 0-3
sentiment = analysis_doc['free_content']['market_impact']['sentiment_en']

# Конвертация sentiment в score:
sentiment_score = parse_sentiment_to_score(sentiment)
# bullish → 3
# mixed → 2
# neutral → 1
# bearish → 0
```

### 3.2 Формула расчета:

```python
# Шаг 1: Рассчитать raw_score (0-36)
raw_score = (ai_impact * 4) + (sentiment_score * 2) + (source_reliability * 3) + (social_buzz * 3)

# Пример:
# ai_impact = 2
# sentiment_score = 3 (bullish)
# source_reliability = 3
# social_buzz = 0
# raw_score = (2*4) + (3*2) + (3*3) + (0*3) = 8 + 6 + 9 + 0 = 23

# Шаг 2: Конвертировать в шкалу 0-100
top_score = (raw_score / 36.0) * 100.0

# Пример:
# top_score = (23 / 36) * 100 = 63.9
```

### 3.3 Сохранение в БД:

```python
await db.news_articles.update_one(
    {"id": news_id}, 
    {
        "$set": {
            "analyzed": True,
            "top_score": 63.9,  # ← AI Score рассчитан!
            "is_published": True
        }
    }
)
```

---

## 📊 ИТОГОВАЯ ФОРМУЛА

```
TOP_SCORE (0-100) = ((AI_Impact × 4) + (Sentiment × 2) + (Source_Reliability × 3) + (Social_Buzz × 3)) / 36 × 100

Где:
• AI_Impact: 0-3 (определяет GPT)
• Sentiment: 0-3 (определяет GPT: bearish=0, neutral=1, mixed=2, bullish=3)
• Source_Reliability: 1-3 (берется из конфига источника)
• Social_Buzz: 0-3 (пока всегда 0, может быть добавлено в будущем)
```

---

## 🎯 ПРИМЕРЫ РАСЧЕТА

### Пример 1: Средняя новость
```
AI_Impact = 2 (medium)
Sentiment = 1 (neutral)
Source_Reliability = 3 (Cointelegraph)
Social_Buzz = 0

Raw = (2×4) + (1×2) + (3×3) + (0×3) = 8 + 2 + 9 + 0 = 19
TOP_SCORE = (19 / 36) × 100 = 52.8
```

### Пример 2: Сильная бычья новость
```
AI_Impact = 3 (strong)
Sentiment = 3 (bullish)
Source_Reliability = 3 (CoinDesk)
Social_Buzz = 0

Raw = (3×4) + (3×2) + (3×3) + (0×3) = 12 + 6 + 9 + 0 = 27
TOP_SCORE = (27 / 36) × 100 = 75.0
```

### Пример 3: Максимальный score (теоретически)
```
AI_Impact = 3 (strong)
Sentiment = 3 (bullish)
Source_Reliability = 3 (high)
Social_Buzz = 3 (viral)

Raw = (3×4) + (3×2) + (3×3) + (3×3) = 12 + 6 + 9 + 9 = 36
TOP_SCORE = (36 / 36) × 100 = 100.0
```

---

## ⏱️ ВРЕМЕННАЯ ЛИНИЯ

```
00:00 - background_worker собирает новость
        ↓ source_reliability = 3, top_score = 0
        
00:01 - Новость сохранена в БД (analyzed=false)
        
00:05 - analyzer_worker замечает новость
        ↓
        
00:06 - Отправка запроса к GPT-4o-mini
        ↓
        
00:08 - GPT возвращает анализ:
        • market_impact.score = 2
        • sentiment = "bullish"
        ↓
        
00:09 - ranking.py рассчитывает top_score:
        • ai_impact = 2
        • sentiment_score = 3
        • source_reliability = 3
        • social_buzz = 0
        • raw = 23
        • top_score = 63.9
        ↓
        
00:10 - Новость обновлена в БД:
        • analyzed = true
        • top_score = 63.9
        • is_published = true
        
00:11 - telegram_poster_worker проверяет:
        • top_score >= 75? ❌ (63.9 < 75)
        • НЕ публикуется в Telegram
```

---

## 🔍 КАК ПРОВЕРИТЬ РАСЧЕТ

### Команда для проверки конкретной новости:

```bash
mongosh test_database --quiet --eval '
var newsId = "ваш-news-id";

// Получить новость
var news = db.news_articles.findOne({id: newsId});
print("=== НОВОСТЬ ===");
print("Title:", news.title_en.substring(0, 50));
print("Source Reliability:", news.source_reliability);
print("Social Buzz:", news.social_buzz);
print("Top Score:", news.top_score);

// Получить анализ
var analysis = db.news_analyses.findOne({news_id: newsId});
if (analysis && analysis.free_content && analysis.free_content.market_impact) {
    print("\n=== АНАЛИЗ GPT ===");
    print("AI Impact:", analysis.free_content.market_impact.score);
    print("Sentiment:", analysis.free_content.market_impact.sentiment_en);
    
    // Пересчитать вручную
    var ai = analysis.free_content.market_impact.score;
    var sentiment_str = analysis.free_content.market_impact.sentiment_en.toLowerCase();
    var sentiment = 1;
    if (sentiment_str.includes("bull")) sentiment = 3;
    else if (sentiment_str.includes("bear")) sentiment = 0;
    else if (sentiment_str.includes("mixed")) sentiment = 2;
    
    var raw = (ai * 4) + (sentiment * 2) + (news.source_reliability * 3) + (news.social_buzz * 3);
    var calculated = Math.round((raw / 36.0) * 100 * 10) / 10;
    
    print("\n=== РАСЧЕТ ===");
    print("Raw Score:", raw);
    print("Calculated Top Score:", calculated);
    print("Match:", calculated === news.top_score ? "✅" : "❌");
}
'
```

---

## 📝 ВАЖНЫЕ МОМЕНТЫ

### Когда НЕ рассчитывается top_score:
- ❌ До анализа GPT (top_score = 0)
- ❌ Если анализ завершился с ошибкой
- ❌ Если GPT не вернул `market_impact.score`

### Когда пересчитывается top_score:
- ✅ После каждого успешного анализа GPT
- ✅ При запуске скрипта `fix_scores.py` (ручной пересчет)

### Почему могут быть расхождения:
1. **Старый код**: До исправлений использовались другие значения `source_reliability` (8, 9)
2. **Кэширование**: Если новость уже проанализирована, повторный анализ не запускается
3. **Ошибки GPT**: Если GPT вернет неправильный формат данных

---

## 🎯 ВЫВОДЫ

**AI Score определяется в 3 этапа:**
1. **Сбор** (background_worker) → устанавливает `source_reliability`
2. **Анализ GPT** (analyzer_worker + GPT-4o-mini) → генерирует `ai_impact` и `sentiment`
3. **Расчет** (ranking.py) → комбинирует все параметры в формулу → получается `top_score (0-100)`

**Ключевой момент:** GPT определяет только 2 параметра из 4 (`ai_impact` и `sentiment`), остальные берутся из конфигурации источника и метаданных новости.
