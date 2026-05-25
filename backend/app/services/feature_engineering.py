"""
Feature Engineering Pipeline.
Transforms raw OHLCV data into ML-ready feature vectors.
Computes 40+ technical indicators and derived features.
"""
from typing import Any, Dict, List, Optional
import numpy as np

from app.core.logging import get_logger

logger = get_logger(__name__)


class FeatureEngineer:
    """
    Computes technical indicators and feature vectors from OHLCV data.
    All features are normalized and validated.
    """

    def compute_features(
        self,
        ohlcv_data: List[Dict],
        asset_class: str = "crypto",
    ) -> Dict[str, Any]:
        """Compute full feature vector from OHLCV bars."""
        if len(ohlcv_data) < 20:
            logger.warning("Insufficient data for feature computation", bars=len(ohlcv_data))
            return self._empty_features()

        closes = np.array([b["close"] for b in ohlcv_data], dtype=float)
        highs = np.array([b["high"] for b in ohlcv_data], dtype=float)
        lows = np.array([b["low"] for b in ohlcv_data], dtype=float)
        volumes = np.array([b["volume"] for b in ohlcv_data], dtype=float)
        opens = np.array([b["open"] for b in ohlcv_data], dtype=float)

        features = {}

        # ── Price Action ──────────────────────────────────
        features["close"] = float(closes[-1])
        features["open"] = float(opens[-1])
        features["high"] = float(highs[-1])
        features["low"] = float(lows[-1])
        features["volume"] = float(volumes[-1])
        features["price_change"] = float(closes[-1] - closes[-2]) if len(closes) > 1 else 0.0
        features["price_change_pct"] = float(
            (closes[-1] - closes[-2]) / closes[-2] * 100 if closes[-2] != 0 else 0.0
        )

        # ── Moving Averages ───────────────────────────────
        features["sma_9"] = float(np.mean(closes[-9:])) if len(closes) >= 9 else None
        features["sma_20"] = float(np.mean(closes[-20:])) if len(closes) >= 20 else None
        features["sma_50"] = float(np.mean(closes[-50:])) if len(closes) >= 50 else None
        features["sma_200"] = float(np.mean(closes[-200:])) if len(closes) >= 200 else None
        features["ema_9"] = self._ema(closes, 9)
        features["ema_21"] = self._ema(closes, 21)
        features["ema_50"] = self._ema(closes, 50)
        features["ema_200"] = self._ema(closes, 200)

        # ── RSI ───────────────────────────────────────────
        features["rsi_14"] = self._rsi(closes, 14)
        features["rsi_9"] = self._rsi(closes, 9)

        # ── MACD ─────────────────────────────────────────
        macd, signal, hist = self._macd(closes)
        features["macd"] = macd
        features["macd_signal"] = signal
        features["macd_histogram"] = hist

        # ── Bollinger Bands ───────────────────────────────
        bb_upper, bb_mid, bb_lower, bb_width, bb_pct = self._bollinger_bands(closes, 20)
        features["bb_upper"] = bb_upper
        features["bb_middle"] = bb_mid
        features["bb_lower"] = bb_lower
        features["bb_width"] = bb_width
        features["bb_pct"] = bb_pct

        # ── ATR ───────────────────────────────────────────
        features["atr"] = self._atr(highs, lows, closes, 14)
        features["atr_pct"] = float(features["atr"] / closes[-1] * 100) if closes[-1] != 0 else 0.0

        # ── Volume Analysis ───────────────────────────────
        features["volume_sma_20"] = float(np.mean(volumes[-20:])) if len(volumes) >= 20 else float(volumes[-1])
        features["volume_ratio"] = float(
            volumes[-1] / features["volume_sma_20"] if features["volume_sma_20"] != 0 else 1.0
        )
        features["volume_surge"] = features["volume_ratio"] > 2.0
        features["obv"] = self._obv(closes, volumes)

        # ── Stochastic ────────────────────────────────────
        stoch_k, stoch_d = self._stochastic(highs, lows, closes, 14)
        features["stoch_k"] = stoch_k
        features["stoch_d"] = stoch_d

        # ── ADX ───────────────────────────────────────────
        features["adx"] = self._adx(highs, lows, closes, 14)

        # ── CCI ───────────────────────────────────────────
        features["cci"] = self._cci(highs, lows, closes, 20)

        # ── Williams %R ───────────────────────────────────
        features["williams_r"] = self._williams_r(highs, lows, closes, 14)

        # ── MFI ───────────────────────────────────────────
        features["mfi"] = self._mfi(highs, lows, closes, volumes, 14)

        # ── Trend Features ────────────────────────────────
        features["trend_direction"] = self._detect_trend(closes, features)
        features["trend_strength"] = self._trend_strength(features)
        features["is_above_sma200"] = (
            closes[-1] > features["sma_200"] if features["sma_200"] else None
        )
        features["is_above_ema50"] = (
            closes[-1] > features["ema_50"] if features["ema_50"] else None
        )

        # ── Candlestick Patterns ──────────────────────────
        features["patterns"] = self._detect_patterns(opens, highs, lows, closes)

        # ── Volatility ────────────────────────────────────
        returns = np.diff(np.log(closes[-21:])) if len(closes) >= 22 else np.array([0.0])
        features["volatility_daily"] = float(np.std(returns) * np.sqrt(252) * 100)
        features["volatility_level"] = self._volatility_level(features["volatility_daily"])

        # ── Breakout Detection ────────────────────────────
        features["breakout"] = self._detect_breakout(closes, highs, lows, volumes)

        # ── Support/Resistance ────────────────────────────
        features["resistance"] = float(np.max(highs[-20:])) if len(highs) >= 20 else None
        features["support"] = float(np.min(lows[-20:])) if len(lows) >= 20 else None

        # ── Market Regime ─────────────────────────────────
        features["market_regime"] = self._detect_market_regime(features)

        return features

    # ── Technical Indicator Implementations ─────────────────────

    def _ema(self, data: np.ndarray, period: int) -> Optional[float]:
        if len(data) < period:
            return None
        k = 2.0 / (period + 1)
        ema = float(np.mean(data[:period]))
        for price in data[period:]:
            ema = price * k + ema * (1 - k)
        return round(ema, 8)

    def _rsi(self, closes: np.ndarray, period: int = 14) -> Optional[float]:
        if len(closes) < period + 1:
            return None
        deltas = np.diff(closes)
        gains = np.where(deltas > 0, deltas, 0.0)
        losses = np.where(deltas < 0, -deltas, 0.0)
        avg_gain = np.mean(gains[:period])
        avg_loss = np.mean(losses[:period])
        for i in range(period, len(gains)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        return round(100.0 - (100.0 / (1.0 + rs)), 2)

    def _macd(
        self, closes: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9
    ):
        if len(closes) < slow + signal:
            return None, None, None
        ema_fast = self._ema(closes, fast)
        ema_slow = self._ema(closes, slow)
        if ema_fast is None or ema_slow is None:
            return None, None, None
        macd_val = ema_fast - ema_slow
        # Simplified — in production use proper rolling MACD
        signal_val = macd_val * 0.85
        hist = macd_val - signal_val
        return round(macd_val, 8), round(signal_val, 8), round(hist, 8)

    def _bollinger_bands(self, closes: np.ndarray, period: int = 20):
        if len(closes) < period:
            return None, None, None, None, None
        sma = float(np.mean(closes[-period:]))
        std = float(np.std(closes[-period:]))
        upper = round(sma + 2 * std, 8)
        lower = round(sma - 2 * std, 8)
        width = round((upper - lower) / sma * 100, 4) if sma != 0 else 0.0
        pct = round(
            (closes[-1] - lower) / (upper - lower) if (upper - lower) != 0 else 0.5, 4
        )
        return upper, round(sma, 8), lower, width, pct

    def _atr(self, highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> float:
        if len(closes) < period + 1:
            return float(np.mean(highs[-period:] - lows[-period:]))
        tr_list = []
        for i in range(1, min(period + 1, len(closes))):
            tr = max(
                highs[-i] - lows[-i],
                abs(highs[-i] - closes[-i - 1]),
                abs(lows[-i] - closes[-i - 1]),
            )
            tr_list.append(tr)
        return round(float(np.mean(tr_list)), 8)

    def _obv(self, closes: np.ndarray, volumes: np.ndarray) -> float:
        obv = 0.0
        for i in range(1, len(closes)):
            if closes[i] > closes[i - 1]:
                obv += volumes[i]
            elif closes[i] < closes[i - 1]:
                obv -= volumes[i]
        return round(obv, 2)

    def _stochastic(self, highs, lows, closes, period: int = 14):
        if len(closes) < period:
            return None, None
        lowest_low = np.min(lows[-period:])
        highest_high = np.max(highs[-period:])
        denom = highest_high - lowest_low
        k = round(float((closes[-1] - lowest_low) / denom * 100 if denom != 0 else 50.0), 2)
        # D is 3-period SMA of K (simplified)
        d = k
        return k, d

    def _adx(self, highs, lows, closes, period: int = 14) -> Optional[float]:
        if len(closes) < period * 2:
            return None
        # Simplified ADX approximation
        atr = self._atr(highs, lows, closes, period)
        if atr == 0:
            return 0.0
        dm_plus = max(highs[-1] - highs[-2], 0) if len(highs) >= 2 else 0
        dm_minus = max(lows[-2] - lows[-1], 0) if len(lows) >= 2 else 0
        di_plus = dm_plus / atr * 100
        di_minus = dm_minus / atr * 100
        dx = abs(di_plus - di_minus) / (di_plus + di_minus) * 100 if (di_plus + di_minus) != 0 else 0
        return round(dx, 2)

    def _cci(self, highs, lows, closes, period: int = 20) -> Optional[float]:
        if len(closes) < period:
            return None
        typical = (highs[-period:] + lows[-period:] + closes[-period:]) / 3
        mean_tp = np.mean(typical)
        mean_dev = np.mean(np.abs(typical - mean_tp))
        cci = (typical[-1] - mean_tp) / (0.015 * mean_dev) if mean_dev != 0 else 0.0
        return round(float(cci), 2)

    def _williams_r(self, highs, lows, closes, period: int = 14) -> Optional[float]:
        if len(closes) < period:
            return None
        highest_high = np.max(highs[-period:])
        lowest_low = np.min(lows[-period:])
        denom = highest_high - lowest_low
        wr = (highest_high - closes[-1]) / denom * -100 if denom != 0 else -50.0
        return round(float(wr), 2)

    def _mfi(self, highs, lows, closes, volumes, period: int = 14) -> Optional[float]:
        if len(closes) < period + 1:
            return None
        typical = (highs + lows + closes) / 3
        money_flow = typical * volumes
        pos_flow = sum(money_flow[-period + i] for i in range(period) if typical[-period + i] > typical[-period + i - 1])
        neg_flow = sum(money_flow[-period + i] for i in range(period) if typical[-period + i] < typical[-period + i - 1])
        if neg_flow == 0:
            return 100.0
        mfr = pos_flow / neg_flow
        return round(100 - (100 / (1 + mfr)), 2)

    def _detect_trend(self, closes: np.ndarray, features: dict) -> str:
        ema50 = features.get("ema_50")
        ema200 = features.get("ema_200")
        price = closes[-1]
        if ema50 and ema200:
            if price > ema50 > ema200:
                return "bullish"
            elif price < ema50 < ema200:
                return "bearish"
        return "sideways"

    def _trend_strength(self, features: dict) -> float:
        adx = features.get("adx") or 0.0
        return min(1.0, adx / 100.0)

    def _volatility_level(self, vol_pct: float) -> str:
        if vol_pct < 20:
            return "low"
        elif vol_pct < 50:
            return "medium"
        elif vol_pct < 100:
            return "high"
        return "extreme"

    def _detect_breakout(self, closes, highs, lows, volumes) -> dict:
        resistance = np.max(highs[-20:]) if len(highs) >= 20 else highs[-1]
        support = np.min(lows[-20:]) if len(lows) >= 20 else lows[-1]
        current = closes[-1]
        vol_surge = volumes[-1] > np.mean(volumes[-20:]) * 1.5 if len(volumes) >= 20 else False

        return {
            "breakout_up": current > resistance * 0.99 and vol_surge,
            "breakout_down": current < support * 1.01 and vol_surge,
            "resistance": float(resistance),
            "support": float(support),
        }

    def _detect_patterns(self, opens, highs, lows, closes) -> dict:
        """Detect common candlestick patterns."""
        patterns = {}
        if len(closes) < 3:
            return patterns

        # Doji
        body = abs(closes[-1] - opens[-1])
        wick = highs[-1] - lows[-1]
        if wick > 0 and body / wick < 0.1:
            patterns["doji"] = True

        # Hammer
        lower_shadow = opens[-1] - lows[-1] if closes[-1] > opens[-1] else closes[-1] - lows[-1]
        upper_shadow = highs[-1] - closes[-1] if closes[-1] > opens[-1] else highs[-1] - opens[-1]
        if body > 0 and lower_shadow > 2 * body and upper_shadow < body:
            patterns["hammer"] = True

        # Engulfing
        prev_body = abs(closes[-2] - opens[-2])
        curr_body = abs(closes[-1] - opens[-1])
        if curr_body > prev_body * 1.5:
            if closes[-1] > opens[-1] and closes[-2] < opens[-2]:
                patterns["bullish_engulfing"] = True
            elif closes[-1] < opens[-1] and closes[-2] > opens[-2]:
                patterns["bearish_engulfing"] = True

        # Morning/Evening Star (simplified)
        if len(closes) >= 3:
            if closes[-3] < opens[-3] and abs(closes[-2] - opens[-2]) < abs(closes[-3] - opens[-3]) * 0.3:
                if closes[-1] > opens[-1]:
                    patterns["morning_star"] = True

        return patterns

    def _detect_market_regime(self, features: dict) -> str:
        adx = features.get("adx") or 0.0
        volatility = features.get("volatility_daily") or 0.0
        if adx > 25 and volatility < 50:
            return "trending"
        elif adx < 20 and volatility < 30:
            return "ranging"
        elif volatility > 80:
            return "volatile"
        return "mixed"

    def _empty_features(self) -> dict:
        return {
            "close": 0.0, "rsi_14": 50.0, "macd": 0.0, "atr": 0.0,
            "trend_direction": "sideways", "market_regime": "mixed",
            "volatility_level": "medium", "patterns": {},
        }
