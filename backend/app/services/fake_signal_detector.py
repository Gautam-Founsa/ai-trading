"""
Fake Signal Detector — identifies potentially manipulated, pump-and-dump,
or low-quality signals using pattern recognition and anomaly detection.
"""
from typing import Any, Dict

from app.core.logging import get_logger

logger = get_logger(__name__)


class FakeSignalDetector:
    """
    Detects signals that may be:
    - Pump-and-dump patterns
    - Wash trading (volume manipulation)
    - Momentum traps
    - Low-quality breakouts
    - Coordinated social media manipulation
    """

    def analyze(
        self,
        features: Dict[str, Any],
        tech_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Analyze for fake/manipulated signal patterns."""
        fake_indicators = []
        fake_score = 0.0

        # ── Volume-Price Divergence ───────────────────────
        volume_ratio = features.get("volume_ratio", 1.0)
        price_change_pct = abs(features.get("price_change_pct", 0.0))

        # Extreme volume but tiny price move = possible wash trading
        if volume_ratio > 5.0 and price_change_pct < 0.5:
            fake_indicators.append("Extreme volume with minimal price movement — possible wash trading")
            fake_score += 0.35

        # Large price move with very low volume = low conviction
        if price_change_pct > 5.0 and volume_ratio < 0.3:
            fake_indicators.append("Large price move on very low volume — low conviction breakout")
            fake_score += 0.25

        # ── Pump Pattern Detection ────────────────────────
        rsi = features.get("rsi_14", 50)
        if rsi and rsi > 85 and volume_ratio > 3.0:
            fake_indicators.append(f"RSI {rsi:.1f} + volume surge — potential pump pattern")
            fake_score += 0.30

        # ── Illiquid Market ───────────────────────────────
        if volume_ratio < 0.1:
            fake_indicators.append("Extremely low liquidity — unreliable price action")
            fake_score += 0.20

        # ── Bollinger Band Breakout Quality ───────────────
        bb_pct = features.get("bb_pct", 0.5)
        if bb_pct and (bb_pct > 1.1 or bb_pct < -0.1):
            fake_indicators.append("Price far outside Bollinger Bands — possible overextension or manipulation")
            fake_score += 0.15

        # ── Rapid Consecutive Signals ─────────────────────
        # In production: check signal history for the symbol
        # If multiple conflicting signals in short period → suspicious
        pass

        # ── Social Sentiment Anomaly ──────────────────────
        # If social sentiment exploded >10x in 1 hour → coordinated
        # In production: check sentiment velocity
        pass

        # Normalize score
        fake_score = min(1.0, fake_score)
        is_fake = fake_score > 0.6

        if is_fake:
            logger.warning(
                "Potential fake signal detected",
                fake_score=fake_score,
                indicators=fake_indicators,
            )

        return {
            "is_fake": is_fake,
            "fake_score": round(fake_score, 4),
            "fake_indicators": fake_indicators,
            "confidence_penalty": fake_score * 0.3,
        }
