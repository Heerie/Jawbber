from __future__ import annotations

from typing import Any

import pytest

from jawbber import gmail
from jawbber.errors import JawbberError
from jawbber.gmail import Gmail

BOUNCE = b"""\
From: Mail Delivery Subsystem <mailer-daemon@googlemail.com>
Subject: Delivery Status Notification (Failure)
X-Failed-Recipients: Careers@Acme.com

Address not found
"""
REMOTE_BOUNCE = b"""\
From: postmaster@acme.com
Subject: Undeliverable
Content-Type: multipart/report; boundary="x"

--x
Content-Type: message/delivery-status

Final-Recipient: rfc822; asha@acme.com
Action: failed
--x--
"""
DELAY = BOUNCE.replace(b"(Failure)", b"(Delay)").replace(b"Careers", b"slow")


class FakeMailbox:
    def __init__(self, *messages: bytes) -> None:
        self._messages = messages
        self.selected = ""

    def __enter__(self) -> FakeMailbox:
        return self

    def __exit__(self, *_: object) -> None: ...

    def login(self, *_: str) -> None: ...

    def list(self) -> tuple[str, list[bytes]]:
        return "OK", [
            b'(\\HasNoChildren) "/" "INBOX"',
            b'(\\All \\HasNoChildren) "/" "[Gmail]/Todos"',
        ]

    def select(self, name: str, readonly: bool) -> None:
        assert readonly
        self.selected = name

    def search(self, *_: Any) -> tuple[str, list[bytes]]:
        return "OK", [b" ".join(str(n).encode() for n in range(len(self._messages)))]

    def fetch(self, numbers: str, _: str) -> tuple[str, list[Any]]:
        messages = [self._messages[int(number)] for number in numbers.split(",")]
        return "OK", [part for message in messages for part in ((b"", message), b")")]


@pytest.fixture
def open_mailbox(monkeypatch: pytest.MonkeyPatch) -> Any:
    def use(*messages: bytes) -> FakeMailbox:
        mailbox = FakeMailbox(*messages)
        monkeypatch.setattr(gmail.imaplib, "IMAP4_SSL", lambda *_, **__: mailbox)
        return mailbox

    return use


class FakeSmtp:
    """Hangs up on sign-in, as Gmail does after a wrong password."""

    def __enter__(self) -> FakeSmtp:
        return self

    def __exit__(self, *_: object) -> None: ...

    def login(self, *_: str) -> None:
        raise gmail.smtplib.SMTPServerDisconnected("Connection unexpectedly closed")


def test_wrong_password_is_explained(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gmail.smtplib, "SMTP_SSL", lambda *_, **__: FakeSmtp())
    with pytest.raises(JawbberError, match="app password"):
        Gmail("me@gmail.com", "wrong").verify()


def test_reads_bounces_but_not_delays(open_mailbox: Any) -> None:
    mailbox = open_mailbox(BOUNCE, REMOTE_BOUNCE, DELAY)
    since = gmail.datetime(2026, 1, 1)
    bounced = Gmail("me@gmail.com", "x").bounced_since(since)
    assert bounced == {"careers@acme.com", "asha@acme.com"}
    assert mailbox.selected == '"[Gmail]/Todos"'


@pytest.mark.parametrize(
    ("headers", "automatic"),
    [
        (b"From: Asha <asha@acme.com>\nSubject: Re: Data Scientist", False),
        (b"From: Asha <asha@acme.com>\nSubject: Automatic reply: Data Scientist", True),
        (b"From: Asha <asha@acme.com>\nSubject: Hi\nAuto-Submitted: auto-replied", True),
        (b"From: no-reply@acme.com\nSubject: Hi", True),
        (b"From: HR <hr@acme.com>\nSubject: Thank you for applying to Acme", True),
    ],
)
def test_tells_people_from_machines(open_mailbox: Any, headers: bytes, automatic: bool) -> None:
    open_mailbox(headers + b"\nDate: Mon, 14 Dec 2026 10:00:00 +0530\nMessage-ID: <1>\n\n")
    [message] = Gmail("me@gmail.com", "x").received_since(gmail.datetime(2026, 1, 1), ["acme.com"])
    assert message.automatic is automatic
    assert message.received_at.isoformat() == "2026-12-14T04:30:00+00:00"
