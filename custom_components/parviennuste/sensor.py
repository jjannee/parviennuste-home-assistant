"""Parviennusteen sensorit."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfPrecipitationDepth, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import ATTRIBUTION, DOMAIN, MANUFACTURER, MODEL_NAME
from .coordinator import EnsembleConfigEntry, EnsembleCoordinator
from .ensemble import Ensemble


@dataclass(frozen=True, kw_only=True)
class EnsembleSensorDescription(SensorEntityDescription):
    """Sensorin kuvaus."""

    now_fn: Callable[[Ensemble, Any], dict[str, Any] | None]
    forecast_fn: Callable[[Ensemble, Any], list[dict]]


def _temperature_now(ens: Ensemble, now) -> dict[str, Any] | None:
    return ens.temperature_now(now)


def _precipitation_now(ens: Ensemble, now) -> dict[str, Any] | None:
    res = ens.precipitation_next(now)
    return None if res is None else {**res[0], **res[1]}


SENSORS: tuple[EnsembleSensorDescription, ...] = (
    EnsembleSensorDescription(
        key="temperature",
        translation_key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        now_fn=_temperature_now,
        forecast_fn=lambda ens, now: ens.temperature_forecast(now),
    ),
    EnsembleSensorDescription(
        key="precipitation",
        translation_key="precipitation",
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        now_fn=_precipitation_now,
        forecast_fn=lambda ens, now: ens.precipitation_forecast(now),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EnsembleConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Lisää sensorit."""
    async_add_entities(EnsembleSensor(entry.runtime_data, entry, d) for d in SENSORS)


class EnsembleSensor(CoordinatorEntity[EnsembleCoordinator], SensorEntity):
    """Parviennusteen sensori: tila on mediaani, attribuuteissa ennuste."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION
    # Ennusteattribuutti on iso eikä sitä tarvita historiassa
    _unrecorded_attributes = frozenset({"forecast"})
    entity_description: EnsembleSensorDescription

    def __init__(
        self,
        coordinator: EnsembleCoordinator,
        entry: EnsembleConfigEntry,
        description: EnsembleSensorDescription,
    ) -> None:
        """Alusta."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self.entity_id = f"sensor.ens_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer=MANUFACTURER,
            model=MODEL_NAME,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://open-meteo.com/en/docs/ensemble-api",
        )

    def _now(self) -> dict[str, Any] | None:
        return self.entity_description.now_fn(self.coordinator.data, dt_util.utcnow())

    @property
    def native_value(self) -> float | None:
        """Mediaani."""
        now = self._now()
        return None if now is None else now["p50"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Nykyhetken persentiilit ja ennuste."""
        ens = self.coordinator.data
        attrs: dict[str, Any] = {}
        now = self._now()
        if now:
            attrs.update({k: v for k, v in now.items() if k != "p50"})
        attrs["members"] = ens.members
        attrs["forecast"] = self.entity_description.forecast_fn(ens, dt_util.utcnow())
        return attrs
