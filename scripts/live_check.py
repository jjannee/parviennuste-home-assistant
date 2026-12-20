"""Tarkistaa oikean Open-Meteo-rajapinnan (Helsinki).

Ajetaan GitHub Actionsissa viikoittain: varmistaa, että vastauksen rakenne,
jäsenmäärä ja ennusteen pituus ovat ennallaan.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import aiohttp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from homeassistant.util import dt as dt_util  # noqa: E402

from custom_components.parviennuste.api import EnsembleClient  # noqa: E402
from custom_components.parviennuste.ensemble import Ensemble  # noqa: E402

HELSINKI = (60.1699, 24.9384)


async def main() -> int:
    async with aiohttp.ClientSession(headers={"User-Agent": "parviennuste-live-check"}) as session:
        data = await EnsembleClient(session).async_get_ensemble(*HELSINKI)
    ens = Ensemble(data)
    now = dt_util.utcnow()
    temp = ens.temperature_forecast(now)
    rain = ens.precipitation_forecast(now)
    days = (data.times[-1] - now).total_seconds() / 86400
    print(f"Jäseniä {data.members}, tunteja {len(data.times)}, ennustetta {days:.1f} vrk")
    print(f"Lämpötila-askelia {len(temp)}, sadeaskelia {len(rain)}")
    print("Ensimmäinen:", temp[0], rain[0], sep="\n  ")
    print("Viimeinen:", temp[-1], rain[-1], sep="\n  ")
    errors = []
    if data.members < 51:
        errors.append(f"jäseniä vain {data.members}")
    if days < 13.5:
        errors.append(f"ennuste vain {days:.1f} vrk")
    if len(temp) < 14 * 4 or len(rain) < 14 * 4:
        errors.append("liian vähän askelia")
    if any(not (e["p10"] <= e["p50"] <= e["p90"]) for e in temp):
        errors.append("persentiilit väärässä järjestyksessä")
    for e in errors:
        print("VIRHE:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
