"""Поля «Сказать» и «Команда» для карточек."""
from __future__ import annotations

from homeassistant.components.text import TextEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import YaJarvisConfigEntry
from .entity import YaJarvisEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: YaJarvisConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([Say(entry.runtime_data, "say"), Command(entry.runtime_data, "command")])


class _Field(YaJarvisEntity, TextEntity):
    """После отправки поле снова пустое."""

    _attr_native_value = ""
    _attr_native_max = 255


class Say(_Field):
    async def async_set_value(self, value: str) -> None:
        if value.strip():
            await self.coordinator.run(self.coordinator.client.announce(value))
        self.async_write_ha_state()


class Command(_Field):
    async def async_set_value(self, value: str) -> None:
        if value.strip():
            await self.coordinator.run(self.coordinator.client.ask(value, speak=True))
        self.async_write_ha_state()
