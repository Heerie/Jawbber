import json
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from jawbber.claude import Account, Claude
from jawbber.errors import JawbberError
from jawbber.jobs import Job, JobStopped
from jawbber.models import City, Profile, Search
from jawbber.scout import Scout
from jawbber.store import Store
from jawbber.workspace import Workspace

FAKE_CLAUDE = (sys.executable, str(Path(__file__).with_name("fake_claude.py")))
SEARCH = Search(roles=["Data Scientist", "ML Engineer"], cities=[City.PUNE], limit=2)


class Setup:
    """A scout whose Claude Code plays back scripted answers."""

    def __init__(self, folder: Path) -> None:
        self.workspace = Workspace(folder)
        settings = self.workspace.settings()
        self.workspace.save_settings(settings.model_copy(update={"blocked_domains": ["boss.com"]}))
        self.store = Store(self.workspace.database)
        self.claude = Claude(folder, command=FAKE_CLAUDE)
        self.scout = Scout(self.store, self.claude, self.workspace)

    def script(self, *answers: dict[str, Any] | str) -> None:
        """Answers are what Claude returns. A string makes it crash with that message."""
        (self.workspace.root / "calls.jsonl").unlink(missing_ok=True)
        replies = [a if isinstance(a, str) else {"structured_output": a} for a in answers]
        (self.workspace.root / "replies.json").write_text(json.dumps(replies))

    @property
    def calls(self) -> list[dict[str, Any]]:
        lines = (self.workspace.root / "calls.jsonl").read_text().splitlines()
        return [json.loads(line) for line in lines]


@pytest.fixture
def setup(tmp_path: Path) -> Setup:
    return Setup(tmp_path)


def companies(*names: str, notes: str = "", **changes: str) -> dict[str, Any]:
    return {
        "companies": [
            {
                "name": name,
                "domain": f"{name.lower()}.com",
                "city": City.PUNE,
                "sector": "Space tech",
                "fit_role": "ml engineer",
                "opening": "Machine Learning Engineer",
                "opening_url": "https://jobs.example.com",
                "reason": "It hires data scientists.",
                **changes,
            }
            for name in names
        ],
        "notes": notes,
    }


def person(name: str, email: str = "", company: str = "acme.com") -> dict[str, str]:
    return {
        "company": company,
        "name": name,
        "title": "CEO",
        "kind": "leader",
        "email": email,
        "source_url": "https://acme.com/team",
    }


def test_continues_one_conversation_until_it_has_enough(setup: Setup) -> None:
    setup.script(companies("Acme", "Boss"), companies("Zeta", "Extra"))
    job = Job("test")
    setup.scout.find_companies(SEARCH, job)

    assert [company.name for company in setup.store.companies()] == ["Acme", "Zeta"]
    assert setup.store.companies()[0].fit_role == "ML Engineer"
    assert (job.done, job.total) == (2, 2)
    assert "Searching for space jobs" in job.view().log

    first, second = setup.calls
    assert "They want to work as: Data Scientist; ML Engineer." in first["prompt"]
    assert "The job has to be in one of these cities: Pune." in first["prompt"]
    assert "Also:" not in first["prompt"]
    assert "--resume" not in first["options"]
    assert second["options"][-2:] == ["--resume", "chat-1"]
    assert second["prompt"].startswith("Find 1 more.")
    assert "- Boss: the job seeker doesn't want to contact this company." in second["prompt"]


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"city": City.MUMBAI}, "it isn't in Pune."),
        ({"domain": "no-mail.com"}, "no-mail.com doesn't receive email."),
        ({"domain": "linkedin.com"}, "that isn't the company's own domain."),
    ],
)
def test_explains_why_a_company_cannot_be_used(
    setup: Setup, changes: dict[str, str], reason: str
) -> None:
    setup.script(companies("Acme", **changes), companies())
    setup.scout.find_companies(SEARCH, Job("test"))
    assert setup.store.companies() == []
    assert f"- Acme: {reason}" in setup.calls[1]["prompt"]


def test_drops_links_that_are_not_web_pages(setup: Setup) -> None:
    setup.script(companies("Acme", opening_url="javascript:alert(1)"), companies())
    setup.scout.find_companies(SEARCH, Job("test"))
    assert setup.store.companies()[0].opening_url == ""


def test_no_cities_means_all_and_odd_roles_mean_the_first(setup: Setup) -> None:
    setup.script(companies("Acme", city=City.KOLKATA, fit_role="Astronaut"))
    search = Search(roles=["Data Scientist"], details="Startups only", limit=1)
    setup.scout.find_companies(search, Job("test"))
    [company] = setup.store.companies()
    assert (company.city, company.fit_role) == ("Kolkata", "Data Scientist")
    assert "Also: Startups only" in setup.calls[0]["prompt"]


def test_remembers_the_resume_and_earlier_searches(setup: Setup) -> None:
    setup.workspace.save_resume(b"%PDF-1.7")
    setup.script(
        {"summary": "Two years of satellite imagery work.", "roles": ["Data Scientist"]},
        companies("Acme", "Zeta", notes="Startup lists worked well."),
    )
    setup.scout.find_companies(SEARCH, Job("test"))
    setup.store.set_included(setup.store.companies()[1].id, False)

    setup.script(companies())
    setup.scout.find_companies(SEARCH, Job("test"))
    [call] = setup.calls  # The resume isn't read again.
    assert "Two years of satellite imagery work." in call["prompt"]
    assert "- Data Scientist; ML Engineer: Startup lists worked well." in call["prompt"]
    assert "avoid similar ones: Zeta (Space tech)." in call["prompt"]
    assert "skip: Acme, Zeta." in call["prompt"]

    setup.workspace.save_resume(b"%PDF-1.7 new")
    assert setup.workspace.profile() is None


def test_claude_gets_only_the_tools_it_needs(setup: Setup) -> None:
    setup.workspace.save_resume(b"%PDF-1.7")
    setup.script({"summary": "Data scientist.", "roles": []}, companies())
    setup.scout.find_companies(SEARCH, Job("test"))
    tools = [call["options"][call["options"].index("--tools") + 1] for call in setup.calls]
    assert tools == ["Read", "WebSearch,WebFetch"]
    assert all("--safe-mode" in call["options"] for call in setup.calls)


def test_finding_openings_needs_a_resume_and_looks_up_people(setup: Setup) -> None:
    with pytest.raises(JawbberError, match="Upload your resume"):
        setup.scout.find_openings(SEARCH, Job("test"))

    setup.workspace.save_resume(b"%PDF-1.7")
    setup.workspace.save_profile(Profile(summary="Vision work."))
    setup.script(companies("Acme"), companies(), {"people": [person("Asha Rao")]})
    job = Job("Finding companies")
    setup.scout.find_openings(SEARCH, job)
    assert [contact.name for contact in setup.store.contacts()] == ["Hiring team", "Asha Rao"]
    assert (job.label, job.done, job.total) == ("Finding people", 1, 1)


def test_reads_the_resume_once(setup: Setup) -> None:
    with pytest.raises(JawbberError, match="Add your resume"):
        setup.scout.read_resume(Job("test"))
    setup.workspace.save_resume(b"%PDF-1.7")
    setup.script({"summary": "Vision work.", "roles": ["Data Scientist", "CV Engineer"]})
    profile = setup.scout.read_resume(Job("test"))
    assert setup.workspace.profile() == profile
    assert profile.roles == ["Data Scientist", "CV Engineer"]
    assert "describe this person's background" in setup.calls[0]["prompt"]


def test_only_saves_published_addresses_at_the_company(setup: Setup) -> None:
    acme = setup.store.add_company("Acme", "acme.com", fit_role="Data Scientist")
    assert acme
    setup.script(
        {
            "people": [
                person("Asha Rao", "Asha@acme.com"),
                person("Ben Cole", "ben@evil.com"),
                person("hiring team", "join@acme.com"),
                person("Someone Else", company="other.com"),
            ]
        }
    )
    setup.scout.find_people([acme], Job("test"))
    assert "Acme (acme.com), : . For: Data Scientist." in setup.calls[0]["prompt"]
    assert {contact.name: contact.email for contact in setup.store.contacts()} == {
        "Hiring team": "join@acme.com",
        "Asha Rao": "asha@acme.com",
        "Ben Cole": "",
    }
    assert setup.store.companies()[0].researched


def test_finds_a_domain(setup: Setup) -> None:
    setup.script({"domain": "https://www.acme.com"}, {"domain": ""})
    assert setup.scout.find_domain("Acme", Job("test")) == "acme.com"
    with pytest.raises(JawbberError, match="Enter it yourself"):
        setup.scout.find_domain("Acme", Job("test"))


def test_problems_are_readable(setup: Setup) -> None:
    replies = [{"is_error": True, "result": "You've hit your limit"}, {}, "Unknown option"]
    (setup.workspace.root / "replies.json").write_text(json.dumps(replies))
    for message in ("You've hit your limit", "incomplete", "Unknown option"):
        with pytest.raises(JawbberError, match=message):
            setup.scout.find_domain("Acme", Job("test"))


def test_stopping_ends_claude_right_away(setup: Setup) -> None:
    setup.script("hang")
    job = Job("test")
    threading.Timer(1, job.stop).start()
    started = time.monotonic()
    with pytest.raises(JobStopped):
        setup.scout.find_domain("Acme", job)
    assert time.monotonic() - started < 10


def test_reports_the_account(setup: Setup, tmp_path: Path) -> None:
    assert Claude(tmp_path, command=["no-such-program"]).account() == Account(installed=False)
    assert setup.claude.account() == Account(installed=True, signed_in=False)

    account = {"loggedIn": True, "email": "me@example.com", "subscriptionType": "pro"}
    (tmp_path / "account.json").write_text(json.dumps(account))
    assert setup.claude.account() == Account(
        installed=True, signed_in=True, email="me@example.com", plan="pro"
    )
