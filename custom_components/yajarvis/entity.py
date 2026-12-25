"""Общая часть сущностей."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import YaJarvisCoordinator


class YaJarvisEntity(CoordinatorEntity[YaJarvisCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: YaJarvisCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        status = coordinator.data.status
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Yandex",
            model=status.get("model"),
            sw_version=f"YaJarvis {status.get('version')}",
            configuration_url=coordinator.client.url,
        )

    @property
    def status(self) -> dict:
        return self.coordinator.data.status
