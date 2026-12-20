"""Open-Meteo Ensemble API -asiakas."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import aiohttp

from .const import API_URL, FORECAST_DAYS, MODEL, PAST_DAYS, REQUEST_TIMEOUT, VARIABLES


class EnsembleError(Exception):
    """Yleinen virhe."""


class EnsembleConnectionError(EnsembleError):
    """Yhteysvirhe."""


class EnsembleApiError(EnsembleError):
    """Rajapinta palautti virheen tai odottamatonta dataa."""


@dataclass(slots=True)
class EnsembleData:
    """Parviennuste tunneittain.

    ``values[muuttuja][tunti]`` on lista jäsenten arvoja (None = puuttuu).
    """

    times: list[datetime]
    values: dict[str, list[list[float | None]]]
    members: int
    latitude: float
    longitude: float
    elevation: float | None


def parse_response(data: dict[str, Any]) -> EnsembleData:
    """Jäsennä rajapinnan JSON."""
    if data.get("error"):
        raise EnsembleApiError(data.get("reason") or "Tuntematon virhe")
    hourly = data.get("hourly")
    if not isinstance(hourly, dict) or "time" not in hourly:
        raise EnsembleApiError("Vastauksesta puuttuu hourly-data")

    times = [datetime.fromisoformat(t).replace(tzinfo=UTC) for t in hourly["time"]]
    values: dict[str, list[list[float | None]]] = {}
    members = 0
    for var in VARIABLES:
        keys = sorted(k for k in hourly if k == var or k.startswith(f"{var}_member"))
        if not keys:
            raise EnsembleApiError(f"Vastauksesta puuttuu {var}")
        members = max(members, len(keys))
        columns = [hourly[k] for k in keys]
        values[var] = [[col[i] for col in columns] for i in range(len(times))]

    return EnsembleData(
        times=times,
        values=values,
        members=members,
        latitude=data.get("latitude"),
        longitude=data.get("longitude"),
        elevation=data.get("elevation"),
    )


class EnsembleClient:
    """Hakee parviennusteen Open-Meteosta."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        """Alusta."""
        self._session = session

    async def _get(self, **params: Any) -> dict[str, Any]:
        """HTTP GET, palauttaa JSONin."""
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                async with self._session.get(API_URL, params=params) as resp:
                    try:
                        data = await resp.json(content_type=None)
                    except ValueError as err:
                        raise EnsembleApiError(f"HTTP {resp.status}: ei JSONia") from err
                    if resp.status >= 400 and not (isinstance(data, dict) and data.get("error")):
                        raise EnsembleApiError(f"HTTP {resp.status}")
                    return data
        except (aiohttp.ClientError, TimeoutError) as err:
            raise EnsembleConnectionError(str(err)) from err

    async def async_get_ensemble(
        self, latitude: float, longitude: float, forecast_days: int = FORECAST_DAYS
    ) -> EnsembleData:
        """Hae lämpötilan ja sademäärän jäsenet."""
        data = await self._get(
            latitude=f"{latitude:.4f}",
            longitude=f"{longitude:.4f}",
            hourly=",".join(VARIABLES),
            models=MODEL,
            forecast_days=forecast_days,
            past_days=PAST_DAYS,
            timezone="GMT",
        )
        return parse_response(data)
