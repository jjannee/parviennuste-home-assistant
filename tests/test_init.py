"""Integraation testit."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.parviennuste.api import EnsembleConnectionError
from custom_components.parviennuste.const import DOMAIN
from custom_components.parviennuste.diagnostics import async_get_config_entry_diagnostics

HELSINKI = {CONF_LATITUDE: 60.1699, CONF_LONGITUDE: 24.9384}


async def setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="Parviennuste", data=HELSINKI, unique_id="60.1699,24.9384")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_setup_and_states(hass: HomeAssistant, mock_api, freezer):
    freezer.move_to("2026-01-11T10:20:00+00:00")
    await setup(hass)
    assert mock_api[0]["models"] == "ecmwf_ifs025"
    assert mock_api[0]["latitude"] == "60.1699"

    temp = hass.states.get("sensor.ens_temperature")
    assert temp.state == "-4.6"
    assert temp.attributes["members"] == 51
    assert len(temp.attributes["forecast"]) == 11
    assert temp.attributes["p10"] < temp.attributes["p90"]

    rain = hass.states.get("sensor.ens_precipitation")
    assert rain.state == "2.2"
    assert rain.attributes["prob_01"] == 67
    assert rain.attributes["forecast"][1]["p50"] == 2.2


async def test_unload(hass: HomeAssistant, mock_api, freezer):
    freezer.move_to("2026-01-11T10:20:00+00:00")
    entry = await setup(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_diagnostics_redacted(hass: HomeAssistant, mock_api, freezer):
    freezer.move_to("2026-01-11T10:20:00+00:00")
    entry = await setup(hass)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["entry"][CONF_LATITUDE] == "**REDACTED**"
    assert diag["members"] == 51
    assert diag["temperature_steps"] == 11


async def test_config_flow(hass: HomeAssistant, mock_api):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_NAME: "", **HELSINKI}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Parviennuste"
    assert result["data"] == HELSINKI

    again = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    again = await hass.config_entries.flow.async_configure(again["flow_id"], {CONF_NAME: "X", **HELSINKI})
    assert again["type"] is FlowResultType.ABORT


async def test_config_flow_cannot_connect(hass: HomeAssistant):
    from unittest.mock import patch

    with patch(
        "custom_components.parviennuste.api.EnsembleClient._get",
        side_effect=EnsembleConnectionError("x"),
    ):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_NAME: "", **HELSINKI})
    assert result["errors"] == {"base": "cannot_connect"}
