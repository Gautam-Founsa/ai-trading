"""
Risk Scoring Model — multi-factor risk assessment engine.
Computes portfolio risk, signal risk, market risk, and anomaly detection.
"""
from typing import Any, Dict, Optional

from app.core.logging import get_logger

logger = get_logger(__name__)


class RiskScoringModel:
    """
    Computes comprehensive risk scores for trading signals.
    
    Risk factors assessed:
    - Volatility risk
    - Trend risk (fighting the trend)
    - Volume/liquidity risk
    - RSI extreme risk
    - Market regime risk
    - External event risk
    """

    async def compute_risk(
        self,
        features: Dict[str, Any],
        symbol: str,
        asset_class: str,
    ) -> Dict[str, Any]:
        """Compute comprehensive risk score for a symbol."""

        risk_components = {}
        risk_reasons = []

        # ── Volatility Risk ───────────────────────────────
        volatility_level = features.get("volatility_level", "medium")
        volatility_risk = {"low": 0.2, "medium": 0.45, "high": 0.70, "extreme": 0.90}
        vol_risk = volatility_risk.get(volatility_level, 0.45)
        risk_components["volatility"] = vol_risk
        if vol_risk > 0.6:
            risk_reasons.append(f"Elevated volatility ({volatility_level})")

        # ── RSI Extreme Risk ──────────────────────────────
        rsi = features.get("rsi_14", 50)
        rsi_risk = 0.3
        if rsi and (rsi > 80 or rsi < 20):
            rsi_risk = 0.75
            risk_reasons.append(f"Extreme RSI reading ({rsi:.1f}) — mean reversion risk")
        elif rsi and (rsi > 70 or rsi < 30):
            rsi_risk = 0.55
        risk_components["rsi_extreme"] = rsi_risk

        # ── Volume Risk ───────────────────────────────────
        volume_ratio = features.get("volume_ratio", 1.0)
        vol_risk_score = 0.3
        if volume_ratio > 3.0:
            vol_risk_score = 0.7
            risk_reasons.append(f"Abnormal volume ({volume_ratio:.1f}x average) — possible manipulation")
        elif volume_ratio < 0.5:
            vol_risk_score = 0.6
            risk_reasons.append("Very low volume — poor liquidity risk")
        risk_components["volume"] = vol_risk_score

        # ── Trend Conflict Risk ───────────────────────────
        trend = features.get("trend_direction", "sideways")
        adx = features.get("adx", 0)
        trend_risk = 0.4
        if trend == "sideways" and adx < 20:
            trend_risk = 0.6
            risk_reasons.append("No clear trend — choppy market conditions")
        elif adx and adx > 40:
            trend_risk = 0.25  # Strong trend = lower entry risk
        risk_components["trend"] = trend_risk

        # ── Crypto-specific risks ─────────────────────────
        whale_activity = False
        if asset_class == "crypto":
            # In production: check on-chain whale wallet data
            whale_activity = False  # Placeholder
            if whale_activity:
                risk_components["whale"] = 0.8
                risk_reasons.append("Large whale wallet movements detected")

        # ── Breakout Risk ─────────────────────────────────
        breakout = features.get("breakout", {})
        if breakout.get("breakout_up") or breakout.get("breakout_down"):
            risk_components["breakout"] = 0.6
            risk_reasons.append("Price at breakout zone — increased volatility expected")

        # ── Market Regime Risk ────────────────────────────
        regime = features.get("market_regime", "mixed")
        regime_risk = {"trending": 0.30, "ranging": 0.40, "volatile": 0.80, "mixed": 0.50}
        risk_components["regime"] = regime_risk.get(regime, 0.5)

        # ── Aggregate Score ───────────────────────────────
        weights = {
            "volatility": 0.30,
            "rsi_extreme": 0.15,
            "volume": 0.15,
            "trend": 0.20,
            "regime": 0.15,
            "breakout": 0.05,
            "whale": 0.00,  # Only counted if detected
        }

        weighted_score = sum(
            risk_components.get(k, 0) * v for k, v in weights.items()
        ) / sum(weights.values())

        # Normalize to [0, 1]
        final_score = round(min(1.0, max(0.0, weighted_score)), 4)

        risk_level = self._score_to_level(final_score)

        # ── Position Size Recommendation ──────────────────
        max_position_pct = self._recommend_position_size(final_score)

        return {
            "score": final_score,
            "level": risk_level,
            "components": risk_components,
            "reasons": risk_reasons,
            "volatility_level": volatility_level,
            "whale_activity": whale_activity,
            "max_position_pct": max_position_pct,
            "upcoming_events": [],  # Populated by external event service
            "macro_conditions": {},  # Populated by macro service
            "regulatory_risks": [],
            "geopolitical_risks": [],
            "central_bank_events": [],
        }

    def _score_to_level(self, score: float) -> str:
        if score < 0.30:
            return "low"
        elif score < 0.55:
            return "medium"
        elif score < 0.75:
            return "high"
        return "critical"

    def _recommend_position_size(self, risk_score: float) -> float:
        """
        Recommend maximum position size based on risk score.
        Higher risk → smaller position (Kelly Criterion-inspired).
        """
        if risk_score < 0.3:
            return 10.0   # Up to 10% of portfolio
        elif risk_score < 0.5:
            return 5.0    # Up to 5%
        elif risk_score < 0.7:
            return 2.0    # Up to 2%
        elif risk_score < 0.85:
            return 1.0    # Up to 1%
        return 0.5        # Very high risk → 0.5% max


class FakeSignalDetector:
    """Detect potentially manipulated or low-quality signals."""
    pass  # Defined in separate module
