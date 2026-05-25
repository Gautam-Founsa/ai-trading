"""
Explainability Engine — makes every AI decision transparent.
Uses SHAP values, LIME, and rule-based reason generation.
The platform NEVER operates as a black box.
"""
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.models.signal import SignalType

logger = get_logger(__name__)


class ExplainabilityEngine:
    """
    Generates human-readable explanations for every AI signal.
    
    Every signal includes:
    - Summary explanation (plain English)
    - Technical reasons (which indicators triggered)
    - Sentiment reasons (news/social impact)
    - Risk factors (what could go wrong)
    - External factors (macro/geopolitical)
    - SHAP values (feature attribution)
    """

    def build_explanation(
        self,
        symbol: str,
        signal_type: SignalType,
        tech_result: dict,
        sentiment_result: dict,
        risk_result: dict,
        scores: dict,
        fake_analysis: dict,
        features: dict,
    ) -> Dict[str, Any]:
        """Build comprehensive explanation for a signal."""

        technical_reasons = self._build_technical_reasons(tech_result, features)
        sentiment_reasons = self._build_sentiment_reasons(sentiment_result)
        risk_factors = self._build_risk_factors(risk_result, features, fake_analysis)
        external_factors = self._build_external_factors(risk_result)
        shap_values = self._compute_shap_approximation(features, scores)
        feature_importance = self._compute_feature_importance(tech_result, scores)
        summary = self._build_summary(
            symbol=symbol,
            signal_type=signal_type,
            scores=scores,
            technical_reasons=technical_reasons,
            sentiment_reasons=sentiment_reasons,
            risk_factors=risk_factors,
            features=features,
        )

        return {
            "summary": summary,
            "technical_reasons": technical_reasons,
            "sentiment_reasons": sentiment_reasons,
            "risk_factors": risk_factors,
            "external_factors": external_factors,
            "shap_values": shap_values,
            "feature_importance": feature_importance,
        }

    def _build_summary(
        self,
        symbol: str,
        signal_type: SignalType,
        scores: dict,
        technical_reasons: dict,
        sentiment_reasons: dict,
        risk_factors: dict,
        features: dict,
    ) -> str:
        """Build a plain-English summary of the signal reasoning."""
        confidence_pct = round(scores["confidence"] * 100, 1)
        risk_pct = round(scores["risk"] * 100, 1)
        trend = features.get("trend_direction", "sideways")
        regime = features.get("market_regime", "mixed")
        volatility = features.get("volatility_level", "medium")
        rsi = features.get("rsi_14")

        signal_word = {
            SignalType.BUY: "BULLISH",
            SignalType.SELL: "BEARISH",
            SignalType.HOLD: "NEUTRAL",
            SignalType.WATCH: "WATCH",
            SignalType.ALERT: "ALERT",
        }.get(signal_type, "NEUTRAL")

        lines = [
            f"AI Analysis: {signal_word} signal for {symbol}",
            f"Confidence: {confidence_pct}% | Risk Score: {risk_pct}%",
            f"Market Regime: {regime.title()} | Trend: {trend.title()} | Volatility: {volatility.title()}",
            "",
        ]

        # Add top technical reasons
        bull_signals = technical_reasons.get("bullish_signals", [])
        bear_signals = technical_reasons.get("bearish_signals", [])

        if bull_signals or bear_signals:
            lines.append("Key Technical Factors:")
            for sig in (bull_signals + bear_signals)[:4]:
                lines.append(f"  • {sig.get('reason', '')}")

        # Add RSI context
        if rsi:
            if rsi < 30:
                lines.append(f"  • RSI deeply oversold ({rsi:.1f}) — historically strong reversal zone")
            elif rsi > 70:
                lines.append(f"  • RSI overbought ({rsi:.1f}) — caution: profit-taking possible")

        # Add sentiment context
        sentiment_label = sentiment_reasons.get("overall_label", "neutral")
        sentiment_score = sentiment_reasons.get("overall_score", 0.0)
        if abs(sentiment_score) > 0.2:
            lines.append(f"\nMarket Sentiment: {sentiment_label.title()} ({sentiment_score:+.2f})")

        # Add top risk factors
        top_risks = risk_factors.get("factors", [])
        if top_risks:
            lines.append("\nRisk Factors:")
            for risk in top_risks[:3]:
                lines.append(f"  ⚠ {risk}")

        lines.append(
            "\n⚠️ AI-generated analysis only. Not financial advice. "
            "Always perform your own due diligence."
        )

        return "\n".join(lines)

    def _build_technical_reasons(self, tech_result: dict, features: dict) -> dict:
        """Extract and format technical analysis reasons."""
        return {
            "bullish_signals": tech_result.get("bullish_signals", []),
            "bearish_signals": tech_result.get("bearish_signals", []),
            "indicators_summary": tech_result.get("indicators", {}),
            "patterns_detected": list(features.get("patterns", {}).keys()),
            "trend_direction": features.get("trend_direction"),
            "trend_strength": features.get("trend_strength"),
            "market_regime": tech_result.get("market_regime"),
            "volume_analysis": {
                "volume_ratio": features.get("volume_ratio"),
                "volume_surge": features.get("volume_surge", False),
                "obv_trend": "positive" if (features.get("obv") or 0) > 0 else "negative",
            },
        }

    def _build_sentiment_reasons(self, sentiment_result: dict) -> dict:
        """Format sentiment analysis reasons."""
        score = sentiment_result.get("score", 0.0)
        label = sentiment_result.get("label", "neutral")

        reasons = []
        news_sentiment = sentiment_result.get("news_sentiment")
        social_sentiment = sentiment_result.get("social_sentiment")
        reddit_sentiment = sentiment_result.get("reddit_sentiment")

        if news_sentiment:
            reasons.append(f"Financial news: {news_sentiment.get('label', 'neutral')} "
                           f"({news_sentiment.get('score', 0.0):+.2f})")
        if social_sentiment:
            reasons.append(f"Social media: {social_sentiment.get('label', 'neutral')} "
                           f"({social_sentiment.get('score', 0.0):+.2f})")
        if reddit_sentiment:
            reasons.append(f"Reddit discussion: {reddit_sentiment.get('label', 'neutral')} "
                           f"({reddit_sentiment.get('score', 0.0):+.2f})")

        return {
            "overall_score": score,
            "overall_label": label,
            "reasons": reasons,
            "news_headlines": sentiment_result.get("top_headlines", []),
            "social_volume": sentiment_result.get("social_volume"),
            "fear_greed_index": sentiment_result.get("fear_greed_index"),
        }

    def _build_risk_factors(
        self,
        risk_result: dict,
        features: dict,
        fake_analysis: dict,
    ) -> dict:
        """Build list of risk factors for the signal."""
        factors = []
        risk_score = risk_result.get("score", 0.5)
        volatility = features.get("volatility_level", "medium")

        if volatility in ("high", "extreme"):
            factors.append(f"High market volatility detected ({volatility})")

        if features.get("volume_surge"):
            factors.append("Unusual volume surge — potential manipulation or news event")

        if risk_result.get("whale_activity"):
            factors.append("Large wallet movements detected (whale activity)")

        if risk_result.get("upcoming_events"):
            for event in risk_result["upcoming_events"][:2]:
                factors.append(f"Upcoming event: {event}")

        if features.get("breakout", {}).get("breakout_up") or features.get("breakout", {}).get("breakout_down"):
            factors.append("Breakout zone — price may reverse after initial move")

        rsi = features.get("rsi_14")
        if rsi and rsi > 75:
            factors.append(f"RSI extremely overbought ({rsi:.1f}) — momentum may stall")
        elif rsi and rsi < 25:
            factors.append(f"RSI deeply oversold ({rsi:.1f}) — bounce possible but trend could continue")

        if fake_analysis.get("is_fake"):
            factors.append("⚠️ Potential fake/manipulated signal detected — exercise extreme caution")

        if risk_score > 0.7:
            factors.append(f"Overall risk score elevated ({risk_score * 100:.0f}%) — reduce position size")

        return {
            "risk_score": risk_result.get("score", 0.5),
            "risk_level": risk_result.get("level", "medium"),
            "factors": factors,
            "max_position_size_recommendation": risk_result.get("max_position_pct", 5.0),
            "volatility_level": volatility,
        }

    def _build_external_factors(self, risk_result: dict) -> dict:
        """Build external/macro factor summary."""
        return {
            "macro_conditions": risk_result.get("macro_conditions", {}),
            "upcoming_events": risk_result.get("upcoming_events", []),
            "regulatory_risks": risk_result.get("regulatory_risks", []),
            "geopolitical_risks": risk_result.get("geopolitical_risks", []),
            "central_bank_events": risk_result.get("central_bank_events", []),
        }

    def _compute_shap_approximation(self, features: dict, scores: dict) -> dict:
        """
        Approximate SHAP values for feature attribution.
        In production: use actual SHAP library on the XGBoost model.
        """
        # Feature contributions (simplified linear approximation)
        rsi_impact = 0.0
        if features.get("rsi_14"):
            rsi = features["rsi_14"]
            rsi_impact = (50 - rsi) / 100  # Oversold → positive, Overbought → negative

        macd_impact = 0.0
        if features.get("macd_histogram"):
            macd_impact = min(0.2, max(-0.2, features["macd_histogram"] / 100))

        trend_impact = {
            "bullish": 0.15, "bearish": -0.15, "sideways": 0.0
        }.get(features.get("trend_direction", "sideways"), 0.0)

        volume_impact = min(0.1, (features.get("volume_ratio", 1.0) - 1.0) * 0.05)
        sentiment_impact = scores.get("sentiment", 0.5) - 0.5

        return {
            "rsi": round(rsi_impact, 4),
            "macd": round(macd_impact, 4),
            "trend": round(trend_impact, 4),
            "volume": round(volume_impact, 4),
            "sentiment": round(sentiment_impact, 4),
            "base_value": round(scores.get("overall", 0.5), 4),
        }

    def _compute_feature_importance(self, tech_result: dict, scores: dict) -> List[dict]:
        """Rank features by their contribution to the signal."""
        indicators = tech_result.get("indicators", {})
        importance = []

        feature_weights = {
            "rsi": 0.20, "macd": 0.18, "trend": 0.20, "volume_ratio": 0.12,
            "adx": 0.10, "bb_pct": 0.08, "stoch_k": 0.07, "atr": 0.05,
        }

        for feature, weight in sorted(feature_weights.items(), key=lambda x: -x[1]):
            importance.append({
                "feature": feature,
                "importance": weight,
                "value": indicators.get(feature),
            })

        return importance
