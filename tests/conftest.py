from collections.abc import Collection
from datetime import datetime
from pathlib import Path

import keyring
import pytest
from keyring.backend import KeyringBackend

from jawbber import addresses, outreach
from jawbber.gmail import Attachment, Gmail, Message
from jawbber.outreach import Outreach
from jawbber.store import Store
from jawbber.workspace import Settings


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
def isolated(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Keep tests off the real keychain, the user's Claude sign-in, the network and the clock."""
    keyring.set_keyring(MemoryKeyring())
    for name in ("ANTHROPIC_API_KEY", "JAWBBER_GMAIL_APP_PASSWORD"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path / "anthropic"))
    monkeypatch.setattr(addresses, "accepts_mail", lambda domain: domain != "no-mail.com")
    monkeypatch.setattr(outreach, "_PAUSE_SECONDS", (0, 0))
    monkeypatch.setattr(outreach, "_SAMPLE_PAUSE_SECONDS", 0)


@pytest.fixture
def store(tmp_path: Path) -> Store:
    return Store(tmp_path / "test.db")


@pytest.fixture
def settings() -> Settings:
    return Settings(full_name="Asha Rao", target_role="Data Scientist")


@pytest.fixture
def gmail() -> FakeGmail:
    return FakeGmail()


@pytest.fixture
def engine(store: Store, settings: Settings, gmail: FakeGmail, tmp_path: Path) -> Outreach:
    resume = tmp_path / "resume.pdf"
    resume.write_bytes(b"%PDF-1.7")
    return Outreach(store, settings, gmail, resume)
