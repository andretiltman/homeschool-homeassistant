"""The integration end to end in Home Assistant's own test harness, against the fake HomeSchool in conftest."""

from __future__ import annotations

import pytest
from homeassistant.components.todo import DOMAIN as TODO_DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.homeschool.const import CONF_API_KEY, DOMAIN

from .conftest import KEY, URL, calendar, family


async def setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_each_kid_gets_points_tasks_left_and_a_todo_list(hass: HomeAssistant, homeschool, entry) -> None:
    await setup(hass, entry)
    points = hass.states.get("sensor.kate_points")
    assert points.state == "40"
    assert points.attributes["level"] == 1
    assert points.attributes["streak"] == 3
    assert points.attributes["total_earned"] == 55
    assert hass.states.get("sensor.lucy_points").state == "30"
    assert hass.states.get("sensor.kate_tasks_left_today").state == "1"
    assert hass.states.get("sensor.kate_tasks_left_today").attributes["waiting_for_parent"] == 1
    assert hass.states.get("todo.kate_tasks").state == "1"
    assert hass.states.get("todo.lucy_tasks").state == "0"
    assert homeschool.mock_calls[0][3]["Authorization"] == f"Bearer {KEY}"


async def test_the_todo_items_say_what_waits_for_a_parent(hass: HomeAssistant, homeschool, entry) -> None:
    await setup(hass, entry)
    result = await hass.services.async_call(
        TODO_DOMAIN, "get_items", {}, target={"entity_id": "todo.kate_tasks"}, blocking=True, return_response=True
    )
    items = {i["uid"]: i for i in result["todo.kate_tasks"]["items"]}
    assert items["job-bed"]["status"] == "completed"
    assert items["job-bed"]["description"] == "Waiting for a parent to approve in HomeSchool"
    assert items["job-read"]["status"] == "needs_action"
    assert items["job-read"]["summary"] == "Read for 20 minutes (+10)"


async def test_ticking_a_task_sends_it_to_homeschool(hass: HomeAssistant, homeschool: AiohttpClientMocker, entry) -> None:
    homeschool.post(f"{URL}/api/integration/people/kid-kate/completions", status=201, json={"id": "c1", "status": "Pending"})
    await setup(hass, entry)
    await hass.services.async_call(
        TODO_DOMAIN, "update_item", {"item": "job-read", "status": "completed"}, target={"entity_id": "todo.kate_tasks"}, blocking=True
    )
    posts = [c for c in homeschool.mock_calls if c[0] == "POST"]
    assert len(posts) == 1
    assert str(posts[0][1]) == f"{URL}/api/integration/people/kid-kate/completions"
    assert posts[0][2] == {"choreTaskId": "job-read", "taskDate": "2026-12-02"}


async def test_an_untick_is_refused_because_only_a_parent_can_undo(hass: HomeAssistant, homeschool, entry) -> None:
    await setup(hass, entry)
    with pytest.raises(HomeAssistantError, match="parent"):
        await hass.services.async_call(
            TODO_DOMAIN, "update_item", {"item": "job-bed", "status": "needs_action"}, target={"entity_id": "todo.kate_tasks"}, blocking=True
        )
    assert not [c for c in homeschool.mock_calls if c[0] == "POST"]


async def test_a_refused_key_asks_for_a_new_one(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, entry) -> None:
    aioclient_mock.get(f"{URL}/api/integration/family", status=401)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert any(flow["context"]["source"] == "reauth" for flow in hass.config_entries.flow.async_progress())


async def test_homeschool_down_retries_later(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, entry) -> None:
    aioclient_mock.get(f"{URL}/api/integration/family", status=502)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_the_config_flow_checks_the_key_and_creates_the_entry(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    aioclient_mock.get(f"{URL}/api/integration/family", status=401)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"url": f"{URL}/", CONF_API_KEY: "wrong"})
    assert result["errors"] == {"base": "invalid_auth"}

    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}/api/integration/family", json=family())
    aioclient_mock.get(f"{URL}/api/integration/calendar", json=calendar())
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"url": f"{URL}/", CONF_API_KEY: KEY})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"url": URL, CONF_API_KEY: KEY}


async def test_a_parent_gets_the_same_device_as_the_kids(hass: HomeAssistant, homeschool, entry) -> None:
    await setup(hass, entry)
    assert hass.states.get("sensor.andre_points").state == "25"
    assert hass.states.get("sensor.andre_points").attributes["role"] == "parent"
    assert hass.states.get("sensor.kate_points").attributes["role"] == "child"
    assert hass.states.get("todo.andre_tasks").state == "0"


async def test_the_family_list_credits_whoever_ticked_it(hass: HomeAssistant, homeschool: AiohttpClientMocker, entry, hass_admin_user) -> None:
    homeschool.post(f"{URL}/api/integration/people/kid-kate/completions", status=201, json={"id": "c2", "status": "Pending"})
    kate = await hass.auth.async_create_user("Kate Tiltman", group_ids=["system-users"])
    await setup(hass, entry)
    assert hass.states.get("todo.family_tasks").state == "1"

    from homeassistant.core import Context
    await hass.services.async_call(
        TODO_DOMAIN, "update_item", {"item": "job-dogs", "status": "completed"},
        target={"entity_id": "todo.family_tasks"}, blocking=True, context=Context(user_id=kate.id),
    )
    posts = [c for c in homeschool.mock_calls if c[0] == "POST"]
    assert [str(p[1]) for p in posts] == [f"{URL}/api/integration/people/kid-kate/completions"]


async def test_the_family_list_refuses_a_tick_from_someone_it_cannot_place(hass: HomeAssistant, homeschool, entry) -> None:
    stranger = await hass.auth.async_create_user("Visitor", group_ids=["system-users"])
    await setup(hass, entry)
    from homeassistant.core import Context
    with pytest.raises(HomeAssistantError, match="options"):
        await hass.services.async_call(
            TODO_DOMAIN, "update_item", {"item": "job-dogs", "status": "completed"},
            target={"entity_id": "todo.family_tasks"}, blocking=True, context=Context(user_id=stranger.id),
        )


async def test_the_options_say_who_is_who_and_are_used_for_ticks(hass: HomeAssistant, homeschool: AiohttpClientMocker, entry) -> None:
    homeschool.post(f"{URL}/api/integration/people/parent-andre/completions", status=201, json={"id": "c3", "status": "Approved"})
    dad = await hass.auth.async_create_user("Dad", group_ids=["system-users"])
    await setup(hass, entry)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"Andre": dad.id, "Kate": "-", "Lucy": "-"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {"people": {"parent-andre": dad.id}}
    await hass.async_block_till_done()

    from homeassistant.core import Context
    await hass.services.async_call(
        TODO_DOMAIN, "update_item", {"item": "job-dogs", "status": "completed"},
        target={"entity_id": "todo.family_tasks"}, blocking=True, context=Context(user_id=dad.id),
    )
    assert [str(c[1]) for c in homeschool.mock_calls if c[0] == "POST"] == [f"{URL}/api/integration/people/parent-andre/completions"]


async def test_a_done_shared_job_says_who_did_it(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, entry) -> None:
    aioclient_mock.get(f"{URL}/api/integration/family", json=family(dogs="Pending", done_by="Lucy"))
    aioclient_mock.get(f"{URL}/api/integration/calendar", json=calendar())
    await setup(hass, entry)
    result = await hass.services.async_call(
        TODO_DOMAIN, "get_items", {}, target={"entity_id": "todo.family_tasks"}, blocking=True, return_response=True
    )
    item = result["todo.family_tasks"]["items"][0]
    assert (item["status"], item["description"]) == ("completed", "Done by Lucy")


async def test_each_person_has_a_school_calendar_with_their_lessons(hass: HomeAssistant, homeschool, entry) -> None:
    await setup(hass, entry)
    state = hass.states.get("calendar.kate_school")
    assert state.attributes["message"] == "Grade 6 Maths: Fractions"
    assert hass.states.get("calendar.lucy_school").state == "off"
    assert hass.states.get("calendar.andre_school") is not None

    from datetime import datetime
    events = await hass.services.async_call(
        "calendar", "get_events",
        {"start_date_time": datetime(2099, 12, 1), "end_date_time": datetime(2099, 12, 3)},
        target={"entity_id": "calendar.kate_school"}, blocking=True, return_response=True,
    )
    assert [e["summary"] for e in events["calendar.kate_school"]["events"]] == ["Grade 6 Maths: Fractions"]
