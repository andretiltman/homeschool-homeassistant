"""A person's entities (a kid's or a parent's) share one device named after them; the family's shared list has its own."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import Person
from .const import DOMAIN
from .coordinator import HomeSchoolCoordinator


def person_device(person: Person) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, person.id)},
        name=person.name,
        manufacturer="HomeSchool",
        model="Parent" if person.role == "parent" else "Learner",
    )


def family_device(entry_id: str) -> DeviceInfo:
    return DeviceInfo(identifiers={(DOMAIN, f"{entry_id}_family")}, name="Family", manufacturer="HomeSchool", model="Shared jobs")


class HomeSchoolKidEntity(CoordinatorEntity[HomeSchoolCoordinator]):
    """An entity of one person in the family, kid or parent."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: HomeSchoolCoordinator, kid_id: str, key: str) -> None:
        super().__init__(coordinator)
        self._kid_id = kid_id
        self._attr_unique_id = f"{kid_id}_{key}"
        self._attr_device_info = person_device(coordinator.data.people[kid_id])

    @property
    def kid(self) -> Person | None:
        return self.coordinator.data.people.get(self._kid_id)

    @property
    def available(self) -> bool:
        return super().available and self.kid is not None
