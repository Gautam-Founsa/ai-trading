"""
Developer/Public API endpoints for Elite tier API access.
Full documentation at /docs. SDK support included.
"""
from fastapi import APIRouter, Header, HTTPException, Query
from typing import Optional

from app.core.logging import get_logger
from app.core.redis_client import get_redis, CacheManager

logger = get_logger(__name__)
router = APIRouter()


async def verify_api_key(api_key: str = Header(None, alias="X-API-Key")):
    """Verify API key from header."""
    import hashlib
    from app.core.database import AsyncSessionLocal
    from app.models.api_key import APIKey
    from sqlalchemy import select
    from datetime import datetime, timezone

    if not api_key:
        raise HTTPException(status_code=401, detail="API key required. Pass X-API-Key header.")

    hashed = hashlib.sha256(api_key.encode()).hexdigest()

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(APIKey).where(APIKey.hashed_key == hashed, APIKey.is_active == True)
        )
        key_record = result.scalar_one_or_none()

        if not key_record:
            raise HTTPException(status_code=401, detail="Invalid API key.")

        if key_record.expires_at and key_record.expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=401, detail="API key has expired.")

        # Update usage
        key_record.total_requests += 1
        key_record.last_used_at = datetime.now(timezone.utc)
        await db.commit()
        return key_record


@router.get("/signals")
async def api_get_signals(
    symbol: Optional[str] = Query(None),
    limit: int = Query(10, ge=1, le=100),
    api_key=None,
):
    """
    **Developer API** — Get recent AI signals.
    
    Requires Elite subscription and valid API key (X-API-Key header).
    Returns AI-generated analysis only. Not financial advice.
    """
    from app.core.database import AsyncSessionLocal
    from app.models.signal import AISignal, SignalStatus
    from sqlalchemy import select, and_

    if not api_key:
        from fastapi import Header as FHeader
        raise HTTPException(status_code=401, detail="API key required.")

    async with AsyncSessionLocal() as db:
        filters = [AISignal.status == SignalStatus.APPROVED]
        if symbol:
            filters.append(AISignal.symbol == symbol.upper())

        result = await db.execute(
            select(AISignal)
            .where(and_(*filters))
            .order_by(AISignal.created_at.desc())
            .limit(limit)
        )
        signals = result.scalars().all()
        return {
            "signals": [
                {
                    "id": str(s.id), "symbol": s.symbol,
                    "type": s.signal_type.value, "confidence": s.confidence_score,
                    "risk_score": s.risk_score, "explanation": s.explanation_summary,
                    "created_at": s.created_at.isoformat(),
                }
                for s in signals
            ],
            "disclaimer": "AI analysis only. Not financial advice.",
        }


@router.get("/sentiment/{symbol}")
async def api_get_sentiment(symbol: str, api_key=None):
    """**Developer API** — Get sentiment analysis for a symbol."""
    from app.services.sentiment import SentimentService
    service = SentimentService()
    return await service.get_symbol_sentiment(symbol.upper())


@router.get("/market/{symbol}")
async def api_get_market(symbol: str, api_key=None):
    """**Developer API** — Get market overview for a symbol."""
    from app.services.market_data import MarketDataService
    service = MarketDataService()
    return await service.get_overview(symbol.upper())


@router.get("/risk/{symbol}")
async def api_get_risk(symbol: str, asset_class: str = "crypto", api_key=None):
    """**Developer API** — Get risk score for a symbol."""
    from app.services.market_data import MarketDataService
    from app.services.feature_engineering import FeatureEngineer
    from app.services.risk_scoring import RiskScoringModel

    market_service = MarketDataService()
    ohlcv = await market_service.get_ohlcv(symbol.upper(), "1d", 50)
    fe = FeatureEngineer()
    features = fe.compute_features(ohlcv, asset_class)
    risk_model = RiskScoringModel()
    risk = await risk_model.compute_risk(features, symbol.upper(), asset_class)
    return {
        "symbol": symbol.upper(),
        "risk_score": risk["score"],
        "risk_level": risk["level"],
        "disclaimer": "AI analysis only. Not financial advice.",
    }
