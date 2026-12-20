"""Asetusvirta (config flow)."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_NAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import EnsembleClient, EnsembleConnectionError, EnsembleError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

DEFAULT_NAME = "Parviennuste"


class EnsembleConfigFlow(ConfigFlow, domain=DOMAIN):
    """Parviennusteen asetusvirta."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Nimi ja sijainti (oletuksena kodin sijainti)."""
        errors: dict[str, str] = {}
        if user_input is not None:
            lat = round(float(user_input[CONF_LATITUDE]), 4)
            lon = round(float(user_input[CONF_LONGITUDE]), 4)
            await self.async_set_unique_id(f"{lat:.4f},{lon:.4f}")
            self._abort_if_unique_id_configured()
            client = EnsembleClient(async_get_clientsession(self.hass))
            try:
                await client.async_get_ensemble(lat, lon, forecast_days=1)
            except EnsembleConnectionError:
                errors["base"] = "cannot_connect"
            except EnsembleError as err:
                _LOGGER.warning("Parviennustetta ei saatu: %s", err)
                errors["base"] = "no_forecast"
            else:
                return self.async_create_entry(
                    title=(user_input.get(CONF_NAME) or "").strip() or DEFAULT_NAME,
                    data={CONF_LATITUDE: lat, CONF_LONGITUDE: lon},
                )

        schema = vol.Schema(
            {
                vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Required(CONF_LATITUDE, default=self.hass.config.latitude): vol.Coerce(float),
                vol.Required(CONF_LONGITUDE, default=self.hass.config.longitude): vol.Coerce(float),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)
