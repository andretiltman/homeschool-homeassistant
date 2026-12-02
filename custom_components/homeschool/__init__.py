"""HomeSchool: each kid's points and today's tasks in Home Assistant."""

from __future__ import annotations

from homeassistant.const import CONF_URL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import HomeSchoolClient
from .const import CONF_API_KEY
from .coordinator import HomeSchoolConfigEntry, HomeSchoolCoordinator

PLATFORMS = [Platform.CALENDAR, Platform.SENSOR, Platform.TODO]


async def async_setup_entry(hass: HomeAssistant, entry: HomeSchoolConfigEntry) -> bool:
    client = HomeSchoolClient(async_get_clientsession(hass), entry.data[CONF_URL], entry.data[CONF_API_KEY])
    coordinator = HomeSchoolCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    # The calendars may start empty and fill on the next read; a missing timetable never stops the points and tasks.
    await coordinator.lessons.async_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_reload_on_options))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HomeSchoolConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _reload_on_options(hass: HomeAssistant, entry: HomeSchoolConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
