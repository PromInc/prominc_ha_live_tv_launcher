"""Sensors exposing matching programmes."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import get_matching_programs, parse_rules
from .const import CONF_RULES, DOMAIN


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry,
                            async_add_entities: AddEntitiesCallback) -> None:
    """Set up the programmes sensor."""
    coordinator = hass.data[DOMAIN]["coordinators"][entry.entry_id]
    async_add_entities([PromIncProgramsSensor(coordinator, entry)])


class PromIncProgramsSensor(CoordinatorEntity, SensorEntity):
    """Expose the union of programmes matched by configured rules."""
    _attr_has_entity_name = True
    _attr_name = "Live TV Programs"
    _attr_icon = "mdi:television-play"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_live_tv_programs"

    @property
    def _rules(self) -> list[dict]:
        try:
            return parse_rules(self._entry.options.get(CONF_RULES, []))
        except (ValueError, TypeError):
            return []

    @property
    def _programs(self) -> list[dict]:
        return get_matching_programs(self.coordinator, self._rules)

    @property
    def native_value(self) -> int:
        """Number of matching current/upcoming programmes."""
        return len(self._programs)

    @property
    def extra_state_attributes(self) -> dict:
        """Expose programme data for dashboards and automations."""
        return {
            "programs": self._programs,
            "rules": self._rules,
            "source_name": self._entry.title,
        }
