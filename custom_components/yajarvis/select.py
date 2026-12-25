"""Выбор ассистента."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import YaJarvisConfigEntry
from .entity import YaJarvisEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: YaJarvisConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([Profile(entry.runtime_data, "profile")])


class Profile(YaJarvisEntity, SelectEntity):
    @property
    def _ids(self) -> dict[str, str]:
        """Имена могут совпадать, тогда к повтору добавляем id."""
        out: dict[str, str] = {}
        for p in self.status.get("profiles") or []:
            name = p.get("name") or p["id"]
            out[f"{name} ({p['id']})" if name in out else name] = p["id"]
        return out

    @property
    def options(self) -> list[str]:
        return list(self._ids)

    @property
    def current_option(self) -> str | None:
        active = self.status.get("active_profile")
        return next((n for n, i in self._ids.items() if i == active), None)

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.run(self.coordinator.client.action("profile", profile=self._ids[option]))
