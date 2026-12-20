"""Parviennuste-integraatio Home Assistantiin (ECMWF-parvi Open-Meteon kautta)."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import EnsembleClient
from .coordinator import EnsembleConfigEntry, EnsembleCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: EnsembleConfigEntry) -> bool:
    """Ota integraatio käyttöön."""
    coordinator = EnsembleCoordinator(hass, entry, EnsembleClient(async_get_clientsession(hass)))
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: EnsembleConfigEntry) -> bool:
    """Poista integraatio käytöstä."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
