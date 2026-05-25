"""Market data endpoints — OHLCV, indicators, scanner, sentiment."""
import uuid
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.api.v1.deps import CurrentUser, DBSession, CurrentSubscription
from app.core.logging import get_logger
from app.core.redis_client import get_redis, CacheManager
from app.models.subscription import SubscriptionTier
from app.services.market_data import MarketDataService
from app.services.sentiment import SentimentService

logger = get_logger(__name__)
router = APIRouter()


class OHLCVBar(BaseModel):
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    rsi: Optional[float] = None
    macd: Optional[float] = None
    ema_20: Optional[float] = None
    bb_upper: Optional[float] = None
    bb_lower: Optional[float] = None


class MarketOverviewResponse(BaseModel):
    symbol: str
    current_price: float
    price_change_24h: float
    price_change_pct_24h: float
    volume_24h: float
    high_24h: float
    low_24h: float
    market_cap: Optional[float] = None
    trend: str
    volatility: str
    rsi: Optional[float] = None
    sentiment_score: Optional[float] = None
    sentiment_label: Optional[str] = None


class ScannerResult(BaseModel):
    symbol: str
    signal_strength: float
    signal_type: str
    confidence: float
    rsi: Optional[float] = None
    trend: str
    volume_surge: bool
    breakout_detected: bool
    sentiment: Optional[str] = None


@router.get("/overview/{symbol}", response_model=MarketOverviewResponse)
async def get_market_overview(
    symbol: str,
    current_user: CurrentUser,
    db: DBSession,
    subscription: CurrentSubscription,
):
    """Get real-time market overview for a symbol."""
    redis = await get_redis()
    cache = CacheManager(redis)

    cache_key = f"market_overview:{symbol.upper()}"
    cached = await cache.get(cache_key)

    # Free tier gets delayed data (15 min cache)
    ttl = 900 if subscription.tier == SubscriptionTier.FREE else 60

    if cached:
        return cached

    market_service = MarketDataService()
    data = await market_service.get_overview(symbol.upper())

    if not data:
        raise HTTPException(status_code=404, detail=f"Symbol {symbol} not found.")

    # Add sentiment for Pro+ users
    if subscription.has_sentiment_analysis:
        sentiment_service = SentimentService()
        sentiment = await sentiment_service.get_symbol_sentiment(symbol.upper())
        data["sentiment_score"] = sentiment.get("score")
        data["sentiment_label"] = sentiment.get("label")

    await cache.set(cache_key, data, ttl=ttl)
    return data


@router.get("/ohlcv/{symbol}", response_model=List[OHLCVBar])
async def get_ohlcv(
    symbol: str,
    current_user: CurrentUser,
    subscription: CurrentSubscription,
    timeframe: str = Query("1d", description="1m, 5m, 15m, 1h, 4h, 1d"),
    limit: int = Query(100, ge=10, le=1000),
):
    """Get OHLCV candlestick data with technical indicators."""
    # Sub-minute data only for Pro+
    if timeframe in ("1m", "5m") and subscription.tier == SubscriptionTier.FREE:
        raise HTTPException(
            status_code=402,
            detail="Sub-minute data requires a Pro or Elite subscription.",
        )

    redis = await get_redis()
    cache = CacheManager(redis)
    cache_key = f"ohlcv:{symbol.upper()}:{timeframe}:{limit}"
    cached = await cache.get(cache_key)
    ttl = 300 if subscription.has_realtime_data else 900

    if cached:
        return cached

    market_service = MarketDataService()
    data = await market_service.get_ohlcv(symbol.upper(), timeframe, limit)
    await cache.set(cache_key, data, ttl=ttl)
    return data


@router.get("/scanner", response_model=List[ScannerResult])
async def run_market_scanner(
    current_user: CurrentUser,
    subscription: CurrentSubscription,
    asset_class: str = Query("crypto", description="crypto|equity|forex"),
    min_volume: Optional[float] = Query(None),
    min_confidence: float = Query(0.6, ge=0.0, le=1.0),
    limit: int = Query(20, ge=1, le=100),
):
    """
    Run AI-powered market scanner to find potential signals.
    Analyzes technical patterns, momentum, and volume across symbols.
    """
    redis = await get_redis()
    cache = CacheManager(redis)
    cache_key = f"scanner:{asset_class}:{min_confidence}:{limit}"
    ttl = 300 if subscription.has_realtime_data else 900

    cached = await cache.get(cache_key)
    if cached:
        return cached

    market_service = MarketDataService()
    results = await market_service.scan_market(
        asset_class=asset_class,
        min_confidence=min_confidence,
        include_sentiment=subscription.has_sentiment_analysis,
        limit=limit,
    )

    await cache.set(cache_key, results, ttl=ttl)
    return results


@router.get("/sentiment/{symbol}")
async def get_sentiment(
    symbol: str,
    current_user: CurrentUser,
    subscription: CurrentSubscription,
):
    """
    Get multi-source sentiment analysis for a symbol.
    Sources: News, Reddit, Twitter/X, social media.
    Requires Pro or Elite subscription.
    """
    if not subscription.has_sentiment_analysis:
        raise HTTPException(
            status_code=402,
            detail="Sentiment analysis requires a Pro or Elite subscription.",
        )

    sentiment_service = SentimentService()
    return await sentiment_service.get_detailed_sentiment(symbol.upper())


@router.get("/macro")
async def get_macro_indicators(
    current_user: CurrentUser,
):
    """
    Get macro-economic indicators: Fed rates, inflation, GDP, etc.
    Used by the AI for external factor analysis.
    """
    redis = await get_redis()
    cache = CacheManager(redis)
    cache_key = "macro_indicators"
    cached = await cache.get(cache_key)
    if cached:
        return cached

    market_service = MarketDataService()
    data = await market_service.get_macro_indicators()
    await cache.set(cache_key, data, ttl=3600)  # Cache 1 hour
    return data


@router.get("/crypto/whale-activity")
async def get_whale_activity(
    current_user: CurrentUser,
    subscription: CurrentSubscription,
    symbol: Optional[str] = Query(None),
):
    """
    Monitor large wallet movements (whale activity) in crypto markets.
    Requires Pro or Elite subscription.
    """
    if subscription.tier == SubscriptionTier.FREE:
        raise HTTPException(
            status_code=402,
            detail="Whale activity monitoring requires a Pro or Elite subscription.",
        )

    market_service = MarketDataService()
    return await market_service.get_whale_activity(symbol)
