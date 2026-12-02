"""A kid's entities share one device named after the kid."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import Kid
from .const import DOMAIN
from .coordinator import HomeSchoolCoordinator


class HomeSchoolKidEntity(CoordinatorEntity[HomeSchoolCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: HomeSchoolCoordinator, kid_id: str, key: str) -> None:
        super().__init__(coordinator)
        self._kid_id = kid_id
        self._attr_unique_id = f"{kid_id}_{key}"
        kid = coordinator.data.kids[kid_id]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, kid_id)},
            name=kid.name,
            manufacturer="HomeSchool",
            model="Learner",
        )

    @property
    def kid(self) -> Kid | None:
        return self.coordinator.data.kids.get(self._kid_id)

    @property
    def available(self) -> bool:
        return super().available and self.kid is not None
