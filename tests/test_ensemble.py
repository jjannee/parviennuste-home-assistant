"""Laskennan testit."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from custom_components.parviennuste.api import EnsembleApiError, parse_response
from custom_components.parviennuste.ensemble import Ensemble, percentile, probabilities, summarize

from .conftest import load

NOW = datetime(2026, 1, 11, 10, 20, tzinfo=UTC)


def ensemble() -> Ensemble:
    return Ensemble(parse_response(load("ensemble.json")))


def test_percentile_linear():
    values = list(range(51))
    assert percentile(values, 10) == 5
    assert percentile(values, 50) == 25
    assert percentile([1, 2, 3, 4], 50) == 2.5
    with pytest.raises(ValueError):
        percentile([], 50)


def test_summarize_requires_members():
    assert summarize([1.0] * 9 + [None]) is None
    assert summarize([1.0] * 10)["p90"] == 1.0
    assert probabilities([0.0] * 5 + [2.0] * 5) == {"prob_01": 50, "prob_1": 50}


def test_parse_response():
    data = parse_response(load("ensemble.json"))
    assert data.members == 51
    assert len(data.times) == 96
    assert data.times[0] == datetime(2026, 1, 10, tzinfo=UTC)
    assert len(data.values["temperature_2m"][0]) == 51


def test_parse_error():
    with pytest.raises(EnsembleApiError, match="Invalid"):
        parse_response({"error": True, "reason": "Invalid model"})
    with pytest.raises(EnsembleApiError):
        parse_response({"latitude": 1})


def test_steps_aligned_to_six_hours():
    steps = ensemble().steps(NOW)
    assert steps[0] == datetime(2026, 1, 11, 6, tzinfo=UTC)
    assert steps[-1] == datetime(2026, 1, 13, 18, tzinfo=UTC)
    assert len(steps) == 11
    assert all(t.hour % 6 == 0 for t in steps)


def test_temperature():
    ens = ensemble()
    now = ens.temperature_now(NOW)
    assert now["p50"] == -4.6
    assert now["p10"] < now["p25"] < now["p50"] < now["p75"] < now["p90"]
    fc = ens.temperature_forecast(NOW)
    assert len(fc) == 11
    assert set(fc[0]) == {"datetime", "p10", "p25", "p50", "p75", "p90"}
    assert fc[0]["datetime"] == "2026-01-11T06:00:00+00:00"
    # hajonta kasvaa ennusteajan myötä
    assert fc[-1]["p90"] - fc[-1]["p10"] > fc[0]["p90"] - fc[0]["p10"]


def test_precipitation():
    ens = ensemble()
    fc = {e["datetime"]: e for e in ens.precipitation_forecast(NOW)}
    assert len(fc) == 11
    # 34/51 jäsentä sataa 11.1. klo 7-18 UTC
    noon = fc["2026-01-11T12:00:00+00:00"]
    assert noon["p50"] == 2.2
    assert noon["p10"] == 0.0
    assert noon["prob_01"] == 67
    assert noon["prob_1"] == 67
    assert fc["2026-01-12T00:00:00+00:00"]["prob_01"] == 0
    stats, probs = ens.precipitation_next(NOW)
    assert stats["p50"] == 2.2
    assert probs["prob_01"] == 67
