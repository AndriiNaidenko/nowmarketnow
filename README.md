# 🚀 Crypto Market News - AI-Powered News Aggregator

Professional crypto-media portal with AI analysis, Telegram integration, and premium subscriptions.

## 🎯 Features

- **Real-time News Aggregation** from 30+ sources
- **AI Analysis & Translation** (EN/RU)
- **Telegram Auto-Posting** with digests
- **Premium Subscriptions** via crypto payments
- **Daily Top News** rankings

## 🛠️ Tech Stack

- **Backend:** FastAPI (Python 3.11)
- **Frontend:** React 18
- **Database:** MongoDB
- **Workers:** Supervisor (multi-worker architecture)
- **AI:** GPT-4o-mini for analysis

## 📦 Railway Deployment

This project is optimized for Railway.app deployment with Docker.

### Quick Deploy:

1. **Create New Project** on Railway
2. **Deploy from GitHub** - select this repo
3. **Settings → Builder → "Dockerfile"** ⚡
4. **Add MongoDB** database
5. **Set Environment Variables**
6. **Deploy** - automatic!

### Environment Variables:

Required variables in Railway Dashboard → Variables:

```
MONGO_URL=${{MongoDB.MONGO_URL}}
DB_NAME=crypto_marketnow
JWT_SECRET=your_secret
EMERGENT_LLM_KEY=your_key
... (full list in deployment guide)
```

## 🏗️ Architecture

All services run in **single Docker container** via Supervisor:

- Backend (FastAPI) - Port 8000
- Background Worker - News collection
- Telegram Poster - Auto-posting
- Daily Top Worker - Rankings
- Analyzer Worker - Translation
- Crypto Monitor - Payments

## 💰 Costs

- Railway: ~$5-10/month (all-inclusive)

---

**Built for crypto community 🚀**
