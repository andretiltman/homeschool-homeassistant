"""Per kid: points (with level and streak) and tasks left today."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import STATUS_APPROVED, STATUS_PENDING
from .coordinator import HomeSchoolConfigEntry, HomeSchoolCoordinator
from .entity import HomeSchoolKidEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: HomeSchoolConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    def add_new_kids() -> None:
        new = [kid_id for kid_id in coordinator.data.kids if kid_id not in known]
        known.update(new)
        async_add_entities(
            entity for kid_id in new for entity in (PointsSensor(coordinator, kid_id), TasksLeftSensor(coordinator, kid_id))
        )

    add_new_kids()
    entry.async_on_unload(coordinator.async_add_listener(add_new_kids))


class PointsSensor(HomeSchoolKidEntity, SensorEntity):
    _attr_translation_key = "points"
    _attr_icon = "mdi:star-circle"
    _attr_native_unit_of_measurement = "points"
    _attr_state_class = SensorStateClass.TOTAL

    def __init__(self, coordinator: HomeSchoolCoordinator, kid_id: str) -> None:
        super().__init__(coordinator, kid_id, "points")

    @property
    def native_value(self) -> int | None:
        return self.kid.balance if self.kid else None

    @property
    def extra_state_attributes(self) -> dict | None:
        kid = self.kid
        if kid is None:
            return None
        return {
            "total_earned": kid.total_earned,
            "level": kid.level,
            "next_level_at": kid.next_level_at,
            "streak": kid.streak,
            "username": kid.username,
            "role": kid.role,
        }


class TasksLeftSensor(HomeSchoolKidEntity, SensorEntity):
    _attr_translation_key = "tasks_left"
    _attr_icon = "mdi:format-list-checks"
    _attr_native_unit_of_measurement = "tasks"

    def __init__(self, coordinator: HomeSchoolCoordinator, kid_id: str) -> None:
        super().__init__(coordinator, kid_id, "tasks_left")

    @property
    def native_value(self) -> int | None:
        kid = self.kid
        if kid is None:
            return None
        return sum(1 for t in kid.tasks if t.status not in (STATUS_PENDING, STATUS_APPROVED))

    @property
    def extra_state_attributes(self) -> dict | None:
        kid = self.kid
        if kid is None:
            return None
        return {
            "total": len(kid.tasks),
            "waiting_for_parent": sum(1 for t in kid.tasks if t.status == STATUS_PENDING),
            "approved": sum(1 for t in kid.tasks if t.status == STATUS_APPROVED),
        }
