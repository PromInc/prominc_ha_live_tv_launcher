"""Minimal Home Assistant module stubs for isolated XMLTV cache tests."""
from datetime import datetime, timezone
import sys
import types


class _Store:
    def __init__(self, hass, version, key):
        self.hass = hass
        self.key = key

    async def async_load(self):
        return self.hass.storage.get(self.key)

    async def async_save(self, data):
        self.hass.storage[self.key] = data


def _utcnow():
    return datetime.now(timezone.utc)


def _parse_datetime(value):
    return datetime.fromisoformat(value)


def _as_local(value):
    return value.astimezone()


storage_module = types.ModuleType("homeassistant.helpers.storage")
storage_module.Store = _Store

dt_module = types.ModuleType("homeassistant.util.dt")
dt_module.utcnow = _utcnow
dt_module.parse_datetime = _parse_datetime
dt_module.as_local = _as_local

helpers_module = types.ModuleType("homeassistant.helpers")
helpers_module.storage = storage_module
util_module = types.ModuleType("homeassistant.util")
util_module.dt = dt_module
homeassistant_module = types.ModuleType("homeassistant")
homeassistant_module.helpers = helpers_module
homeassistant_module.util = util_module

sys.modules.setdefault("homeassistant", homeassistant_module)
sys.modules.setdefault("homeassistant.helpers", helpers_module)
sys.modules.setdefault("homeassistant.helpers.storage", storage_module)
sys.modules.setdefault("homeassistant.util", util_module)
sys.modules.setdefault("homeassistant.util.dt", dt_module)
