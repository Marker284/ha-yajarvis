"""Объявления голосом Джарвиса."""
from __future__ import annotations

from homeassistant.components.notify import NotifyEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import YaJarvisConfigEntry
from .entity import YaJarvisEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: YaJarvisConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([YaJarvisNotify(entry.runtime_data, "announce")])


class YaJarvisNotify(YaJarvisEntity, NotifyEntity):
    async def async_send_message(self, message: str, title: str | None = None) -> None:
        text = f"{title}. {message}" if title else message
        await self.coordinator.run(self.coordinator.client.announce(text))
