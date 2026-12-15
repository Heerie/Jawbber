"""The web server behind the dashboard. It only answers the computer it runs on."""

from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Annotated

from fastapi import Body, FastAPI, Query, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from jawbber import addresses
from jawbber.dashboard import Dashboard, build_dashboard
from jawbber.errors import JawbberError
from jawbber.gmail import Gmail
from jawbber.jobs import Job, JobRunner, JobView
from jawbber.models import Company, ContactKind, Draft
from jawbber.outreach import Outreach
from jawbber.scout import PRICES, Scout, claude_client, verify
from jawbber.store import Store
from jawbber.templates import PLACEHOLDERS
from jawbber.workspace import CLAUDE_API_KEY, GMAIL_APP_PASSWORD, Settings, Workspace

_STATIC = Path(__file__).parent / "static"
_CONTENT_POLICY = (
    "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
    "font-src 'self' data:; frame-ancestors 'none'; form-action 'none'; base-uri 'none'"
)


class Services:
    """Builds the parts of the app from the user's current settings."""

    def __init__(self, workspace: Workspace) -> None:
        self.workspace = workspace
        self.store = Store(workspace.database)
        self.jobs = JobRunner()

    def gmail(self) -> Gmail:
        address, password = self.workspace.settings().gmail_address, GMAIL_APP_PASSWORD.get()
        if not address or not password:
            raise JawbberError("Connect Gmail in Settings first.")
        return Gmail(address, password)

    def scout(self) -> Scout:
        client, settings = claude_client(CLAUDE_API_KEY.get()), self.workspace.settings()
        if client is None:
            raise JawbberError("Connect Claude in Settings first.")
        return Scout(self.store, client, settings.model, settings.blocked_domains)

    def outreach(self) -> Outreach:
        settings = self.workspace.settings()
        if not settings.full_name or not settings.target_role:
            raise JawbberError("Add your name and the role you want in Settings first.")
        return Outreach(self.store, settings, self.gmail(), self.workspace.resume)


class Setup(BaseModel):
    claude: bool
    gmail: bool
    profile: bool
    resume: bool


class SettingsView(BaseModel):
    settings: Settings
    setup: Setup
    models: list[str] = list(PRICES)
    placeholders: tuple[str, ...] = PLACEHOLDERS


class ClaudeAccount(BaseModel):
    api_key: str = Field(min_length=1)


class GmailAccount(BaseModel):
    address: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    app_password: str = Field(min_length=1)


class Search(BaseModel):
    prompt: str = Field(min_length=10, max_length=2000)
    limit: int = Field(default=20, ge=1, le=50)


class CompanyUpdate(BaseModel):
    included: bool


class Recruiter(BaseModel):
    name: str = Field(min_length=2)
    company: str = Field(min_length=2)
    domain: str = ""


class Batch(BaseModel):
    contact_ids: list[int] = Field(min_length=1, max_length=100)
    sample: bool = False


def create_app(services: Services, port: int) -> FastAPI:
    app = FastAPI(title="Jawbber", openapi_url=None)
    workspace, store, jobs = services.workspace, services.store, services.jobs
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    @app.middleware("http")
    async def local_only(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Stop other websites from using the dashboard through the user's browser.

        Checking Host defeats DNS rebinding. Browsers always send Origin with a request that
        changes something, so checking it means no other site can make this app send email.
        """
        host, origin = request.headers.get("host"), request.headers.get("origin")
        changes_something = request.method not in {"GET", "HEAD"}
        if host not in hosts or (changes_something and origin != f"http://{host}"):
            return JSONResponse({"detail": "Forbidden"}, status_code=403)
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = _CONTENT_POLICY
        return response

    @app.exception_handler(JawbberError)
    async def show_error(_: Request, error: JawbberError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=400)

    # Settings

    @app.get("/api/settings")
    def get_settings() -> SettingsView:
        settings = workspace.settings()
        return SettingsView(
            settings=settings,
            setup=Setup(
                claude=claude_client(CLAUDE_API_KEY.get()) is not None,
                gmail=bool(settings.gmail_address and GMAIL_APP_PASSWORD.get()),
                profile=bool(settings.full_name and settings.target_role),
                resume=workspace.resume.exists(),
            ),
        )

    @app.put("/api/settings")
    def put_settings(settings: Settings) -> SettingsView:
        if settings.model not in PRICES:
            raise JawbberError("Choose one of the listed Claude models.")
        for template in settings.templates.values():
            template.check()
        blocked = {
            text: addresses.clean_domain(text) for text in settings.blocked_domains if text.strip()
        }
        if invalid := [text for text, domain in blocked.items() if not domain]:
            raise JawbberError(f'"{invalid[0]}" isn\'t a company domain. Use the form example.com.')
        settings.blocked_domains = sorted({domain for domain in blocked.values() if domain})
        settings.gmail_address = workspace.settings().gmail_address
        workspace.save_settings(settings)
        return get_settings()

    @app.put("/api/claude")
    def connect_claude(account: ClaudeAccount) -> SettingsView:
        key = account.api_key.strip()
        if client := claude_client(key):
            verify(client, workspace.settings().model)
        CLAUDE_API_KEY.set(key)
        return get_settings()

    @app.put("/api/gmail")
    def connect_gmail(account: GmailAccount) -> SettingsView:
        Gmail(account.address, account.app_password).verify()
        GMAIL_APP_PASSWORD.set(account.app_password)
        settings = workspace.settings()
        workspace.save_settings(settings.model_copy(update={"gmail_address": account.address}))
        return get_settings()

    @app.put("/api/resume")
    def put_resume(pdf: Annotated[bytes, Body(media_type="application/pdf")]) -> SettingsView:
        workspace.save_resume(pdf)
        return get_settings()

    # Companies and people

    @app.get("/api/dashboard")
    def get_dashboard() -> Dashboard:
        return build_dashboard(store)

    @app.post("/api/searches", status_code=202)
    def start_search(search: Search) -> JobView:
        scout, resume = services.scout(), workspace.resume

        def work(job: Job) -> None:
            scout.find_companies(search.prompt, search.limit, resume, job)

        return jobs.start("Finding companies", work).view()

    @app.post("/api/people", status_code=202)
    def find_people() -> JobView:
        scout = services.scout()
        companies = [c for c in store.companies() if c.included and not c.researched]
        if not companies:
            raise JawbberError("Every selected company has been looked up already.")
        return jobs.start("Finding people", lambda job: scout.find_people(companies, job)).view()

    @app.patch("/api/companies/{company_id}", status_code=204)
    def update_company(company_id: int, update: CompanyUpdate) -> None:
        store.set_included(company_id, update.included)

    @app.post("/api/recruiters")
    def add_recruiter(recruiter: Recruiter) -> Draft:
        """Save a recruiter the user knows by name, and draft the email to them."""
        if not addresses.name_parts(recruiter.name):
            raise JawbberError("Enter the recruiter's name in Latin letters.")
        outreach = services.outreach()
        company = _company_for(recruiter)
        contact = store.save_contact(company.id, recruiter.name.strip(), ContactKind.RECRUITER)
        draft = outreach.draft(contact.id)
        if draft is None:
            raise JawbberError(
                f"{contact.name} was already emailed, or {company.name} has already replied."
            )
        return draft

    def _company_for(recruiter: Recruiter) -> Company:
        """Find or save the recruiter's company. Claude looks up the domain if nobody knows it."""
        name = recruiter.company.strip()
        saved = {company.name.casefold(): company.domain for company in store.companies()}
        if recruiter.domain:
            domain = addresses.clean_domain(recruiter.domain) or ""
            if not domain or not addresses.accepts_mail(domain):
                raise JawbberError(f"{recruiter.domain} doesn't receive email. Check the domain.")
        else:
            domain = saved.get(name.casefold()) or services.scout().find_domain(
                name, Job("Finding the email domain")
            )
        blocked = workspace.settings().blocked_domains
        if any(addresses.belongs_to(domain, other) for other in blocked):
            raise JawbberError(f"{name} is on your never-contact list.")
        # Not included, so batches leave the company out. No effect if it's already saved.
        store.add_company(name, domain, included=False)
        return next(company for company in store.companies() if company.domain == domain)

    # Email

    @app.get("/api/drafts")
    def get_drafts(size: Annotated[int, Query(ge=1, le=100)] = 20) -> list[Draft]:
        return services.outreach().plan(size)

    @app.post("/api/batches", status_code=202)
    def start_batch(batch: Batch) -> JobView:
        outreach = services.outreach()
        if batch.sample:
            return jobs.start(
                "Sending you samples", lambda job: outreach.send_samples(batch.contact_ids, job)
            ).view()
        return jobs.start(
            "Sending emails", lambda job: outreach.send(batch.contact_ids, job)
        ).view()

    @app.post("/api/inbox/check", status_code=202)
    def check_inbox() -> JobView:
        outreach = services.outreach()
        return jobs.start("Checking your inbox", outreach.check_inbox).view()

    # The background job

    @app.get("/api/job")
    def get_job() -> JobView | None:
        return jobs.current.view() if jobs.current else None

    @app.delete("/api/job", status_code=204)
    def end_job() -> None:
        jobs.end()

    app.mount("/", StaticFiles(directory=_STATIC, html=True))
    return app
