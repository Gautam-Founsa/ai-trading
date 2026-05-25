# AI Trading Intelligence — Architecture Documentation

> ⚠️ **DISCLAIMER**: This platform provides AI-generated market analysis only. Not financial advice.

---

## System Architecture Overview

```
┌──────────────────────────────────────────────────────────────────────────┐
│                         USERS / CLIENTS                                   │
│              Web Browser · Mobile · API Clients · Webhooks               │
└────────────────────────────┬─────────────────────────────────────────────┘
                             │ HTTPS / WSS
                             ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                    NGINX (API Gateway + Load Balancer)                    │
│          SSL Termination · Rate Limiting · Security Headers               │
│          DDoS Protection · Request Routing · WebSocket Proxy              │
└──────────┬────────────────────────────────────────┬───────────────────────┘
           │                                        │
           ▼                                        ▼
┌──────────────────────┐              ┌─────────────────────────┐
│  FRONTEND (Next.js)  │              │   BACKEND (FastAPI)     │
│  - Landing Page      │              │   - REST API v1         │
│  - Auth (JWT/OAuth)  │              │   - WebSocket Server    │
│  - Dashboard         │              │   - Auth + RBAC         │
│  - Signal Center     │              │   - Signal Engine       │
│  - Verification UI   │              │   - Verification HITL   │
│  - Market Scanner    │              │   - Subscription Mgmt   │
│  - Sentiment Dash    │              │   - Admin Panel         │
│  - Risk Dashboard    │              │   - Developer API       │
│  - Portfolio View    │              │   - Stripe Webhooks     │
│  - Subscription      │              └──────────┬──────────────┘
└──────────────────────┘                         │
                                    ┌────────────┼────────────┐
                                    ▼            ▼            ▼
                           ┌──────────────┐ ┌────────┐ ┌──────────┐
                           │  PostgreSQL  │ │ Redis  │ │  Kafka   │
                           │  (Primary)   │ │ Cache  │ │ Streams  │
                           │  - Users     │ │ PubSub │ │ Events   │
                           │  - Signals   │ │ Limits │ │          │
                           │  - Verify    │ └────────┘ └──────────┘
                           │  - Subs      │
                           │  - Audit     │
                           └──────────────┘
                                    │
                         ┌──────────▼──────────┐
                         │   CELERY WORKERS    │
                         │  - AI Queue         │
                         │  - Notifications    │
                         │  - Data Ingestion   │
                         │  - Subscriptions    │
                         │  - Model Retraining │
                         └──────────┬──────────┘
                                    │
                    ┌───────────────▼────────────────┐
                    │          AI/ML ENGINE           │
                    │                                 │
                    │  ┌─────────────────────────┐   │
                    │  │   Feature Engineering   │   │
                    │  │ (40+ Technical Indicators│   │
                    │  └────────────┬────────────┘   │
                    │               │                 │
                    │  ┌────────────▼────────────┐   │
                    │  │   Technical Analysis    │   │
                    │  │  XGBoost + RandomForest │   │
                    │  │  + Rule-Based Fallback  │   │
                    │  └────────────┬────────────┘   │
                    │               │                 │
                    │  ┌────────────▼────────────┐   │
                    │  │   Sentiment Analysis    │   │
                    │  │  FinBERT + VADER NLP    │   │
                    │  │  News + Reddit + Twitter│   │
                    │  └────────────┬────────────┘   │
                    │               │                 │
                    │  ┌────────────▼────────────┐   │
                    │  │    Risk Scoring         │   │
                    │  │  Multi-Factor Scoring   │   │
                    │  │  Anomaly Detection      │   │
                    │  │  Fake Signal Detection  │   │
                    │  └────────────┬────────────┘   │
                    │               │                 │
                    │  ┌────────────▼────────────┐   │
                    │  │   Explainability        │   │
                    │  │  SHAP Values + LIME     │   │
                    │  │  Plain-English Summary  │   │
                    │  └────────────┬────────────┘   │
                    └───────────────┼────────────────┘
                                    │
                    ┌───────────────▼────────────────┐
                    │   HUMAN-IN-THE-LOOP GATE ✓     │
                    │                                 │
                    │  Signal generated →             │
                    │  User reviews explanation →     │
                    │  User acknowledges risk →       │
                    │  User approves/rejects →        │
                    │  Optional: broker execution     │
                    │  (NEVER automatic)              │
                    └────────────────────────────────┘
```

---

## Core Design Principles

### 1. Explainability First
Every AI signal includes:
- Plain-English summary of why the signal was generated
- Technical indicators that triggered the analysis
- SHAP values for feature attribution
- Confidence score with breakdown
- Risk factors and warnings

### 2. Human-in-the-Loop (Mandatory)
No trade can ever be executed without:
1. User reviewing the AI explanation
2. User acknowledging the risk disclaimer
3. User explicitly approving the signal
4. User requesting execution (optional)

Automatic trading is **architecturally impossible** by design.

### 3. Zero Black Box
The system uses:
- Interpretable ML models (XGBoost, Random Forest)
- SHAP values for model explainability
- Rule-based reasoning for transparency
- Complete audit trails for all decisions

### 4. Privacy First
- Argon2id password hashing
- JWT tokens (never stored in DB)
- Encrypted sensitive fields (MFA secrets)
- Comprehensive audit logging
- GDPR-compliant architecture
- Sensitive fields stripped from logs

---

## AI Pipeline Flow

```
Raw OHLCV Data (200 bars)
        ↓
Feature Engineering (40+ indicators)
    RSI, MACD, Bollinger Bands, ATR, ADX, CCI,
    Williams %R, MFI, OBV, Stochastic, EMA/SMA
        ↓
Technical Analysis Model (XGBoost + RF ensemble)
    → Bullish/Bearish/Neutral direction
    → Confidence score
    → Supporting evidence list
        ↓
Sentiment Analysis (FinBERT + VADER)
    → News score (News API → FinBERT NLP)
    → Social score (Reddit → VADER)
    → Fear & Greed Index
        ↓
Risk Scoring (Multi-factor)
    → Volatility risk
    → Volume/liquidity risk
    → RSI extreme risk
    → Market regime risk
    → Fake signal detection
        ↓
Ensemble Scoring (weighted combination)
    → Overall confidence
    → Risk score
    → Combined recommendation
        ↓
Explainability Engine
    → SHAP values
    → Feature importance ranking
    → Plain-English explanation
    → Price targets (ATR-based)
        ↓
Signal Record (stored with full explanation)
        ↓
Human Verification Required ← ← ← ← ←
        ↓                              ↑
  User Approves                   User Rejects
  (with risk acknowledgement)      (no action)
        ↓
Optional Broker Execution
(only if user explicitly requests)
```

---

## Database Schema Summary

| Table | Purpose |
|-------|---------|
| `users` | User accounts with RBAC, MFA, security settings |
| `user_sessions` | Active JWT sessions for monitoring |
| `audit_logs` | Immutable audit trail (compliance) |
| `subscriptions` | Stripe-linked subscription records |
| `usage_records` | Metered usage for billing |
| `ai_signals` | AI-generated signals with full explainability |
| `trade_verifications` | Human approval records (HITL) |
| `portfolios` | User portfolio tracking |
| `positions` | Individual trade positions |
| `market_data` | OHLCV + technical indicator storage |
| `symbols` | Tradable instrument registry |
| `risk_alerts` | AI-generated risk notifications |
| `api_keys` | Developer API key management |
| `notifications` | Multi-channel notification records |

---

## API Structure

```
/api/v1/
├── auth/
│   ├── POST /register
│   ├── POST /login
│   ├── POST /logout
│   ├── POST /refresh
│   ├── POST /mfa/setup
│   ├── POST /mfa/enable
│   └── POST /mfa/verify
├── users/
│   ├── GET  /me
│   ├── PATCH /me
│   ├── POST /me/change-password
│   ├── DELETE /me
│   └── GET/DELETE /me/sessions
├── signals/
│   ├── POST /generate         ← AI analysis trigger
│   ├── GET  /                 ← List signals
│   ├── GET  /{id}             ← Full explainability view
│   └── DELETE /{id}           ← Cancel signal
├── verification/
│   ├── GET  /pending          ← HITL queue
│   ├── GET  /{id}
│   ├── POST /{id}/approve     ← Human approval
│   ├── POST /{id}/reject      ← Human rejection
│   └── POST /{id}/execute     ← Optional broker execution
├── market/
│   ├── GET  /overview/{symbol}
│   ├── GET  /ohlcv/{symbol}
│   ├── GET  /scanner
│   ├── GET  /sentiment/{symbol}
│   ├── GET  /macro
│   └── GET  /crypto/whale-activity
├── risk/
│   ├── GET  /alerts
│   ├── GET  /score/{symbol}
│   ├── GET  /market-overview
│   └── GET  /portfolio/{id}
├── portfolio/
│   ├── GET/POST /
│   └── GET/POST /{id}/positions
├── subscriptions/
│   ├── GET  /current
│   ├── POST /checkout
│   ├── POST /portal
│   ├── GET  /usage
│   └── POST /cancel
├── notifications/
│   ├── GET  /
│   ├── POST /{id}/read
│   └── POST /read-all
├── api-keys/
│   ├── GET  /
│   ├── POST /
│   └── DELETE /{id}
├── admin/
│   ├── GET  /dashboard
│   ├── GET  /users
│   ├── GET  /audit-logs
│   └── GET  /ai-performance
├── developer/
│   ├── GET  /signals
│   ├── GET  /sentiment/{symbol}
│   ├── GET  /market/{symbol}
│   └── GET  /risk/{symbol}
└── webhooks/
    └── POST /stripe
```

---

## Security Architecture

```
Zero-Trust Model:
  Every request → Authentication → Authorization → RBAC check
  
Authentication layers:
  1. JWT access tokens (30 min expiry)
  2. Refresh tokens (30 day expiry)
  3. TOTP MFA (required for execution)
  4. API keys (hashed SHA-256, never stored plain)
  
Data protection:
  - Argon2id password hashing (time_cost=2, memory=64MB)
  - Fernet encryption for sensitive fields (MFA secrets)
  - TLS 1.3 for all transit
  - AES-256 at rest (database + S3)
  
Rate limiting:
  - Free tier: 100 req/hour
  - Pro tier: 1,000 req/hour  
  - Elite tier: 10,000 req/hour
  - Auth endpoints: 10 req/hour (brute force protection)
  
Audit logging:
  - All auth events
  - All signal approvals/rejections
  - All execution requests
  - All admin actions
  - Sensitive fields NEVER logged
```

---

## Subscription Tiers

| Feature | Free | Pro | Elite |
|---------|------|-----|-------|
| Daily AI Signals | 5 | 50 | Unlimited |
| Real-time Data | ❌ 15min delay | ✅ | ✅ |
| Sentiment Analysis | ❌ | ✅ FinBERT+VADER | ✅ FinBERT+VADER |
| Advanced AI | ❌ | ✅ | ✅ |
| Portfolio AI | ❌ | ❌ | ✅ |
| API Access | ❌ | ❌ | ✅ |
| Webhooks | ❌ | ❌ | ✅ |
| Broker Integration | ❌ | ✅ | ✅ |
| Priority Alerts | ❌ | ✅ | ✅ |
| Market Scans/day | 10 | 100 | Unlimited |
| API Rate Limit | 100/hr | 1000/hr | 10000/hr |

---

## Deployment

See `docker-compose.yml` for local development.  
See `infrastructure/k8s/` for Kubernetes production deployment.  
See `infrastructure/terraform/` for AWS infrastructure provisioning.  
See `.github/workflows/ci-cd.yml` for CI/CD pipeline.

**Quick start:**
```bash
cp .env.example .env
docker-compose up -d
# Frontend: http://localhost:3000
# API: http://localhost:8000
# API Docs: http://localhost:8000/docs
# Grafana: http://localhost:3001
```
