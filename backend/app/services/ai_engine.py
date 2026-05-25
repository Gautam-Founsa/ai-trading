"""
AI Engine Service — orchestrates all AI/ML models to produce
explainable trading signals. Never a black box.

Pipeline:
  Market Data → Feature Engineering → Multi-Model Ensemble
  → Confidence Scoring → Explainability → Risk Filter → Signal
"""
import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import numpy as np

from app.core.logging import get_logger
from app.models.signal import SignalType, SignalTimeframe
from app.services.feature_engineering import FeatureEngineer
from app.services.technical_analysis import TechnicalAnalysisModel
from app.services.sentiment import SentimentService
from app.services.risk_scoring import RiskScoringModel
from app.services.explainability import ExplainabilityEngine
from app.services.fake_signal_detector import FakeSignalDetector
from app.services.market_data import MarketDataService

logger = get_logger(__name__)


class AIEngineService:
    """
    Master AI orchestration engine.
    Combines 7 specialist AI models into a unified signal.
    """

    def __init__(self):
        self.feature_engineer = FeatureEngineer()
        self.technical_model = TechnicalAnalysisModel()
        self.sentiment_service = SentimentService()
        self.risk_model = RiskScoringModel()
        self.explainability = ExplainabilityEngine()
        self.fake_detector = FakeSignalDetector()
        self.market_service = MarketDataService()
        self.model_version = "1.0.0"

    async def analyze_symbol(
        self,
        symbol: str,
        timeframe: SignalTimeframe,
        asset_class: str,
        include_sentiment: bool = True,
        include_external_factors: bool = True,
        user_risk_tolerance: str = "medium",
    ) -> Dict[str, Any]:
        """
        Full AI analysis pipeline for a symbol.
        Returns a rich, explainable signal dict.
        """
        logger.info("Starting AI analysis", symbol=symbol, timeframe=timeframe)

        # ── 1. Fetch market data ─────────────────────────────
        ohlcv_data = await self.market_service.get_ohlcv(symbol, timeframe.value, limit=200)
        if not ohlcv_data:
            raise ValueError(f"No market data available for {symbol}")

        # ── 2. Feature engineering ───────────────────────────
        features = self.feature_engineer.compute_features(ohlcv_data, asset_class)

        # ── 3. Run models concurrently ────────────────────────
        tasks = [
            self.technical_model.predict(features),
            self.risk_model.compute_risk(features, symbol, asset_class),
        ]
        if include_sentiment:
            tasks.append(self.sentiment_service.get_symbol_sentiment(symbol))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        tech_result = results[0] if not isinstance(results[0], Exception) else {}
        risk_result = results[1] if not isinstance(results[1], Exception) else {}
        sentiment_result = (
            results[2] if len(results) > 2 and not isinstance(results[2], Exception)
            else {"score": 0.0, "label": "neutral"}
        )

        # ── 4. Fake signal detection ──────────────────────────
        fake_analysis = self.fake_detector.analyze(features, tech_result)

        # ── 5. Multi-factor scoring ───────────────────────────
        scores = self._compute_ensemble_scores(
            tech_result=tech_result,
            risk_result=risk_result,
            sentiment_result=sentiment_result,
            fake_analysis=fake_analysis,
            user_risk_tolerance=user_risk_tolerance,
        )

        # ── 6. Determine signal direction ─────────────────────
        signal_type = self._determine_signal_type(scores, tech_result, risk_result)

        # ── 7. Compute price targets ──────────────────────────
        price_targets = self._compute_price_targets(
            ohlcv_data=ohlcv_data,
            features=features,
            signal_type=signal_type,
            risk_result=risk_result,
        )

        # ── 8. Build explainability ───────────────────────────
        explanation = self.explainability.build_explanation(
            symbol=symbol,
            signal_type=signal_type,
            tech_result=tech_result,
            sentiment_result=sentiment_result,
            risk_result=risk_result,
            scores=scores,
            fake_analysis=fake_analysis,
            features=features,
        )

        # ── 9. Assemble final result ──────────────────────────
        result = {
            "signal_type": signal_type,
            "confidence_score": round(scores["confidence"], 4),
            "risk_score": round(scores["risk"], 4),
            "sentiment_score": round(sentiment_result.get("score", 0.0), 4),
            "technical_score": round(scores["technical"], 4),
            "fundamental_score": round(scores.get("fundamental", 0.5), 4),
            "overall_score": round(scores["overall"], 4),
            "entry_price": price_targets.get("entry"),
            "stop_loss": price_targets.get("stop_loss"),
            "take_profit_1": price_targets.get("tp1"),
            "take_profit_2": price_targets.get("tp2"),
            "take_profit_3": price_targets.get("tp3"),
            "risk_reward_ratio": price_targets.get("rr_ratio"),
            "explanation_summary": explanation["summary"],
            "technical_reasons": explanation["technical_reasons"],
            "sentiment_reasons": explanation["sentiment_reasons"],
            "risk_factors": explanation["risk_factors"],
            "external_factors": explanation.get("external_factors"),
            "indicators_used": tech_result.get("indicators"),
            "shap_values": explanation.get("shap_values"),
            "feature_importance": explanation.get("feature_importance"),
            "market_regime": tech_result.get("market_regime"),
            "volatility_level": risk_result.get("volatility_level"),
            "market_conditions": tech_result.get("market_conditions"),
            "is_fake_signal": fake_analysis.get("is_fake", False),
            "fake_signal_score": fake_analysis.get("fake_score", 0.0),
            "model_version": self.model_version,
        }

        logger.info(
            "AI analysis complete",
            symbol=symbol,
            signal_type=signal_type.value,
            confidence=result["confidence_score"],
            risk=result["risk_score"],
        )

        return result

    def _compute_ensemble_scores(
        self,
        tech_result: dict,
        risk_result: dict,
        sentiment_result: dict,
        fake_analysis: dict,
        user_risk_tolerance: str,
    ) -> Dict[str, float]:
        """
        Weighted ensemble scoring across all models.
        Weights adjust based on user risk tolerance.
        """
        tech_score = tech_result.get("score", 0.5)
        risk_raw = risk_result.get("score", 0.5)
        sentiment_raw = sentiment_result.get("score", 0.0)
        # Normalize sentiment from [-1, 1] to [0, 1]
        sentiment_score = (sentiment_raw + 1.0) / 2.0

        # Ensemble weights by risk tolerance
        weights = {
            "low":    {"technical": 0.35, "risk": 0.40, "sentiment": 0.25},
            "medium": {"technical": 0.45, "risk": 0.30, "sentiment": 0.25},
            "high":   {"technical": 0.50, "risk": 0.20, "sentiment": 0.30},
        }.get(user_risk_tolerance, {"technical": 0.45, "risk": 0.30, "sentiment": 0.25})

        overall = (
            tech_score * weights["technical"]
            + (1.0 - risk_raw) * weights["risk"]
            + sentiment_score * weights["sentiment"]
        )

        # Penalize if fake signal suspected
        fake_penalty = fake_analysis.get("fake_score", 0.0) * 0.3
        confidence = max(0.0, min(1.0, overall - fake_penalty))

        return {
            "technical": round(tech_score, 4),
            "risk": round(risk_raw, 4),
            "sentiment": round(sentiment_score, 4),
            "overall": round(overall, 4),
            "confidence": round(confidence, 4),
            "fundamental": 0.5,  # Placeholder for fundamental model
        }

    def _determine_signal_type(
        self,
        scores: dict,
        tech_result: dict,
        risk_result: dict,
    ) -> SignalType:
        """Determine BUY/SELL/HOLD based on ensemble scores."""
        direction = tech_result.get("direction", "neutral")
        confidence = scores["confidence"]
        risk = scores["risk"]

        # High risk → WATCH instead of trade signal
        if risk > 0.80:
            return SignalType.WATCH

        if confidence < 0.40:
            return SignalType.HOLD

        if direction == "bullish" and confidence >= 0.55:
            return SignalType.BUY
        elif direction == "bearish" and confidence >= 0.55:
            return SignalType.SELL
        else:
            return SignalType.HOLD

    def _compute_price_targets(
        self,
        ohlcv_data: list,
        features: dict,
        signal_type: SignalType,
        risk_result: dict,
    ) -> Dict[str, Optional[float]]:
        """Compute ATR-based price targets for entry, SL, and TPs."""
        if not ohlcv_data or signal_type == SignalType.HOLD:
            return {}

        current_price = ohlcv_data[-1]["close"]
        atr = features.get("atr", current_price * 0.02)

        if signal_type == SignalType.BUY:
            entry = current_price
            stop_loss = round(entry - (2.0 * atr), 8)
            tp1 = round(entry + (1.5 * atr), 8)
            tp2 = round(entry + (3.0 * atr), 8)
            tp3 = round(entry + (5.0 * atr), 8)
        elif signal_type == SignalType.SELL:
            entry = current_price
            stop_loss = round(entry + (2.0 * atr), 8)
            tp1 = round(entry - (1.5 * atr), 8)
            tp2 = round(entry - (3.0 * atr), 8)
            tp3 = round(entry - (5.0 * atr), 8)
        else:
            return {}

        risk = abs(entry - stop_loss)
        reward = abs(tp1 - entry)
        rr_ratio = round(reward / risk, 2) if risk > 0 else 0.0

        return {
            "entry": round(entry, 8),
            "stop_loss": stop_loss,
            "tp1": tp1,
            "tp2": tp2,
            "tp3": tp3,
            "rr_ratio": rr_ratio,
        }
