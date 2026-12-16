import sys
import time
from pathlib import Path

import pytest
from conftest import TEMPLATES, FakeGmail
from fastapi.testclient import TestClient

from jawbber import api
from jawbber.api import Lane, Services, create_app
from jawbber.claude import Claude
from jawbber.errors import JawbberError
from jawbber.gmail import Gmail
from jawbber.workspace import Workspace

ORIGIN = "http://127.0.0.1:8765"


class FakeServices(Services):
    def __init__(self, workspace: Workspace, gmail: FakeGmail) -> None:
        super().__init__(workspace)
        self._gmail = gmail

    def gmail(self) -> Gmail:
        return self._gmail

    def claude(self) -> Claude:
        fake = str(Path(__file__).with_name("fake_claude.py"))
        return Claude(self.workspace.root, command=[sys.executable, fake])


@pytest.fixture
def services(tmp_path: Path, gmail: FakeGmail) -> FakeServices:
    return FakeServices(Workspace(tmp_path), gmail)


@pytest.fixture
def client(services: FakeServices) -> TestClient:
    return TestClient(create_app(services, 8765), base_url=ORIGIN, headers={"Origin": ORIGIN})


def set_up(client: TestClient) -> None:
    settings = client.get("/api/settings").json()["settings"]
    settings["full_name"] = "Asha Rao"
    settings["templates"] = {kind: template.model_dump() for kind, template in TEMPLATES.items()}
    assert client.put("/api/settings", json=settings).status_code == 200
    assert client.put("/api/resume", content=b"%PDF-1.7").status_code == 200


def wait_for_mail(client: TestClient) -> dict[str, object]:
    for _ in range(200):
        job: dict[str, object] = client.get("/api/jobs").json()["mail"]
        if not job["running"]:
            return job
        time.sleep(0.01)
    raise AssertionError("The job didn't finish")


@pytest.mark.parametrize(
    "headers",
    [
        {"Origin": "https://evil.com"},
        {"Origin": "http://localhost:3000"},
        {"Origin": "http://evil.com:8765", "Host": "evil.com:8765"},
    ],
)
def test_other_websites_cannot_use_the_api(client: TestClient, headers: dict[str, str]) -> None:
    body = {"contact_ids": [1]}
    assert client.post("/api/batches", json=body, headers=headers).status_code == 403


def test_changes_need_an_origin_and_reads_need_the_right_host(services: FakeServices) -> None:
    bare = TestClient(create_app(services, 8765), base_url=ORIGIN)
    assert bare.post("/api/inbox/check").status_code == 403
    assert bare.get("/api/settings", headers={"Host": "evil.com"}).status_code == 403
    assert bare.get("/api/settings").status_code == 200


def test_setup_is_reported(
    client: TestClient, gmail: FakeGmail, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(api, "Gmail", lambda *_: gmail)
    setup = client.get("/api/settings").json()["setup"]
    assert setup == {"gmail": False, "name": False, "resume": False}

    set_up(client)
    account = {"address": "me@gmail.com", "app_password": "abcd efgh"}
    view = client.put("/api/gmail", json=account).json()
    assert view["setup"] == {"gmail": True, "name": True, "resume": True}
    assert "abcd" not in client.get("/api/settings").text


def test_settings_are_checked(client: TestClient) -> None:
    settings = client.get("/api/settings").json()["settings"]
    view = client.put("/api/settings", json=settings | {"blocked_domains": ["www.Boss.com"]})
    assert view.json()["settings"]["blocked_domains"] == ["boss.com"]

    bad = client.put("/api/settings", json=settings | {"blocked_domains": ["my boss"]})
    assert (bad.status_code, "my boss" in bad.json()["detail"]) == (400, True)
    assert client.put("/api/settings", json=settings | {"daily_limit": 500}).status_code == 422
    assert client.put("/api/resume", content=b"not a pdf").status_code == 400


def test_searches_only_cover_the_listed_cities(client: TestClient) -> None:
    assert "Delhi NCR" in client.get("/api/settings").json()["cities"]
    search = {"roles": ["Data Scientist"], "cities": ["Pune", "London"]}
    assert client.post("/api/searches", json=search).status_code == 422
    search = {"roles": [], "cities": ["Pune"]}
    assert client.post("/api/searches", json=search).status_code == 422


def test_searching_needs_a_resume_and_a_claude_account(client: TestClient) -> None:
    assert client.get("/api/claude").json()["signed_in"] is False
    search = {"roles": ["Data Scientist"]}
    response = client.post("/api/searches", json=search)
    assert (response.status_code, "Upload your resume" in response.json()["detail"]) == (400, True)

    client.put("/api/resume", content=b"%PDF-1.7")
    response = client.post("/api/searches", json=search)
    assert (response.status_code, "Connect Claude" in response.json()["detail"]) == (400, True)


def test_resume_reading_can_be_corrected(client: TestClient) -> None:
    assert client.get("/api/profile").json() is None
    profile = {"summary": "Builds vision models.", "roles": ["Data Scientist"]}
    assert client.put("/api/profile", json=profile).json() == profile
    assert client.get("/api/profile").json() == profile
    assert client.put("/api/profile", json={"summary": ""}).status_code == 422


def test_review_then_send(client: TestClient, services: FakeServices, gmail: FakeGmail) -> None:
    gmail.exists = {"careers@acme.com"}
    services.store.add_company("Acme", "acme.com")
    assert client.get("/api/drafts").status_code == 400  # The name is missing.

    set_up(client)
    [draft] = client.get("/api/drafts").json()
    assert draft["address"] == "careers@acme.com"
    assert client.post("/api/batches", json={"contact_ids": [draft["contact_id"]]}).is_success
    assert wait_for_mail(client)["error"] == ""
    assert gmail.sent == [("careers@acme.com", draft["subject"], draft["body"])]
    assert client.get("/api/drafts").json() == []
    assert client.delete("/api/jobs/mail").status_code == 204
    assert client.get("/api/jobs").json() == {"research": None, "mail": None}

    dashboard = client.get("/api/dashboard").json()
    assert dashboard["companies"][0]["status"] == "sent"
    assert dashboard["emails"][0]["recipient"] == "Hiring team"


def test_recruiters_at_a_known_domain(client: TestClient, services: FakeServices) -> None:
    set_up(client)
    recruiter = {"name": "Priya Nair", "company": "Acme", "role": "Analyst", "domain": "acme.com"}
    draft = client.post("/api/recruiters", json=recruiter).json()
    assert draft["address"] == "priya@acme.com"
    assert draft["subject"].startswith("Analyst at Acme")
    assert client.get("/api/drafts").json() == []  # Batches leave recruiters' companies out.


def test_blocked_companies_cannot_be_added(client: TestClient) -> None:
    set_up(client)
    settings = client.get("/api/settings").json()["settings"]
    client.put("/api/settings", json=settings | {"blocked_domains": ["boss.com"]})
    recruiter = {"name": "Priya Nair", "company": "Boss", "role": "Analyst", "domain": "boss.com"}
    response = client.post("/api/recruiters", json=recruiter)
    assert (response.status_code, "never-contact" in response.json()["detail"]) == (400, True)


def test_sending_reports_the_cooldown(client: TestClient) -> None:
    assert client.get("/api/settings").json()["pause_seconds"] == [45, 120]


def test_scheduling_a_batch(client: TestClient, services: FakeServices) -> None:
    set_up(client)
    services.store.add_company("Acme", "acme.com")
    contact = services.store.contacts()[0].id
    for _ in range(40):  # Today's limit is used up, so only a scheduled batch can be planned.
        services.store.add_email(contact, "old@acme.com", "published", "Hi")
    services.store.add_company("Zeta", "zeta.com")
    assert client.get("/api/drafts").json() == []
    [draft] = client.get("/api/drafts?scheduled=true").json()

    batch = {"contact_ids": [draft["contact_id"]], "window": {"start": "11:00", "end": "08:00"}}
    assert client.post("/api/batches", json=batch).status_code == 422
    batch["window"] = {"start": "08:00", "end": "11:00"}
    assert client.post("/api/batches", json=batch).is_success
    client.delete("/api/jobs/mail")

    settings = client.get("/api/settings").json()["settings"]
    assert settings["send_window"] == {"start": "08:00:00", "end": "11:00:00"}
    old_page = settings | {"send_window": None}
    saved = client.put("/api/settings", json=old_page).json()["settings"]
    assert saved["send_window"] == settings["send_window"]


def test_a_waiting_batch_does_not_block_research(services: FakeServices) -> None:
    mail, research = services.jobs[Lane.MAIL], services.jobs[Lane.RESEARCH]
    mail.start("Sending emails", lambda job: job.wait(30))
    research.start("Finding companies", lambda job: None)
    with pytest.raises(JawbberError, match="Sending emails"):
        mail.start("Checking your inbox", lambda job: None)
    mail.end()
