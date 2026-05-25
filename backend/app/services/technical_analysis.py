"""
Technical Analysis AI Model.
Uses XGBoost + Random Forest ensemble for technical signal prediction.
Production model loads from the model registry; dev uses rule-based fallback.
"""
import os
import pickle
from typing import Any, Dict, Optional

import numpy as np

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class TechnicalAnalysisModel:
    """
    Ensemble ML model for technical analysis.
    Primary: XGBoost gradient boosting
    Secondary: Random Forest
    Tertiary: Rule-based fallback
    """

    def __init__(self):
        self.xgb_model = None
        self.rf_model = None
        self._load_models()

    def _load_models(self):
        """Load pre-trained models from registry if available."""
        model_path = settings.MODEL_REGISTRY_PATH
        xgb_path = os.path.join(model_path, "technical_xgb_v1.pkl")
        rf_path = os.path.join(model_path, "technical_rf_v1.pkl")

        try:
            if os.path.exists(xgb_path):
                with open(xgb_path, "rb") as f:
                    self.xgb_model = pickle.load(f)
                logger.info("XGBoost technical model loaded")
        except Exception as e:
            logger.warning("Could not load XGBoost model, using rule-based", error=str(e))

        try:
            if os.path.exists(rf_path):
                with open(rf_path, "rb") as f:
                    self.rf_model = pickle.load(f)
                logger.info("Random Forest technical model loaded")
        except Exception as e:
            logger.warning("Could not load RF model", error=str(e))

    async def predict(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Run technical analysis prediction on feature vector."""
        if self.xgb_model and self.rf_model:
            return await self._ml_predict(features)
        return self._rule_based_predict(features)

    async def _ml_predict(self, features: dict) -> dict:
        """ML model inference (XGBoost + RF ensemble)."""
        try:
            feature_vec = self._features_to_vector(features)
            xgb_proba = self.xgb_model.predict_proba([feature_vec])[0]
            rf_proba = self.rf_model.predict_proba([feature_vec])[0]
            ensemble_proba = (xgb_proba * 0.6 + rf_proba * 0.4)
            direction_idx = int(np.argmax(ensemble_proba))
            directions = ["bearish", "neutral", "bullish"]
            direction = directions[direction_idx]
            score = float(ensemble_proba[direction_idx])

            return self._build_result(features, direction, score)
        except Exception as e:
            logger.error("ML prediction failed, falling back to rules", error=str(e))
            return self._rule_based_predict(features)

    def _rule_based_predict(self, features: dict) -> dict:
        """
        Rule-based technical analysis system.
        Used when ML models are not yet trained/available.
        Each rule is transparent and explainable.
        """
        bullish_signals = []
        bearish_signals = []
        neutral_signals = []

        rsi = features.get("rsi_14")
        macd = features.get("macd")
        macd_signal = features.get("macd_signal")
        macd_hist = features.get("macd_histogram")
        trend = features.get("trend_direction", "sideways")
        bb_pct = features.get("bb_pct")
        stoch_k = features.get("stoch_k")
        adx = features.get("adx") or 0.0
        ema50 = features.get("ema_50")
        ema200 = features.get("ema_200")
        close = features.get("close", 0.0)
        volume_ratio = features.get("volume_ratio", 1.0)
        patterns = features.get("patterns", {})

        # ── RSI Analysis ──────────────────────────────────
        if rsi is not None:
            if rsi < 30:
                bullish_signals.append({"indicator": "RSI", "value": rsi, "reason": f"RSI oversold at {rsi:.1f}"})
            elif rsi > 70:
                bearish_signals.append({"indicator": "RSI", "value": rsi, "reason": f"RSI overbought at {rsi:.1f}"})
            elif 40 <= rsi <= 60:
                neutral_signals.append({"indicator": "RSI", "value": rsi, "reason": f"RSI neutral at {rsi:.1f}"})

        # ── MACD Analysis ─────────────────────────────────
        if macd is not None and macd_signal is not None:
            if macd > macd_signal and (macd_hist or 0) > 0:
                bullish_signals.append({"indicator": "MACD", "value": macd, "reason": "MACD bullish crossover — momentum positive"})
            elif macd < macd_signal and (macd_hist or 0) < 0:
                bearish_signals.append({"indicator": "MACD", "value": macd, "reason": "MACD bearish crossover — momentum negative"})

        # ── Trend Analysis ────────────────────────────────
        if trend == "bullish":
            bullish_signals.append({"indicator": "Trend", "value": trend, "reason": "Price above EMA50 and EMA200 — bullish structure"})
        elif trend == "bearish":
            bearish_signals.append({"indicator": "Trend", "value": trend, "reason": "Price below EMA50 and EMA200 — bearish structure"})

        # ── Bollinger Bands ───────────────────────────────
        if bb_pct is not None:
            if bb_pct < 0.05:
                bullish_signals.append({"indicator": "BB", "value": bb_pct, "reason": "Price touching lower Bollinger Band — potential reversal"})
            elif bb_pct > 0.95:
                bearish_signals.append({"indicator": "BB", "value": bb_pct, "reason": "Price at upper Bollinger Band — overbought zone"})

        # ── Stochastic ────────────────────────────────────
        if stoch_k is not None:
            if stoch_k < 20:
                bullish_signals.append({"indicator": "Stochastic", "value": stoch_k, "reason": f"Stochastic oversold at {stoch_k:.1f}"})
            elif stoch_k > 80:
                bearish_signals.append({"indicator": "Stochastic", "value": stoch_k, "reason": f"Stochastic overbought at {stoch_k:.1f}"})

        # ── ADX / Trend Strength ──────────────────────────
        if adx > 25:
            signal = f"Strong trend detected — ADX {adx:.1f}"
            if trend == "bullish":
                bullish_signals.append({"indicator": "ADX", "value": adx, "reason": signal})
            elif trend == "bearish":
                bearish_signals.append({"indicator": "ADX", "value": adx, "reason": signal})

        # ── Volume Analysis ───────────────────────────────
        if volume_ratio > 2.0:
            vol_reason = f"Volume surge detected — {volume_ratio:.1f}x average"
            if trend == "bullish":
                bullish_signals.append({"indicator": "Volume", "value": volume_ratio, "reason": vol_reason})
            else:
                bearish_signals.append({"indicator": "Volume", "value": volume_ratio, "reason": vol_reason})

        # ── Pattern Analysis ──────────────────────────────
        if patterns.get("bullish_engulfing") or patterns.get("hammer") or patterns.get("morning_star"):
            bullish_signals.append({"indicator": "Pattern", "value": list(patterns.keys()), "reason": f"Bullish candlestick pattern: {list(patterns.keys())}"})
        if patterns.get("bearish_engulfing"):
            bearish_signals.append({"indicator": "Pattern", "value": list(patterns.keys()), "reason": "Bearish engulfing pattern detected"})

        # ── Score Calculation ─────────────────────────────
        b_count = len(bullish_signals)
        s_count = len(bearish_signals)
        total = b_count + s_count + len(neutral_signals)

        if total == 0:
            direction, score = "neutral", 0.5
        elif b_count > s_count:
            direction = "bullish"
            score = min(0.95, 0.5 + (b_count - s_count) / (total + 1) * 0.5)
        elif s_count > b_count:
            direction = "bearish"
            score = min(0.95, 0.5 + (s_count - b_count) / (total + 1) * 0.5)
        else:
            direction, score = "neutral", 0.5

        return self._build_result(
            features, direction, score,
            bullish_signals=bullish_signals,
            bearish_signals=bearish_signals,
        )

    def _build_result(
        self,
        features: dict,
        direction: str,
        score: float,
        bullish_signals: list = None,
        bearish_signals: list = None,
    ) -> dict:
        return {
            "direction": direction,
            "score": round(score, 4),
            "bullish_signals": bullish_signals or [],
            "bearish_signals": bearish_signals or [],
            "market_regime": features.get("market_regime", "mixed"),
            "indicators": {
                "rsi": features.get("rsi_14"),
                "macd": features.get("macd"),
                "macd_signal": features.get("macd_signal"),
                "bb_pct": features.get("bb_pct"),
                "stoch_k": features.get("stoch_k"),
                "adx": features.get("adx"),
                "atr": features.get("atr"),
                "volume_ratio": features.get("volume_ratio"),
                "ema_50": features.get("ema_50"),
                "ema_200": features.get("ema_200"),
            },
            "patterns": features.get("patterns", {}),
            "market_conditions": {
                "trend": features.get("trend_direction"),
                "volatility": features.get("volatility_level"),
                "volume_surge": features.get("volume_surge", False),
                "breakout": features.get("breakout", {}),
            },
        }

    def _features_to_vector(self, features: dict) -> list:
        """Convert feature dict to ordered numpy vector for ML models."""
        keys = [
            "rsi_14", "rsi_9", "macd", "macd_signal", "macd_histogram",
            "bb_pct", "bb_width", "stoch_k", "stoch_d", "adx", "cci",
            "williams_r", "mfi", "atr_pct", "volume_ratio", "obv",
            "price_change_pct", "trend_strength",
        ]
        return [float(features.get(k) or 0.0) for k in keys]
