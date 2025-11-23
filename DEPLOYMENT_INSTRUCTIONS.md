# 🚀 ІНСТРУКЦІЯ: DEPLOYMENT НА PRODUCTION

## ⚡ ШВИДКИЙ СТАРТ

### Крок 1: Зберегти на GitHub (ОБОВ'ЯЗКОВО!)
1. В Emergent чаті натисніть кнопку **"Save to Github"**
2. Дочекайтеся підтвердження що код збережено

### Крок 2: Preview (Рекомендовано)
1. Натисніть кнопку **"Preview"** у верхньому правому куті
2. Перевірте що сайт відкривається
3. Перевірте що новини відображаються

### Крок 3: Deploy на Production
1. Натисніть кнопку **"Deploy"** у верхньому правому куті чату
2. Натисніть **"Deploy Now"**
3. Дочекайтеся завершення (~10 хвилин)
4. Отримаєте URL: `https://news-pipeline.emergent.host`

---

## 📋 ЩО ВІДБУВАЄТЬСЯ ПІД ЧАС DEPLOYMENT

### Emergent автоматично:
1. ✅ Створює окрему production базу даних (MongoDB)
2. ✅ Розгортає backend на порту 8001
3. ✅ Розгортає frontend на порту 3000
4. ✅ Запускає всі 6 воркерів через supervisor
5. ✅ Налаштовує HTTPS сертифікати
6. ✅ Створює публічний URL

### Час deployment: ~10 хвилин

---

## ⚙️ ПІСЛЯ DEPLOYMENT

### ❗ ВАЖЛИВО: Налаштувати Environment Variables

1. Відкрийте deployed app URL
2. Перейдіть в Settings → Environment Variables
3. Додайте ВСІ необхідні змінні:

```bash
# Обов'язкові змінні:
MONGO_URL=mongodb://localhost:27017
DB_NAME=test_database

# OpenAI (виберіть один):
OPENAI_API_KEY=sk-...
# АБО
EMERGENT_LLM_KEY=...

# Telegram:
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHANNEL_ID_RU=@ai_marketnow
TELEGRAM_CHANNEL_ID_EN=@marketnow_ai

# Frontend:
REACT_APP_BACKEND_URL=https://news-pipeline.emergent.host

# Додаткові:
FRONTEND_URL=https://nowmarketnow.com
USDT_WALLET_ADDRESS=...
CORS_ORIGINS=https://news-pipeline.emergent.host,https://nowmarketnow.com
```

4. Збережіть зміни
5. Воркери автоматично перезапустяться

---

## ✅ ПЕРЕВІРКА ПІСЛЯ DEPLOYMENT

### 1. Перевірити сайт (через 1 хв після deployment):
```
Відкрийте: https://news-pipeline.emergent.host
```
**Очікується:** Сайт відкривається, дизайн завантажується

### 2. Перевірити API (через 1 хв):
```bash
curl https://news-pipeline.emergent.host/api/news/latest?page=1
```
**Очікується:** JSON з новинами (може бути порожній спочатку)

### 3. Перевірити Health воркерів (через 2 хв):
```bash
curl https://news-pipeline.emergent.host/api/workers/health
```
**Очікується:** 
```json
{
  "healthy": true,
  "running_workers": 6
}
```

### 4. Дочекатися перших новин (через 10 хв):
Воркери почнуть збирати новини через ~5-10 хвилин після запуску.

Перевірте:
```bash
curl https://news-pipeline.emergent.host/api/news/latest?page=1
```
**Очікується:** Новини з'являються

---

## 🔍 ДІАГНОСТИКА ПРОБЛЕМ

### Якщо сайт не відкривається:
- Дочекайтеся завершення deployment (10 хв)
- Перевірте що deployment completed (не failed)
- Спробуйте відкрити в іншому браузері

### Якщо API повертає помилку:
- Перевірте Environment Variables
- Переконайтеся що OPENAI_API_KEY або EMERGENT_LLM_KEY встановлено
- Перезапустіть воркери (якщо є доступ)

### Якщо воркери не працюють:
```bash
curl https://news-pipeline.emergent.host/api/workers/health
```
Якщо `"healthy": false`:
- Перевірте Environment Variables
- Зверніться до support в Emergent
- Можна зробити rollback і спробувати знову

### Якщо новини не з'являються:
- Дочекайтеся 15-20 хвилин (перший цикл збору)
- Перевірте health воркерів
- Перевірте що OPENAI_API_KEY працює

---

## 🔗 ПРИВ'ЯЗКА CUSTOM DOMAIN

### Щоб використовувати nowmarketnow.com:

**В Emergent:**
1. Settings → Custom Domain
2. Введіть: `nowmarketnow.com`
3. Скопіюйте CNAME record

**У вашого DNS провайдера:**
1. Додайте CNAME запис:
   ```
   Type: CNAME
   Name: @ (або nowmarketnow.com)
   Value: news-pipeline.emergent.host
   TTL: 3600
   ```
2. Збережіть зміни

**Очікування:**
- DNS propagation: 1-24 години
- Після цього nowmarketnow.com буде працювати!

### Оновити FRONTEND_URL:
Коли домен запрацює, оновіть:
```bash
FRONTEND_URL=https://nowmarketnow.com
```

Це потрібно щоб посилання в Telegram вели на ваш домен.

---

## 💰 ВАРТІСТЬ

### Production Deployment:
- **50 кредитів/місяць** за deployed app
- Включає:
  - 24/7 hosting
  - HTTPS сертифікати
  - Керована інфраструктура
  - Automatic scaling
  - Backup та rollback
  - Custom domain support

### Безкоштовно:
- Preview environment (але засинає при неактивності)
- Rollback до попередньої версії
- Git integration

---

## 🎯 ОЧІКУВАНИЙ РЕЗУЛЬТАТ

### Після успішного deployment:

**Сайт:**
- ✅ Працює 24/7 на `https://news-pipeline.emergent.host`
- ✅ Не засинає (на відміну від preview)
- ✅ Швидкий і стабільний

**Воркери:**
- ✅ Збирають новини кожні 5 хвилин
- ✅ Аналізують через GPT
- ✅ Постять в Telegram (75-89 балів)
- ✅ Оновлюють Premium Insights (90+)

**Новини:**
- ✅ Перші новини через 10-15 хвилин
- ✅ Постійне оновлення
- ✅ AI Score відображається
- ✅ Telegram постинг працює

---

## 🔄 ЯКЩО ЩОсь ПІШЛО НЕ ТАК

### Rollback до стабільної версії:
1. В Emergent UI → History/Rollback
2. Виберіть checkpoint: "WORKING VERSION: All workers functional"
3. Натисніть Restore

### Або повторний deployment:
1. Виправте проблему в коді
2. Збережіть на GitHub
3. Зробіть Deploy знову

---

## 📞 ПІДТРИМКА

### Якщо потрібна допомога:
1. Перевірте логи в Emergent dashboard
2. Зверніться до Emergent support
3. Використайте rollback якщо critical

### Документація:
- `STABLE_VERSION_CHECKPOINT.md` - стабільна версія
- `DEPLOYMENT_READY.md` - технічні деталі
- `FINAL_SUMMARY_DEPLOYMENT.md` - повний звіт

---

## ✅ CHECKLIST

**Перед deployment:**
- [ ] Збережено на GitHub
- [ ] Preview протестовано
- [ ] Environment variables підготовлені (список вище)

**Під час deployment:**
- [ ] Натиснуто Deploy Now
- [ ] Дочекалися завершення (~10 хв)
- [ ] Отримали production URL

**Після deployment:**
- [ ] Налаштовано Environment Variables
- [ ] Перевірено сайт відкривається
- [ ] Перевірено API працює
- [ ] Перевірено health воркерів
- [ ] Дочекалися перших новин (~15 хв)
- [ ] (Опціонально) Прив'язано custom domain

---

## 🎉 ГОТОВО!

Після виконання всіх кроків у вас буде:
- ✅ Production сайт працює 24/7
- ✅ Воркери автоматично збирають новини
- ✅ Telegram постинг працює
- ✅ Все стабільно без втручання

**Час до повного запуску:** ~20-25 хвилин  
(10 хв deployment + 10 хв перші новини + 5 хв налаштування)

---

**Успішного deployment! 🚀**
