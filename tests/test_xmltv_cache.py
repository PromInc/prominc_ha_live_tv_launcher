"""Tests for XMLTV cache behavior when the provider returns HTTP 429."""
import asyncio
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
from pathlib import Path

import pytest


MODULE_PATH = (
    Path(__file__).parents[1]
    / "custom_components"
    / "prominc_live_tv_launcher"
    / "xmltv.py"
)
spec = importlib.util.spec_from_file_location("prominc_xmltv_under_test", MODULE_PATH)
xmltv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(xmltv)

URL = "https://example.invalid/guide.xml"
CACHE_KEY = (
    "prominc_live_tv_launcher_"
    + hashlib.sha256(URL.encode("utf-8")).hexdigest()[:24]
)
GUIDE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<tv>
  <channel id="channel-1">
    <display-name>Test Channel</display-name>
    <number>4.1</number>
  </channel>
  <programme start="20261220180000 +0000" stop="20261220190000 +0000" channel="channel-1">
    <title>Test Show</title>
    <desc>A cached sample program.</desc>
  </programme>
</tv>
"""


class FakeHass:
    def __init__(self, storage=None):
        self.storage = storage if storage is not None else {}


class Fake429(Exception):
    status = 429


class FakeResponse:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    def raise_for_status(self):
        raise Fake429("HTTP 429 Too Many Requests")

    async def text(self):
        raise AssertionError("A 429 response must not provide a guide body")


class FakeSession:
    def __init__(self):
        self.calls = 0

    def get(self, url, timeout):
        self.calls += 1
        return FakeResponse()


def make_cached_storage(*, age=timedelta(hours=25)):
    now = datetime.now(timezone.utc)
    return {
        CACHE_KEY: {
            "xml": GUIDE_XML,
            "fetched_at": (now - age).isoformat(),
            "last_attempt": (now - age).isoformat(),
        }
    }


def run(coro):
    return asyncio.run(coro)


def test_429_returns_last_successful_cached_guide():
    hass = FakeHass(make_cached_storage())
    session = FakeSession()

    result = run(xmltv.async_fetch_guide(session, URL, hass))

    assert result["programmes"][0]["title"] == "Test Show"
    assert session.calls == 1
    assert hass.storage[CACHE_KEY]["xml"] == GUIDE_XML


def test_429_cache_survives_restart_without_another_request():
    storage = make_cached_storage()
    first_hass = FakeHass(storage)
    first_session = FakeSession()

    first_result = run(xmltv.async_fetch_guide(first_session, URL, first_hass))
    assert first_result["programmes"][0]["title"] == "Test Show"
    assert first_session.calls == 1

    # A new Home Assistant instance represents a restart; persistent storage remains.
    restarted_hass = FakeHass(storage)
    restarted_session = FakeSession()
    restarted_result = run(
        xmltv.async_fetch_guide(restarted_session, URL, restarted_hass)
    )

    assert restarted_result["programmes"][0]["title"] == "Test Show"
    assert restarted_session.calls == 0


def test_expired_cache_is_preserved_when_refresh_returns_429():
    hass = FakeHass(make_cached_storage(age=timedelta(days=3)))
    session = FakeSession()
    original_xml = hass.storage[CACHE_KEY]["xml"]

    result = run(xmltv.async_fetch_guide(session, URL, hass))

    assert result["programmes"][0]["title"] == "Test Show"
    assert session.calls == 1
    assert hass.storage[CACHE_KEY]["xml"] == original_xml


def test_429_without_cache_raises_and_suppresses_retries():
    hass = FakeHass()
    session = FakeSession()

    with pytest.raises(Fake429):
        run(xmltv.async_fetch_guide(session, URL, hass))

    assert session.calls == 1

    # The failed attempt is persisted, so a coordinator retry won't hit the provider.
    with pytest.raises(RuntimeError, match="no cached guide"):
        run(xmltv.async_fetch_guide(session, URL, hass))

    assert session.calls == 1
