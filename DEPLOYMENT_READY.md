# ✅ ГОТОВО ДО PRODUCTION DEPLOYMENT

## Дата: 2025-11-19

---

## 🔧 ЩО ВИПРАВЛЕНО

### 1. **supervisord.conf - Backend порт**
```diff
- command=python -m uvicorn server:app --host 0.0.0.0 --port=8000
+ command=/root/.venv/bin/uvicorn server:app --host 0.0.0.0 --port 8001 --workers 1 --reload
```
✅ Тепер backend на правильному порту 8001

### 2. **supervisord.conf - Frontend програма**
Додано секцію:
```ini
[program:frontend]
command=yarn start
directory=/app/frontend
autostart=true
autorestart=true
priority=5
environment=PATH="/usr/local/bin:/usr/bin:/bin",PORT="3000"
```
✅ Frontend буде запускатися на production

### 3. **.gitignore - Видалено блокування .env**
```diff
- *.env
- *.env.*
(видалено 10+ дублікатів)
```
✅ Тепер .env файли будуть включені в deployment

---

## 📝 ДОДАТКОВІ КОНФІГИ ДЛЯ PRODUCTION

### Environment Variables які потрібно встановити:

```bash
# Database
MONGO_URL=mongodb://localhost:27017
DB_NAME=test_database

# Backend
CORS_ORIGINS=https://news-pipeline.emergent.host,https://nowmarketnow.com

# Frontend
REACT_APP_BACKEND_URL=https://news-pipeline.emergent.host

# Telegram
TELEGRAM_CHANNEL_ID_RU=@ai_marketnow
TELEGRAM_CHANNEL_ID_EN=@marketnow_ai
TELEGRAM_BOT_TOKEN=[ваш токен]

# OpenAI
OPENAI_API_KEY=[ваш ключ]
# АБО
EMERGENT_LLM_KEY=[universal key]

# Frontend URL (для посилань в Telegram)
FRONTEND_URL=https://nowmarketnow.com

# Crypto
USDT_WALLET_ADDRESS=[ваш гаманець]
TRON_API_KEY=[ключ якщо є]
```

---

## 🚀 ЯК ЗРОБИТИ DEPLOYMENT

### Крок 1: Commit і Push зміни
```bash
git add .
git commit -m "Fix production deployment config"
git push
```

### Крок 2: Deploy в Emergent
1. Натисніть кнопку "Deploy" в Emergent UI
2. Дочекайтеся завершення (~10 хвилин)
3. Deployment створить:
   - `news-pipeline.emergent.host` (публічний URL)
   - Окрема MongoDB база
   - Окремі воркери

### Крок 3: Налаштування Environment Variables
1. Після deployment відкрийте Settings → Environment Variables
2. Додайте всі змінні з списку вище
3. Натисніть Save/Apply

### Крок 4: Перезапуск
```bash
# Якщо потрібно перезапустити після зміни env vars
supervisorctl restart all
```

---

## ✅ ПЕРЕВІРКА ПІСЛЯ DEPLOYMENT

### 1. Перевірити сайт:
```bash
curl https://news-pipeline.emergent.host/
```
**Очікується:** HTML сторінка

### 2. Перевірити API:
```bash
curl https://news-pipeline.emergent.host/api/news/latest?page=1
```
**Очікується:** JSON з новинами

### 3. Перевірити health воркерів:
```bash
curl https://news-pipeline.emergent.host/api/workers/health
```
**Очікується:** `{"healthy": true, "running_workers": 6}`

### 4. Дочекатися нових новин:
Через ~10 хвилин воркери повинні зібрати перші новини.
Перевірте:
```bash
curl https://news-pipeline.emergent.host/api/news/latest?page=1 | jq '.news | length'
```
**Очікується:** Число > 0

---

## 🎯 ВАЖЛИВО

### Після deployment на production:

1. **Воркери запустяться автоматично** (завдяки autostart=true)
2. **База буде порожня спочатку** - потрібно дочекатися першого збору новин
3. **Telegram посилання** будуть вести на ваш домен (FRONTEND_URL)
4. **Production працює 24/7** (не засинає як preview)

### Моніторинг:

**Перевірка статусу:**
```bash
curl https://news-pipeline.emergent.host/api/workers/health
```

**Перевірка логів (якщо є доступ):**
```bash
tail -f /var/log/supervisor/*.err.log
```

---

## 🔗 ПРИВ'ЯЗКА ДОМЕНУ

### Щоб прив'язати nowmarketnow.com:

1. В Emergent Settings → Custom Domain
2. Додайте: `nowmarketnow.com`
3. У вашого DNS провайдера додайте CNAME:
   ```
   nowmarketnow.com  →  news-pipeline.emergent.host
   ```
4. Дочекайтеся DNS propagation (~1-24 години)

---

## ✅ CHECKLIST

Перед deployment:
- [x] Backend порт виправлено на 8001
- [x] Frontend програма додана в supervisord.conf
- [x] .gitignore не блокує .env файли
- [x] Воркери мають autostart=true
- [ ] Commit і push зроблено
- [ ] Environment variables підготовлені

Після deployment:
- [ ] Сайт відкривається
- [ ] API працює
- [ ] Воркери запущені (health check)
- [ ] Новини з'являються (~10 хв)
- [ ] Telegram постинг працює
- [ ] Домен прив'язано (опціонально)

---

## 🎉 ОЧІКУВАНИЙ РЕЗУЛЬТАТ

Після правильного deployment:
- ✅ Сайт працює 24/7 на `news-pipeline.emergent.host`
- ✅ Воркери збирають новини кожні 5 хвилин
- ✅ Telegram постинг працює для новин 75-89 балів
- ✅ Premium Insights оновлюється для новин 90+
- ✅ Все працює автоматично без втручання

**Вартість:** 50 кредитів/місяць за deployed app

---

**Статус:** ✅ ГОТОВО ДО DEPLOYMENT
