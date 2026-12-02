"""Reads the family from HomeSchool once a minute for every entity."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import Family, HomeSchoolAuthError, HomeSchoolClient, HomeSchoolError
from .const import DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type HomeSchoolConfigEntry = ConfigEntry[HomeSchoolCoordinator]


class HomeSchoolCoordinator(DataUpdateCoordinator[Family]):
    """One read of `/api/integration/family` shared by every kid's entities."""

    config_entry: HomeSchoolConfigEntry

    def __init__(self, hass: HomeAssistant, entry: HomeSchoolConfigEntry, client: HomeSchoolClient) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=UPDATE_INTERVAL)
        self.client = client

    async def _async_update_data(self) -> Family:
        try:
            return await self.client.family()
        except HomeSchoolAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except HomeSchoolError as err:
            raise UpdateFailed(str(err)) from err
