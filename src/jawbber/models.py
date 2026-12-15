"""The things Jawbber keeps track of."""

from enum import StrEnum

from pydantic import BaseModel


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
    role: str
    role_url: str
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
