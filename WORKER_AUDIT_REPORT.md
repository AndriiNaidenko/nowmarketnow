# 📋 АУДИТ СИСТЕМЫ ВОРКЕРОВ
## Дата: 2025-11-19

---

## 1️⃣ ТЕКУЩИЕ ВОРКЕРЫ В СИСТЕМЕ

### ✅ Активные воркеры (с supervisor конфигами):

| Воркер | Файл | Supervisor Config | Статус | Интервал | Приоритет |
|--------|------|------------------|---------|----------|-----------|
| **background_worker** | `background_worker.py` | ✅ Есть | 🟢 RUNNING | 300s (5 мин) | 10 |
| **analyzer_worker** | `analyzer_worker.py` | ✅ Есть | 🟢 RUNNING | 300s (5 мин) | 15 |
| **telegram_poster** | `telegram_poster_worker.py` | ✅ Есть | 🟢 RUNNING | N/A | 20 |
| **daily_top_worker** | `daily_top_worker.py` | ✅ Есть | 🟢 RUNNING | N/A | 20 |
| **news_pipeline** | `news_pipeline_worker.py` | ✅ Есть | 🟢 RUNNING | 300s (5 мин) | 15 |

### ⚠️ Воркеры БЕЗ supervisor конфигов (не запускаются автоматически):

| Воркер | Файл | Supervisor Config | Причина |
|--------|------|------------------|---------|
| **premium_insights_worker** | `premium_insights_worker.py` | ❌ НЕТ | Конфиг не создан |
| **crypto_monitor_worker** | `crypto_monitor_worker.py` | ❌ НЕТ | Конфиг не создан |

---

## 2️⃣ КАК СТАРТУЮТ ВОРКЕРЫ

### Механизм запуска:
- **Через Supervisor** - все воркеры управляются процесс-менеджером `supervisord`
- **Конфигурация**: `/etc/supervisor/conf.d/*.conf`
- **autostart=true** - автоматический старт при загрузке supervisor
- **autorestart=true** - автоматический перезапуск при падении
- **startretries=10** - до 10 попыток перезапуска

### Команда запуска (пример):
```bash
command=/root/.venv/bin/python background_worker.py
directory=/app/backend
```

### Логи воркеров:
```
/var/log/supervisor/background_worker.log
/var/log/supervisor/background_worker.err.log
/var/log/supervisor/analyzer_worker.log
/var/log/supervisor/analyzer_worker.err.log
/var/log/supervisor/telegram_poster.log
/var/log/supervisor/telegram_poster.err.log
/var/log/supervisor/daily_top_worker.log
/var/log/supervisor/daily_top_worker.err.log
/var/log/supervisor/news_pipeline.log
/var/log/supervisor/news_pipeline.err.log
```

---

## 3️⃣ ЧТО ПРОИСХОДИТ ПРИ ДЕПЛОЕ

### Текущая проблема:
```
❌ ПРОБЛЕМА: После деплоя воркеры перестают работать
```

### Анализ причин:

#### 🔴 КРИТИЧЕСКАЯ ПРОБЛЕМА #1: КОНФЛИКТ ВОРКЕРОВ
**Симптом**: Два воркера делают одно и то же!
- `background_worker.py` - сбор новостей + анализ (старая архитектура)
- `news_pipeline_worker.py` - unified worker (новая архитектура)

**Последствия**:
- Дублирование работы
- Конкуренция за одни и те же записи в БД
- Возможные race conditions
- Непредсказуемое поведение

**Текущее состояние**:
- Оба воркера запущены одновременно! ⚠️
- news_pipeline показывает "0 new articles" - возможно, background_worker их уже забрал

#### 🔴 КРИТИЧЕСКАЯ ПРОБЛЕМА #2: ОТСУТСТВУЮЩИЕ КОНФИГИ
**Воркеры без автозапуска**:
- `premium_insights_worker.py` - нет `.conf`
- `crypto_monitor_worker.py` - нет `.conf`

**Последствия**:
- Эти воркеры НЕ запускаются автоматически при деплое
- Функции, которые они реализуют, не работают после деплоя
- Нужно запускать вручную

#### 🟡 ПРОБЛЕМА #3: ПРОЦЕСС ДЕПЛОЯ
**Что происходит**:
1. Код обновляется в `/app/backend/`
2. Supervisor перезапускает все процессы
3. Воркеры с `autostart=true` поднимаются заново
4. НО если в коде есть ошибки → воркер падает
5. Если `startretries` исчерпаны → статус становится FATAL

**Команда деплоя** (предположительно):
```bash
# В Emergent preview environment:
git pull  # или другой механизм обновления кода
sudo supervisorctl restart all
```

---

## 4️⃣ ДЕТАЛЬНАЯ ЛОГИКА КАЖДОГО ВОРКЕРА

### 🔵 background_worker.py
**Функции**:
1. Сбор новостей из RSS (CryptoCompare)
2. Сбор твитов через Twitter collector
3. Scraping полного текста статей
4. Запуск анализа для pending news
5. Обновление heartbeat в БД

**Интервал**: 300 секунд (5 минут)

**Логика цикла**:
```python
while True:
    - update_heartbeat()
    - fetch_rss_news()  # Сбор RSS
    - fetch_twitter_news()  # Сбор Twitter
    - analyze_pending_news()  # Анализ
    - sleep(300)
```

**Зависимости**:
- MongoDB
- OpenAI API (для анализа)
- RSS источники
- Nitter instances (для Twitter)

---

### 🔵 analyzer_worker.py
**Функция**: ТОЛЬКО анализ pending новостей (специализированный)

**Интервал**: 300 секунд (5 минут)

**Логика**:
```python
while True:
    - find pending news (analyzed=False)
    - sort by: source_reliability DESC, created_at DESC
    - analyze top 20 news
    - concurrent analysis (5 parallel tasks)
    - sleep(300)
```

**Преимущество**: Работает быстрее и чаще, чем background_worker

---

### 🔵 telegram_poster_worker.py
**Функция**: Постинг новостей в Telegram канал

**Логика**:
- Ищет новости с `ai_score >= 40`
- Отправляет сообщения в Telegram
- Использует ссылки на `nowmarketnow.com/news/{id}`

**Исправление (сделано)**:
```python
# Было: AI Impact Score: {score}/50
# Стало: AI Impact Score: {score}/100 ✅
```

---

### 🔵 daily_top_worker.py
**Функция**: Обновление топовых новостей

**Логика**:
- Находит топ-6 новостей за последние 24 часа
- По полю `top_score`
- Помечает их `is_premium_insight = true`

---

### 🔵 news_pipeline_worker.py (❗ НОВЫЙ, НО КОНФЛИКТУЕТ)
**Функция**: Unified state-machine worker

**State Machine**:
1. `raw_fetched` → Fetch headers/links
2. `content_fetched` → Scrape full article
3. `analyzed` → GPT-5.1 analysis + translation
4. `ready_for_front` → Mark as ready

**Проблема**: Конфликтует с background_worker + analyzer_worker!

**Текущее состояние**:
- Запущен, но не находит новых статей (0 articles)
- Возможно, background_worker забирает их раньше

---

### 🔵 premium_insights_worker.py (❌ НЕТ КОНФИГА)
**Файл существует**: `/app/backend/premium_insights_worker.py`
**Supervisor config**: ❌ ОТСУТСТВУЕТ

**Что нужно**:
```ini
[program:premium_insights_worker]
command=/root/.venv/bin/python premium_insights_worker.py
directory=/app/backend
autostart=true
autorestart=true
...
```

---

### 🔵 crypto_monitor_worker.py (❌ НЕТ КОНФИГА)
**Файл существует**: `/app/backend/crypto_monitor_worker.py`
**Supervisor config**: ❌ ОТСУТСТВУЕТ

**Что нужно**:
```ini
[program:crypto_monitor_worker]
command=/root/.venv/bin/python crypto_monitor_worker.py
directory=/app/backend
autostart=true
autorestart=true
...
```

---

## 5️⃣ ПЛАН ИСПРАВЛЕНИЯ

### ✅ Вариант A: Multi-Worker Architecture (РЕКОМЕНДУЮ)

#### Шаг 1: Отключить news_pipeline_worker
```bash
sudo rm /etc/supervisor/conf.d/news_pipeline.conf
sudo supervisorctl reread
sudo supervisorctl update
```

#### Шаг 2: Создать конфиги для отсутствующих воркеров
```bash
# premium_insights_worker.conf
# crypto_monitor_worker.conf
```

#### Шаг 3: Перезапустить все
```bash
sudo supervisorctl restart all
```

### ✅ Вариант B: Single Worker (State Machine)

#### Шаг 1: Отключить старые воркеры
```bash
sudo rm /etc/supervisor/conf.d/background_worker.conf
sudo rm /etc/supervisor/conf.d/analyzer_worker.conf
```

#### Шаг 2: Оставить только news_pipeline
```bash
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl restart news_pipeline
```

#### Шаг 3: Проверить работу
```bash
tail -f /var/log/supervisor/news_pipeline.log
```

---

## 6️⃣ HEALTH CHECK ENDPOINT

### План реализации:

#### Добавить в `server.py`:
```python
@app.get("/api/workers/health")
async def workers_health_check():
    """Check status of all background workers"""
    db = await get_database()
    
    workers_status = await db.system_status.find(
        {"_id": {"$in": [
            "background_worker",
            "analyzer_worker", 
            "telegram_poster",
            "daily_top_worker",
            "news_pipeline"
        ]}}
    ).to_list(length=10)
    
    return {
        "workers": workers_status,
        "healthy": len(workers_status) > 0,
        "count": len(workers_status)
    }
```

#### Формат ответа:
```json
{
  "workers": [
    {
      "_id": "background_worker",
      "status": "running",
      "last_heartbeat": "2025-11-19T10:35:00Z",
      "last_cycle": "2025-11-19T10:34:50Z",
      "consecutive_errors": 0
    },
    {
      "_id": "analyzer_worker",
      "status": "running",
      "last_heartbeat": "2025-11-19T10:35:02Z",
      "last_cycle": "2025-11-19T10:34:48Z",
      "consecutive_errors": 0
    }
  ],
  "healthy": true,
  "count": 2
}
```

---

## 7️⃣ РЕКОМЕНДАЦИИ

### 🎯 Немедленные действия:

1. **ВЫБРАТЬ АРХИТЕКТУРУ**: Multi-worker ИЛИ Single-worker (нельзя оба сразу!)
2. **ОТКЛЮЧИТЬ КОНФЛИКТУЮЩИЙ ВОРКЕР**: Либо news_pipeline, либо background_worker
3. **СОЗДАТЬ ОТСУТСТВУЮЩИЕ КОНФИГИ**: Для premium_insights и crypto_monitor
4. **ДОБАВИТЬ HEALTH-CHECK**: API endpoint `/api/workers/health`
5. **ПРОТЕСТИРОВАТЬ ДЕПЛОЙ**: Сделать тестовый деплой и проверить, что воркеры поднялись

### 🔍 Долгосрочные улучшения:

1. **Централизованный мониторинг**: Dashboard для состояния воркеров
2. **Alerting**: Уведомления при падении воркеров
3. **Graceful shutdown**: Корректная остановка при деплое
4. **Zero-downtime deploy**: Деплой без остановки сервисов

---

## 8️⃣ КОМАНДЫ ДЛЯ ДИАГНОСТИКИ

```bash
# Статус всех воркеров
sudo supervisorctl -c /etc/supervisor/supervisord.conf status

# Перезапуск конкретного воркера
sudo supervisorctl restart background_worker

# Перезапуск всех
sudo supervisorctl restart all

# Логи воркера (последние 50 строк)
tail -n 50 /var/log/supervisor/background_worker.log

# Проверка процессов
ps aux | grep worker

# Health check через API
curl http://localhost:8001/api/workers/health
```

---

## ✅ ВЫВОДЫ

**Основная проблема**: Конфликт двух архитектур (multi-worker + single-worker)
**Решение**: Выбрать одну архитектуру и отключить другую
**Критично**: Создать конфиги для premium_insights и crypto_monitor
**Важно**: Добавить health-check endpoint для мониторинга
