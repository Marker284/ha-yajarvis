"""YaJarvis: Джарвис на Яндекс Станции."""
from __future__ import annotations

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import YaJarvisClient
from .const import CONF_COOKIE, DOMAIN
from .coordinator import YaJarvisConfigEntry, YaJarvisCoordinator

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.CONVERSATION,
    Platform.MEDIA_PLAYER,
    Platform.NOTIFY,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TEXT,
]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
ENTRY = {vol.Optional("config_entry_id"): cv.string}


def _coordinator(call: ServiceCall) -> YaJarvisCoordinator:
    """Колонка из вызова; если она одна, указывать её не нужно."""
    wanted = call.data.get("config_entry_id")
    entries = [
        e
        for e in call.hass.config_entries.async_entries(DOMAIN)
        if e.state is ConfigEntryState.LOADED and wanted in (None, e.entry_id)
    ]
    if len(entries) != 1:
        raise ServiceValidationError("Колонка не подключена" if not entries else "Укажите, какая из колонок")
    return entries[0].runtime_data


async def _announce(call: ServiceCall) -> None:
    c = _coordinator(call)
    volume = call.data.get("volume")
    await c.run(
        c.client.announce(
            call.data["message"],
            # У колонки десять ступеней громкости, а не проценты.
            volume=None if volume is None else max(1, round(volume / 10)),
            profile=call.data.get("profile"),
            chime=call.data.get("chime"),
            rewrite_as_jarvis=call.data.get("rewrite"),
        )
    )


async def _ask(call: ServiceCall) -> ServiceResponse:
    c = _coordinator(call)
    return {"answer": await c.run(c.client.ask(call.data["text"], call.data["speak"]))}


async def _timer(call: ServiceCall) -> None:
    c = _coordinator(call)
    await c.run(
        c.client.action(
            "timer",
            op="add",
            seconds=int(call.data["duration"].total_seconds()),
            label=call.data.get("label", ""),
        )
    )


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    hass.services.async_register(
        DOMAIN,
        "announce",
        _announce,
        vol.Schema(
            {
                **ENTRY,
                vol.Required("message"): cv.string,
                vol.Optional("volume"): vol.All(vol.Coerce(int), vol.Range(1, 100)),
                vol.Optional("profile"): cv.string,
                vol.Optional("chime"): cv.boolean,
                vol.Optional("rewrite"): cv.boolean,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "ask",
        _ask,
        vol.Schema({**ENTRY, vol.Required("text"): cv.string, vol.Optional("speak", default=False): cv.boolean}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        "set_timer",
        _timer,
        vol.Schema(
            {**ENTRY, vol.Required("duration"): cv.positive_time_period, vol.Optional("label"): cv.string}
        ),
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: YaJarvisConfigEntry) -> bool:
    def keep(cookie: str) -> None:
        hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_COOKIE: cookie})

    client = YaJarvisClient(
        async_create_clientsession(hass, cookie_jar=aiohttp.DummyCookieJar()),
        entry.data[CONF_HOST],
        entry.data[CONF_PORT],
        entry.data[CONF_COOKIE],
        keep,
    )
    coordinator = YaJarvisCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: YaJarvisConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
