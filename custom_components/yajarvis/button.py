"""Кнопки."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import YaJarvisConfigEntry
from .entity import YaJarvisEntity

BUTTONS = {"talk": {}, "stop": {}, "dismiss_timer": {"op": "dismiss"}}


async def async_setup_entry(
    hass: HomeAssistant, entry: YaJarvisConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities(YaJarvisButton(entry.runtime_data, key) for key in BUTTONS)


class YaJarvisButton(YaJarvisEntity, ButtonEntity):
    async def async_press(self) -> None:
        key = self._attr_translation_key
        action = "timer" if key == "dismiss_timer" else key
        await self.coordinator.run(self.coordinator.client.action(action, **BUTTONS[key]))
