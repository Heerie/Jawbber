"""Send through Gmail, and read bounces and replies back from it."""

import email
import email.policy
import imaplib
import re
import smtplib
from collections.abc import Collection, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from email.message import EmailMessage
from email.utils import formataddr, parseaddr
from typing import NamedTuple

from jawbber.errors import JawbberError

_AUTOMATIC = re.compile(
    r"auto(matic)?[- ]?reply|out of (the )?office|application received|acknowledg"
    r"|thank(s| you) for (applying|your (application|interest|email|message))"
    r"|(we have |we've )?received your",
    re.IGNORECASE,
)
_FAILED_RECIPIENT = re.compile(rb"^Final-Recipient:\s*rfc822;\s*<?([^\s>]+)", re.I | re.M)


class GmailUnreachable(JawbberError):
    """The internet connection is down, or Gmail is."""


class Attachment(NamedTuple):
    filename: str
    pdf: bytes


class Message(NamedTuple):
    message_id: str
    sender: str
    address: str
    subject: str
    received_at: datetime
    automatic: bool


class Gmail:
    def __init__(self, address: str, app_password: str) -> None:
        self.address = address
        self._password = app_password.replace(" ", "")

    def verify(self) -> None:
        """Raise if Gmail doesn't accept the address and app password."""
        with self._smtp(), self._mailbox():
            pass

    def send(
        self, sender_name: str, to: str, subject: str, body: str, attachment: Attachment
    ) -> None:
        message = EmailMessage()
        message["From"] = formataddr((sender_name, self.address))
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        message.add_attachment(
            attachment.pdf, maintype="application", subtype="pdf", filename=attachment.filename
        )
        with self._smtp() as smtp:
            smtp.send_message(message)

    def bounced_since(self, since: datetime) -> set[str]:
        """Addresses that mail servers have rejected."""
        bounced: set[str] = set()
        with self._mailbox() as mailbox:
            query = f'(OR FROM "mailer-daemon" FROM "postmaster") SINCE {since:%d-%b-%Y}'
            # The start is enough: a notice can end with a copy of the email and its attachment.
            for raw in _fetch(mailbox, query, "(BODY.PEEK[]<0.50000>)"):
                notice = email.message_from_bytes(raw, policy=email.policy.default)
                if "delay" in str(notice["Subject"]).lower():
                    continue  # Gmail is still trying.
                header = str(notice["X-Failed-Recipients"] or "")
                found = [match.decode() for match in _FAILED_RECIPIENT.findall(raw)]
                bounced.update(a.strip().lower() for a in [*header.split(","), *found] if a.strip())
        return bounced

    def received_since(self, since: datetime, domains: Collection[str]) -> list[Message]:
        """Messages from anyone at these domains."""
        messages = []
        with self._mailbox() as mailbox:
            for domain in domains:
                query = f'FROM "@{domain}" SINCE {since:%d-%b-%Y}'
                for raw in _fetch(mailbox, query, "(BODY.PEEK[HEADER])"):
                    messages.append(_parse(raw))
        return messages

    @contextmanager
    def _smtp(self) -> Iterator[smtplib.SMTP_SSL]:
        with _readable_errors(), smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
            try:
                smtp.login(self.address, self._password)
            except (smtplib.SMTPAuthenticationError, smtplib.SMTPServerDisconnected) as error:
                # Gmail refuses a wrong password, or just hangs up.
                raise JawbberError(
                    "Gmail didn't accept that. Use an app password, not your normal password."
                ) from error
            yield smtp

    @contextmanager
    def _mailbox(self) -> Iterator[imaplib.IMAP4_SSL]:
        with _readable_errors(), imaplib.IMAP4_SSL("imap.gmail.com", timeout=30) as mailbox:
            mailbox.login(self.address, self._password)
            mailbox.select(_all_mail(mailbox), readonly=True)
            yield mailbox


def _all_mail(mailbox: imaplib.IMAP4_SSL) -> str:
    r"""Gmail translates folder names, so find "All Mail" by its \All flag."""
    _, folders = mailbox.list()
    for folder in folders:
        if isinstance(folder, bytes) and rb"\All" in folder:
            return '"' + folder.decode().split('"')[-2] + '"'
    return "INBOX"


def _fetch(mailbox: imaplib.IMAP4_SSL, query: str, parts: str) -> Iterator[bytes]:
    _, found = mailbox.search(None, query)
    if numbers := found[0].split():
        _, data = mailbox.fetch(b",".join(numbers).decode(), parts)
        yield from (part[1] for part in data if isinstance(part, tuple))


def _parse(raw: bytes) -> Message:
    headers = email.message_from_bytes(raw, policy=email.policy.default)
    sender, subject = str(headers["From"] or ""), str(headers["Subject"] or "")
    address = parseaddr(sender)[1].lower()
    sent = getattr(headers["Date"], "datetime", None) or datetime.now(UTC)
    return Message(
        message_id=str(headers["Message-ID"] or f"{address} {sent.isoformat()}").strip(),
        sender=sender,
        address=address,
        subject=subject,
        received_at=sent.astimezone(UTC),
        automatic=(
            str(headers["Auto-Submitted"] or "no").lower() != "no"
            or re.match(r"no-?reply|do-?not-?reply", address) is not None
            or _AUTOMATIC.search(subject) is not None
        ),
    )


@contextmanager
def _readable_errors() -> Iterator[None]:
    try:
        yield
    except (smtplib.SMTPException, imaplib.IMAP4.error) as error:
        raise JawbberError(f"Gmail returned an error: {error}") from error
    except OSError as error:
        raise GmailUnreachable("Couldn't reach Gmail. Check your internet connection.") from error
