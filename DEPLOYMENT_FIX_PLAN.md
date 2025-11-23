# 🛠️ ПЛАН ИСПРАВЛЕНИЯ: Автозапуск воркеров после деплоя

## 🔍 ДИАГНОСТИКА ЗАВЕРШЕНА

### Найденные проблемы:

#### ❌ КРИТИЧНО #1: Конфликт архитектур
- **news_pipeline_worker** (новый unified worker) + **background_worker** (старый multi-worker) работают одновременно
- Они конкурируют за одни и те же записи в БД
- news_pipeline показывает "0 new articles" потому что background_worker уже забрал их
- **Решение**: Выбрать ОДНУ архитектуру

#### ❌ КРИТИЧНО #2: Отсутствующие конфиги supervisor
- `premium_insights_worker.py` - файл есть, `.conf` НЕТ → не запускается автоматически
- `crypto_monitor_worker.py` - файл есть, `.conf` НЕТ → не запускается автоматически
- **Решение**: Создать конфиги для автозапуска

#### ⚠️ ВАЖНО #3: Нет health-check endpoint
- Невозможно проверить статус воркеров через API
- **Решение**: Добавить `/api/workers/health` endpoint

---

## 🎯 РЕШЕНИЕ: Multi-Worker Architecture + Автозапуск

### Выбор архитектуры: **Multi-Worker** (текущая стабильная версия)

**Причина**:
- Уже работает в Emergent preview
- Протестирована и стабильна
- Пользователь откатился на эту версию после проблем с VPS

**Действия**:
1. ❌ **Отключить** `news_pipeline_worker` (конфликтует)
2. ✅ **Оставить** `background_worker`, `analyzer_worker`, `telegram_poster`, `daily_top_worker`
3. ✅ **Добавить** `premium_insights_worker` и `crypto_monitor_worker` в автозапуск
4. ✅ **Создать** health-check endpoint

---

## 📝 ПОШАГОВЫЙ ПЛАН РЕАЛИЗАЦИИ

### Шаг 1: Отключить news_pipeline_worker
```bash
# Удалить конфиг supervisor
sudo rm /etc/supervisor/conf.d/news_pipeline.conf

# Обновить supervisor
sudo supervisorctl reread
sudo supervisorctl update

# Остановить процесс
sudo supervisorctl stop news_pipeline
```

### Шаг 2: Создать конфиги для недостающих воркеров

#### premium_insights_worker.conf
```ini
[program:premium_insights_worker]
command=/root/.venv/bin/python premium_insights_worker.py
directory=/app/backend
autostart=true
autorestart=true
startretries=10
startsecs=10
stopwaitsecs=30
stopasgroup=true
killasgroup=true
stdout_logfile=/var/log/supervisor/premium_insights_worker.log
stderr_logfile=/var/log/supervisor/premium_insights_worker.err.log
priority=25
```

#### crypto_monitor_worker.conf
```ini
[program:crypto_monitor_worker]
command=/root/.venv/bin/python crypto_monitor_worker.py
directory=/app/backend
autostart=true
autorestart=true
startretries=10
startsecs=10
stopwaitsecs=30
stopasgroup=true
killasgroup=true
stdout_logfile=/var/log/supervisor/crypto_monitor_worker.log
stderr_logfile=/var/log/supervisor/crypto_monitor_worker.err.log
priority=25
```

### Шаг 3: Добавить Health-Check Endpoint

#### В `server.py`:
```python
@app.get("/api/workers/health")
async def workers_health_check():
    """
    Проверка статуса всех фоновых воркеров
    Возвращает heartbeat данные из коллекции system_status
    """
    db = await get_database()
    
    # Список всех активных воркеров
    expected_workers = [
        "background_worker",
        "analyzer_worker",
        "telegram_poster_worker",
        "daily_top_worker",
        "premium_insights_worker",
        "crypto_monitor_worker"
    ]
    
    # Получить статус каждого воркера
    workers_status = []
    current_time = datetime.now(timezone.utc)
    
    for worker_id in expected_workers:
        status_doc = await db.system_status.find_one({"_id": worker_id})
        
        if status_doc:
            # Проверить, когда был последний heartbeat
            last_heartbeat = status_doc.get("last_heartbeat")
            if last_heartbeat:
                if isinstance(last_heartbeat, str):
                    last_heartbeat = datetime.fromisoformat(last_heartbeat)
                time_since_heartbeat = (current_time - last_heartbeat).total_seconds()
                is_alive = time_since_heartbeat < 600  # 10 минут
            else:
                is_alive = False
            
            workers_status.append({
                "worker_id": worker_id,
                "status": "running" if is_alive else "stale",
                "last_heartbeat": status_doc.get("last_heartbeat"),
                "last_cycle": status_doc.get("last_cycle"),
                "consecutive_errors": status_doc.get("consecutive_errors", 0),
                "last_error": status_doc.get("last_error"),
                "time_since_heartbeat_seconds": time_since_heartbeat if last_heartbeat else None
            })
        else:
            workers_status.append({
                "worker_id": worker_id,
                "status": "not_reporting",
                "last_heartbeat": None,
                "last_cycle": None,
                "consecutive_errors": 0,
                "last_error": None,
                "time_since_heartbeat_seconds": None
            })
    
    # Определить общий статус
    all_healthy = all(w["status"] == "running" for w in workers_status)
    running_count = sum(1 for w in workers_status if w["status"] == "running")
    
    return {
        "healthy": all_healthy,
        "total_workers": len(expected_workers),
        "running_workers": running_count,
        "workers": workers_status,
        "checked_at": current_time.isoformat()
    }
```

### Шаг 4: Обновить heartbeat логику в воркерах

#### Для воркеров БЕЗ heartbeat (premium_insights, crypto_monitor):

Добавить функцию:
```python
async def update_heartbeat(db, worker_id):
    """Update worker heartbeat in system_status collection"""
    try:
        await db.system_status.update_one(
            {"_id": worker_id},
            {
                "$set": {
                    "last_heartbeat": datetime.now(timezone.utc).isoformat(),
                    "status": "running"
                }
            },
            upsert=True
        )
    except Exception as e:
        logger.error(f"Failed to update heartbeat: {e}")
```

И вызывать её в main loop:
```python
while True:
    await update_heartbeat(db, "premium_insights_worker")
    # ... основная логика ...
    await asyncio.sleep(INTERVAL)
```

### Шаг 5: Перезапустить все воркеры
```bash
# Перечитать конфиги
sudo supervisorctl reread

# Применить изменения
sudo supervisorctl update

# Перезапустить все процессы
sudo supervisorctl restart all

# Проверить статус
sudo supervisorctl status
```

### Шаг 6: Проверить работу

#### Команда 1: Статус supervisor
```bash
sudo supervisorctl -c /etc/supervisor/supervisord.conf status
```

**Ожидаемый результат**:
```
analyzer_worker                  RUNNING   pid 31, uptime 0:00:10
background_worker                RUNNING   pid 30, uptime 0:00:10
crypto_monitor_worker            RUNNING   pid 36, uptime 0:00:10
daily_top_worker                 RUNNING   pid 33, uptime 0:00:10
premium_insights_worker          RUNNING   pid 37, uptime 0:00:10
telegram_poster_worker           RUNNING   pid 34, uptime 0:00:10
```

#### Команда 2: Health-check endpoint
```bash
curl http://localhost:8001/api/workers/health | jq
```

**Ожидаемый результат**:
```json
{
  "healthy": true,
  "total_workers": 6,
  "running_workers": 6,
  "workers": [
    {
      "worker_id": "background_worker",
      "status": "running",
      "last_heartbeat": "2025-11-19T11:00:00Z",
      "last_cycle": "2025-11-19T10:59:50Z",
      "consecutive_errors": 0,
      "last_error": null,
      "time_since_heartbeat_seconds": 5.2
    },
    ...
  ],
  "checked_at": "2025-11-19T11:00:05Z"
}
```

#### Команда 3: Проверить свежие новости в БД
```bash
mongo test_database --eval 'db.news_articles.find().sort({created_at:-1}).limit(5).forEach(function(doc) { print(doc.id + " | " + doc.title_en.substring(0, 50) + " | " + doc.created_at); })'
```

**Ожидаемый результат**: Новости с датой после деплоя

#### Команда 4: Логи воркеров
```bash
tail -n 20 /var/log/supervisor/background_worker.log
tail -n 20 /var/log/supervisor/premium_insights_worker.log
```

### Шаг 7: Симуляция деплоя

**Тестовый деплой**:
```bash
# 1. Остановить все воркеры
sudo supervisorctl stop all

# 2. Подождать 5 секунд (симуляция обновления кода)
sleep 5

# 3. Запустить все воркеры
sudo supervisorctl start all

# 4. Проверить статус
sudo supervisorctl status

# 5. Проверить health-check через 30 секунд
sleep 30
curl http://localhost:8001/api/workers/health | jq '.healthy'
```

**Ожидаемый результат**: `true`

---

## 🚀 DEPLOYMENT PROTOCOL (для будущих деплоев)

### Правильная процедура деплоя:

```bash
# 1. Pull новый код
cd /app
git pull origin main  # или другой механизм обновления

# 2. Установить новые зависимости (если есть)
cd /app/backend
pip install -r requirements.txt

cd /app/frontend
yarn install

# 3. Перезапустить все сервисы
sudo supervisorctl restart all

# 4. Проверить статус через 10 секунд
sleep 10
sudo supervisorctl status

# 5. Проверить health-check
curl http://localhost:8001/api/workers/health

# 6. Проверить логи на ошибки
tail -n 50 /var/log/supervisor/backend.err.log
tail -n 50 /var/log/supervisor/background_worker.err.log
```

---

## 📊 ФИНАЛЬНАЯ АРХИТЕКТУРА

```
┌─────────────────────────────────────────────────────────────┐
│                     SUPERVISOR                              │
│                  (автозапуск при старте)                    │
└─────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────────┐
        │                   │                       │
        ▼                   ▼                       ▼
  ┌──────────┐        ┌──────────┐          ┌──────────┐
  │ backend  │        │ frontend │          │ mongodb  │
  │  (8001)  │        │  (3000)  │          │ (27017)  │
  └──────────┘        └──────────┘          └──────────┘
                            
                            │
        ┌───────────────────┼───────────────────────┐
        │                   │                       │
        ▼                   ▼                       ▼
┌────────────────┐  ┌────────────────┐  ┌────────────────┐
│ background_    │  │ analyzer_      │  │ telegram_      │
│ worker         │  │ worker         │  │ poster_worker  │
│ (приоритет 10) │  │ (приоритет 15) │  │ (приоритет 20) │
│                │  │                │  │                │
│ - Сбор RSS     │  │ - ТОЛЬКО       │  │ - Постинг в    │
│ - Сбор Twitter │  │   анализ       │  │   Telegram     │
│ - Scraping     │  │ - 20 news/cycle│  │ - ai_score≥40  │
│ - Анализ       │  │ - 5 parallel   │  │                │
│ - Heartbeat    │  │                │  │                │
│                │  │                │  │                │
│ Цикл: 300s     │  │ Цикл: 300s     │  │ Цикл: N/A      │
└────────────────┘  └────────────────┘  └────────────────┘
        │                   │                       │
        ▼                   ▼                       ▼
┌────────────────┐  ┌────────────────┐  ┌────────────────┐
│ daily_top_     │  │ premium_       │  │ crypto_        │
│ worker         │  │ insights_      │  │ monitor_       │
│ (приоритет 20) │  │ worker         │  │ worker         │
│                │  │ (приоритет 25) │  │ (приоритет 25) │
│ - Топ новости  │  │                │  │                │
│   за день      │  │ - Топ-6 за 48h │  │ - Мониторинг   │
│                │  │ - По top_score │  │   USDT TRC-20  │
│                │  │ - Fallback по  │  │ - Активация    │
│                │  │   дате         │  │   premium      │
│ Цикл: N/A      │  │                │  │                │
│                │  │ Цикл: 900s     │  │ Цикл: N/A      │
└────────────────┘  └────────────────┘  └────────────────┘
                            │
                            ▼
                  ┌───────────────────┐
                  │   MongoDB         │
                  │   system_status   │
                  │                   │
                  │ - Heartbeats      │
                  │ - Worker status   │
                  │ - Error tracking  │
                  └───────────────────┘
```

---

## ✅ CHECKLIST ДЛЯ ПРОВЕРКИ

После реализации проверить:

- [ ] `news_pipeline.conf` удален из `/etc/supervisor/conf.d/`
- [ ] `premium_insights_worker.conf` создан
- [ ] `crypto_monitor_worker.conf` создан
- [ ] Endpoint `/api/workers/health` добавлен в `server.py`
- [ ] Heartbeat добавлен в `premium_insights_worker.py`
- [ ] Heartbeat добавлен в `crypto_monitor_worker.py`
- [ ] `sudo supervisorctl status` показывает 6 RUNNING воркеров (без news_pipeline)
- [ ] `curl /api/workers/health` возвращает `"healthy": true`
- [ ] После `supervisorctl restart all` все воркеры поднимаются автоматически
- [ ] Логи воркеров не содержат ошибок
- [ ] В БД появляются новые новости после деплоя
- [ ] Коллекция `system_status` содержит heartbeat'ы всех 6 воркеров

---

## 🎯 ОЖИДАЕМЫЙ РЕЗУЛЬТАТ

**После реализации**:
✅ Все 6 воркеров запускаются автоматически при старте системы  
✅ После каждого деплоя (`sudo supervisorctl restart all`) воркеры поднимаются заново  
✅ Health-check endpoint позволяет проверить статус воркеров через API  
✅ Нет конфликтов между воркерами (news_pipeline отключен)  
✅ Новости продолжают собираться и анализироваться после деплоя  
✅ Telegram постинг работает  
✅ Premium Insights обновляются  
✅ Crypto payments мониторятся  

**Время простоя при деплое**: ~10-15 секунд (время перезапуска воркеров)
