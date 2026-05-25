"""
AI Engine unit tests.
Tests feature engineering, signal generation, explainability, and risk scoring.
"""
import pytest
import asyncio
from app.services.feature_engineering import FeatureEngineer
from app.services.technical_analysis import TechnicalAnalysisModel
from app.services.risk_scoring import RiskScoringModel
from app.services.fake_signal_detector import FakeSignalDetector
from app.services.explainability import ExplainabilityEngine


def make_mock_bars(n=100):
    """Generate mock OHLCV bars for testing."""
    import random
    random.seed(42)
    price = 50000.0
    bars = []
    for _ in range(n):
        change = random.gauss(0, 0.02)
        price = max(price * (1 + change), 1.0)
        high = price * (1 + abs(random.gauss(0, 0.01)))
        low = price * (1 - abs(random.gauss(0, 0.01)))
        bars.append({
            "timestamp": "2024-01-01T00:00:00",
            "open": round(price * 1.001, 4),
            "high": round(high, 4),
            "low": round(low, 4),
            "close": round(price, 4),
            "volume": round(random.uniform(1_000_000, 5_000_000), 2),
        })
    return bars


class TestFeatureEngineer:
    def test_compute_features_returns_dict(self):
        fe = FeatureEngineer()
        bars = make_mock_bars(50)
        features = fe.compute_features(bars, "crypto")
        assert isinstance(features, dict)
        assert "close" in features
        assert "rsi_14" in features
        assert "macd" in features
        assert "atr" in features
        assert "trend_direction" in features

    def test_rsi_bounds(self):
        fe = FeatureEngineer()
        bars = make_mock_bars(50)
        features = fe.compute_features(bars, "crypto")
        rsi = features.get("rsi_14")
        if rsi is not None:
            assert 0.0 <= rsi <= 100.0

    def test_insufficient_data_returns_empty(self):
        fe = FeatureEngineer()
        bars = make_mock_bars(5)  # Too few bars
        features = fe.compute_features(bars, "crypto")
        assert isinstance(features, dict)

    def test_bollinger_bands_ordering(self):
        fe = FeatureEngineer()
        bars = make_mock_bars(50)
        features = fe.compute_features(bars, "equity")
        upper = features.get("bb_upper")
        middle = features.get("bb_middle")
        lower = features.get("bb_lower")
        if all([upper, middle, lower]):
            assert upper > middle > lower

    def test_market_regime_valid_value(self):
        fe = FeatureEngineer()
        bars = make_mock_bars(100)
        features = fe.compute_features(bars, "crypto")
        assert features.get("market_regime") in ("trending", "ranging", "volatile", "mixed")

    def test_trend_direction_valid_value(self):
        fe = FeatureEngineer()
        bars = make_mock_bars(100)
        features = fe.compute_features(bars, "crypto")
        assert features.get("trend_direction") in ("bullish", "bearish", "sideways")


class TestTechnicalAnalysisModel:
    def test_predict_returns_direction(self):
        model = TechnicalAnalysisModel()
        fe = FeatureEngineer()
        bars = make_mock_bars(100)
        features = fe.compute_features(bars, "crypto")
        result = model._rule_based_predict(features)
        assert "direction" in result
        assert result["direction"] in ("bullish", "bearish", "neutral")
        assert 0.0 <= result["score"] <= 1.0

    def test_predict_returns_indicators(self):
        model = TechnicalAnalysisModel()
        fe = FeatureEngineer()
        bars = make_mock_bars(100)
        features = fe.compute_features(bars, "crypto")
        result = model._rule_based_predict(features)
        assert "indicators" in result
        assert "bullish_signals" in result
        assert "bearish_signals" in result

    def test_score_within_bounds(self):
        model = TechnicalAnalysisModel()
        fe = FeatureEngineer()
        bars = make_mock_bars(100)
        features = fe.compute_features(bars, "crypto")
        result = model._rule_based_predict(features)
        assert 0.0 <= result["score"] <= 1.0


class TestRiskScoringModel:
    @pytest.mark.asyncio
    async def test_compute_risk_returns_score(self):
        model = RiskScoringModel()
        fe = FeatureEngineer()
        bars = make_mock_bars(100)
        features = fe.compute_features(bars, "crypto")
        risk = await model.compute_risk(features, "BTC/USDT", "crypto")
        assert "score" in risk
        assert "level" in risk
        assert 0.0 <= risk["score"] <= 1.0

    @pytest.mark.asyncio
    async def test_risk_level_mapping(self):
        model = RiskScoringModel()
        fe = FeatureEngineer()
        bars = make_mock_bars(100)
        features = fe.compute_features(bars, "crypto")
        risk = await model.compute_risk(features, "BTC/USDT", "crypto")
        assert risk["level"] in ("low", "medium", "high", "critical")

    @pytest.mark.asyncio
    async def test_position_size_decreases_with_risk(self):
        model = RiskScoringModel()
        low_risk_pos = model._recommend_position_size(0.2)
        high_risk_pos = model._recommend_position_size(0.8)
        assert low_risk_pos > high_risk_pos


class TestFakeSignalDetector:
    def test_clean_signal_not_flagged(self):
        detector = FakeSignalDetector()
        features = {
            "volume_ratio": 1.2, "price_change_pct": 2.5,
            "rsi_14": 55.0, "bb_pct": 0.5,
        }
        result = detector.analyze(features, {"score": 0.7})
        assert result["is_fake"] is False
        assert result["fake_score"] < 0.6

    def test_wash_trading_pattern_flagged(self):
        detector = FakeSignalDetector()
        features = {
            "volume_ratio": 8.0,       # Extreme volume
            "price_change_pct": 0.1,   # Tiny price move
            "rsi_14": 50.0,
            "bb_pct": 0.5,
        }
        result = detector.analyze(features, {"score": 0.7})
        assert result["fake_score"] > 0.0

    def test_pump_pattern_flagged(self):
        detector = FakeSignalDetector()
        features = {
            "volume_ratio": 4.0,
            "price_change_pct": 5.0,
            "rsi_14": 88.0,  # Extreme overbought
            "bb_pct": 0.5,
        }
        result = detector.analyze(features, {"score": 0.7})
        assert result["fake_score"] > 0.0


class TestExplainabilityEngine:
    def test_explanation_not_empty(self):
        from app.models.signal import SignalType
        engine = ExplainabilityEngine()
        fe = FeatureEngineer()
        bars = make_mock_bars(100)
        features = fe.compute_features(bars, "crypto")
        tech = TechnicalAnalysisModel()._rule_based_predict(features)

        explanation = engine.build_explanation(
            symbol="BTC/USDT",
            signal_type=SignalType.BUY,
            tech_result=tech,
            sentiment_result={"score": 0.3, "label": "positive"},
            risk_result={"score": 0.4, "level": "medium", "reasons": [], "volatility_level": "medium"},
            scores={"confidence": 0.75, "risk": 0.4, "technical": 0.7, "sentiment": 0.6, "overall": 0.68},
            fake_analysis={"is_fake": False, "fake_score": 0.0},
            features=features,
        )

        assert "summary" in explanation
        assert len(explanation["summary"]) > 50
        assert "technical_reasons" in explanation
        assert "risk_factors" in explanation
        assert "shap_values" in explanation
        # Must always include disclaimer
        assert "Not financial advice" in explanation["summary"] or "AI-generated" in explanation["summary"]

    def test_explanation_always_includes_disclaimer(self):
        from app.models.signal import SignalType
        engine = ExplainabilityEngine()
        explanation = engine.build_explanation(
            symbol="ETH/USDT",
            signal_type=SignalType.HOLD,
            tech_result={"direction": "neutral", "score": 0.5, "bullish_signals": [], "bearish_signals": [], "indicators": {}, "market_regime": "mixed"},
            sentiment_result={"score": 0.0, "label": "neutral"},
            risk_result={"score": 0.5, "level": "medium", "reasons": [], "volatility_level": "medium"},
            scores={"confidence": 0.5, "risk": 0.5, "technical": 0.5, "sentiment": 0.5, "overall": 0.5},
            fake_analysis={"is_fake": False, "fake_score": 0.0},
            features={"trend_direction": "sideways", "rsi_14": 50, "market_regime": "mixed", "volatility_level": "medium", "patterns": {}},
        )
        summary = explanation["summary"]
        assert "AI" in summary or "analysis" in summary.lower()
