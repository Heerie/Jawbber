"""SQLite storage. Timestamps are UTC in ISO format, so they sort as text."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from jawbber.models import (
    Company,
    Contact,
    ContactKind,
    Email,
    EmailStatus,
    PastSearch,
    Reply,
    Search,
)

HIRING_TEAM = "Hiring team"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS companies (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL,
    domain     TEXT NOT NULL UNIQUE,
    city       TEXT NOT NULL DEFAULT '',
    sector     TEXT NOT NULL DEFAULT '',
    opening     TEXT NOT NULL DEFAULT '',
    opening_url TEXT NOT NULL DEFAULT '',
    fit_role    TEXT NOT NULL DEFAULT '',
    reason      TEXT NOT NULL DEFAULT '',
    included   INTEGER NOT NULL DEFAULT 1,
    researched INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS contacts (
    id         INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies (id) ON DELETE CASCADE,
    name       TEXT NOT NULL COLLATE NOCASE,
    title      TEXT NOT NULL DEFAULT '',
    kind       TEXT NOT NULL,
    email      TEXT NOT NULL DEFAULT '',
    source_url TEXT NOT NULL DEFAULT '',
    role       TEXT NOT NULL DEFAULT '',
    UNIQUE (company_id, name)
);
CREATE TABLE IF NOT EXISTS emails (
    id         INTEGER PRIMARY KEY,
    contact_id INTEGER NOT NULL REFERENCES contacts (id) ON DELETE CASCADE,
    address    TEXT NOT NULL,
    pattern    TEXT NOT NULL,
    subject    TEXT NOT NULL,
    status     TEXT NOT NULL,
    sent_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS replies (
    message_id  TEXT PRIMARY KEY,
    company_id  INTEGER NOT NULL REFERENCES companies (id) ON DELETE CASCADE,
    sender      TEXT NOT NULL,
    subject     TEXT NOT NULL,
    received_at TEXT NOT NULL,
    automatic   INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS patterns (
    domain  TEXT PRIMARY KEY,
    pattern TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS searches (
    id     INTEGER PRIMARY KEY,
    search TEXT NOT NULL,  -- JSON
    notes  TEXT NOT NULL DEFAULT ''
);
"""


def timestamp(moment: datetime | None = None) -> str:
    return (moment or datetime.now(UTC)).astimezone(UTC).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: Path) -> None:
        self._path = path
        with self._connect() as db:
            db.executescript(_SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self._path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    # Companies

    def companies(self) -> list[Company]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM companies ORDER BY name COLLATE NOCASE")
            return [Company(**row) for row in rows]

    def add_company(
        self,
        name: str,
        domain: str,
        *,
        city: str = "",
        sector: str = "",
        opening: str = "",
        opening_url: str = "",
        fit_role: str = "",
        reason: str = "",
        included: bool = True,
    ) -> Company | None:
        """Save a company and its hiring inbox. Returns None if the domain is already saved."""
        with self._connect() as db:
            row = db.execute(
                "INSERT INTO companies (name, domain, city, sector, opening, opening_url,"
                " fit_role, reason, included) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT (domain) DO NOTHING RETURNING *",
                (name, domain, city, sector, opening, opening_url, fit_role, reason, included),
            ).fetchone()
            if row is None:
                return None
            db.execute(
                "INSERT INTO contacts (company_id, name, kind) VALUES (?, ?, ?)",
                (row["id"], HIRING_TEAM, ContactKind.HIRING),
            )
            return Company(**row)

    def set_included(self, company_id: int, included: bool) -> None:
        with self._connect() as db:
            db.execute("UPDATE companies SET included = ? WHERE id = ?", (included, company_id))

    def mark_researched(self, company_id: int) -> None:
        with self._connect() as db:
            db.execute("UPDATE companies SET researched = 1 WHERE id = ?", (company_id,))

    # Contacts

    def contacts(self) -> list[Contact]:
        with self._connect() as db:
            return [Contact(**row) for row in db.execute("SELECT * FROM contacts ORDER BY id")]

    def save_contact(
        self,
        company_id: int,
        name: str,
        kind: ContactKind,
        *,
        title: str = "",
        email: str = "",
        source_url: str = "",
        role: str = "",
    ) -> Contact:
        """Add a contact, or fill in details that were missing from an existing one."""
        with self._connect() as db:
            row = db.execute(
                "INSERT INTO contacts (company_id, name, kind, title, email, source_url, role)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT (company_id, name) DO UPDATE SET"
                " title = COALESCE(NULLIF(title, ''), excluded.title),"
                " email = COALESCE(NULLIF(email, ''), excluded.email),"
                " source_url = COALESCE(NULLIF(source_url, ''), excluded.source_url),"
                " role = COALESCE(NULLIF(excluded.role, ''), role)"
                " RETURNING *",
                (company_id, name, kind, title, email, source_url, role),
            ).fetchone()
            return Contact(**row)

    # Emails and replies

    def emails(self) -> list[Email]:
        with self._connect() as db:
            return [Email(**row) for row in db.execute("SELECT * FROM emails ORDER BY id")]

    def add_email(self, contact_id: int, address: str, pattern: str, subject: str) -> None:
        with self._connect() as db:
            db.execute(
                "INSERT INTO emails (contact_id, address, pattern, subject, status, sent_at)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (contact_id, address, pattern, subject, EmailStatus.SENT, timestamp()),
            )

    def set_email_status(self, email_id: int, status: EmailStatus) -> None:
        with self._connect() as db:
            db.execute("UPDATE emails SET status = ? WHERE id = ?", (status, email_id))

    def replies(self) -> list[Reply]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM replies ORDER BY received_at DESC")
            return [Reply(**row) for row in rows]

    def add_reply(self, reply: Reply) -> bool:
        """Save a reply. Returns False if it was already saved."""
        with self._connect() as db:
            added = db.execute(
                "INSERT INTO replies (message_id, company_id, sender, subject, received_at,"
                " automatic) VALUES (:message_id, :company_id, :sender, :subject, :received_at,"
                " :automatic) ON CONFLICT DO NOTHING",
                reply.model_dump(),
            )
            return added.rowcount == 1

    # What works at each domain

    def patterns(self) -> dict[str, str]:
        with self._connect() as db:
            return {row["domain"]: row["pattern"] for row in db.execute("SELECT * FROM patterns")}

    def learn_pattern(self, domain: str, pattern: str) -> None:
        with self._connect() as db:
            db.execute(
                "INSERT INTO patterns (domain, pattern) VALUES (?, ?)"
                " ON CONFLICT (domain) DO UPDATE SET pattern = excluded.pattern",
                (domain, pattern),
            )

    # Searches

    def add_search(self, search: Search) -> int:
        with self._connect() as db:
            row = db.execute(
                "INSERT INTO searches (search) VALUES (?) RETURNING id", (search.model_dump_json(),)
            ).fetchone()
            return int(row["id"])

    def save_notes(self, search_id: int, notes: str) -> None:
        with self._connect() as db:
            db.execute("UPDATE searches SET notes = ? WHERE id = ?", (notes, search_id))

    def past_searches(self, limit: int) -> list[PastSearch]:
        """The latest searches, newest first."""
        with self._connect() as db:
            rows = db.execute("SELECT * FROM searches ORDER BY id DESC LIMIT ?", (limit,))
            return [
                PastSearch(search=Search.model_validate_json(row["search"]), notes=row["notes"])
                for row in rows
            ]
