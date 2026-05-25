"""Risk management and anomaly detection endpoints."""
import uuid
from typing import List, Optional

from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.api.v1.deps import CurrentUser, DBSession
from app.core.logging import get_logger
from app.core.redis_client import get_redis, CacheManager
from app.models.risk import RiskAlert, RiskLevel
from app.services.market_data import MarketDataService
from app.services.feature_engineering import FeatureEngineer
from app.services.risk_scoring import RiskScoringModel
from sqlalchemy import select

logger = get_logger(__name__)
router = APIRouter()


class RiskAlertResponse(BaseModel):
    id: str
    symbol: Optional[str]
    alert_type: str
    risk_level: str
    title: str
    description: str
    recommendation: Optional[str]
    risk_score: float
    contributing_factors: Optional[dict]
    is_active: bool
    created_at: str

    class Config:
        from_attributes = True


@router.get("/alerts", response_model=List[dict])
async def get_risk_alerts(
    current_user: CurrentUser,
    db: DBSession,
    active_only: bool = Query(True),
    limit: int = Query(50, le=200),
):
    """Get risk alerts for the current user."""
    filters = [RiskAlert.user_id == current_user.id]
    if active_only:
        filters.append(RiskAlert.is_active == True)

    from sqlalchemy import and_
    result = await db.execute(
        select(RiskAlert)
        .where(and_(*filters))
        .order_by(RiskAlert.created_at.desc())
        .limit(limit)
    )
    alerts = result.scalars().all()
    return [
        {
            "id": str(a.id),
            "symbol": a.symbol,
            "alert_type": a.alert_type.value,
            "risk_level": a.risk_level.value,
            "title": a.title,
            "description": a.description,
            "recommendation": a.recommendation,
            "risk_score": a.risk_score,
            "contributing_factors": a.contributing_factors,
            "is_active": a.is_active,
            "created_at": a.created_at.isoformat(),
        }
        for a in alerts
    ]


@router.get("/score/{symbol}")
async def get_symbol_risk_score(
    symbol: str,
    current_user: CurrentUser,
    asset_class: str = Query("crypto"),
):
    """
    Get real-time risk score for a symbol.
    Returns risk level, contributing factors, and position size recommendation.
    """
    redis = await get_redis()
    cache = CacheManager(redis)
    cache_key = f"risk_score:{symbol.upper()}:{asset_class}"
    cached = await cache.get(cache_key)
    if cached:
        return cached

    market_service = MarketDataService()
    ohlcv = await market_service.get_ohlcv(symbol.upper(), "1d", 50)

    fe = FeatureEngineer()
    features = fe.compute_features(ohlcv, asset_class)

    risk_model = RiskScoringModel()
    risk = await risk_model.compute_risk(features, symbol.upper(), asset_class)

    result = {
        "symbol": symbol.upper(),
        "risk_score": risk["score"],
        "risk_level": risk["level"],
        "volatility_level": risk["volatility_level"],
        "factors": risk["reasons"],
        "max_position_pct": risk["max_position_pct"],
        "components": risk["components"],
        "disclaimer": "AI-generated risk assessment only. Not financial advice.",
    }

    await cache.set(cache_key, result, ttl=300)
    return result


@router.get("/market-overview")
async def get_market_risk_overview(current_user: CurrentUser):
    """Get overall market risk conditions."""
    redis = await get_redis()
    cache = CacheManager(redis)
    cached = await cache.get("market_risk_overview")
    if cached:
        return cached

    market_service = MarketDataService()
    macro = await market_service.get_macro_indicators()

    vix = macro.get("vix", 18)
    risk_level = "low" if vix < 15 else "medium" if vix < 25 else "high" if vix < 35 else "critical"

    result = {
        "market_risk_level": risk_level,
        "vix": vix,
        "macro_conditions": macro,
        "market_regime": "neutral",
        "key_risks": [
            "Monitor Fed interest rate decisions",
            "Geopolitical tensions may affect risk assets",
            "Watch for earnings season volatility",
        ],
        "disclaimer": "AI-generated market analysis. Not financial advice.",
    }

    await cache.set("market_risk_overview", result, ttl=1800)
    return result


@router.get("/portfolio/{portfolio_id}")
async def get_portfolio_risk(
    portfolio_id: uuid.UUID,
    current_user: CurrentUser,
    db: DBSession,
):
    """Get AI-powered portfolio risk assessment."""
    from app.models.portfolio import Portfolio, Position, PositionStatus
    from sqlalchemy import and_

    result = await db.execute(
        select(Portfolio).where(
            and_(Portfolio.id == portfolio_id, Portfolio.user_id == current_user.id)
        )
    )
    portfolio = result.scalar_one_or_none()
    if not portfolio:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Portfolio not found.")

    positions_result = await db.execute(
        select(Position).where(
            and_(
                Position.portfolio_id == portfolio_id,
                Position.status == PositionStatus.OPEN,
            )
        )
    )
    positions = positions_result.scalars().all()

    total_exposure = sum(
        (p.quantity * (p.current_price or p.entry_price)) for p in positions
    )

    return {
        "portfolio_id": str(portfolio_id),
        "open_positions": len(positions),
        "total_exposure": total_exposure,
        "concentration_risk": "low" if len(positions) > 5 else "high",
        "symbols": [p.symbol for p in positions],
        "ai_risk_score": portfolio.ai_risk_score,
        "ai_risk_level": portfolio.ai_risk_level,
        "last_assessment": portfolio.last_risk_assessment_at,
        "recommendations": [
            "Diversify across asset classes to reduce concentration risk",
            "Ensure stop-losses are set for all open positions",
        ],
        "disclaimer": "AI portfolio analysis only. Not financial advice.",
    }
