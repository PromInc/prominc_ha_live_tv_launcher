"""Minimal XMLTV downloader and parser with timezone-aware timestamps."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import re
import xml.etree.ElementTree as ET

from homeassistant.util import dt as dt_util

_XMLTV_TIME = re.compile(r"^(\d{14})(?:\s+([+-]\d{4}))?$")


def parse_xmltv_datetime(value: str, hass) -> datetime:
    """Parse YYYYMMDDhhmmss [+/-]HHMM and return HA-local aware datetime."""
    match = _XMLTV_TIME.match(value.strip())
    if not match:
        raise ValueError(f"Unsupported XMLTV timestamp: {value!r}")

    naive = datetime.strptime(match.group(1), "%Y%m%d%H%M%S")
    offset_text = match.group(2) or "+0000"
    sign = 1 if offset_text[0] == "+" else -1
    hours = int(offset_text[1:3])
    minutes = int(offset_text[3:5])
    offset = timezone(sign * timedelta(hours=hours, minutes=minutes))
    aware = naive.replace(tzinfo=offset)
    return dt_util.as_local(aware)


async def async_fetch_guide(session, url: str, hass) -> dict:
    """Download and parse XMLTV."""
    async with session.get(url, timeout=30) as response:
        response.raise_for_status()
        body = await response.read()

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
