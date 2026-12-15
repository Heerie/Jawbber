import sqlite3
from pathlib import Path

from jawbber.models import Search
from jawbber.store import Store

# What the first versions of Jawbber made.
OLD_SCHEMA = """
CREATE TABLE companies (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, domain TEXT NOT NULL UNIQUE,
    city TEXT NOT NULL DEFAULT '', sector TEXT NOT NULL DEFAULT '', role TEXT NOT NULL DEFAULT '',
    role_url TEXT NOT NULL DEFAULT '', reason TEXT NOT NULL DEFAULT '',
    included INTEGER NOT NULL DEFAULT 1, researched INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE contacts (
    id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL, name TEXT NOT NULL COLLATE NOCASE,
    title TEXT NOT NULL DEFAULT '', kind TEXT NOT NULL, email TEXT NOT NULL DEFAULT '',
    source_url TEXT NOT NULL DEFAULT '', UNIQUE (company_id, name)
);
CREATE TABLE searches (
    id INTEGER PRIMARY KEY, search TEXT NOT NULL, notes TEXT NOT NULL DEFAULT ''
);
INSERT INTO companies (name, domain, role, role_url, reason)
    VALUES ('Acme', 'acme.com', 'CV Engineer', 'https://acme.com/jobs', 'Fits.');
INSERT INTO contacts (company_id, name, kind) VALUES (1, 'Hiring team', 'hiring');
INSERT INTO searches (search, notes) VALUES (
    '{"prompt": "Geospatial Scientist, Vision Engineer", "cities": [], "limit": 50}', 'Ok.'
);
"""


def test_upgrades_a_database_from_an_earlier_version(tmp_path: Path) -> None:
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as db:
        db.executescript(OLD_SCHEMA)

    for _ in range(2):  # Opening it again changes nothing.
        store = Store(path)
        [company] = store.companies()
        assert (company.opening, company.opening_url) == ("CV Engineer", "https://acme.com/jobs")
        assert company.fit_role == "Geospatial Scientist"
        assert store.contacts()[0].role == ""
        [past] = store.past_searches(1)
        assert past.search == Search(roles=["Geospatial Scientist", "Vision Engineer"], limit=50)
        assert past.notes == "Ok."
