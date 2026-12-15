from datetime import UTC, datetime, timedelta

import pytest
from conftest import FakeGmail

from jawbber import outreach
from jawbber.errors import JawbberError
from jawbber.gmail import Message
from jawbber.jobs import Job
from jawbber.models import Company, Contact, ContactKind, EmailStatus
from jawbber.outreach import Outreach
from jawbber.store import Store
from jawbber.templates import Template
from jawbber.workspace import Settings


def add_company(store: Store, name: str = "Acme", **details: str) -> Company:
    details.setdefault("fit_role", "Data Scientist")
    company = store.add_company(name, f"{name.lower()}.com", **details)
    assert company
    return company


def add_leader(store: Store, company: Company, name: str = "Asha Rao") -> Contact:
    return store.save_contact(company.id, name, ContactKind.LEADER)


def send(engine: Outreach, store: Store) -> Job:
    job = Job("test")
    engine.send([contact.id for contact in store.contacts()], job)
    return job


def statuses(store: Store) -> dict[str, EmailStatus]:
    return {email.address: email.status for email in store.emails()}


def test_companies_with_openings_come_first(engine: Outreach, store: Store) -> None:
    add_company(store, "Alpha")
    add_company(store, "Zeta", opening="Vision Scientist")
    drafts = engine.plan(10)
    assert [draft.company for draft in drafts] == ["Zeta", "Alpha"]
    assert drafts[0].subject == "Application: Vision Scientist at Zeta"
    assert drafts[1].subject == "Application: Data Scientist at Alpha"
    assert drafts[0].body.startswith("Hello Zeta team,")


def test_a_recruiter_can_be_asked_about_another_role(engine: Outreach, store: Store) -> None:
    acme = add_company(store)
    recruiter = store.save_contact(acme.id, "Asha Rao", ContactKind.RECRUITER, role="ML Engineer")
    draft = engine.draft(recruiter.id)
    assert draft and draft.subject == "ML Engineer at Acme: application from Asha Rao"


def test_nothing_is_sent_until_the_email_is_written(
    engine: Outreach, store: Store, settings: Settings
) -> None:
    add_leader(store, add_company(store))
    settings.templates = {**settings.templates, ContactKind.HIRING: Template(subject="", body="")}
    with pytest.raises(JawbberError, match="Write your email to hiring teams in Templates"):
        engine.plan(10)


def test_shows_the_cooldown_and_checks_for_bounces_right_after(
    engine: Outreach, store: Store, gmail: FakeGmail, monkeypatch: pytest.MonkeyPatch
) -> None:
    pauses: list[float] = []
    monkeypatch.setattr(outreach, "PAUSE_SECONDS", (45, 45))
    monkeypatch.setattr(outreach, "_BOUNCE_SECONDS", 20)
    monkeypatch.setattr(Job, "wait", lambda job, seconds: pauses.append(seconds) is None and False)
    gmail.exists = {"careers@a.com", "careers@b.com"}
    for name in "AB":
        add_company(store, name)
    job = send(engine, store)
    assert pauses == [45, 20]  # A pause between the two, then a short wait for bounces.
    assert job.view().log[-1] == "0 new bounces, 0 new replies"


def test_plan_limits_contacts_per_company_and_skips_unticked(
    engine: Outreach, store: Store
) -> None:
    acme = add_company(store)
    for name in ("Asha Rao", "Ben Cole", "Chen Li"):
        add_leader(store, acme, name)
    other = add_company(store, "Other")
    store.set_included(other.id, False)
    assert [draft.recipient for draft in engine.plan(10)] == ["Hiring team", "Asha Rao"]


def test_retries_until_an_address_exists(engine: Outreach, store: Store, gmail: FakeGmail) -> None:
    gmail.exists = {"hr@acme.com", "asharao@acme.com"}
    add_leader(store, add_company(store))
    job = send(engine, store)
    assert gmail.recipients == [
        "careers@acme.com",
        "asha@acme.com",
        "hr@acme.com",
        "asha.rao@acme.com",
        "asharao@acme.com",
    ]
    assert (job.done, job.total) == (5, 5)


def test_gives_up_after_four_bounces(engine: Outreach, store: Store, gmail: FakeGmail) -> None:
    add_company(store)
    send(engine, store)
    assert len(gmail.sent) == 4
    assert engine.plan(10) == []


def test_tries_every_address_for_a_recruiter(
    engine: Outreach, store: Store, gmail: FakeGmail
) -> None:
    recruiter = store.save_contact(add_company(store).id, "Asha Rao", ContactKind.RECRUITER)
    engine.send([recruiter.id], Job("test"))
    assert len(gmail.sent) > 10
    assert len(set(gmail.recipients)) == len(gmail.sent)


def test_never_emails_one_address_twice(engine: Outreach, store: Store) -> None:
    acme = add_company(store)
    add_leader(store, acme, "Rahul Shah")
    first = engine.plan(10)
    assert "rahul@acme.com" in [draft.address for draft in first]
    store.add_email(store.contacts()[1].id, "rahul@acme.com", "{first}", "Hi")
    other = add_leader(store, acme, "Rahul Verma")
    draft = engine.draft(other.id)
    assert draft and draft.address == "rahul.verma@acme.com"


def test_delivered_address_teaches_the_pattern(
    engine: Outreach, store: Store, gmail: FakeGmail, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(outreach, "_BOUNCE_WINDOW", timedelta(0))
    gmail.exists = {"careers@acme.com", "asha.rao@acme.com"}
    acme = add_company(store)
    add_leader(store, acme)
    send(engine, store)
    engine.settle()
    assert statuses(store)["asha.rao@acme.com"] is EmailStatus.DELIVERED
    draft = engine.draft(add_leader(store, acme, "Ben Cole").id)
    assert draft and draft.address == "ben.cole@acme.com"


def test_stops_at_the_daily_limit(
    engine: Outreach, store: Store, settings: Settings, gmail: FakeGmail
) -> None:
    settings.daily_limit = 2
    gmail.exists = {"careers@a.com", "careers@b.com", "careers@c.com"}
    for name in "ABC":
        add_company(store, name)
    assert len(engine.plan(10)) == 2
    send(engine, store)
    assert len(gmail.sent) == 2
    assert engine.plan(10) == []


def test_never_contacts_blocked_companies(
    engine: Outreach, store: Store, settings: Settings, gmail: FakeGmail
) -> None:
    settings.blocked_domains = ["acme.com"]
    add_leader(store, add_company(store))
    assert engine.plan(10) == []
    send(engine, store)
    assert gmail.sent == []


def test_a_reply_ends_outreach_to_that_company(
    engine: Outreach, store: Store, gmail: FakeGmail
) -> None:
    gmail.exists = {"careers@acme.com"}
    acme = add_company(store)
    engine.send([store.contacts()[0].id], Job("test"))
    add_leader(store, acme)

    def message(id: str, address: str, automatic: bool) -> Message:
        return Message(id, address, address, "Re: Hi", datetime.now(UTC), automatic)

    gmail.received = [message("1", "careers@acme.com", True)]
    engine.check_inbox(Job("test"))
    assert statuses(store) == {"careers@acme.com": EmailStatus.DELIVERED}
    assert len(engine.plan(10)) == 1

    gmail.received += [message("2", "ceo@acme.com", False), message("3", "x@acme.co", False)]
    engine.check_inbox(Job("test"))
    assert [reply.message_id for reply in store.replies() if not reply.automatic] == ["2"]
    assert engine.plan(10) == []


def test_stopping_ends_the_batch(engine: Outreach, store: Store, gmail: FakeGmail) -> None:
    for name in "ABC":
        add_company(store, name)
    job = Job("test")
    job.stop()
    engine.send([contact.id for contact in store.contacts()], job)
    assert gmail.sent == []


def test_samples_go_to_the_user_and_are_not_recorded(
    engine: Outreach, store: Store, gmail: FakeGmail
) -> None:
    add_company(store)
    engine.send_samples([store.contacts()[0].id], Job("test"))
    assert gmail.recipients == ["me@gmail.com"]
    assert gmail.sent[0][1].startswith("[Sample for careers@acme.com]")
    assert store.emails() == []
