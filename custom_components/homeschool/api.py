"""HomeSchool's integration API: one family's points and today's tasks, read and ticked with a service key."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import aiohttp


class HomeSchoolError(Exception):
    """HomeSchool could not be reached or answered with an error."""


class HomeSchoolAuthError(HomeSchoolError):
    """HomeSchool refused the key."""


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    points: int
    status: str


@dataclass(frozen=True)
class Kid:
    id: str
    name: str
    username: str | None
    balance: int
    total_earned: int
    level: int
    next_level_at: int
    streak: int
    tasks: tuple[Task, ...]


@dataclass(frozen=True)
class Family:
    date: date
    kids: dict[str, Kid]


class HomeSchoolClient:
    """Talks to `<url>/api/integration` with `Authorization: Bearer <key>`."""

    def __init__(self, session: aiohttp.ClientSession, url: str, api_key: str) -> None:
        self._session = session
        self._url = url.rstrip("/")
        self._key = api_key

    async def _request(self, method: str, path: str, json: dict | None = None) -> aiohttp.ClientResponse:
        try:
            response = await self._session.request(
                method,
                f"{self._url}{path}",
                json=json,
                headers={"Authorization": f"Bearer {self._key}"},
                timeout=aiohttp.ClientTimeout(total=15),
            )
        except (aiohttp.ClientError, TimeoutError) as err:
            raise HomeSchoolError(f"HomeSchool could not be reached: {err}") from err
        if response.status in (401, 403):
            raise HomeSchoolAuthError("HomeSchool refused the integration key")
        if response.status == 404 and path.startswith("/api/integration/family"):
            raise HomeSchoolAuthError("HomeSchool's integration is switched off (no key or family reference set)")
        return response

    async def family(self) -> Family:
        response = await self._request("GET", "/api/integration/family")
        if response.status != 200:
            raise HomeSchoolError(f"HomeSchool answered {response.status}")
        body = await response.json()
        kids = {}
        for child in body["children"]:
            points = child["points"]
            kids[child["childId"]] = Kid(
                id=child["childId"],
                name=child["displayName"],
                username=child.get("username"),
                balance=points["balance"],
                total_earned=points["totalEarned"],
                level=points["level"],
                next_level_at=points["nextLevelAt"],
                streak=points["streak"],
                tasks=tuple(
                    Task(id=t["id"], title=t["title"], points=t["points"], status=t["status"])
                    for t in child["tasks"]
                ),
            )
        return Family(date=date.fromisoformat(body["date"]), kids=kids)

    async def tick(self, kid_id: str, task_id: str, day: date) -> bool:
        """Ticks a task off for a kid. False when it was already ticked."""
        response = await self._request(
            "POST",
            f"/api/integration/children/{kid_id}/completions",
            json={"choreTaskId": task_id, "taskDate": day.isoformat()},
        )
        if response.status == 409:
            return False
        if response.status == 404:
            raise HomeSchoolError("HomeSchool does not have that task for that kid today")
        if response.status >= 400:
            raise HomeSchoolError(f"HomeSchool answered {response.status}")
        return True
