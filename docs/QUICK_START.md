# Quick Start Guide

## Prerequisites
- Docker 24+
- Docker Compose v2+
- Node.js 20+ (for local frontend dev)
- Python 3.11+ (for local backend dev)

## 1. Clone & Configure
```bash
git clone https://github.com/Gautam-Founsa/ai-trading.git
cd ai-trading
cp .env.example .env
# Edit .env with your API keys and secrets
```

## 2. Start All Services
```bash
docker-compose up -d
```

This starts:
| Service | URL |
|---------|-----|
| Frontend (Next.js) | http://localhost:3000 |
| Backend API (FastAPI) | http://localhost:8000 |
| API Documentation | http://localhost:8000/docs |
| Grafana Monitoring | http://localhost:3001 |
| Kibana Logs | http://localhost:5601 |
| Flower (Celery) | http://localhost:5555 |
| Prometheus | http://localhost:9090 |

## 3. First Login
1. Go to http://localhost:3000/auth/register
2. Create an account (acknowledge the risk disclaimer)
3. Log in and explore the dashboard

## 4. Generate Your First Signal
1. Go to **AI Signals** → enter a symbol (e.g. `BTC/USDT`)
2. Click **Analyze** — the AI runs its full pipeline
3. A signal is generated in `PENDING_REVIEW` state
4. Go to **Verification Panel**
5. Review the AI explanation, acknowledge risk, approve/reject

## 5. Configure API Keys (Optional)
Add to your `.env`:
```
ALPHA_VANTAGE_API_KEY=...   # Real market data
NEWS_API_KEY=...             # Financial news sentiment
REDDIT_CLIENT_ID=...         # Reddit sentiment
STRIPE_SECRET_KEY=...        # Payments
```

## ⚠️ Legal Notice
This platform provides AI-generated market analysis for informational
purposes only. It does NOT constitute financial advice. All trading
decisions are made exclusively by the user. Trading involves substantial
risk of loss.
