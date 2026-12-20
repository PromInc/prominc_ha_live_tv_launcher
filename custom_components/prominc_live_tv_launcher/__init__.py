"""PromInc Live TV Launcher integration."""
from __future__ import annotations

from datetime import timedelta
import logging
import re

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CoreState, EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import CONF_RULES, CONF_URL, DEFAULT_SCAN_INTERVAL, DOMAIN, PLATFORMS
from .xmltv import async_fetch_guide
from .frontend import async_register_frontend

_LOGGER = logging.getLogger(__name__)


def parse_rules(raw_rules) -> list[dict]:
    """Normalize structured rules; retain compatibility with 0.2.x text rules."""
    if isinstance(raw_rules, str):
        rules = []
        for line_number, raw_line in enumerate(raw_rules.splitlines(), start=1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [part.strip() for part in line.split("|")]
            if len(parts) != 5:
                raise ValueError(f"Rule line {line_number}: expected 5 pipe-separated fields.")
            name, field, match_type, pattern, hours_text = parts
            try:
                hours_ahead = int(hours_text)
            except ValueError as err:
                raise ValueError(f"Rule line {line_number}: hours_ahead must be an integer.") from err
            rules.append({"id": f"legacy_{line_number}", "name": name, "field": field,
                          "match": match_type, "pattern": pattern,
                          "hours_ahead": hours_ahead, "labels": []})
        return rules
    normalized = []
    for item in raw_rules or []:
        if not isinstance(item, dict):
            continue
        rule = {
            "id": str(item.get("id") or f"rule_{len(normalized)+1}"),
            "name": str(item.get("name", "")).strip(),
            "field": item.get("field", "title"),
            "match": item.get("match", "contains"),
            "pattern": str(item.get("pattern", "")).strip(),
            "hours_ahead": int(item.get("hours_ahead", 48)),
            "labels": list(item.get("labels", [])),
        }
        if not rule["name"] or not rule["pattern"]:
            raise ValueError("Each rule needs a name and search pattern.")
        if rule["field"] not in {"title", "description", "both"}:
            raise ValueError("Invalid search field.")
        if rule["match"] not in {"contains", "regex"}:
            raise ValueError("Invalid match method.")
        if not 1 <= rule["hours_ahead"] <= 336:
            raise ValueError("Look-ahead must be between 1 and 336 hours.")
        if rule["match"] == "regex":
            re.compile(rule["pattern"], re.IGNORECASE)
        normalized.append(rule)
    return normalized

def _matches(program: dict, rule: dict) -> bool:
    """Match one programme against one rule."""
    if rule["field"] == "title":
        haystack = program["title"]
    elif rule["field"] == "description":
        haystack = program["description"]
    else:
        haystack = f'{program["title"]}\n{program["description"]}'
    if rule["match"] == "regex":
        return bool(re.search(rule["pattern"], haystack, re.IGNORECASE))
    return rule["pattern"].casefold() in haystack.casefold()


def get_matching_programs(coordinator, rules: list[dict], now=None) -> list[dict]:
    """Return deduplicated current/upcoming programmes matching any configured rule."""
    now = now or dt_util.now()
    found: dict[str, dict] = {}
    for rule in rules:
        cutoff = now + timedelta(hours=rule["hours_ahead"])
        for program in coordinator.data.get("programmes", []):
            start, end = program["start"], program["stop"]
            if end <= now or start > cutoff or not _matches(program, rule):
                continue
            key = "|".join((program["channel_id"], start.isoformat(), program["title"]))
            if key not in found:
                found[key] = {
                    "channel_id": program["channel_id"],
                    "channel_name": program["channel_name"],
                    "channel_number": program.get("channel_number"),
                    "title": program["title"],
                    "description": program["description"],
                    "start": start.isoformat(),
                    "end": end.isoformat(),
                    "status": "live" if start <= now < end else "upcoming",
                    "matched_rules": [],
                    "matched_rule_ids": [],
                    "labels": [],
                }
            if rule["name"] not in found[key]["matched_rules"]:
                found[key]["matched_rules"].append(rule["name"])
            if rule["id"] not in found[key]["matched_rule_ids"]:
                found[key]["matched_rule_ids"].append(rule["id"])
            for label_id in rule.get("labels", []):
                if label_id not in found[key]["labels"]:
                    found[key]["labels"].append(label_id)
    return sorted(found.values(), key=lambda item: item["start"])


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Register domain actions once, not once per config entry."""
    hass.data.setdefault(DOMAIN, {"coordinators": {}})

    # Serve and register the bundled dashboard card once per HA instance.
    from pathlib import Path
    from homeassistant.components.http import StaticPathConfig
    try:
        await hass.http.async_register_static_paths([
            StaticPathConfig(
                f"/{DOMAIN}/prominc-live-tv-card.js",
                str(Path(__file__).parent / "www" / "prominc-live-tv-card.js"),
                cache_headers=False,
            )
        ])
    except RuntimeError:
        # The path may already be registered after an integration reload.
        _LOGGER.debug("Live TV Launcher card path already registered")

    async def _register_card(_event=None):
        await async_register_frontend(hass)

    if hass.state == CoreState.running:
        hass.async_create_task(_register_card())
    else:
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _register_card)

    async def search_program(call: ServiceCall):
        """Search programme titles across loaded guide sources."""
        title = call.data["title"]
        use_regex = call.data.get("regex", False)
        hours_ahead = call.data.get("hours_ahead", 48)
        now = dt_util.now()
        cutoff = now + timedelta(hours=hours_ahead)
        try:
            matcher = re.compile(title, re.IGNORECASE) if use_regex else None
        except re.error as err:
            raise ValueError(f"Invalid regular expression: {err}") from err
        results = []
        for coordinator in hass.data[DOMAIN]["coordinators"].values():
            for program in coordinator.data.get("programmes", []):
                if program["stop"] <= now or program["start"] > cutoff:
                    continue
                matched = (bool(matcher.search(program["title"])) if matcher
                           else title.casefold() in program["title"].casefold())
                if matched:
                    results.append({
                        "channel_id": program["channel_id"],
                        "channel_name": program["channel_name"],
                        "channel_number": program.get("channel_number"),
                        "title": program["title"],
                        "description": program["description"],
                        "start": program["start"].isoformat(),
                        "end": program["stop"].isoformat(),
                        "is_airing": program["start"] <= now < program["stop"],
                    })
        results.sort(key=lambda item: item["start"])
        return {"results": results}

    async def tune_channel(call: ServiceCall):
        """Tune a Roku TV through Home Assistant's native media_player action."""
        await hass.services.async_call("media_player", "play_media", {
            "entity_id": call.data["entity_id"],
            "media_content_type": "channel",
            "media_content_id": call.data["channel"],
        }, blocking=True)

    hass.services.async_register(DOMAIN, "search_program", search_program,
                                 supports_response=SupportsResponse.ONLY)
    hass.services.async_register(DOMAIN, "tune_channel", tune_channel)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up an XMLTV guide source."""
    session = async_get_clientsession(hass)

    async def async_update():
        return await async_fetch_guide(session, entry.data[CONF_URL], hass)

    coordinator = DataUpdateCoordinator(
        hass, _LOGGER, name=f"{DOMAIN}_{entry.entry_id}",
        update_method=async_update,
        update_interval=timedelta(minutes=DEFAULT_SCAN_INTERVAL),
    )
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {"coordinators": {}})
    hass.data[DOMAIN]["coordinators"][entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a configured guide."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    hass.data.get(DOMAIN, {}).get("coordinators", {}).pop(entry.entry_id, None)
    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload after options change."""
    await hass.config_entries.async_reload(entry.entry_id)
