"""
Data ingestion Celery tasks — scheduled market data refresh.
"""
import asyncio
from app.workers.celery_app import celery_app
from app.core.logging import get_logger

logger = get_logger(__name__)


@celery_app.task(name="app.workers.tasks.data_tasks.refresh_market_scanner")
def refresh_market_scanner():
    """Refresh cached market scanner results every 5 minutes."""
    async def _run():
        from app.core.redis_client import get_redis, CacheManager
        from app.services.market_data import MarketDataService

        redis = await get_redis()
        cache = CacheManager(redis)
        service = MarketDataService()

        for asset_class in ["crypto", "equity"]:
            try:
                results = await service.scan_market(asset_class=asset_class, limit=30)
                await cache.set(f"scanner:{asset_class}:0.6:30", results, ttl=360)
                logger.info("Market scanner refreshed", asset_class=asset_class, count=len(results))
            except Exception as e:
                logger.error("Scanner refresh failed", asset_class=asset_class, error=str(e))

    asyncio.get_event_loop().run_until_complete(_run())


@celery_app.task(name="app.workers.tasks.data_tasks.update_macro_indicators")
def update_macro_indicators():
    """Update macro economic indicators hourly."""
    async def _run():
        from app.core.redis_client import get_redis, CacheManager
        from app.services.market_data import MarketDataService

        redis = await get_redis()
        cache = CacheManager(redis)
        service = MarketDataService()

        try:
            macro = await service.get_macro_indicators()
            await cache.set("macro_indicators", macro, ttl=3700)
            logger.info("Macro indicators updated")
        except Exception as e:
            logger.error("Macro indicator update failed", error=str(e))

    asyncio.get_event_loop().run_until_complete(_run())


@celery_app.task(name="app.workers.tasks.data_tasks.ingest_ohlcv_batch")
def ingest_ohlcv_batch(symbols: list, timeframe: str = "1d"):
    """Ingest and store OHLCV data for a batch of symbols."""
    async def _run():
        from app.services.market_data import MarketDataService
        from app.core.database import AsyncSessionLocal
        from app.models.market import MarketData

        service = MarketDataService()
        async with AsyncSessionLocal() as db:
            for symbol in symbols:
                try:
                    data = await service.get_ohlcv(symbol, timeframe, 200)
                    logger.info("OHLCV ingested", symbol=symbol, bars=len(data))
                except Exception as e:
                    logger.error("OHLCV ingestion failed", symbol=symbol, error=str(e))

    asyncio.get_event_loop().run_until_complete(_run())
