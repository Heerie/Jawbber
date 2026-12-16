"""The web server behind the dashboard. It only answers the computer it runs on."""

from collections.abc import Awaitable, Callable
from enum import StrEnum
from pathlib import Path
from typing import Annotated

from fastapi import Body, FastAPI, Query, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from jawbber import addresses
from jawbber.claude import MODELS, Account, Claude
from jawbber.dashboard import Dashboard, build_dashboard
from jawbber.errors import JawbberError
from jawbber.gmail import Gmail
from jawbber.jobs import Job, JobRunner, JobView
from jawbber.models import City, Company, ContactKind, Draft, Profile, Role, Search, Window
from jawbber.outreach import PAUSE_SECONDS, Outreach
from jawbber.scout import Scout
from jawbber.store import Store
from jawbber.templates import PLACEHOLDERS
from jawbber.workspace import GMAIL_APP_PASSWORD, Settings, Workspace

_STATIC = Path(__file__).parent / "static"
_CONTENT_POLICY = (
    "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
    "font-src 'self' data:; frame-ancestors 'none'; form-action 'none'; base-uri 'none'"
)


class Lane(StrEnum):
    """Claude's work and Gmail's run side by side. Each does one job at a time."""

    RESEARCH = "research"
    MAIL = "mail"


class Services:
    """Builds the parts of the app from the user's current settings."""

    def __init__(self, workspace: Workspace) -> None:
        self.workspace = workspace
        self.store = Store(workspace.database)
        self.jobs = {lane: JobRunner() for lane in Lane}

    def gmail(self) -> Gmail:
        address, password = self.workspace.settings().gmail_address, GMAIL_APP_PASSWORD.get()
        if not address or not password:
            raise JawbberError("Connect Gmail in Settings first.")
        return Gmail(address, password)

    def claude(self) -> Claude:
        return Claude(self.workspace.root, self.workspace.settings().model)

    def scout(self) -> Scout:
        claude = self.claude()
        if not claude.account().signed_in:
            raise JawbberError("Connect Claude first. Settings shows how.")
        return Scout(self.store, claude, self.workspace)

    def outreach(self) -> Outreach:
        if not self.workspace.settings().full_name:
            raise JawbberError("Add your name in Settings first.")
        return Outreach(self.store, self.workspace.settings, self.gmail(), self.workspace.resume)


class Setup(BaseModel):
    gmail: bool
    name: bool
    resume: bool


class SettingsView(BaseModel):
    settings: Settings
    setup: Setup
    cities: list[City] = list(City)
    models: tuple[str, ...] = MODELS
    placeholders: tuple[str, ...] = PLACEHOLDERS
    pause_seconds: tuple[int, int] = PAUSE_SECONDS


class GmailAccount(BaseModel):
    address: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    app_password: str = Field(min_length=1)


class CompanyUpdate(BaseModel):
    included: bool


class Recruiter(BaseModel):
    name: str = Field(min_length=2)
    company: str = Field(min_length=2)
    role: Role
    domain: str = ""


class Batch(BaseModel):
    contact_ids: list[int] = Field(min_length=1, max_length=100)
    sample: bool = False
    window: Window | None = None  # None sends right away.


def create_app(services: Services, port: int) -> FastAPI:
    app = FastAPI(title="Jawbber", openapi_url=None)
    workspace, store = services.workspace, services.store
    research, mail = services.jobs[Lane.RESEARCH], services.jobs[Lane.MAIL]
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
                gmail=bool(settings.gmail_address and GMAIL_APP_PASSWORD.get()),
                name=bool(settings.full_name),
                resume=workspace.resume.exists(),
            ),
        )

    @app.put("/api/settings")
    def put_settings(settings: Settings) -> SettingsView:
        if settings.model not in MODELS:
            raise JawbberError("Choose one of the listed Claude models.")
        for template in settings.templates.values():
            template.check()
        blocked = {
            text: addresses.clean_domain(text) for text in settings.blocked_domains if text.strip()
        }
        if invalid := [text for text, domain in blocked.items() if not domain]:
            raise JawbberError(f'"{invalid[0]}" isn\'t a company domain. Use the form example.com.')
        settings.blocked_domains = sorted({domain for domain in blocked.values() if domain})
        # These two are saved by connecting Gmail and by sending, so a page opened before that
        # mustn't undo them.
        current = workspace.settings()
        settings.gmail_address = current.gmail_address
        settings.send_window = current.send_window
        workspace.save_settings(settings)
        return get_settings()

    @app.get("/api/claude")
    def get_claude() -> Account:
        return services.claude().account()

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

    # The resume, as Claude reads it

    @app.get("/api/profile")
    def get_profile() -> Profile | None:
        return workspace.profile()

    @app.put("/api/profile")
    def put_profile(profile: Profile) -> Profile:
        workspace.save_profile(profile)
        return profile

    @app.post("/api/profile", status_code=202)
    def read_resume() -> JobView:
        scout = services.scout()
        return research.start("Reading your resume", scout.read_resume).view()

    # Companies and people

    @app.get("/api/dashboard")
    def get_dashboard() -> Dashboard:
        return build_dashboard(store)

    @app.post("/api/searches", status_code=202)
    def start_search(search: Search) -> JobView:
        if not workspace.resume.exists():
            raise JawbberError("Upload your resume first.")
        scout = services.scout()
        return research.start(
            "Finding companies", lambda job: scout.find_openings(search, job)
        ).view()

    @app.post("/api/people", status_code=202)
    def find_people() -> JobView:
        scout = services.scout()
        companies = [c for c in store.companies() if c.included and not c.researched]
        if not companies:
            raise JawbberError("Every selected company has been looked up already.")
        return research.start(
            "Finding people", lambda job: scout.find_people(companies, job)
        ).view()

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
        contact = store.save_contact(
            company.id, recruiter.name.strip(), ContactKind.RECRUITER, role=recruiter.role
        )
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
    def get_drafts(
        size: Annotated[int, Query(ge=1, le=100)] = 20, scheduled: bool = False
    ) -> list[Draft]:
        return services.outreach().plan(size, scheduled=scheduled)

    @app.post("/api/batches", status_code=202)
    def start_batch(batch: Batch) -> JobView:
        outreach = services.outreach()
        if batch.sample:
            return mail.start(
                "Sending you samples", lambda job: outreach.send_samples(batch.contact_ids, job)
            ).view()
        job = mail.start(
            "Sending emails", lambda job: outreach.send(batch.contact_ids, job, batch.window)
        )
        settings = workspace.settings()
        workspace.save_settings(settings.model_copy(update={"send_window": batch.window}))
        return job.view()

    @app.post("/api/inbox/check", status_code=202)
    def check_inbox() -> JobView:
        outreach = services.outreach()
        return mail.start("Checking your inbox", outreach.check_inbox).view()

    # Background jobs

    @app.get("/api/jobs")
    def get_jobs() -> dict[Lane, JobView | None]:
        return {
            lane: runner.current.view() if runner.current else None
            for lane, runner in services.jobs.items()
        }

    @app.delete("/api/jobs/{lane}", status_code=204)
    def end_job(lane: Lane) -> None:
        services.jobs[lane].end()

    app.mount("/", StaticFiles(directory=_STATIC, html=True))
    return app
