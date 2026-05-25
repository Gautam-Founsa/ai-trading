"""Main API v1 router — aggregates all sub-routers."""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    users,
    signals,
    market,
    verification,
    risk,
    portfolio,
    subscriptions,
    notifications,
    api_keys,
    admin,
    webhooks,
    developer,
)

api_router = APIRouter()

# ── Auth & Users ────────────────────────────────────────────────
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])

# ── Core Trading Intelligence ────────────────────────────────────
api_router.include_router(signals.router, prefix="/signals", tags=["AI Signals"])
api_router.include_router(market.router, prefix="/market", tags=["Market Data"])
api_router.include_router(verification.router, prefix="/verification", tags=["Human Verification"])
api_router.include_router(risk.router, prefix="/risk", tags=["Risk Management"])
api_router.include_router(portfolio.router, prefix="/portfolio", tags=["Portfolio"])

# ── Platform ─────────────────────────────────────────────────────
api_router.include_router(subscriptions.router, prefix="/subscriptions", tags=["Subscriptions"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])
api_router.include_router(api_keys.router, prefix="/api-keys", tags=["API Keys"])

# ── Admin ────────────────────────────────────────────────────────
api_router.include_router(admin.router, prefix="/admin", tags=["Admin"])

# ── Integrations ─────────────────────────────────────────────────
api_router.include_router(webhooks.router, prefix="/webhooks", tags=["Webhooks"])
api_router.include_router(developer.router, prefix="/developer", tags=["Developer API"])
