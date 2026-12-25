import base64
from pathlib import Path

from aiohttp import web
import pytest

pytest_plugins = "pytest_homeassistant_custom_component"

PNG = base64.b64encode(b"\x89PNG fake").decode()


class Panel:
    """Поддельная панель: те же адреса и правила входа, что у настоящей."""

    def __init__(self):
        self.calls = []
        self.session = "s1"
        self.renew = None
        self.fail = None
        self.status = {
            "ok": True, "version": "0.11.5", "model": "Яндекс Станция Мини 2", "speaker_room": "",
            "talking": False, "phase": "idle", "muted": False, "volume": 1, "voice_volume_set": 40,
            "wake_enabled": True, "active_profile": "p1",
            "profiles": [{"id": "p1", "name": "Джарвис"}, {"id": "p2", "name": "Джарвис"}],
            "timers_count": 0, "timers_ringing": False,
            "sys": {"temp_c": 44.0, "mem_avail_mb": 119, "wifi_dbm": -55},
            "last_user_text": "привет", "last_jarvis_answer": "x" * 400,
        }
        self.music = {
            "playing": True, "active": True, "paused": False, "pos": 12.7, "dur": 180, "can_next": True,
            "source": "youtube", "source_name": "YouTube",
            "track": {"Title": "Группа крови", "Author": "Кино", "Art": f"data:image/png;base64,{PNG}"},
            "sources": [{"id": "youtube", "name": "YouTube"}, {"id": "airplay", "name": "AirPlay"}],
        }

    async def handle(self, r):
        body = await r.json() if r.can_read_body else None
        if r.method != "GET" and r.headers.get("X-Jarvis") != "1":
            return web.Response(status=403)
        if r.path == "/api/login":
            if body["password"] != "right":
                return web.json_response({"error": "Неверный пароль"}, status=401)
            resp = web.json_response({"ok": True})
            resp.set_cookie("jarvis_session", self.session)
            return resp
        if r.path == "/healthz":
            return web.json_response({"ready": True, "version": "0.11.5", "mic": True})
        if r.cookies.get("jarvis_session") != self.session:
            return web.json_response({"error": "Нужен вход"}, status=401)
        if r.method != "GET":
            self.calls.append((r.path, body))
            if self.fail:
                return web.json_response({"error": self.fail}, status=400)
        if r.path == "/api/ha/ask":
            return web.json_response({"ok": True, "answer": "Слушаю: " + body["text"]})
        data = {"/api/ha/status": self.status, "/api/music": self.music}.get(r.path, {"ok": True})
        resp = web.json_response(data)
        if r.path == "/api/state" and self.renew:
            self.session = self.renew
            resp.set_cookie("jarvis_session", self.renew)
        return resp


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations, socket_enabled):
    # У тестового набора HA есть свой пакет custom_components, добавляем к нему наш.
    import custom_components

    ours = str(Path(__file__).parents[1] / "custom_components")
    if ours not in custom_components.__path__:
        custom_components.__path__.append(ours)
    yield


@pytest.fixture
async def panel(aiohttp_server):
    p = Panel()
    app = web.Application()
    app.router.add_route("*", "/{tail:.*}", p.handle)
    server = await aiohttp_server(app)
    p.host, p.port = server.host, server.port
    return p
