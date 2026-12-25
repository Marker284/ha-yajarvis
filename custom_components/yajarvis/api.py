"""Клиент HTTP API панели YaJarvis."""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

import aiohttp

COOKIE = "jarvis_session"


class YaJarvisError(Exception):
    """Колонка ответила ошибкой."""


class YaJarvisConnectionError(YaJarvisError):
    """Колонка недоступна."""


class YaJarvisAuthError(YaJarvisError):
    """Нет входа или пароль неверный."""


class YaJarvisClient:
    """Пароль нигде не хранится: после входа остаётся подписанная сессия на 30 дней."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        port: int,
        cookie: str = "",
        on_cookie: Callable[[str], None] | None = None,
    ) -> None:
        self._session = session
        self.url = f"http://{host}:{port}"
        self.cookie = cookie
        self._on_cookie = on_cookie

    async def request(self, method: str, path: str, body: Any = None, timeout: float = 10) -> Any:
        headers = {"X-Jarvis": "1"}
        if self.cookie:
            headers["Cookie"] = f"{COOKIE}={self.cookie}"
        try:
            async with self._session.request(
                method,
                self.url + path,
                json=body,
                headers=headers,
                allow_redirects=False,
                timeout=aiohttp.ClientTimeout(total=timeout),
            ) as r:
                try:
                    data = await r.json(content_type=None)
                except ValueError:
                    data = None
                status, fresh = r.status, r.cookies.get(COOKIE)
        except (aiohttp.ClientError, TimeoutError, asyncio.TimeoutError) as e:
            raise YaJarvisConnectionError(str(e) or "Колонка не ответила вовремя") from e
        if status in (401, 428):
            raise YaJarvisAuthError("Нужен вход")
        if status >= 400:
            why = data.get("error") if isinstance(data, dict) else None
            raise YaJarvisError(why or f"HTTP {status}")
        if fresh is not None and fresh.value and fresh.value != self.cookie:
            self.cookie = fresh.value
            if self._on_cookie:
                self._on_cookie(self.cookie)
        if not isinstance(data, dict):
            raise YaJarvisError("Это не панель YaJarvis")
        return data

    async def login(self, password: str) -> None:
        self.cookie = ""
        await self.request("POST", "/api/login", {"password": password}, timeout=20)
        if not self.cookie:
            raise YaJarvisError("Это не панель YaJarvis")

    async def action(self, action: str, **fields: Any) -> Any:
        return await self.request("POST", "/api/ha/action", {"action": action, **fields})

    async def music(self, action: str, **fields: Any) -> Any:
        body = {k: v for k, v in fields.items() if v is not None}
        return await self.request("POST", "/api/music", {"action": action, **body}, timeout=60)

    async def announce(self, text: str, **fields: Any) -> Any:
        body = {k: v for k, v in fields.items() if v is not None}
        return await self.request("POST", "/api/ha/announce", {"text": text, **body}, timeout=60)

    async def ask(self, text: str, speak: bool = False) -> str:
        r = await self.request("POST", "/api/ha/ask", {"text": text, "speak": speak}, timeout=120)
        return str(r.get("answer") or "")
