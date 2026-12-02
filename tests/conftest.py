"""A fake HomeSchool for every test: Kate with an open task and a waiting one, Lucy with nothing today."""

from __future__ import annotations

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.homeschool.const import CONF_API_KEY, DOMAIN

URL = "https://school.test"
KEY = "wall-key"


def family(kate_bed: str = "Pending", dogs: str = "Todo", done_by: str | None = None) -> dict:
    return {
        "date": "2026-12-02",
        "children": [
            {
                "childId": "kid-kate", "username": "kate", "displayName": "Kate", "avatarKey": "panda",
                "points": {"balance": 40, "totalEarned": 55, "level": 1, "levelFloor": 0, "nextLevelAt": 100, "streak": 3},
                "tasks": [
                    {"id": "job-bed", "title": "Make your bed", "points": 5, "status": kate_bed},
                    {"id": "job-read", "title": "Read for 20 minutes", "points": 10, "status": "Todo"},
                ],
            },
            {
                "childId": "kid-lucy", "username": "lucy", "displayName": "Lucy", "avatarKey": "fox",
                "points": {"balance": 30, "totalEarned": 30, "level": 1, "levelFloor": 0, "nextLevelAt": 100, "streak": 0},
                "tasks": [],
            },
        ],
        "parents": [
            {
                "childId": "parent-andre", "username": None, "displayName": "Andre", "avatarKey": "fox",
                "points": {"balance": 25, "totalEarned": 25, "level": 1, "levelFloor": 0, "nextLevelAt": 100, "streak": 1},
                "tasks": [{"id": "job-run", "title": "Go for a run", "points": 15, "status": "Approved"}],
            },
        ],
        "shared": [{"id": "job-dogs", "title": "Feed the dogs", "points": 10, "status": dogs, "doneBy": done_by}],
    }


def calendar() -> dict:
    return {
        "from": "2026-12-02",
        "to": "2026-12-09",
        "people": [
            {
                "personId": "kid-kate", "name": "Kate", "role": "Child",
                "entries": [
                    {"id": "lesson-1", "start": "2099-12-02T08:00:00+02:00", "end": "2099-12-02T08:45:00+02:00",
                     "subject": "Grade 6 Maths", "title": "Fractions", "kind": "Task"},
                ],
            },
            {"personId": "kid-lucy", "name": "Lucy", "role": "Child", "entries": []},
            {"personId": "parent-andre", "name": "Andre", "role": "Parent", "entries": []},
        ],
    }


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def homeschool(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    aioclient_mock.get(f"{URL}/api/integration/family", json=family())
    aioclient_mock.get(f"{URL}/api/integration/calendar", json=calendar())
    return aioclient_mock


@pytest.fixture
def entry() -> MockConfigEntry:
    return MockConfigEntry(domain=DOMAIN, unique_id=URL, title="HomeSchool", data={"url": URL, CONF_API_KEY: KEY})
