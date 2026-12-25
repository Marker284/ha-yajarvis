"""Разговор и сигнал таймера."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import YaJarvisConfigEntry
from .entity import YaJarvisEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: YaJarvisConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities(Flag(entry.runtime_data, key) for key in ("talking", "timers_ringing"))


class Flag(YaJarvisEntity, BinarySensorEntity):
    @property
    def is_on(self) -> bool:
        return bool(self.status.get(self._attr_translation_key))
