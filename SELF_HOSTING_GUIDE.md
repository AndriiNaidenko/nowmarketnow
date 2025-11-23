# 🚀 Руководство по развертыванию на собственном хостинге

## Варианты хостинга

### 1. VPS/Dedicated Server (Рекомендуется)

**Преимущества:**
- Полный контроль
- Дешевле в долгосрочной перспективе
- Простая настройка

**Провайдеры:**
- Hetzner (от €4.5/мес)
- DigitalOcean (от $6/мес)
- Vultr (от $6/мес)
- Contabo (от €4/мес)

#### Шаг 1: Подготовка сервера

```bash
# Установить Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Установить Docker Compose
sudo apt-get update
sudo apt-get install docker-compose-plugin
```

#### Шаг 2: Клонировать репозиторий

```bash
git clone <ваш-репозиторий>
cd <папка-проекта>
```

#### Шаг 3: Настроить переменные окружения

Создайте файл `.env` в корне проекта:

```bash
# MongoDB
MONGO_URL=mongodb://mongodb:27017
DB_NAME=crypto_news_db

# OpenAI
OPENAI_API_KEY=sk-proj-...

# Telegram (опционально)
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID_RU=your_chat_id
TELEGRAM_CHAT_ID_EN=your_chat_id

# Email (опционально)
RESEND_API_KEY=your_resend_key
FROM_EMAIL=noreply@yourdomain.com

# JWT
JWT_SECRET=your_secret_key_here

# Frontend URL
FRONTEND_URL=https://yourdomain.com
CORS_ORIGINS=https://yourdomain.com

# CryptoCompare (опционально)
CRYPTOCOMPARE_API_KEY=your_key
```

#### Шаг 4: Создать docker-compose.yml

```yaml
version: '3.8'

services:
  mongodb:
    image: mongo:7
    restart: unless-stopped
    volumes:
      - mongodb_data:/data/db
    ports:
      - "27017:27017"
    environment:
      MONGO_INITDB_DATABASE: crypto_news_db

  app:
    build: .
    restart: unless-stopped
    ports:
      - "8000:8000"
    depends_on:
      - mongodb
    env_file:
      - .env
    environment:
      - MONGO_URL=mongodb://mongodb:27017
      - PORT=8000

  nginx:
    image: nginx:alpine
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - app

volumes:
  mongodb_data:
```

#### Шаг 5: Настроить Nginx (опционально для SSL)

Создайте `nginx.conf`:

```nginx
events {
    worker_connections 1024;
}

http {
    upstream backend {
        server app:8000;
    }

    server {
        listen 80;
        server_name yourdomain.com;

        location / {
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }

        # Статические файлы frontend
        location /static {
            alias /app/frontend/build/static;
        }
    }
}
```

#### Шаг 6: Запустить приложение

```bash
# Собрать и запустить
docker-compose up -d

# Проверить логи
docker-compose logs -f app

# Проверить healthcheck
curl http://localhost:8000/health
```

#### Шаг 7: Настроить SSL с Certbot (для production)

```bash
# Установить certbot
sudo apt-get install certbot python3-certbot-nginx

# Получить сертификат
sudo certbot --nginx -d yourdomain.com

# Автоматическое обновление
sudo certbot renew --dry-run
```

---

### 2. Облачные платформы

#### Google Cloud Run

```bash
# Собрать образ
gcloud builds submit --tag gcr.io/PROJECT_ID/crypto-news

# Развернуть
gcloud run deploy crypto-news \
  --image gcr.io/PROJECT_ID/crypto-news \
  --platform managed \
  --region us-central1 \
  --set-env-vars MONGO_URL=your_mongo_url,OPENAI_API_KEY=your_key
```

#### AWS ECS/Fargate

1. Создать ECR репозиторий
2. Загрузить Docker образ
3. Создать Task Definition
4. Создать ECS Service
5. Настроить Load Balancer

#### Azure Container Instances

```bash
az container create \
  --resource-group myResourceGroup \
  --name crypto-news \
  --image yourdockerusername/crypto-news:latest \
  --dns-name-label crypto-news-app \
  --ports 8000 \
  --environment-variables \
    MONGO_URL=your_mongo_url \
    OPENAI_API_KEY=your_key
```

---

### 3. Kubernetes (для масштабируемости)

#### Создать deployment.yaml

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: crypto-news
spec:
  replicas: 2
  selector:
    matchLabels:
      app: crypto-news
  template:
    metadata:
      labels:
        app: crypto-news
    spec:
      containers:
      - name: app
        image: yourdockerusername/crypto-news:latest
        ports:
        - containerPort: 8000
        env:
        - name: MONGO_URL
          valueFrom:
            secretKeyRef:
              name: crypto-news-secrets
              key: mongo-url
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: crypto-news-secrets
              key: openai-key
---
apiVersion: v1
kind: Service
metadata:
  name: crypto-news-service
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 8000
  selector:
    app: crypto-news
```

---

## Мониторинг

### Проверка состояния

```bash
# Простой healthcheck
curl http://yourdomain.com/health

# Детальный статус
curl http://yourdomain.com/api/health/detailed

# Статус системы
curl http://yourdomain.com/api/system/status
```

### Логи

```bash
# Docker Compose
docker-compose logs -f app

# Kubernetes
kubectl logs -f deployment/crypto-news

# Проверить конкретный воркер
docker-compose exec app tail -f /var/log/supervisor/background_worker.*.log
```

---

## Обновление

```bash
# Для Docker Compose
git pull
docker-compose down
docker-compose build --no-cache
docker-compose up -d

# Для Kubernetes
kubectl set image deployment/crypto-news app=yourdockerusername/crypto-news:v2
```

---

## Backup MongoDB

```bash
# Создать backup
docker exec mongodb mongodump --out /backup

# Восстановить
docker exec mongodb mongorestore /backup
```

---

## Проблемы и решения

### Healthcheck не проходит
- Увеличьте timeout в конфиге
- Проверьте доступность MongoDB
- Проверьте логи: `docker-compose logs app`

### Воркеры не запускаются
- Проверьте OpenAI API ключ
- Проверьте MongoDB подключение
- Проверьте логи supervisor: `docker-compose exec app supervisorctl status`

### Нет новых новостей
- Проверьте API ключи источников
- Проверьте логи background_worker
- Проверьте интернет соединение контейнера

---

## Рекомендации по производительности

1. **MongoDB**: Используйте выделенный сервер или Atlas
2. **Redis**: Добавьте для кеширования (опционально)
3. **CDN**: Используйте для статических файлов
4. **Масштабирование**: Увеличьте replicas в docker-compose/k8s

---

## Стоимость

### VPS (Hetzner CPX21)
- CPU: 3 vCPU
- RAM: 4 GB
- Storage: 80 GB SSD
- **Стоимость**: ~€7.50/мес (~₽750/мес)

### MongoDB Atlas Free Tier
- Storage: 512 MB
- **Стоимость**: Бесплатно

**Итого**: ~₽750/мес вместо Railway (~$20/мес = ₽2000/мес)

---

## Контакты

Если возникнут вопросы по развертыванию, создайте issue в репозитории.
