"""Микрофон и слово активации."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import YaJarvisConfigEntry
from .entity import YaJarvisEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: YaJarvisConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([Microphone(entry.runtime_data, "microphone"), Wake(entry.runtime_data, "wake")])


class _Switch(YaJarvisEntity, SwitchEntity):
    async def _set(self, on: bool) -> None:
        raise NotImplementedError

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)


class Microphone(_Switch):
    @property
    def is_on(self) -> bool:
        return not self.status.get("muted")

    async def _set(self, on: bool) -> None:
        await self.coordinator.run(self.coordinator.client.action("mute", muted=not on))


class Wake(_Switch):
    @property
    def is_on(self) -> bool:
        return bool(self.status.get("wake_enabled"))

    async def _set(self, on: bool) -> None:
        await self.coordinator.run(self.coordinator.client.action("wake", enabled=on))
