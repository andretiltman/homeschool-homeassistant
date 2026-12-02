"""Per kid: today's tasks as a to-do list. Ticking one sends it to HomeSchool for a parent to approve."""

from __future__ import annotations

from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntity, TodoListEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import HomeSchoolError
from .const import STATUS_APPROVED, STATUS_PENDING, STATUS_REJECTED
from .coordinator import HomeSchoolConfigEntry, HomeSchoolCoordinator
from .entity import HomeSchoolKidEntity

_NOTES = {
    STATUS_PENDING: "Waiting for a parent to approve in HomeSchool",
    STATUS_APPROVED: "Approved",
    STATUS_REJECTED: "Try again",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: HomeSchoolConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    known: set[str] = set()

    def add_new_kids() -> None:
        new = [kid_id for kid_id in coordinator.data.kids if kid_id not in known]
        known.update(new)
        async_add_entities(TasksTodo(coordinator, kid_id) for kid_id in new)

    add_new_kids()
    entry.async_on_unload(coordinator.async_add_listener(add_new_kids))


class TasksTodo(HomeSchoolKidEntity, TodoListEntity):
    _attr_translation_key = "tasks"
    _attr_supported_features = TodoListEntityFeature.UPDATE_TODO_ITEM

    def __init__(self, coordinator: HomeSchoolCoordinator, kid_id: str) -> None:
        super().__init__(coordinator, kid_id, "tasks")

    @property
    def todo_items(self) -> list[TodoItem] | None:
        kid = self.kid
        if kid is None:
            return None
        return [
            TodoItem(
                uid=task.id,
                summary=f"{task.title} (+{task.points})",
                status=TodoItemStatus.COMPLETED if task.status in (STATUS_PENDING, STATUS_APPROVED) else TodoItemStatus.NEEDS_ACTION,
                description=_NOTES.get(task.status),
            )
            for task in kid.tasks
        ]

    async def async_update_todo_item(self, item: TodoItem) -> None:
        kid = self.kid
        task = next((t for t in kid.tasks if t.id == item.uid), None) if kid else None
        if task is None:
            raise HomeAssistantError("That task isn't on today's list any more")
        ticked = task.status in (STATUS_PENDING, STATUS_APPROVED)
        if item.status == TodoItemStatus.COMPLETED and not ticked:
            try:
                await self.coordinator.client.tick(kid.id, task.id, self.coordinator.data.date)
            except HomeSchoolError as err:
                raise HomeAssistantError(str(err)) from err
            await self.coordinator.async_request_refresh()
        elif item.status == TodoItemStatus.NEEDS_ACTION and ticked:
            raise HomeAssistantError("A tick can only be undone by a parent in HomeSchool")
        elif item.summary and item.summary != f"{task.title} (+{task.points})":
            raise HomeAssistantError("Tasks are edited in HomeSchool")
