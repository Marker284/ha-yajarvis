"""Датчики."""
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
from homeassistant.const import (
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfInformation,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import YaJarvisConfigEntry, YaJarvisCoordinator
from .entity import YaJarvisEntity

PHASES = ["idle", "listening", "thinking", "speaking", "alarm", "error", "bluetooth"]


@dataclass(frozen=True, kw_only=True)
class Description(SensorEntityDescription):
    value: Callable[[dict[str, Any]], Any]


def _sys(key: str) -> Callable[[dict[str, Any]], Any]:
    return lambda s: (s.get("sys") or {}).get(key)


DIAG = {"entity_category": EntityCategory.DIAGNOSTIC, "state_class": SensorStateClass.MEASUREMENT}
SENSORS = (
    Description(
        key="phase",
        device_class=SensorDeviceClass.ENUM,
        options=PHASES,
        value=lambda s: p if (p := s.get("phase") or "idle") in PHASES else None,
    ),
    Description(key="timers", value=lambda s: s.get("timers_count")),
    # Слова из комнаты по умолчанию в историю HA не пишем.
    Description(
        key="last_question",
        entity_registry_enabled_default=False,
        value=lambda s: (s.get("last_user_text") or "")[:255] or None,
    ),
    Description(
        key="last_answer",
        entity_registry_enabled_default=False,
        value=lambda s: (s.get("last_jarvis_answer") or "")[:255] or None,
    ),
    Description(
        key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value=_sys("temp_c"),
        **DIAG,
    ),
    Description(
        key="wifi",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        value=_sys("wifi_dbm"),
        **DIAG,
    ),
    Description(
        key="memory_free",
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.MEGABYTES,
        value=_sys("mem_avail_mb"),
        **DIAG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: YaJarvisConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities(Sensor(entry.runtime_data, d) for d in SENSORS)


class Sensor(YaJarvisEntity, SensorEntity):
    entity_description: Description

    def __init__(self, coordinator: YaJarvisCoordinator, description: Description) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value(self.status)
