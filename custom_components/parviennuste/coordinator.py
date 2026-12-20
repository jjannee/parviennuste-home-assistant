"""Päivityskoordinaattori."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import EnsembleClient, EnsembleError
from .const import DOMAIN, UPDATE_INTERVAL
from .ensemble import Ensemble

_LOGGER = logging.getLogger(__name__)

type EnsembleConfigEntry = ConfigEntry[EnsembleCoordinator]


class EnsembleCoordinator(DataUpdateCoordinator[Ensemble]):
    """Hakee parviennusteen tunnin välein."""

    config_entry: EnsembleConfigEntry

    def __init__(self, hass: HomeAssistant, entry: EnsembleConfigEntry, client: EnsembleClient) -> None:
        """Alusta."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.client = client

    async def _async_update_data(self) -> Ensemble:
        entry = self.config_entry
        try:
            data = await self.client.async_get_ensemble(entry.data[CONF_LATITUDE], entry.data[CONF_LONGITUDE])
        except EnsembleError as err:
            raise UpdateFailed(f"Parviennusteen haku epäonnistui: {err}") from err
        return Ensemble(data)
