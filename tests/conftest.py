from collections.abc import Collection
from datetime import datetime
from pathlib import Path

import keyring
import pytest
from keyring.backend import KeyringBackend

from jawbber import addresses, outreach
from jawbber.gmail import Attachment, Gmail, Message
from jawbber.models import ContactKind
from jawbber.outreach import Outreach
from jawbber.store import Store
from jawbber.templates import Template
from jawbber.workspace import Settings

TEMPLATES = {
    ContactKind.LEADER: Template(subject="{role} at {company}?", body="Hi {first_name},\n\nHello."),
    ContactKind.HIRING: Template(
        subject="Application: {role} at {company}", body="Hello {first_name},\n\nHello."
    ),
    ContactKind.RECRUITER: Template(
        subject="{role} at {company}: application from {sender_name}", body="Hi {first_name}"
    ),
}


class MemoryKeyring(KeyringBackend):
    priority = 1

    def __init__(self) -> None:
        super().__init__()
        self._passwords: dict[tuple[str, str], str] = {}

    def get_password(self, service: str, username: str) -> str | None:
        return self._passwords.get((service, username))

    def set_password(self, service: str, username: str, password: str) -> None:
        self._passwords[service, username] = password


class FakeGmail(Gmail):
    """Records what would be sent, and bounces any address that isn't in `exists`."""

    def __init__(self, exists: Collection[str] = ()) -> None:
        super().__init__("me@gmail.com", "app password")
        self.exists = exists
        self.sent: list[tuple[str, str, str]] = []
        self.received: list[Message] = []

    def verify(self) -> None:
        pass

    def send(
        self, sender_name: str, to: str, subject: str, body: str, attachment: Attachment
    ) -> None:
        self.sent.append((to, subject, body))

    def bounced_since(self, since: datetime) -> set[str]:
        return {to for to, _, _ in self.sent if to not in self.exists}

    def received_since(self, since: datetime, domains: Collection[str]) -> list[Message]:
        return self.received

    @property
    def recipients(self) -> list[str]:
        return [to for to, _, _ in self.sent]


@pytest.fixture(autouse=True)
def isolated(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep tests off the real keychain, the network and the clock."""
    keyring.set_keyring(MemoryKeyring())
    monkeypatch.delenv("JAWBBER_GMAIL_APP_PASSWORD", raising=False)
    monkeypatch.setattr(addresses, "accepts_mail", lambda domain: domain != "no-mail.com")
    monkeypatch.setattr(outreach, "PAUSE_SECONDS", (0, 0))
    monkeypatch.setattr(outreach, "_SAMPLE_PAUSE_SECONDS", 0)
    monkeypatch.setattr(outreach, "_BOUNCE_SECONDS", 0)


@pytest.fixture
def store(tmp_path: Path) -> Store:
    return Store(tmp_path / "test.db")


@pytest.fixture
def settings() -> Settings:
    return Settings(full_name="Asha Rao", templates=TEMPLATES)


@pytest.fixture
def gmail() -> FakeGmail:
    return FakeGmail()


@pytest.fixture
def engine(store: Store, settings: Settings, gmail: FakeGmail, tmp_path: Path) -> Outreach:
    resume = tmp_path / "resume.pdf"
    resume.write_bytes(b"%PDF-1.7")
    return Outreach(store, lambda: settings, gmail, resume)
