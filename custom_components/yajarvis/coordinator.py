"""Опрос колонки."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import YaJarvisAuthError, YaJarvisClient, YaJarvisError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
type YaJarvisConfigEntry = ConfigEntry[YaJarvisCoordinator]


@dataclass
class Snapshot:
    status: dict[str, Any]
    music: dict[str, Any]
    at: datetime


class YaJarvisCoordinator(DataUpdateCoordinator[Snapshot]):
    config_entry: YaJarvisConfigEntry

    def __init__(self, hass: HomeAssistant, entry: YaJarvisConfigEntry, client: YaJarvisClient) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=timedelta(seconds=5))
        self.client = client
        self._renewed: datetime | None = None

    async def _async_update_data(self) -> Snapshot:
        now = dt_util.utcnow()
        try:
            # Только этот запрос продлевает вход, поэтому изредка делаем и его.
            if self._renewed is None or now - self._renewed > timedelta(hours=6):
                await self.client.request("GET", "/api/state")
                self._renewed = now
            status, music = await asyncio.gather(
                self.client.request("GET", "/api/ha/status"),
                self.client.request("GET", "/api/music"),
            )
        except YaJarvisAuthError as e:
            raise ConfigEntryAuthFailed(str(e)) from e
        except YaJarvisError as e:
            raise UpdateFailed(str(e)) from e
        return Snapshot(status, music, dt_util.utcnow())

    async def run(self, call: Any) -> Any:
        """Выполнить команду, показать ошибку колонки как есть и обновить состояние."""
        try:
            return await call
        except YaJarvisAuthError as e:
            self.config_entry.async_start_reauth(self.hass)
            raise HomeAssistantError(str(e)) from e
        except YaJarvisError as e:
            raise HomeAssistantError(str(e)) from e
        finally:
            await self.async_request_refresh()
