"""Diagnostiikka."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .coordinator import EnsembleConfigEntry

TO_REDACT = {CONF_LATITUDE, CONF_LONGITUDE, "latitude", "longitude"}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: EnsembleConfigEntry) -> dict[str, Any]:
    """Diagnostiikkatiedot."""
    ens = entry.runtime_data.data
    now = dt_util.utcnow()
    temp = ens.temperature_forecast(now)
    rain = ens.precipitation_forecast(now)
    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "members": ens.members,
        "hours": len(ens.data.times),
        "first_time": ens.data.times[0].isoformat() if ens.data.times else None,
        "last_time": ens.data.times[-1].isoformat() if ens.data.times else None,
        "elevation": ens.data.elevation,
        "temperature_steps": len(temp),
        "precipitation_steps": len(rain),
        "temperature_first": temp[:2],
        "precipitation_first": rain[:2],
    }
