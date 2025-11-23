# ✅ НОВАЯ ЛОГИКА ПУБЛИКАЦИИ НОВОСТЕЙ

## Дата: 2025-11-19

---

## 🎯 СИСТЕМА РАСПРЕДЕЛЕНИЯ НОВОСТЕЙ

### Логика по score:

| Score | Канал | Описание |
|-------|-------|----------|
| **75-80** | 📱 **Telegram** | Важные новости, срочные события |
| **80+** | 💎 **Premium Insights** | Топовые аналитические материалы |
| **< 75** | 🌐 **Сайт** | Обычные новости |

---

## 📱 TELEGRAM (75-80 баллов)

### Файл: `telegram_poster_worker.py`

**Параметры:**
```python
HOT_NEWS_MIN_THRESHOLD = 75    # Минимум для Telegram
HOT_NEWS_MAX_THRESHOLD = 80    # Максимум для Telegram (выше → Premium)
```

**Логика:**
```python
# Публикуются новости с 75 <= score < 80
cursor = db.news_articles.find({
    "top_score": {
        "$gte": 75,  # Минимум 75
        "$lt": 80    # Меньше 80 (иначе Premium)
    },
    "created_at": {"$gte": two_hours_ago}  # Только свежие (< 2 часов)
})
```

**Текущая статистика:**
- ✅ 44 новости в диапазоне 75-80
- ✅ Постятся только свежие (< 2 часов)

---

## 💎 PREMIUM INSIGHTS (80+ баллов)

### Файл: `premium_insights_worker.py`

**Параметры:**
```python
PREMIUM_SCORE_THRESHOLD = 80   # Минимум для Premium Insights
TOP_INSIGHTS_COUNT = 6         # Топ-6 новостей
```

**Логика:**
```python
# Публикуются новости с score >= 80
top_news = await db.news_articles.find({
    "top_score": {"$gte": 80},  # Только score >= 80
    "created_at": {"$gte": last_48h}  # За последние 48 часов
}).sort([
    ("top_score", -1),    # Сортировка по score (выше первым)
    ("created_at", -1)    # При одинаковом score - новее первым
]).limit(6)
```

**Дополнительные функции:**
- Помечает новости флагом `is_premium_insight: true`
- Сбрасывает флаг для старых новостей, выпавших из топа
- Сохраняет в отдельную коллекцию `premium_insights`

**Текущая статистика:**
- ⚠️ 0 новостей с score >= 80
- Причина: максимальный score сейчас = 75

---

## 📊 ПОЧЕМУ МАКСИМУМ 75?

### Текущая формула:
```
TOP_SCORE = ((AI_Impact × 4) + (Sentiment × 2) + (Source_Reliability × 3) + (Social_Buzz × 3)) / 36 × 100
```

### Максимальные значения (сейчас):
- `AI_Impact = 3` (максимум от GPT)
- `Sentiment = 3` (максимум = bullish)
- `Source_Reliability = 3` (максимум в конфиге)
- `Social_Buzz = 0` ❗ **Всегда 0!**

### Расчет максимума:
```
Raw = (3×4) + (3×2) + (3×3) + (0×3) = 12 + 6 + 9 + 0 = 27
TOP_SCORE = (27 / 36) × 100 = 75.0
```

**Чтобы получить 80+:**
- Нужно `Social_Buzz >= 1`
- Или изменить веса в формуле

---

## 🔧 КАК ПОЛУЧИТЬ SCORE 80+

### Вариант 1: Добавить Social_Buzz

**Где:** `background_worker.py`, `twitter_collector.py`

**Как:**
1. При сборе новости подсчитывать:
   - Лайки/репосты в Twitter
   - Просмотры статьи
   - Количество комментариев
2. Конвертировать в шкалу 0-3:
   - 0 = нет активности
   - 1 = низкая (< 100 взаимодействий)
   - 2 = средняя (100-1000)
   - 3 = высокая (> 1000)

**Пример:**
```python
# При сборе новости:
social_buzz = 0
if tweet_likes + tweet_retweets > 1000:
    social_buzz = 3
elif tweet_likes + tweet_retweets > 100:
    social_buzz = 2
elif tweet_likes + tweet_retweets > 0:
    social_buzz = 1

# Сохранить:
"social_buzz": social_buzz  # Теперь может быть 1-3
```

**Результат:**
```
Raw = (3×4) + (3×2) + (3×3) + (3×3) = 12 + 6 + 9 + 9 = 36
TOP_SCORE = (36 / 36) × 100 = 100.0 (максимум!)
```

### Вариант 2: Изменить веса (НЕ рекомендуется)

**Где:** `ranking.py`

**Как:**
```python
# Увеличить вес AI_Impact:
raw_score = (ai_impact * 5) + (sentiment_score * 2) + (source_reliability * 3) + (social_buzz * 3)
```

**Результат:**
```
Raw = (3×5) + (3×2) + (3×3) + (0×3) = 15 + 6 + 9 + 0 = 30
TOP_SCORE = (30 / 39) × 100 = 76.9
```

❌ **Проблема:** Нужно пересчитать все существующие новости!

---

## 🧪 ТЕСТИРОВАНИЕ

### Создать тестовую новость с score 80+:

```python
# В MongoDB:
await db.news_articles.update_one(
    {"id": "test-news-id"},
    {
        "$set": {
            "social_buzz": 2,  # Добавить social_buzz
            # Это даст score = 75 + (2×3/36×100) = 75 + 16.7 = 91.7
        }
    }
)

# Пересчитать score:
cd /app/backend
python fix_scores.py
```

### Проверить результат:

```bash
# Должна появиться в Premium Insights:
mongosh test_database --quiet --eval '
db.news_articles.countDocuments({top_score: {$gte: 80}})
'

# Должна быть помечена флагом:
mongosh test_database --quiet --eval '
db.news_articles.findOne({top_score: {$gte: 80}}, {id:1, top_score:1, is_premium_insight:1})
'
```

---

## 📈 ТЕКУЩАЯ СТАТИСТИКА

```bash
mongosh test_database --quiet --eval '
print("=== РАСПРЕДЕЛЕНИЕ НОВОСТЕЙ ===");
print("< 75 (только сайт):", db.news_articles.countDocuments({top_score: {$lt: 75}}));
print("75-80 (Telegram):", db.news_articles.countDocuments({top_score: {$gte: 75, $lt: 80}}));
print("80+ (Premium):", db.news_articles.countDocuments({top_score: {$gte: 80}}));
print("\nМаксимальный score:", db.news_articles.find({}, {top_score:1}).sort({top_score:-1}).limit(1).toArray()[0].top_score);
'
```

**Результат:**
```
=== РАСПРЕДЕЛЕНИЕ НОВОСТЕЙ ===
< 75 (только сайт): 842
75-80 (Telegram): 44
80+ (Premium): 0

Максимальный score: 75
```

---

## ✅ ВЫВОДЫ

### Реализовано:
1. ✅ **Telegram:** публикует только 75-80 баллов
2. ✅ **Premium Insights:** публикует только 80+ баллов
3. ✅ Фильтр по времени (свежие новости < 2 часов для Telegram)
4. ✅ Флаг `is_premium_insight` для премиальных новостей

### Осталось (опционально):
1. ⚠️ Добавить `Social_Buzz` для получения score 80+
2. ⚠️ Протестировать Premium Insights с реальными новостями

### Рекомендации:
- **Текущая логика работает корректно**
- Для появления Premium Insights нужно либо:
  - Добавить подсчет `social_buzz` (лайки, репосты)
  - Или дождаться действительно сильных новостей с максимальными параметрами от GPT
- Система готова к автоматическому распределению, как только появятся новости 80+

---

## 🔍 КОМАНДЫ ДЛЯ МОНИТОРИНГА

### Проверить Telegram очередь:
```bash
mongosh test_database --quiet --eval '
var twoHoursAgo = new Date(Date.now() - 2*60*60*1000).toISOString();
print("Новостей для Telegram:", db.news_articles.countDocuments({
    top_score: {$gte: 75, $lt: 80},
    telegram_posted: {$ne: true},
    created_at: {$gte: twoHoursAgo}
}));
'
```

### Проверить Premium Insights:
```bash
mongosh test_database --quiet --eval '
var last48h = new Date(Date.now() - 48*60*60*1000).toISOString();
print("Новостей для Premium:", db.news_articles.countDocuments({
    top_score: {$gte: 80},
    created_at: {$gte: last48h}
}));
'
```

### Посмотреть логи:
```bash
# Telegram worker:
tail -f /var/log/supervisor/telegram_poster.err.log

# Premium worker:
tail -f /var/log/supervisor/premium_insights_worker.err.log
```

---

**Система настроена и готова к работе!** ✅
