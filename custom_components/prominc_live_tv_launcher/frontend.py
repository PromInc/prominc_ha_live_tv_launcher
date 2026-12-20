"""Automatic registration of the bundled Lovelace card."""
from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_call_later

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
_CARD_URL = f"/{DOMAIN}/prominc-live-tv-card.js"
_CARD_VERSION = "0.4.6"


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Register the card resource in Storage-mode Lovelace dashboards.

    YAML resource mode is intentionally left alone because Home Assistant
    treats its resource collection as read-only.
    """
    lovelace = hass.data.get("lovelace")
    if lovelace is None:
        _LOGGER.debug("Lovelace is not loaded; skipping card resource registration")
        return

    if lovelace.resource_mode != "storage":
        _LOGGER.info(
            "Lovelace is in YAML resource mode; add %s as a module resource manually",
            _CARD_URL,
        )
        return

    async def _register_when_loaded(_now=None) -> None:
        resources = lovelace.resources
        # ResourceStorageCollection is lazy-loaded in current Home Assistant.
        # Load it explicitly before inspecting or modifying its items.
        if not resources.loaded:
            await resources.async_load()

        url = f"{_CARD_URL}?v={_CARD_VERSION}"
        existing = [
            resource for resource in resources.async_items()
            if resource.get("url", "").split("?", 1)[0] == _CARD_URL
        ]

        if existing:
            # Keep a single resource and update its URL when the integration
            # version changes, so clients fetch the new module.
            primary = existing[0]
            if primary.get("url") != url or primary.get("res_type") != "module":
                await resources.async_update_item(
                    primary["id"], {"res_type": "module", "url": url}
                )
            for duplicate in existing[1:]:
                await resources.async_delete_item(duplicate["id"])
            _LOGGER.debug("Updated existing Live TV Launcher dashboard resource")
            return

        await resources.async_create_item({"res_type": "module", "url": url})
        _LOGGER.info("Registered PromInc Live TV Launcher dashboard card")

    await _register_when_loaded()
