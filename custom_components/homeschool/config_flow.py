"""Set up HomeSchool with its address and integration key; checked by reading the family once."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_URL
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import SelectOptionDict, SelectSelector, SelectSelectorConfig, SelectSelectorMode

from .api import HomeSchoolAuthError, HomeSchoolClient, HomeSchoolError
from .const import CONF_API_KEY, CONF_PEOPLE, DOMAIN

NOBODY = "-"

SCHEMA = vol.Schema({vol.Required(CONF_URL): str, vol.Required(CONF_API_KEY): str})


class HomeSchoolConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return HomeSchoolOptionsFlow()

    async def _check(self, url: str, key: str) -> str | None:
        try:
            await HomeSchoolClient(async_get_clientsession(self.hass), url, key).family()
        except HomeSchoolAuthError:
            return "invalid_auth"
        except HomeSchoolError:
            return "cannot_connect"
        return None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip().rstrip("/")
            await self.async_set_unique_id(url.lower())
            self._abort_if_unique_id_configured()
            error = await self._check(url, user_input[CONF_API_KEY].strip())
            if error:
                errors["base"] = error
            else:
                return self.async_create_entry(title="HomeSchool", data={CONF_URL: url, CONF_API_KEY: user_input[CONF_API_KEY].strip()})
        return self.async_show_form(step_id="user", data_schema=self.add_suggested_values_to_schema(SCHEMA, user_input), errors=errors)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            key = user_input[CONF_API_KEY].strip()
            error = await self._check(entry.data[CONF_URL], key)
            if error:
                errors["base"] = error
            else:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_API_KEY: key})
        return self.async_show_form(
            step_id="reauth_confirm", data_schema=vol.Schema({vol.Required(CONF_API_KEY): str}), errors=errors
        )


class HomeSchoolOptionsFlow(OptionsFlow):
    """Who each HomeSchool person is in Home Assistant, so a tick on the family list goes to whoever made it."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        people = self.config_entry.runtime_data.data.people
        by_name = {p.name: p.id for p in people.values()}
        if user_input is not None:
            chosen = {by_name[name]: user for name, user in user_input.items() if name in by_name and user != NOBODY}
            return self.async_create_entry(data={CONF_PEOPLE: chosen})

        users = [u for u in await self.hass.auth.async_get_users() if not u.system_generated and u.is_active]
        choices = [SelectOptionDict(value=NOBODY, label="Nobody")] + [SelectOptionDict(value=u.id, label=u.name or u.id) for u in users]
        current = self.config_entry.options.get(CONF_PEOPLE, {})
        first = lambda name: name.strip().split(" ")[0].casefold() if name.strip() else ""
        schema = {}
        for person in sorted(people.values(), key=lambda p: (p.role != "parent", p.name)):
            guess = next((u.id for u in users if u.name and first(u.name) == first(person.name)), NOBODY)
            schema[vol.Optional(person.name, default=current.get(person.id, guess))] = SelectSelector(
                SelectSelectorConfig(options=choices, mode=SelectSelectorMode.DROPDOWN)
            )
        return self.async_show_form(step_id="init", data_schema=vol.Schema(schema))
