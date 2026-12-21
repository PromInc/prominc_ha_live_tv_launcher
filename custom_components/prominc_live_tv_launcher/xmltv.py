"""XMLTV downloader, parser, and persistent 24-hour URL cache."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import re
import xml.etree.ElementTree as ET

from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

_XMLTV_TIME = re.compile(r"^(\d{14})(?:\s+([+-]\d{4}))?$")
_CACHE_VERSION = 1
_CACHE_TTL = timedelta(hours=24)


def parse_xmltv_datetime(value: str, hass) -> datetime:
    """Parse YYYYMMDDhhmmss [+/-]HHMM and return HA-local aware datetime."""
    match = _XMLTV_TIME.match(value.strip())
    if not match:
        raise ValueError(f"Unsupported XMLTV timestamp: {value!r}")
    naive = datetime.strptime(match.group(1), "%Y%m%d%H%M%S")
    offset_text = match.group(2) or "+0000"
    sign = 1 if offset_text[0] == "+" else -1
    offset = timezone(sign * timedelta(hours=int(offset_text[1:3]), minutes=int(offset_text[3:5])))
    return dt_util.as_local(naive.replace(tzinfo=offset))


def _parse_xmltv(body: str, hass) -> dict:
    """Parse an XMLTV document into channels and programmes."""
    root = ET.fromstring(body)
    channels = {}
    for channel in root.findall("channel"):
        channel_id = channel.get("id", "")
        names = [node.text for node in channel.findall("display-name") if node.text]
        numbers = [node.text for node in channel.findall("number") if node.text]
        channels[channel_id] = {
            "name": names[0] if names else channel_id,
            "number": numbers[0] if numbers else None,
        }

    programmes = []
    for node in root.findall("programme"):
        channel_id = node.get("channel", "")
        try:
            start = parse_xmltv_datetime(node.attrib["start"], hass)
            stop = parse_xmltv_datetime(node.attrib["stop"], hass)
        except (KeyError, ValueError):
            continue
        title_node = node.find("title")
        desc_node = node.find("desc")
        programmes.append({
            "channel_id": channel_id,
            "channel_name": channels.get(channel_id, {}).get("name", channel_id),
            "channel_number": channels.get(channel_id, {}).get("number"),
            "title": (title_node.text or "").strip() if title_node is not None else "",
            "description": (desc_node.text or "").strip() if desc_node is not None else "",
            "start": start,
            "stop": stop,
        })
    return {"channels": channels, "programmes": programmes}


async def async_fetch_guide(session, url: str, hass) -> dict:
    """Load a cached guide and download at most once per 24 hours per URL.

    The raw XML is stored in HA's .storage directory, shared by integration
    entries using the same URL. A failed request (including HTTP 429) falls
    back to the last successfully parsed guide.
    """
    cache_id = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    store = Store(hass, _CACHE_VERSION, f"prominc_live_tv_launcher_{cache_id}")
    cached = await store.async_load() or {}
    now = dt_util.utcnow()
    cached_xml = cached.get("xml")
    last_attempt_value = cached.get("last_attempt")
    last_success_value = cached.get("fetched_at")
    last_attempt = dt_util.parse_datetime(last_attempt_value) if isinstance(last_attempt_value, str) else None
    last_success = dt_util.parse_datetime(last_success_value) if isinstance(last_success_value, str) else None

    if cached_xml and last_success and now - last_success < _CACHE_TTL:
        return _parse_xmltv(cached_xml, hass)

    # Avoid retry storms across restarts when the provider is rate-limiting us.
    if last_attempt and now - last_attempt < _CACHE_TTL:
        if cached_xml:
            return _parse_xmltv(cached_xml, hass)
        raise RuntimeError("Open-EPG download was attempted within the last 24 hours; no cached guide is available.")

    cached["last_attempt"] = now.isoformat()
    await store.async_save(cached)

    try:
        async with session.get(url, timeout=30) as response:
            response.raise_for_status()
            body = await response.text()
        # Validate before replacing the last known-good cache.
        parsed = _parse_xmltv(body, hass)
        await store.async_save({
            "xml": body,
            "fetched_at": now.isoformat(),
            "last_attempt": now.isoformat(),
        })
        return parsed
    except Exception:
        if cached_xml:
            return _parse_xmltv(cached_xml, hass)
        raise
