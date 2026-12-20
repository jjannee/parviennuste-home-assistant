"""Testien yhteiset fixturet."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str) -> dict:
    """Lue JSON-fixture."""
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Salli custom-integraatiot."""
    return


@pytest.fixture
def mock_api():
    """Korvaa HTTP-kutsut fixturella. Palauttaa listan kutsujen parametreista."""
    calls: list[dict] = []

    async def fake_get(self, **params):
        calls.append(params)
        return load("ensemble.json")

    with patch("custom_components.parviennuste.api.EnsembleClient._get", new=fake_get):
        yield calls
