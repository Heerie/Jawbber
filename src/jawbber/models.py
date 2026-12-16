"""The things Jawbber keeps track of."""

from datetime import datetime, time, timedelta
from enum import StrEnum
from typing import Annotated, Self

from pydantic import BaseModel, Field, StringConstraints, model_validator


class City(StrEnum):
    """Where a search can look: India's eight metropolitan cities, for now."""

    AHMEDABAD = "Ahmedabad"
    BENGALURU = "Bengaluru"
    CHENNAI = "Chennai"
    DELHI_NCR = "Delhi NCR"
    HYDERABAD = "Hyderabad"
    KOLKATA = "Kolkata"
    MUMBAI = "Mumbai"
    PUNE = "Pune"


Role = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]


class Search(BaseModel):
    """What someone is looking for. No cities means any of them."""

    roles: list[Role] = Field(min_length=1, max_length=10)
    cities: list[City] = []
    details: str = Field(default="", max_length=1000)
    limit: int = Field(default=25, ge=1, le=100)


class Profile(BaseModel):
    """How Claude reads the resume. People can correct it, since it steers every search."""

    summary: str = Field(min_length=1, max_length=3000)
    roles: list[Role] = Field(default=[], max_length=10)  # Suggested by Claude.


class PastSearch(BaseModel):
    search: Search
    notes: str  # What Claude learned, in its own words.


class ContactKind(StrEnum):
    LEADER = "leader"
    HIRING = "hiring"
    RECRUITER = "recruiter"


class EmailStatus(StrEnum):
    SENT = "sent"
    DELIVERED = "delivered"
    BOUNCED = "bounced"


class Company(BaseModel):
    id: int
    name: str
    domain: str
    city: str
    sector: str
    opening: str  # A listed job that fits, if Claude found one.
    opening_url: str
    fit_role: str  # Which of the roles the user wants it fits.
    reason: str
    included: bool
    researched: bool


class Contact(BaseModel):
    id: int
    company_id: int
    name: str
    title: str
    kind: ContactKind
    email: str
    source_url: str
    role: str  # The role to mention when emailing them. Empty means the company's.


class Email(BaseModel):
    id: int
    contact_id: int
    address: str
    pattern: str
    subject: str
    status: EmailStatus
    sent_at: str


class Reply(BaseModel):
    message_id: str
    company_id: int
    sender: str
    subject: str
    received_at: str
    automatic: bool


class Window(BaseModel):
    """The hours emails may go out, on weekdays, by this computer's clock."""

    start: time
    end: time

    @model_validator(mode="after")
    def _ends_after_it_starts(self) -> Self:
        if self.start >= self.end:
            raise ValueError("the end has to be later than the start")
        return self

    def next_opening(self, moment: datetime) -> datetime:
        """The first time inside the window, from `moment` on. That's `moment` if it's open."""
        day = moment.date()
        while day.weekday() >= 5 or moment >= datetime.combine(day, self.end):
            day += timedelta(days=1)
        return max(moment, datetime.combine(day, self.start))


class Draft(BaseModel):
    """An email that is ready to send."""

    contact_id: int
    company: str
    recipient: str
    kind: ContactKind
    address: str
    pattern: str
    subject: str
    body: str
