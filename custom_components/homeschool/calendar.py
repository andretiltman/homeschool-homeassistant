"""Per person: their planned lessons from HomeSchool's timetable, as a calendar."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .api import HomeSchoolError, Lesson
from .coordinator import HomeSchoolConfigEntry, HomeSchoolCoordinator, LessonsCoordinator
from .entity import person_device

MAX_DAYS = 62


def _event(lesson: Lesson) -> CalendarEvent:
    summary = lesson.subject if lesson.title == lesson.subject else f"{lesson.subject}: {lesson.title}"
    return CalendarEvent(start=lesson.start, end=lesson.end, summary=summary, description=lesson.kind, uid=lesson.id)


async def async_setup_entry(
    hass: HomeAssistant, entry: HomeSchoolConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    def add_new_people() -> None:
        new = [person_id for person_id in coordinator.data.people if person_id not in known]
        known.update(new)
        async_add_entities(SchoolCalendar(coordinator, person_id) for person_id in new)

    add_new_people()
    entry.async_on_unload(coordinator.async_add_listener(add_new_people))


class SchoolCalendar(CoordinatorEntity[LessonsCoordinator], CalendarEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "school"

    def __init__(self, family: HomeSchoolCoordinator, person_id: str) -> None:
        super().__init__(family.lessons)
        self._family = family
        self._person_id = person_id
        self._attr_unique_id = f"{person_id}_school"
        self._attr_device_info = person_device(family.data.people[person_id])

    def _mine(self, lessons: list[Lesson]) -> list[Lesson]:
        return sorted((x for x in lessons if x.person_id == self._person_id), key=lambda x: x.start)

    @property
    def event(self) -> CalendarEvent | None:
        """The lesson on now, or else the next one this week."""
        now = dt_util.now()
        upcoming = [x for x in self._mine(self.coordinator.data or []) if x.end > now]
        return _event(upcoming[0]) if upcoming else None

    async def async_get_events(self, hass: HomeAssistant, start_date: datetime, end_date: datetime) -> list[CalendarEvent]:
        first = dt_util.as_local(start_date).date()
        last = dt_util.as_local(end_date).date()
        lessons: list[Lesson] = []
        try:
            while first <= last:
                chunk_end = min(last, first + timedelta(days=MAX_DAYS))
                lessons += await self.coordinator.client.calendar(first, chunk_end)
                first = chunk_end + timedelta(days=1)
        except HomeSchoolError as err:
            raise HomeAssistantError(str(err)) from err
        return [_event(x) for x in self._mine(lessons) if x.end > start_date and x.start < end_date]
