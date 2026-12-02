"""Who in HomeSchool a Home Assistant user is: set in the integration's options, or matched by first name."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .api import Person
from .const import CONF_PEOPLE


def _first(name: str) -> str:
    return name.strip().split(" ")[0].casefold() if name.strip() else ""


async def person_for_user(hass: HomeAssistant, entry: ConfigEntry, people: dict[str, Person], user_id: str | None) -> Person | None:
    if not user_id:
        return None
    for person_id, ha_user in entry.options.get(CONF_PEOPLE, {}).items():
        if ha_user == user_id and person_id in people:
            return people[person_id]
    user = await hass.auth.async_get_user(user_id)
    if user is None or not user.name:
        return None
    matches = [p for p in people.values() if _first(p.name) == _first(user.name)]
    return matches[0] if len(matches) == 1 else None
