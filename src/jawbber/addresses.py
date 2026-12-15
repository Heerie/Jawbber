"""Work out which address a person probably has, and which domains can receive email."""

import re
import unicodedata
from collections.abc import Collection
from functools import lru_cache
from typing import NamedTuple

import dns.exception
import dns.resolver

# Most common first. {f} and {l} are initials.
_NAME_PATTERNS = (
    "{first}", "{first}.{last}", "{first}{last}", "{f}{last}", "{f}.{last}", "{first}_{last}",
    "{first}{l}", "{first}.{l}", "{last}.{first}", "{last}{first}", "{last}", "{last}{f}",
    "{last}.{f}", "{first}-{last}", "{last}_{first}",
)  # fmt: skip
_MIDDLE_NAME_PATTERNS = (
    "{first}{middle}", "{first}.{middle}", "{first}{middle}{last}", "{first}.{middle}.{last}",
)  # fmt: skip
_SHARED_INBOXES = ("careers", "hr", "jobs", "talent", "people", "hiring")

# A name can collide with a shared inbox: Priya Raman's initials are pr@.
_RESERVED = {
    *_SHARED_INBOXES, "accounts", "admin", "all", "billing", "contact", "design", "dev", "finance",
    "hello", "help", "info", "legal", "marketing", "media", "office", "press", "sales", "security",
    "support", "team", "tech",
}  # fmt: skip
_HONORIFICS = {"dr", "miss", "mr", "mrs", "ms", "prof", "shri", "smt", "sri"}
_PUBLIC_DOMAINS = {
    "gmail.com", "googlemail.com", "hotmail.com", "linkedin.com", "outlook.com", "yahoo.com",
}  # fmt: skip
_DOMAIN = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}")


class Guess(NamedTuple):
    address: str
    pattern: str


def name_parts(full_name: str) -> list[str]:
    """Split a name into its parts as written, without titles such as Dr."""
    parts = re.split(r"[\s.]+", full_name.strip())
    return [part for part in parts if _letters(part) and _letters(part) not in _HONORIFICS]


def person_guesses(
    full_name: str, domain: str, known_pattern: str | None = None, failed: Collection[str] = ()
) -> list[Guess]:
    """Every sensible address for a person, likeliest first.

    `known_pattern` is one that worked for a colleague. Patterns in `failed` bounced for a
    colleague, so they go last.
    """
    parts = [_letters(part) for part in name_parts(full_name)]
    if not parts:
        return []
    first, *middle, last = parts if len(parts) > 1 else [parts[0], ""]
    values = {
        "first": first, "middle": "".join(middle), "last": last, "f": first[:1], "l": last[:1],
    }  # fmt: skip

    patterns = [*_NAME_PATTERNS[:3], *_MIDDLE_NAME_PATTERNS, *_NAME_PATTERNS[3:]]
    patterns.sort(key=lambda pattern: (pattern != known_pattern, pattern in failed))

    guesses: dict[str, Guess] = {}
    for pattern in patterns:
        if any(not values[key] for key in re.findall(r"{(\w+)}", pattern)):
            continue
        local = pattern.format(**values)
        if len(local) > 2 and local not in _RESERVED:
            guesses.setdefault(local, Guess(f"{local}@{domain}", pattern))
    return list(guesses.values())


def inbox_guesses(domain: str) -> list[Guess]:
    """The shared inboxes a company is likely to read applications in."""
    return [Guess(f"{inbox}@{domain}", inbox) for inbox in _SHARED_INBOXES]


def clean_domain(text: str) -> str | None:
    """Turn 'https://www.Example.com/jobs' into 'example.com'. None if it can't be a company's."""
    host = re.sub(r"^\w+://", "", text.strip().lower()).split("/")[0].split("@")[-1]
    host = host.removeprefix("www.")
    return host if _DOMAIN.fullmatch(host) and host not in _PUBLIC_DOMAINS else None


def belongs_to(address: str, domain: str) -> bool:
    """Whether an address or domain is at `domain` or one of its subdomains."""
    host = address.strip().lower().rsplit("@", 1)[-1]
    return host == domain or host.endswith(f".{domain}")


@lru_cache(maxsize=1024)
def accepts_mail(domain: str) -> bool:
    """Whether a domain has a mail server. Assumes it does if DNS doesn't answer in time."""
    try:
        records = dns.resolver.resolve(domain, "MX", lifetime=10)
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers):
        return False
    except dns.exception.DNSException:
        return True
    return any(str(record.exchange) != "." for record in records)


def _letters(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", plain.lower())
