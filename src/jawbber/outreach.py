"""Decide who to email next and at which address, send, and learn from what bounces.

Nobody's address is known for certain, so each contact has a list of likely ones. Jawbber emails
the likeliest. If it bounces, the next one is tried, until one sticks: the person gets one email.
"""

import random
from collections import defaultdict, deque
from collections.abc import Callable
from datetime import UTC, datetime, time, timedelta
from functools import cached_property
from pathlib import Path

from jawbber.addresses import Guess, belongs_to, inbox_guesses, name_parts, person_guesses
from jawbber.errors import JawbberError
from jawbber.gmail import Attachment, Gmail, GmailUnreachable
from jawbber.jobs import Job
from jawbber.models import (
    Company,
    Contact,
    ContactKind,
    Draft,
    Email,
    EmailStatus,
    Reply,
    Window,
)
from jawbber.store import HIRING_TEAM, Store, timestamp
from jawbber.workspace import Settings

_MAX_GUESSES = 4  # Per contact. Recruiters are looked up by hand, so every guess is tried.
_CONTACTS_PER_COMPANY = 2  # Per batch, so a company isn't emailed all at once.
PAUSE_SECONDS = (45, 120)  # Between emails, like a person sending them.
_SAMPLE_PAUSE_SECONDS = 3
_BOUNCE_SECONDS = 20  # Most mail servers reject an unknown address within seconds.
_RECIPIENTS = {
    ContactKind.LEADER: "leaders",
    ContactKind.HIRING: "hiring teams",
    ContactKind.RECRUITER: "recruiters",
}
_BOUNCE_WINDOW = timedelta(hours=1)  # No bounce by then counts as delivered.


class Outreach:
    def __init__(
        self, store: Store, read_settings: Callable[[], Settings], gmail: Gmail, resume: Path
    ) -> None:
        self._store = store
        # Read each time, because a batch can wait for days and settings can change meanwhile.
        self._read_settings = read_settings
        self._gmail = gmail
        self._resume = resume

    def plan(self, size: int, *, scheduled: bool = False) -> list[Draft]:
        """Draft the next batch: companies with an opening first, and a few people at each.

        A scheduled batch can be bigger than what's left of today's limit. It carries on tomorrow.
        """
        history = _History(self._store)
        contacts = defaultdict(list)
        for contact in history.contacts.values():
            contacts[contact.company_id].append(contact)

        companies = [company for company in history.companies.values() if company.included]
        companies.sort(key=lambda company: not company.opening)
        if not scheduled:
            size = min(size, self._left_today(history))

        drafts: list[Draft] = []
        planned: set[str] = set()
        for company in companies:
            chosen = 0
            for contact in contacts[company.id]:
                if len(drafts) == size:
                    return drafts
                draft = self._draft(contact, history)
                if chosen < _CONTACTS_PER_COMPANY and draft and draft.address not in planned:
                    drafts.append(draft)
                    planned.add(draft.address)
                    chosen += 1
        return drafts

    def draft(self, contact_id: int) -> Draft | None:
        """Draft the next email to a contact. None if they were reached or no address is left."""
        history = _History(self._store)
        contact = history.contacts.get(contact_id)
        return self._draft(contact, history) if contact else None

    def send(self, contact_ids: list[int], job: Job, window: Window | None = None) -> None:
        """Email these contacts one by one, retrying at the next address whenever one bounces.

        With a window, emails only go out inside it, for as many weekdays as the batch needs.
        """
        queue = deque(contact_ids)
        job.total = len(queue)
        job.pace = sum(PAUSE_SECONDS) / 2
        while queue:
            if window:
                self._wait_for(window, job)
            elif not self._left_today(_History(self._store)):
                job.log("Reached today's limit. Send the rest tomorrow.")
                break
            if job.stopped:
                return
            draft = self.draft(queue.popleft())
            job.done += 1
            if draft is None:
                continue
            self._send(draft, draft.address, draft.subject)
            self._store.add_email(draft.contact_id, draft.address, draft.pattern, draft.subject)
            job.log(f"Sent to {draft.address}")
            # Between emails, pause like a person would. After the last, wait just for bounces.
            if job.cool_down(random.uniform(*PAUSE_SECONDS) if queue else _BOUNCE_SECONDS):
                return
            for email in self.settle():
                job.log(f"{email.address} doesn't exist")
                if email.contact_id in contact_ids and self.draft(email.contact_id):
                    queue.append(email.contact_id)
                    job.total += 1
        self.check_inbox(job)

    def _wait_for(self, window: Window, job: Job) -> None:
        """Wait until the window is open and the daily limit has room. Returns early if stopped."""
        now = earliest = datetime.now()
        if not self._left_today(_History(self._store)):
            earliest = datetime.combine(now.date() + timedelta(days=1), time.min)
        opening = window.next_opening(earliest)
        if opening <= now:
            return
        job.log(f"Waiting until {opening:%A, %H:%M}")
        job.cool_down((opening - now).total_seconds())

        # Someone may have replied meanwhile. A computer that just woke up may not be online yet.
        while not job.stopped:
            try:
                return self.check_inbox(job)
            except GmailUnreachable:
                job.log("Couldn't reach Gmail. Trying again in a minute.")
                job.cool_down(60)

    def send_samples(self, contact_ids: list[int], job: Job) -> None:
        """Send these emails to the user instead, to show exactly what would go out."""
        job.total = len(contact_ids)
        for contact_id in contact_ids:
            if draft := self.draft(contact_id):
                self._send(
                    draft, self._gmail.address, f"[Sample for {draft.address}] {draft.subject}"
                )
                job.log(f"Sent you the email for {draft.address}")
            job.done += 1
            if job.cool_down(_SAMPLE_PAUSE_SECONDS):
                return

    def check_inbox(self, job: Job) -> None:
        """Look for bounces and replies."""
        bounced = self.settle()
        replies = self._collect_replies()
        for reply in replies:
            job.log(f"{'Automatic reply' if reply.automatic else 'Reply'} from {reply.sender}")
        job.log(f"{len(bounced)} new bounces, {len(replies)} new replies")

    def settle(self) -> list[Email]:
        """Mark emails that bounced, or that have had time to bounce and didn't.

        Returns the ones that bounced.
        """
        waiting = [e for e in self._store.emails() if e.status is EmailStatus.SENT]
        if not waiting:
            return []
        first_sent = datetime.fromisoformat(waiting[0].sent_at)
        rejected = self._gmail.bounced_since(first_sent - timedelta(days=1))

        bounced = []
        for email in waiting:
            if email.address in rejected:
                self._store.set_email_status(email.id, EmailStatus.BOUNCED)
                bounced.append(email)
            elif datetime.now(UTC) - datetime.fromisoformat(email.sent_at) > _BOUNCE_WINDOW:
                self._mark_delivered(email)
        return bounced

    def _collect_replies(self) -> list[Reply]:
        history = _History(self._store)
        if not history.emails:
            return []
        first_sent: dict[int, datetime] = {}
        for email in history.emails:
            company_id = history.contacts[email.contact_id].company_id
            first_sent.setdefault(company_id, datetime.fromisoformat(email.sent_at))

        domains = {history.companies[company_id].domain: company_id for company_id in first_sent}
        new = []
        for message in self._gmail.received_since(min(first_sent.values()), domains):
            company_id = next(
                (id for domain, id in domains.items() if belongs_to(message.address, domain)), 0
            )
            if not company_id or message.received_at < first_sent[company_id]:
                continue
            reply = Reply(
                message_id=message.message_id,
                company_id=company_id,
                sender=message.sender,
                subject=message.subject,
                received_at=timestamp(message.received_at),
                automatic=message.automatic,
            )
            if self._store.add_reply(reply):
                new.append(reply)
            for email in history.emails:
                if email.address == message.address and email.status is EmailStatus.SENT:
                    self._mark_delivered(email)
        return new

    def _mark_delivered(self, email: Email) -> None:
        self._store.set_email_status(email.id, EmailStatus.DELIVERED)
        if email.pattern.startswith("{"):
            self._store.learn_pattern(email.address.rsplit("@", 1)[1], email.pattern)

    def _left_today(self, history: "_History") -> int:
        midnight = timestamp(datetime.now().astimezone().replace(hour=0, minute=0, second=0))
        sent = sum(email.sent_at >= midnight for email in history.emails)
        return max(self._read_settings().daily_limit - sent, 0)

    def _draft(self, contact: Contact, history: "_History") -> Draft | None:
        settings, company = self._read_settings(), history.companies[contact.company_id]
        if any(belongs_to(company.domain, blocked) for blocked in settings.blocked_domains):
            return None
        # Recruiters were added by hand, so they don't depend on the company's tick.
        if not company.included and contact.kind is not ContactKind.RECRUITER:
            return None
        guess = history.next_guess(contact)
        if guess is None:
            return None

        template = settings.templates[contact.kind]
        if not template.written:
            raise JawbberError(
                f"Write your email to {_RECIPIENTS[contact.kind]} in Templates first."
            )
        shared = contact.name == HIRING_TEAM
        subject, body = template.render(
            {
                "first_name": f"{company.name} team" if shared else name_parts(contact.name)[0],
                "company": company.name,
                "role": contact.role or company.opening or company.fit_role,
                "sender_name": settings.full_name,
                "phone": settings.phone,
                "link": settings.link,
            }
        )
        return Draft(
            contact_id=contact.id,
            company=company.name,
            recipient=contact.name,
            kind=contact.kind,
            address=guess.address,
            pattern=guess.pattern,
            subject=subject,
            body=body,
        )

    def _send(self, draft: Draft, to: str, subject: str) -> None:
        if not self._resume.exists():
            raise JawbberError("Add your resume in Settings first.")
        sender_name = self._read_settings().full_name
        filename = f"{sender_name} Resume.pdf".replace(" ", "_")
        self._gmail.send(
            sender_name=sender_name,
            to=to,
            subject=subject,
            body=draft.body,
            attachment=Attachment(filename, self._resume.read_bytes()),
        )


class _History:
    """Everything sent so far, and what it says about where to send next."""

    def __init__(self, store: Store) -> None:
        self.companies: dict[int, Company] = {company.id: company for company in store.companies()}
        self.contacts: dict[int, Contact] = {contact.id: contact for contact in store.contacts()}
        self.emails = store.emails()
        self._patterns = store.patterns()
        self._answered = {reply.company_id for reply in store.replies() if not reply.automatic}

    @cached_property
    def _emails_by_contact(self) -> dict[int, list[Email]]:
        emails = defaultdict(list)
        for email in self.emails:
            emails[email.contact_id].append(email)
        return emails

    @cached_property
    def _failed_patterns(self) -> dict[int, set[str]]:
        """Patterns that bounced, by company."""
        failed = defaultdict(set)
        for email in self.emails:
            if email.status is EmailStatus.BOUNCED:
                failed[self.contacts[email.contact_id].company_id].add(email.pattern)
        return failed

    def next_guess(self, contact: Contact) -> Guess | None:
        """The next address to try. None if the contact was reached or the company answered."""
        sent = self._emails_by_contact.get(contact.id, [])
        reached = any(email.status is not EmailStatus.BOUNCED for email in sent)
        if reached or contact.company_id in self._answered:
            return None
        if len(sent) >= _MAX_GUESSES and contact.kind is not ContactKind.RECRUITER:
            return None

        tried = {email.address for email in self.emails}
        return next((guess for guess in self._guesses(contact) if guess.address not in tried), None)

    def _guesses(self, contact: Contact) -> list[Guess]:
        domain = self.companies[contact.company_id].domain
        published = [Guess(contact.email, "published")] if contact.email else []
        if contact.name == HIRING_TEAM:
            return [*published, *inbox_guesses(domain)]
        failed = self._failed_patterns.get(contact.company_id, set())
        return [
            *published,
            *person_guesses(contact.name, domain, self._patterns.get(domain), failed),
        ]
