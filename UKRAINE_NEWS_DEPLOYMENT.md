# 🇺🇦 Ukraine News Worker - Deployment Guide

## Що було змінено

### ✅ Основні зміни

1. **Повний текст статей** (`ukraine_news_worker.py`)
   - Додано `newspaper3k` для витягування повного тексту
   - Функція `extract_full_article()` з user-agent headers
   - Оновлено `translate_and_summarize()` для роботи з повним текстом

2. **Нові джерела** (`ukraine_news_worker.py`)
   - Washington Post
   - Wall Street Journal
   - The Economist
   - **Всього: 17 джерел**

3. **Розширений AI фільтр** (`ukraine_news_ai_filter.py`)
   - 5 категорій: Військові, Економіка, Дипломатія, Технології, Міжнародна підтримка
   - Менш суворий фільтр для більшої різноманітності

4. **Збільшена частота** (`ukraine_news_worker.py`)
   - З 1 новини → 2-3 новини за цикл
   - Цикл: кожні 5 хвилин

5. **Нові залежності** (`requirements.txt`)
   - `newspaper3k==0.2.8`
   - `lxml_html_clean==0.4.3`
   - Оновлено через `pip freeze`

6. **Supervisor конфігурація** (`supervisord.conf`)
   - Додано секції для всіх 7 воркерів
   - `ukraine_news_worker` з пріоритетом 45

---

## 📋 Чеклист для деплою на Railway

### Перед деплоєм:

- [x] ✅ Код оновлено
- [x] ✅ requirements.txt оновлено
- [x] ✅ supervisord.conf містить ukraine_news_worker
- [ ] ⚠️  Environment variables на Railway (перевірте)
- [ ] ⚠️  Railway service перезапущено

### Environment Variables (Railway):

```bash
# MongoDB
MONGO_URL=<railway_mongodb_url>
DB_NAME=<your_db_name>

# OpenAI
OPENAI_API_KEY=<your_openai_key>

# Telegram
TELEGRAM_BOT_TOKEN_RU=<your_bot_token>
TELEGRAM_CHANNEL_ID=@nownewnow

# Frontend (optional)
FRONTEND_URL=https://nowmarketnow.com
```

---

## 🚀 Deployment Steps

### 1. Push Changes to Railway

```bash
# Якщо ви використовуєте Railway CLI:
railway up

# Або через Git:
git add .
git commit -m "Enhanced Ukraine News Worker: full text extraction + new sources"
git push
```

### 2. Verify Deployment

Після деплою перевірте логи:

```bash
railway logs
```

Або через Railway Dashboard → Logs → Фільтр по "ukraine_news_worker"

### 3. Expected Log Output

Успішний запуск:
```
🇺🇦 Ukraine News Worker started - checking every 5 minutes
✓ MongoDB connected
🇺🇦 Starting Ukraine news fetch cycle with AI filter...
📊 Collected X articles, grouping by events...
📊 Grouped into Y unique events
✓ Important event: <event_summary>
✓ Extracted 2500 characters from article
✓ Posted 1/3: <article_title>
✓ Cycle complete: X articles, Y events, Z posted, W filtered
💤 Sleeping for 5 minutes...
```

### 4. Monitor First Posts

Перевірте канал [@nownewnow](https://t.me/nownewnow) через 5-10 хвилин.

**Очікуваний формат постів:**
```
🇺🇦 [Заголовок українською]

[Повний текст статті українською - не короткий опис!]

📰 Джерело: Reuters
🔗 [Читати оригінал](url)
```

---

## 🔍 Troubleshooting

### Проблема: Воркер не стартує

**Логи:**
```bash
railway logs --filter ukraine_news_worker
```

**Перевірити:**
- Environment variables встановлені?
- `OPENAI_API_KEY` дійсний?
- `TELEGRAM_BOT_TOKEN_RU` правильний?
- MongoDB підключення працює?

### Проблема: Пости все ще короткі

**Причини:**
1. Старий код на Railway (не задеплоєно)
2. Article extraction fails → fallback до description
3. Сайти блокують requests

**Рішення:**
- Перевірте логи на "✓ Extracted X characters"
- Якщо бачите "⚠ Article too short" → працює fallback
- Якщо бачите "✗ Article extraction failed" → проблема з мережею/блокуванням

### Проблема: Мало новин

**Причини:**
1. AI фільтр занадто суворий
2. Мало статей про Україну в цей час
3. Дублікати вже постились

**Рішення:**
- Перевірте логи: "⊘ Filtered: <reason>"
- Подивіться співвідношення "posted" vs "filtered"
- Якщо filtered > 80%, можна послабити фільтр ще більше

### Проблема: Помилки newspaper3k

**Логи:**
```
✗ Article extraction failed: 403/404/500
```

**Норма:** Деякі сайти блокують автоматичні запити. Воркер використовує fallback до RSS description.

---

## 📊 Metrics to Monitor

### Healthy Worker:
- ✅ Цикл виконується кожні 5 хв
- ✅ 10-30 статей збирається за цикл
- ✅ 3-8 подій ідентифікується
- ✅ 1-3 важливих події постяться
- ✅ 70%+ статей мають full text extraction

### Unhealthy Worker:
- ❌ Цикл не виконується
- ❌ 0 статей збирається
- ❌ Всі події фільтруються
- ❌ MongoDB errors
- ❌ OpenAI API errors (rate limit, invalid key)

---

## 🎯 Expected Results

### Раніше:
```
🇺🇦 Стів Розенберг: Кремль мовчить про злану...

📰 Джерело: BBC
🔗 Читати оригінал
```

### Тепер:
```
🇺🇦 Стів Розенберг: Кремль мовчить про злану плану – але радить Києву прийняти

Росія та Україна можуть незабаром вступити в період інтенсивної 
дипломатії, пише редактор BBC з Росії. Кремль зберігає мовчання щодо 
витоку останнього проєкту пропозиції США та Росії, який в основному 
включає поступки з боку України, а не Росії. Однак прес-секретар 
Володимира Путіна Дмитро Пєсков заявив, що Москва радить Києву 
"прислухатися" до слів керівництва США...

[продовження повного тексту]

📰 Джерело: BBC
🔗 Читати оригінал
```

---

## ✅ Deployment Checklist Complete

- [x] Code changes ready
- [x] Dependencies updated
- [x] Supervisor config updated
- [x] Backend testing: 100% pass (15/15)
- [ ] Deploy to Railway
- [ ] Verify logs
- [ ] Check channel posts
- [ ] Monitor for 24h

---

**Готово до деплою! 🚀**
