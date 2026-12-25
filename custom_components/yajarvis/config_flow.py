"""Подключение колонки: адрес и пароль панели."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import YaJarvisAuthError, YaJarvisClient, YaJarvisConnectionError, YaJarvisError
from .const import CONF_COOKIE, DEFAULT_PORT, DOMAIN

PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD, autocomplete="current-password"))


class YaJarvisConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _login(self, host: str, port: int, password: str) -> tuple[str, str, dict[str, str]]:
        """Сессия, название колонки и ошибки формы. Пароль дальше этой функции не идёт."""
        client = YaJarvisClient(
            async_create_clientsession(self.hass, cookie_jar=aiohttp.DummyCookieJar()), host, port
        )
        try:
            await client.login(password)
            status = await client.request("GET", "/api/ha/status")
        except YaJarvisAuthError:
            return "", "", {"base": "invalid_auth"}
        except YaJarvisConnectionError:
            return "", "", {"base": "cannot_connect"}
        except YaJarvisError as e:
            self.error = str(e)
            return "", "", {"base": "refused"}
        return client.cookie, status.get("speaker_room") or status.get("model") or "YaJarvis", {}

    error = ""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip().removeprefix("http://").rstrip("/")
            port = user_input[CONF_PORT]
            if host.count(":") == 1:
                host, _, tail = host.partition(":")
                port = int(tail) if tail.isdigit() else port
            self._async_abort_entries_match({CONF_HOST: host})
            cookie, title, errors = await self._login(host, port, user_input[CONF_PASSWORD])
            if not errors:
                return self.async_create_entry(
                    title=title, data={CONF_HOST: host, CONF_PORT: port, CONF_COOKIE: cookie}
                )
        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_PORT, default=DEFAULT_PORT): vol.All(vol.Coerce(int), vol.Range(1, 65535)),
                vol.Required(CONF_PASSWORD): PASSWORD,
            }
        )
        shown = {k: v for k, v in (user_input or {}).items() if k != CONF_PASSWORD}
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, shown),
            errors=errors,
            description_placeholders={"error": self.error},
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            cookie, _, errors = await self._login(
                entry.data[CONF_HOST], entry.data[CONF_PORT], user_input[CONF_PASSWORD]
            )
            if not errors:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_COOKIE: cookie})
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): PASSWORD}),
            errors=errors,
            description_placeholders={"error": self.error, "name": entry.title},
        )
