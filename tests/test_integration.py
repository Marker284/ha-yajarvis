from datetime import timedelta
from ipaddress import ip_address

from homeassistant.components import conversation
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.core import Context
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
import pytest
from pytest_socket import socket_allow_hosts
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

DOMAIN = "yajarvis"


@pytest.fixture
async def entry(hass, panel):
    assert await async_setup_component(hass, "homeassistant", {})
    e = MockConfigEntry(
        domain=DOMAIN, title="Джарвис", data={"host": panel.host, "port": panel.port, "session": "s1"}
    )
    e.add_to_hass(hass)
    assert await hass.config_entries.async_setup(e.entry_id)
    await hass.async_block_till_done()
    return e


def eid(hass, entry, platform, key):
    r = er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}_{key}")
    assert r, key
    return r


async def call(hass, domain, service, entity=None, **data):
    if entity:
        data["entity_id"] = entity
    await hass.services.async_call(domain, service, data, blocking=True)


async def tick(hass, **delta):
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(**delta))
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_flow(hass, panel):
    assert await async_setup_component(hass, "homeassistant", {})
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    form = {"host": f"http://{panel.host}:{panel.port}/", "port": 8080}
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {**form, "password": "nope"})
    assert r["errors"] == {"base": "invalid_auth"}
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {**form, "host": "127.0.0.1:1", "password": "right"})
    assert r["errors"] == {"base": "cannot_connect"}
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {**form, "password": "right"})
    assert r["title"] == "Яндекс Станция Мини 2"
    # Пароля в сохранённой записи нет.
    assert r["data"] == {"host": panel.host, "port": panel.port, "session": "s1"}
    await hass.async_block_till_done()
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {**form, "password": "right"})
    assert r["reason"] == "already_configured"


async def test_player(hass, panel, entry, hass_client):
    p = eid(hass, entry, "media_player", "player")
    s = hass.states.get(p)
    assert s.state == "playing"
    a = s.attributes
    assert (a["media_title"], a["media_artist"], a["volume_level"]) == ("Группа крови", "Кино", 0.1)
    assert (a["media_duration"], a["media_position"]) == (180, 12)
    img = await (await hass_client()).get(a["entity_picture"])
    assert await img.read() == b"\x89PNG fake"

    await call(hass, "media_player", "volume_set", p, volume_level=0.2)
    await call(hass, "media_player", "media_pause", p)
    await call(hass, "media_player", "media_play", p)
    await call(hass, "media_player", "media_next_track", p)
    await call(hass, "media_player", "media_previous_track", p)
    await call(hass, "media_player", "media_stop", p)
    await call(hass, "media_player", "media_seek", p, seek_position=30)
    await call(hass, "media_player", "select_source", p, source="AirPlay")
    await call(hass, "media_player", "play_media", p, media_content_type="music", media_content_id="кино")
    await call(hass, "media_player", "play_media", p, media_content_type="music", media_content_id="цой",
               enqueue="add", extra={"source": "YouTube"})
    assert panel.calls == [
        ("/api/speaker/volume", {"percent": 20}),
        ("/api/music", {"action": "pause"}),
        ("/api/music", {"action": "resume"}),
        ("/api/music", {"action": "next"}),
        ("/api/music", {"action": "prev"}),
        ("/api/music", {"action": "stop"}),
        ("/api/music", {"action": "seek", "sec": 30}),
        ("/api/settings", {"music_source": "airplay"}),
        ("/api/music", {"action": "play", "query": "кино"}),
        ("/api/music", {"action": "queue", "query": "цой", "source": "youtube"}),
    ]
    with pytest.raises(ServiceValidationError):
        await call(hass, "media_player", "play_media", p, media_content_type="music",
                   media_content_id="media-source://tts/x")
    panel.fail = "Ничего не нашлось"
    with pytest.raises(HomeAssistantError, match="Ничего не нашлось"):
        await call(hass, "media_player", "media_next_track", p)


async def test_idle_and_airplay(hass, panel, entry):
    p = eid(hass, entry, "media_player", "player")
    panel.music = {"playing": False, "active": False, "paused": False, "cur": None, "track": None, "dur": None,
                   "pos": 0.0, "source": "airplay", "source_name": "AirPlay",
                   "sources": [{"id": "airplay", "name": "AirPlay", "likes": None}]}
    await tick(hass, seconds=6)
    assert hass.states.get(p).state == "idle"
    panel.music |= {"playing": True, "track": {"Title": "Песня"}, "dur": 100}
    await tick(hass, seconds=12)
    s = hass.states.get(p)
    assert s.state == "playing" and not s.attributes["supported_features"] & 2  # без перемотки


async def test_controls(hass, panel, entry):
    prof = eid(hass, entry, "select", "profile")
    assert hass.states.get(prof).attributes["options"] == ["Джарвис", "Джарвис (p2)"]
    await call(hass, "select", "select_option", prof, option="Джарвис (p2)")
    await call(hass, "switch", "turn_off", eid(hass, entry, "switch", "microphone"))
    await call(hass, "switch", "turn_off", eid(hass, entry, "switch", "wake"))
    await call(hass, "number", "set_value", eid(hass, entry, "number", "voice_volume"), value=50)
    for k in ("talk", "stop", "dismiss_timer"):
        await call(hass, "button", "press", eid(hass, entry, "button", k))
    await call(hass, "notify", "send_message", eid(hass, entry, "notify", "announce"), message="Стирка готова")
    for k in ("say", "command"):
        await call(hass, "text", "set_value", eid(hass, entry, "text", k), value="эй")
        assert hass.states.get(eid(hass, entry, "text", k)).state == ""
    await call(hass, DOMAIN, "announce", message="Ужин", volume=20)
    await call(hass, DOMAIN, "set_timer", duration={"minutes": 5}, label="чай")
    assert [b for _, b in panel.calls] == [
        {"action": "profile", "profile": "p2"},
        {"action": "mute", "muted": True},
        {"action": "wake", "enabled": False},
        {"action": "voice_volume", "level": 50},
        {"action": "talk"},
        {"action": "stop"},
        {"action": "timer", "op": "dismiss"},
        {"text": "Стирка готова"},
        {"text": "эй"},
        {"text": "эй", "speak": True},
        {"text": "Ужин", "volume": 2},
        {"action": "timer", "op": "add", "seconds": 300, "label": "чай"},
    ]
    assert hass.states.get(eid(hass, entry, "sensor", "temperature")).state == "44.0"
    assert hass.states.get(eid(hass, entry, "sensor", "phase")).state == "idle"
    # Разговоры в историю по умолчанию не попадают.
    assert hass.states.get(eid(hass, entry, "sensor", "last_question")) is None


async def test_assist(hass, panel, entry):
    agent = eid(hass, entry, "conversation", "assistant")
    r = await conversation.async_converse(hass, "который час", None, Context(), language="ru", agent_id=agent)
    assert r.response.speech["plain"]["speech"] == "Слушаю: который час"
    r = await hass.services.async_call(DOMAIN, "ask", {"text": "эй"}, blocking=True, return_response=True)
    assert r == {"answer": "Слушаю: эй"}
    panel.fail = "Нет ключа"
    r = await conversation.async_converse(hass, "эй", None, Context(), language="ru", agent_id=agent)
    assert "Нет ключа" in r.response.speech["plain"]["speech"]


async def test_session(hass, panel, entry):
    # Панель продлила вход: новая сессия сохранена, запись не перезагружалась.
    data = entry.runtime_data
    panel.renew = "s2"
    data._renewed = None
    await tick(hass, seconds=6)
    assert entry.data["session"] == "s2" and entry.runtime_data is data
    # Пароль сменили: ровно один запрос войти заново.
    panel.session, panel.renew = "s3", None
    await tick(hass, seconds=12)
    await tick(hass, seconds=18)
    flows = [f for f in hass.config_entries.flow.async_progress() if f["context"]["source"] == SOURCE_REAUTH]
    assert len(flows) == 1
    r = await hass.config_entries.flow.async_configure(flows[0]["flow_id"], {"password": "right"})
    assert r["reason"] == "reauth_successful"
    await hass.async_block_till_done()
    assert entry.data["session"] == "s3" and entry.state is ConfigEntryState.LOADED
    assert await hass.config_entries.async_unload(entry.entry_id)


def seen(panel, host=None, name="YaJarvis", **props):
    return ZeroconfServiceInfo(
        ip_address=ip_address(host or panel.host), ip_addresses=[ip_address(host or panel.host)], port=panel.port,
        hostname="yajarvis.local.", type="_http._tcp.local.", name=f"{name}._http._tcp.local.",
        properties=props or {"path": "/", "model": "mini2", "version": "0.11.5"},
    )


async def discover(hass, info):
    return await hass.config_entries.flow.async_init(DOMAIN, context={"source": "zeroconf"}, data=info)


async def test_discovery(hass, panel):
    assert await async_setup_component(hass, "homeassistant", {})
    assert (await discover(hass, seen(panel, path="/")))["reason"] == "not_yajarvis"
    r = await discover(hass, seen(panel))
    assert r["step_id"] == "discovered"
    assert (await discover(hass, seen(panel)))["reason"] == "already_in_progress"
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"password": "nope"})
    assert r["errors"] == {"base": "invalid_auth"}
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"password": "right"})
    assert r["data"] == {"host": panel.host, "port": panel.port, "mdns": "YaJarvis", "session": "s1"}
    assert r["result"].unique_id is None
    await hass.async_block_till_done()
    assert (await discover(hass, seen(panel)))["reason"] == "already_configured"


async def test_address_change(hass, panel, entry):
    socket_allow_hosts(["127.0.0.1", "127.0.0.2", "127.0.0.3"])
    # Добавленная вручную колонка запоминает своё имя в сети.
    assert (await discover(hass, seen(panel)))["reason"] == "already_configured"
    assert entry.data["mdns"] == "YaJarvis"
    # Старый адрес жив: колонка с тем же именем на другом адресе — чужая, запись не трогаем.
    r = await discover(hass, seen(panel, host="127.0.0.2"))
    assert entry.data["host"] == panel.host and r.get("reason") != "already_configured"
    # Старый адрес молчит: переезжаем.
    hass.config_entries.async_update_entry(entry, data={**entry.data, "host": "127.0.0.3", "port": 1})
    assert (await discover(hass, seen(panel)))["reason"] == "already_configured"
    await hass.async_block_till_done()
    assert (entry.data["host"], entry.data["port"]) == (panel.host, panel.port)
    assert entry.state is ConfigEntryState.LOADED
