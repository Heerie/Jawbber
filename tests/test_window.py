from collections.abc import Callable
from datetime import datetime, time, timedelta, tzinfo

import pytest
from conftest import FakeGmail
from pydantic import ValidationError

from jawbber import outreach, store
from jawbber.gmail import GmailUnreachable
from jawbber.jobs import Job
from jawbber.models import Window
from jawbber.outreach import Outreach
from jawbber.store import Store
from jawbber.workspace import Settings

MORNING = Window(start=time(8), end=time(11))
FRIDAY = datetime(2026, 12, 18)
MONDAY = datetime(2026, 12, 21)


@pytest.mark.parametrize(
    ("moment", "opening"),
    [
        (FRIDAY.replace(hour=6), FRIDAY.replace(hour=8)),
        (FRIDAY.replace(hour=9, minute=30), FRIDAY.replace(hour=9, minute=30)),
        (FRIDAY.replace(hour=11), MONDAY.replace(hour=8)),
        (FRIDAY + timedelta(days=1, hours=9), MONDAY.replace(hour=8)),
        (MONDAY.replace(hour=15), MONDAY + timedelta(days=1, hours=8)),
    ],
)
def test_opens_on_weekdays_only(moment: datetime, opening: datetime) -> None:
    assert MORNING.next_opening(moment) == opening


def test_has_to_end_after_it_starts() -> None:
    with pytest.raises(ValidationError, match="later than the start"):
        Window(start=time(11), end=time(8))


class Clock(datetime):
    """A clock that only moves when a job pauses."""

    moment = FRIDAY

    @classmethod
    def now(cls, tz: tzinfo | None = None) -> datetime:  # type: ignore[override]
        return cls.moment.astimezone(tz) if tz else cls.moment


@pytest.fixture
def during_pauses(monkeypatch: pytest.MonkeyPatch) -> list[Callable[[], None]]:
    """Things to do while a job pauses, such as the user changing their mind."""
    actions: list[Callable[[], None]] = []

    def cool_down(job: Job, seconds: float) -> bool:
        Clock.moment += timedelta(seconds=seconds)
        for action in actions:
            action()
        return job.stopped

    monkeypatch.setattr(outreach, "datetime", Clock)
    monkeypatch.setattr(store, "datetime", Clock)
    monkeypatch.setattr(outreach, "PAUSE_SECONDS", (90, 90))
    monkeypatch.setattr(Job, "cool_down", cool_down)
    return actions


def send(engine: Outreach, store: Store, start: datetime, companies: str) -> list[datetime]:
    """Send one email to each company, in the morning. Returns when each one went out."""
    Clock.moment = start
    for name in companies:
        store.add_company(name, f"{name.lower()}.com", fit_role="Data Scientist")
    engine.send([contact.id for contact in store.contacts()], Job("test"), MORNING)
    times = [datetime.fromisoformat(email.sent_at) for email in store.emails()]
    return [moment.astimezone().replace(tzinfo=None) for moment in times]


@pytest.mark.usefixtures("during_pauses")
def test_carries_on_after_the_weekend(engine: Outreach, store: Store, gmail: FakeGmail) -> None:
    gmail.exists = {f"careers@{name}.com" for name in "abc"}
    assert send(engine, store, FRIDAY.replace(hour=10, minute=59), "ABC") == [
        FRIDAY.replace(hour=10, minute=59),
        MONDAY.replace(hour=8),
        MONDAY.replace(hour=8, minute=1, second=30),
    ]


@pytest.mark.usefixtures("during_pauses")
def test_carries_on_tomorrow_at_the_daily_limit(
    engine: Outreach, store: Store, gmail: FakeGmail, settings: Settings
) -> None:
    settings.daily_limit = 1
    gmail.exists = {"careers@a.com", "careers@b.com"}
    assert send(engine, store, MONDAY.replace(hour=8), "AB") == [
        MONDAY.replace(hour=8),
        MONDAY + timedelta(days=1, hours=8),
    ]


def test_respects_changes_made_while_it_waits(
    engine: Outreach,
    store: Store,
    settings: Settings,
    during_pauses: list[Callable[[], None]],
) -> None:
    def change_mind() -> None:
        settings.blocked_domains = ["a.com"]
        store.set_included(2, False)

    during_pauses.append(change_mind)
    assert send(engine, store, MONDAY, "AB") == []


@pytest.mark.usefixtures("during_pauses")
def test_waits_for_the_internet_after_waking_up(
    engine: Outreach, store: Store, gmail: FakeGmail, monkeypatch: pytest.MonkeyPatch
) -> None:
    gmail.exists = {"careers@a.com", "careers@b.com"}
    offline = iter([True, True])
    read = gmail.bounced_since

    def bounced_since(since: datetime) -> set[str]:
        if Clock.moment.hour >= 8 and Clock.moment.date() > FRIDAY.date() and next(offline, False):
            raise GmailUnreachable("Couldn't reach Gmail.")
        return read(since)

    monkeypatch.setattr(gmail, "bounced_since", bounced_since)
    assert send(engine, store, FRIDAY.replace(hour=10, minute=59), "AB") == [
        FRIDAY.replace(hour=10, minute=59),
        MONDAY.replace(hour=8, minute=2),
    ]
