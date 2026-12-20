"""Config and options flows for PromInc Live TV Launcher."""
from __future__ import annotations

import copy
import uuid
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import parse_rules
from .const import CONF_RULES, CONF_URL, DOMAIN
from .xmltv import async_fetch_guide


class PromIncLiveTVConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure an XMLTV guide source."""
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip()
            try:
                await async_fetch_guide(async_get_clientsession(self.hass), url, self.hass)
            except Exception:  # noqa: BLE001
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(url)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input.get("name") or "XMLTV Guide",
                    data={CONF_URL: url},
                    options={CONF_RULES: []},
                )
        schema = vol.Schema({
            vol.Required(CONF_URL): str,
            vol.Optional("name", default=""): str,
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return PromIncLiveTVOptionsFlow()


class PromIncLiveTVOptionsFlow(config_entries.OptionsFlow):
    """Manage matching rules through a form-based UI."""

    async def async_step_init(self, user_input=None):
        self._rules = copy.deepcopy(self.config_entry.options.get(CONF_RULES, []))
        if isinstance(self._rules, str):
            self._rules = parse_rules(self._rules)
        return await self.async_step_menu()

    async def async_step_menu(self, user_input=None):
        return self.async_show_menu(
            step_id="menu",
            menu_options=["add_rule", "edit_rule", "delete_rule", "finish"],
        )

    async def async_step_add_rule(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                rule = dict(user_input)
                rule["id"] = uuid.uuid4().hex[:12]
                rule["labels"] = [label for label in (rule.get("labels") or []) if label != "__no_items_available__"]
                parse_rules([rule])
            except (ValueError, TypeError):
                errors["base"] = "invalid_rule"
            else:
                self._rules.append(rule)
                return await self.async_step_menu()
        return self.async_show_form(
            step_id="add_rule",
            data_schema=self._rule_schema(),
            errors=errors,
        )

    async def async_step_edit_rule(self, user_input=None):
        if not self._rules:
            return await self.async_step_menu()
        if user_input is not None:
            index = int(user_input["rule"])
            self._edit_index = index
            return await self.async_step_edit_rule_details()
        options = {str(i): f'{r["name"]} — {r["pattern"]}' for i, r in enumerate(self._rules)}
        return self.async_show_form(
            step_id="edit_rule",
            data_schema=vol.Schema({vol.Required("rule"): vol.In(options)}),
        )

    async def async_step_edit_rule_details(self, user_input=None):
        errors = {}
        old = self._rules[self._edit_index]
        if user_input is not None:
            try:
                updated = dict(user_input)
                updated["id"] = old["id"]
                updated["labels"] = [label for label in (updated.get("labels") or []) if label != "__no_items_available__"]
                parse_rules([updated])
            except (ValueError, TypeError):
                errors["base"] = "invalid_rule"
            else:
                self._rules[self._edit_index] = updated
                return await self.async_step_menu()
        return self.async_show_form(
            step_id="edit_rule_details",
            data_schema=self._rule_schema(old),
            errors=errors,
        )

    async def async_step_delete_rule(self, user_input=None):
        if not self._rules:
            return await self.async_step_menu()
        if user_input is not None:
            self._rules.pop(int(user_input["rule"]))
            return await self.async_step_menu()
        options = {str(i): f'{r["name"]} — {r["pattern"]}' for i, r in enumerate(self._rules)}
        return self.async_show_form(
            step_id="delete_rule",
            data_schema=vol.Schema({vol.Required("rule"): vol.In(options)}),
        )

    async def async_step_finish(self, user_input=None):
        return self.async_create_entry(title="", data={CONF_RULES: self._rules})

    @staticmethod
    def _rule_schema(existing=None):
        existing = existing or {}
        return vol.Schema({
            vol.Required("name", default=existing.get("name", "")): str,
            vol.Required("pattern", default=existing.get("pattern", "")): str,
            vol.Required("field", default=existing.get("field", "title")):
                selector.SelectSelector(selector.SelectSelectorConfig(options=[
                    {"value": "title", "label": "Program title"},
                    {"value": "description", "label": "Description"},
                    {"value": "both", "label": "Title and description"},
                ])),
            vol.Required("match", default=existing.get("match", "contains")):
                selector.SelectSelector(selector.SelectSelectorConfig(options=[
                    {"value": "contains", "label": "Contains"},
                    {"value": "regex", "label": "Regular expression"},
                ])),
            vol.Required("hours_ahead", default=existing.get("hours_ahead", 48)):
                selector.NumberSelector(selector.NumberSelectorConfig(
                    min=1, max=336, step=1, mode=selector.NumberSelectorMode.BOX)),
            vol.Optional("labels", default=existing.get("labels", [])):
                selector.LabelSelector(selector.LabelSelectorConfig(multiple=True)),
        })
