"""Громкость голоса Джарвиса."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import YaJarvisConfigEntry
from .entity import YaJarvisEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: YaJarvisConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([VoiceVolume(entry.runtime_data, "voice_volume")])


class VoiceVolume(YaJarvisEntity, NumberEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min_value = 10
    _attr_native_max_value = 100
    _attr_native_step = 5
    _attr_native_unit_of_measurement = PERCENTAGE

    @property
    def native_value(self) -> float | None:
        return self.status.get("voice_volume_set")

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.run(self.coordinator.client.action("voice_volume", level=int(value)))
