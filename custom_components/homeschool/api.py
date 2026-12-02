"""HomeSchool's integration API: one family's people, points, tasks and planned lessons, read and ticked with a service key."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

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
    done_by: str | None = None


@dataclass(frozen=True)
class Person:
    id: str
    name: str
    role: str
    username: str | None
    balance: int
    total_earned: int
    level: int
    next_level_at: int
    streak: int
    tasks: tuple[Task, ...]


# The kids kept their old name in the first version; everything that used it still works.
Kid = Person


@dataclass(frozen=True)
class Family:
    date: date
    people: dict[str, Person]
    shared: tuple[Task, ...] = ()

    @property
    def kids(self) -> dict[str, Person]:
        return self.people


@dataclass(frozen=True)
class Lesson:
    id: str
    person_id: str
    start: datetime
    end: datetime
    subject: str
    title: str
    kind: str


def _task(t: dict) -> Task:
    return Task(id=t["id"], title=t["title"], points=t["points"], status=t["status"], done_by=t.get("doneBy"))


def _person(p: dict, role: str) -> Person:
    points = p["points"]
    return Person(
        id=p["childId"],
        name=p["displayName"],
        role=role,
        username=p.get("username"),
        balance=points["balance"],
        total_earned=points["totalEarned"],
        level=points["level"],
        next_level_at=points["nextLevelAt"],
        streak=points["streak"],
        tasks=tuple(_task(t) for t in p["tasks"]),
    )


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
        people = [_person(p, "child") for p in body["children"]] + [_person(p, "parent") for p in body.get("parents", [])]
        return Family(
            date=date.fromisoformat(body["date"]),
            people={p.id: p for p in people},
            shared=tuple(_task(t) for t in body.get("shared", [])),
        )

    async def tick(self, person_id: str, task_id: str, day: date) -> bool:
        """Ticks a task off for someone (their own or a shared one). False when it was already done."""
        response = await self._request(
            "POST",
            f"/api/integration/people/{person_id}/completions",
            json={"choreTaskId": task_id, "taskDate": day.isoformat()},
        )
        if response.status == 409:
            return False
        if response.status == 404:
            raise HomeSchoolError("HomeSchool does not have that task for that person today")
        if response.status >= 400:
            raise HomeSchoolError(f"HomeSchool answered {response.status}")
        return True

    async def calendar(self, start: date, end: date) -> list[Lesson]:
        """Everyone's planned lessons from start to end (both included, at most 62 days)."""
        response = await self._request("GET", f"/api/integration/calendar?from={start.isoformat()}&to={end.isoformat()}")
        if response.status != 200:
            raise HomeSchoolError(f"HomeSchool answered {response.status} for the calendar")
        body = await response.json()
        return [
            Lesson(
                id=e["id"],
                person_id=p["personId"],
                start=datetime.fromisoformat(e["start"]),
                end=datetime.fromisoformat(e["end"]),
                subject=e["subject"],
                title=e["title"],
                kind=e["kind"],
            )
            for p in body["people"]
            for e in p["entries"]
        ]
