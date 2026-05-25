"""
Celery tasks for AI/ML background processing.
Handles: signal generation, model retraining, risk monitoring.
"""
import asyncio
from datetime import datetime, timezone, timedelta

from app.workers.celery_app import celery_app
from app.core.logging import get_logger

logger = get_logger(__name__)


@celery_app.task(
    name="app.workers.tasks.ai_tasks.expire_stale_signals",
    bind=True,
    max_retries=3,
)
def expire_stale_signals(self):
    """Mark expired signals as EXPIRED."""
    async def _run():
        from app.core.database import AsyncSessionLocal
        from app.models.signal import AISignal, SignalStatus
        from sqlalchemy import select, and_, update

        async with AsyncSessionLocal() as db:
            now = datetime.now(timezone.utc)
            await db.execute(
                update(AISignal)
                .where(
                    and_(
                        AISignal.status == SignalStatus.PENDING_REVIEW,
                        AISignal.valid_until < now,
                    )
                )
                .values(status=SignalStatus.EXPIRED)
            )
            await db.commit()
        logger.info("Expired stale signals")

    asyncio.get_event_loop().run_until_complete(_run())


@celery_app.task(
    name="app.workers.tasks.ai_tasks.trigger_model_retraining",
    bind=True,
)
def trigger_model_retraining(self):
    """
    Trigger daily model retraining pipeline.
    Downloads fresh data, retrains XGBoost + RF, validates, deploys.
    """
    logger.info("Starting model retraining pipeline")

    # In production: trigger MLflow experiment
    # Steps:
    # 1. Download latest OHLCV data
    # 2. Engineer features
    # 3. Train XGBoost + RF + LSTM
    # 4. Validate against holdout set
    # 5. A/B test against current model
    # 6. Deploy if performance improved
    # 7. Log to MLflow/model registry

    logger.info("Model retraining pipeline triggered (stub — configure MLflow for production)")


@celery_app.task(
    name="app.workers.tasks.ai_tasks.run_risk_monitoring",
    bind=True,
)
def run_risk_monitoring(self):
    """
    Continuous risk monitoring — checks all open signals and portfolios.
    Generates risk alerts if conditions change significantly.
    """
    async def _run():
        from app.core.database import AsyncSessionLocal
        from app.models.signal import AISignal, SignalStatus
        from app.models.risk import RiskAlert, RiskAlertType, RiskLevel
        from app.services.market_data import MarketDataService
        from app.services.feature_engineering import FeatureEngineer
        from app.services.risk_scoring import RiskScoringModel
        from sqlalchemy import select

        async with AsyncSessionLocal() as db:
            # Get active approved signals
            result = await db.execute(
                select(AISignal).where(
                    AISignal.status == SignalStatus.APPROVED
                ).limit(100)
            )
            signals = result.scalars().all()

            market_service = MarketDataService()
            fe = FeatureEngineer()
            risk_model = RiskScoringModel()

            for signal in signals:
                try:
                    ohlcv = await market_service.get_ohlcv(signal.symbol, "1h", 50)
                    features = fe.compute_features(ohlcv, signal.asset_class)
                    risk = await risk_model.compute_risk(features, signal.symbol, signal.asset_class)

                    # Alert if risk escalated
                    if risk["score"] > 0.80 and signal.risk_score < 0.60:
                        alert = RiskAlert(
                            user_id=signal.user_id,
                            symbol=signal.symbol,
                            alert_type=RiskAlertType.VOLATILITY_SPIKE,
                            risk_level=RiskLevel.HIGH,
                            title=f"Risk Escalation: {signal.symbol}",
                            description=(
                                f"Risk for {signal.symbol} has escalated to HIGH. "
                                f"Risk score increased from {signal.risk_score:.2f} "
                                f"to {risk['score']:.2f}."
                            ),
                            recommendation="Consider reviewing your position and risk settings.",
                            risk_score=risk["score"],
                            contributing_factors=risk.get("components"),
                        )
                        db.add(alert)
                except Exception as e:
                    logger.error("Risk monitoring failed for signal",
                                 signal_id=str(signal.id), error=str(e))

            await db.commit()

    asyncio.get_event_loop().run_until_complete(_run())


@celery_app.task(
    name="app.workers.tasks.ai_tasks.generate_batch_signals",
    bind=True,
)
def generate_batch_signals(self, user_id: str, symbols: list):
    """Generate AI signals for multiple symbols in batch (Elite tier)."""
    async def _run():
        from app.services.ai_engine import AIEngineService
        from app.models.signal import SignalTimeframe

        engine = AIEngineService()
        results = []
        for symbol in symbols[:20]:
            try:
                result = await engine.analyze_symbol(
                    symbol=symbol,
                    timeframe=SignalTimeframe.D1,
                    asset_class="crypto" if "/" in symbol else "equity",
                )
                results.append({"symbol": symbol, "result": result})
            except Exception as e:
                logger.error("Batch signal generation failed", symbol=symbol, error=str(e))

        return results

    return asyncio.get_event_loop().run_until_complete(_run())
