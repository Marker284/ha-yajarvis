"""Плеер колонки."""
from __future__ import annotations

import base64
import binascii
from datetime import datetime
import hashlib
from typing import Any

from homeassistant.components.media_player import (
    ATTR_MEDIA_ENQUEUE,
    ATTR_MEDIA_EXTRA,
    MediaPlayerDeviceClass,
    MediaPlayerEnqueue,
    MediaPlayerEntity,
    MediaPlayerEntityFeature as Feature,
    MediaPlayerState,
    MediaType,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import YaJarvisConfigEntry
from .entity import YaJarvisEntity

COVERS = ("Art", "art", "cover", "Cover", "coverUrl", "cover_url", "Thumb", "thumb", "thumbnail", "artwork", "image")


async def async_setup_entry(
    hass: HomeAssistant, entry: YaJarvisConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([YaJarvisPlayer(entry.runtime_data, "player")])


class YaJarvisPlayer(YaJarvisEntity, MediaPlayerEntity):
    _attr_name = None
    _attr_device_class = MediaPlayerDeviceClass.SPEAKER
    _attr_media_content_type = MediaType.MUSIC
    _attr_volume_step = 0.1

    @property
    def music(self) -> dict[str, Any]:
        return self.coordinator.data.music

    @property
    def track(self) -> dict[str, Any]:
        t = self.music.get("track") or self.music.get("cur")
        return t if isinstance(t, dict) else {}

    @property
    def state(self) -> MediaPlayerState:
        if self.music.get("playing"):
            return MediaPlayerState.PLAYING
        if self.music.get("paused") and (self.music.get("active", True) or self.track):
            return MediaPlayerState.PAUSED
        return MediaPlayerState.IDLE

    @property
    def supported_features(self) -> Feature:
        f = (
            Feature.PLAY | Feature.PAUSE | Feature.STOP | Feature.VOLUME_SET | Feature.VOLUME_STEP
            | Feature.PREVIOUS_TRACK | Feature.PLAY_MEDIA | Feature.MEDIA_ENQUEUE
        )
        if self.music.get("can_next") is not False:
            f |= Feature.NEXT_TRACK
        # Перемотка потока AirPlay — дело отправителя.
        if self.media_duration and self.music.get("source") != "airplay":
            f |= Feature.SEEK
        if len(self.music.get("sources") or []) > 1:
            f |= Feature.SELECT_SOURCE
        return f

    @property
    def volume_level(self) -> float | None:
        v = self.status.get("volume")
        return v / 10 if isinstance(v, int) and v >= 0 else None

    @property
    def media_title(self) -> str | None:
        return self.track.get("Title") or None

    @property
    def media_artist(self) -> str | None:
        return self.track.get("Author") or None

    @property
    def media_album_name(self) -> str | None:
        return self.track.get("Album") or None

    @property
    def media_duration(self) -> int | None:
        return int(self.music.get("dur") or self.track.get("Duration") or 0) or None

    @property
    def media_position(self) -> int | None:
        return int(self.music.get("pos") or 0) if self.track else None

    @property
    def media_position_updated_at(self) -> datetime | None:
        return self.coordinator.data.at if self.track else None

    @property
    def _cover(self) -> str:
        for place in (self.track, self.music):
            for k in COVERS:
                if isinstance(v := place.get(k), str) and v:
                    return v
        return ""

    @property
    def media_image_url(self) -> str | None:
        c = self._cover
        return "https:" + c if c.startswith("//") else c if c.startswith(("http://", "https://")) else None

    @property
    def media_image_hash(self) -> str | None:
        c = self._cover
        return hashlib.sha256(c.encode()).hexdigest()[:16] if c else None

    async def async_get_media_image(self) -> tuple[bytes | None, str | None]:
        """Обложка с телефона приходит прямо в ответе панели, а не ссылкой."""
        head, _, body = self._cover.partition(",")
        if head.startswith("data:image/") and head.endswith(";base64"):
            try:
                return base64.b64decode(body), head[5:-7]
            except (binascii.Error, ValueError):
                return None, None
        return await super().async_get_media_image()

    @property
    def _names(self) -> dict[str, str]:
        return {s.get("name") or s["id"]: s["id"] for s in self.music.get("sources") or [] if s.get("id")}

    @property
    def source_list(self) -> list[str]:
        return list(self._names)

    @property
    def source(self) -> str | None:
        return self.music.get("source_name") or None

    async def _music(self, action: str, **fields: Any) -> None:
        await self.coordinator.run(self.coordinator.client.music(action, **fields))

    async def async_media_play(self) -> None:
        await self._music("resume")

    async def async_media_pause(self) -> None:
        await self._music("pause")

    async def async_media_stop(self) -> None:
        await self._music("stop")

    async def async_media_next_track(self) -> None:
        await self._music("next")

    async def async_media_previous_track(self) -> None:
        await self._music("prev")

    async def async_media_seek(self, position: float) -> None:
        await self._music("seek", sec=position)

    async def async_set_volume_level(self, volume: float) -> None:
        c = self.coordinator
        await c.run(c.client.request("POST", "/api/speaker/volume", {"percent": round(volume * 100)}))

    async def async_select_source(self, source: str) -> None:
        if source not in self._names:
            raise ServiceValidationError(f"Нет источника «{source}»")
        c = self.coordinator
        await c.run(c.client.request("PUT", "/api/settings", {"music_source": self._names[source]}))

    async def async_play_media(self, media_type: MediaType | str, media_id: str, **kwargs: Any) -> None:
        """media_id — то, что вы сказали бы вслух: исполнитель, песня, жанр."""
        if kwargs.get("announce") or media_id.startswith("media-source://"):
            raise ServiceValidationError(
                "Колонка не играет файлы по ссылке. Для объявлений есть действие yajarvis.announce, "
                "для файлов и радио — Music Assistant"
            )
        source = (kwargs.get(ATTR_MEDIA_EXTRA) or {}).get("source")
        queue = kwargs.get(ATTR_MEDIA_ENQUEUE) in (MediaPlayerEnqueue.ADD, MediaPlayerEnqueue.NEXT)
        await self._music("queue" if queue else "play", query=media_id, source=self._names.get(source, source))
