"""What the dashboard shows, put together from the store."""

from enum import StrEnum

from pydantic import BaseModel

from jawbber.models import Company, Contact, Email, EmailStatus, Reply, Search
from jawbber.store import Store


class Status(StrEnum):
    """How far things have got with a company or contact, furthest first."""

    REPLIED = "replied"
    DELIVERED = "delivered"
    SENT = "sent"
    BOUNCED = "bounced"
    NEW = "new"


class ContactView(Contact):
    status: Status
    address: str


class CompanyView(Company):
    status: Status
    contacts: list[ContactView]


class EmailView(Email):
    company: str
    recipient: str


class ReplyView(Reply):
    company: str


class Dashboard(BaseModel):
    companies: list[CompanyView]
    emails: list[EmailView]
    replies: list[ReplyView]
    last_search: Search | None
    claude_cost: float


def build_dashboard(store: Store) -> Dashboard:
    emails, replies, contacts = store.emails(), store.replies(), store.contacts()
    companies = {company.id: company for company in store.companies()}
    people = {contact.id: contact for contact in contacts}
    answered = {reply.company_id for reply in replies if not reply.automatic}

    latest = {email.contact_id: email for email in emails}
    contacts_by_company: dict[int, list[ContactView]] = {id: [] for id in companies}
    for contact in contacts:
        email = latest.get(contact.id)
        contacts_by_company[contact.company_id].append(
            ContactView(
                **contact.model_dump(),
                status=_status(email.status) if email else Status.NEW,
                address=email.address if email else contact.email,
            )
        )

    order = list(Status)
    return Dashboard(
        companies=[
            CompanyView(
                **company.model_dump(),
                contacts=contacts_by_company[company.id],
                status=Status.REPLIED
                if company.id in answered
                else min((c.status for c in contacts_by_company[company.id]), key=order.index),
            )
            for company in companies.values()
        ],
        emails=[
            EmailView(
                **email.model_dump(),
                company=companies[people[email.contact_id].company_id].name,
                recipient=people[email.contact_id].name,
            )
            for email in reversed(emails)
        ],
        replies=[
            ReplyView(**reply.model_dump(), company=companies[reply.company_id].name)
            for reply in replies
        ],
        last_search=store.last_search(),
        claude_cost=store.claude_cost(),
    )


def _status(status: EmailStatus) -> Status:
    return Status(status.value)
