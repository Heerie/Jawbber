import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import anthropic
import httpx2
import pytest

from jawbber.errors import JawbberError
from jawbber.jobs import Job
from jawbber.models import City, Search
from jawbber.scout import Scout, claude_client, verify
from jawbber.store import Store

Reply = dict[str, Any]


def tool_calls(name: str, *inputs: dict[str, str]) -> Reply:
    blocks = [
        {"type": "tool_use", "id": f"toolu_{index}", "name": name, "input": value}
        for index, value in enumerate(inputs)
    ]
    return message(blocks, "tool_use")


def message(content: list[dict[str, Any]], stop_reason: str = "end_turn") -> Reply:
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-5",
        "content": content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {
            "input_tokens": 100_000,
            "output_tokens": 1_000,
            "server_tool_use": {"web_search_requests": 2, "web_fetch_requests": 0},
        },
    }


class FakeClaude:
    """Answers the real SDK with scripted replies, and keeps the requests it received."""

    def __init__(self, *replies: Reply) -> None:
        self._replies = iter(replies)
        self.requests: list[dict[str, Any]] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(json.loads(request.content))
        return httpx2.Response(200, json=next(self._replies))

    def tool_results(self, request: int) -> list[str]:
        results = self.requests[request]["messages"][-1]["content"]
        return [
            result["content"]
            if isinstance(result["content"], str)
            else result["content"][0]["text"]
            for result in results
        ]


def client_for(handler: Callable[[httpx2.Request], httpx2.Response]) -> anthropic.Anthropic:
    transport = httpx2.MockTransport(handler)
    http_client = anthropic.DefaultHttpxClient(transport=transport)
    return anthropic.Anthropic(api_key="test", max_retries=0, http_client=http_client)


def scout_with(store: Store, claude: FakeClaude) -> Scout:
    return Scout(store, client_for(claude), "claude-opus-5-5", blocked_domains=["boss.com"])


SEARCH = Search(prompt="Space jobs", cities=[City.PUNE], limit=5)


def company(name: str, domain: str, role_url: str = "", city: City = City.PUNE) -> dict[str, str]:
    return {
        "name": name,
        "domain": domain,
        "city": city,
        "sector": "Space tech",
        "role": "Data Scientist",
        "role_url": role_url,
        "reason": "It hires data scientists.",
    }


def test_saves_companies_and_explains_rejections(store: Store, tmp_path: Path) -> None:
    claude = FakeClaude(
        tool_calls(
            "save_company",
            company("Acme", "https://www.acme.com", "javascript:alert(1)"),
            company("Acme again", "acme.com"),
            company("My boss", "boss.com"),
            company("No mail", "no-mail.com"),
            company("Elsewhere", "elsewhere.com", city=City.MUMBAI),
        ),
        message([{"type": "text", "text": "Done."}]),
    )
    resume = tmp_path / "resume.pdf"
    resume.write_bytes(b"%PDF-1.7")
    job = Job("test")
    scout_with(store, claude).find_companies(SEARCH, resume, job)

    [saved] = store.companies()
    assert (saved.name, saved.domain, saved.role_url) == ("Acme", "acme.com", "")
    assert [contact.name for contact in store.contacts()] == ["Hiring team"]
    assert (job.done, job.total) == (1, 5)
    assert store.last_search() == SEARCH
    assert store.claude_cost() == pytest.approx(2 * (0.40 + 0.02 + 0.02))

    results = claude.tool_results(1)
    assert results[0] == "Saved."
    assert "Already saved" in results[1]
    assert "doesn't want to contact" in results[2]
    assert "doesn't receive email" in results[3]
    assert "office in Pune" in results[4]


def test_request_has_the_resume_search_tool_and_strict_schema(store: Store, tmp_path: Path) -> None:
    claude = FakeClaude(message([{"type": "text", "text": "Nothing found."}]))
    resume = tmp_path / "resume.pdf"
    resume.write_bytes(b"%PDF-1.7")
    scout_with(store, claude).find_companies(SEARCH, resume, Job("test"))

    [request] = claude.requests
    assert request["model"] == "claude-opus-5-5"
    document, prompt = request["messages"][0]["content"]
    assert document["type"] == "document"
    assert "these cities, and any opening has to be based there: Pune." in prompt["text"]
    search, save = request["tools"]
    assert search["type"] == "web_search_20260318"
    assert save["strict"] is True
    assert save["input_schema"]["additionalProperties"] is False


def test_no_cities_means_all_of_them(store: Store, tmp_path: Path) -> None:
    claude = FakeClaude(
        tool_calls(
            "save_company",
            company("Acme", "acme.com", city=City.KOLKATA),
            company("Zeta", "zeta.com", city=City.DELHI_NCR),
        ),
        message([]),
    )
    search = Search(prompt="Space jobs")
    scout_with(store, claude).find_companies(search, tmp_path / "none.pdf", Job("test"))
    assert [saved.city for saved in store.companies()] == ["Kolkata", "Delhi NCR"]


def test_only_saves_published_addresses_at_the_company(store: Store) -> None:
    acme = store.add_company("Acme", "acme.com")
    assert acme
    person = {"title": "CEO", "kind": "leader", "source_url": "https://acme.com/team"}
    claude = FakeClaude(
        tool_calls(
            "save_person",
            {**person, "name": "Asha Rao", "email": ""},
            {**person, "name": "Mallory", "email": "mallory@evil.com"},
            {"name": "hiring team", "title": "", "kind": "hiring", "email": "join@acme.com",
             "source_url": ""},
        ),
        message([]),
    )  # fmt: skip
    scout_with(store, claude).find_people([acme], Job("test"))

    assert {contact.name: contact.email for contact in store.contacts()} == {
        "Hiring team": "join@acme.com",
        "Asha Rao": "",
    }
    assert store.companies()[0].researched


def test_finds_a_domain(store: Store) -> None:
    claude = FakeClaude(tool_calls("save_domain", {"domain": "acme.com"}), message([]))
    assert scout_with(store, claude).find_domain("Acme", Job("test")) == "acme.com"


def test_errors_are_readable(store: Store) -> None:
    def reject(_: httpx2.Request) -> httpx2.Response:
        error = {"type": "authentication_error", "message": "invalid x-api-key"}
        return httpx2.Response(401, json={"type": "error", "error": error})

    with pytest.raises(JawbberError, match="didn't accept your API key"):
        verify(client_for(reject), "claude-opus-5-5")

    refusal = FakeClaude(message([], "refusal"))
    with pytest.raises(JawbberError, match="declined"):
        scout_with(store, refusal).find_domain("Acme", Job("test"))


def test_connects_only_with_credentials(tmp_path: Path) -> None:
    assert claude_client("key")
    assert claude_client(None) is None
    (tmp_path / "anthropic").mkdir()  # A sign-in that was started but never finished.
    assert claude_client(None) is None
