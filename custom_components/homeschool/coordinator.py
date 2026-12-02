"""Reads the family from HomeSchool once a minute for every entity."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import Family, HomeSchoolAuthError, HomeSchoolClient, HomeSchoolError, Lesson
from .const import DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type HomeSchoolConfigEntry = ConfigEntry[HomeSchoolCoordinator]


class HomeSchoolCoordinator(DataUpdateCoordinator[Family]):
    """One read of `/api/integration/family` shared by every kid's entities."""

    config_entry: HomeSchoolConfigEntry

    def __init__(self, hass: HomeAssistant, entry: HomeSchoolConfigEntry, client: HomeSchoolClient) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=UPDATE_INTERVAL)
        self.client = client
        self.lessons = LessonsCoordinator(hass, entry, client)

    async def _async_update_data(self) -> Family:
        try:
            return await self.client.family()
        except HomeSchoolAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except HomeSchoolError as err:
            raise UpdateFailed(str(err)) from err


class LessonsCoordinator(DataUpdateCoordinator[list[Lesson]]):
    """Everyone's planned lessons from today for a week, for each calendar's current and next lesson."""

    config_entry: HomeSchoolConfigEntry

    def __init__(self, hass: HomeAssistant, entry: HomeSchoolConfigEntry, client: HomeSchoolClient) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=f"{DOMAIN}_lessons", update_interval=timedelta(minutes=15))
        self.client = client

    async def _async_update_data(self) -> list[Lesson]:
        today = dt_util.now().date()
        try:
            return await self.client.calendar(today, today + timedelta(days=7))
        except HomeSchoolAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except HomeSchoolError as err:
            raise UpdateFailed(str(err)) from err
