"""Weekly AI feedback: deterministic readiness score and data-driven fallback text."""

import json
from types import SimpleNamespace

import pytest

from src.analytics import ai_coach
from src.analytics.ai_coach import calculate_readiness_score, generate_weekly_coaching_insights
from src.config import READINESS_BASE_SCORE

# A completed week well in the past, so it is never "in progress".
WEEK = {
    "run_dist": 30.0,
    "bike_dist": 80.0,
    "swim_dist": 2000,
    "total_time_seconds": 6 * 3600,
    "activities_count": 6,
    "relative_effort": 300,
    "elevation_m": 400,
    "week_monday": "2020-01-06",
    "week_sunday": "2020-01-12",
}


@pytest.fixture
def no_llm(monkeypatch):
    monkeypatch.setattr(ai_coach, "_get_gemini_client", lambda: None)


class _FakeClient:
    def __init__(self, payload):
        self.models = SimpleNamespace(generate_content=lambda **_k: SimpleNamespace(text=json.dumps(payload)))


def test_llm_cannot_override_readiness_score(monkeypatch):
    fake = _FakeClient({"feedback": "f", "readiness_evaluation": "r", "recommendations": [], "readiness_score": 12})
    monkeypatch.setattr(ai_coach, "_get_gemini_client", lambda: fake)
    garmin = {"avg_sleep_h": 8.0, "avg_hrv": 75.0}
    out = generate_weekly_coaching_insights(WEEK, garmin)
    assert out["readiness_score"] == calculate_readiness_score(8.0, 75.0)
    assert out["source"] != "smart-heuristics"


def test_fallback_flags_fatigue(no_llm):
    out = generate_weekly_coaching_insights(WEEK, {"avg_sleep_h": 5.5, "avg_hrv": 40.0})
    assert "short" in out["feedback"] and "low" in out["feedback"]
    assert "below target" in out["readiness_evaluation"]
    assert "adapting well" not in out["readiness_evaluation"]
    assert any("Sleep" in r for r in out["recommendations"])
    assert len(out["recommendations"]) == 3


def test_fallback_recovered_week(no_llm):
    out = generate_weekly_coaching_insights(WEEK, {"avg_sleep_h": 8.0, "avg_hrv": 75.0})
    assert "good recovery" in out["feedback"]
    assert "no sign of excess fatigue" in out["readiness_evaluation"]
    assert not out["feedback"].startswith("Solid")


def test_fallback_without_biometrics_makes_no_recovery_claim(no_llm):
    out = generate_weekly_coaching_insights(WEEK, None)
    assert "Recovery" not in out["feedback"]
    assert "No sleep or HRV data" in out["readiness_evaluation"]
    assert out["readiness_score"] == READINESS_BASE_SCORE


def test_fallback_empty_week(no_llm):
    out = generate_weekly_coaching_insights({**WEEK, "activities_count": 0, "total_time_seconds": 0}, None)
    assert out["feedback"] == "No sessions were logged this week."
