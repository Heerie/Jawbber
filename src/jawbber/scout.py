"""Claude searches the web for companies that fit, and for the people to contact there.

One search is one conversation: Claude finds a few companies at a time, hears which ones couldn't be
used and why, and carries on. Between searches it gets a short memory instead of old conversations,
which would use more of the user's Claude plan every time.
"""

from concurrent.futures import ThreadPoolExecutor
from typing import Literal

from pydantic import BaseModel, Field

from jawbber import addresses
from jawbber.claude import Claude
from jawbber.errors import JawbberError
from jawbber.jobs import Job
from jawbber.models import City, Company, ContactKind, Search
from jawbber.store import HIRING_TEAM, Store
from jawbber.workspace import Workspace

_WEB = ("WebSearch", "WebFetch")
_COMPANIES_AT_ONCE = 5
_PARALLEL_LOOKUPS = 2
_SEARCHES_REMEMBERED = 5


class Profile(BaseModel):
    summary: str


class FoundCompany(BaseModel):
    name: str = Field(description="The name people know the company by.")
    domain: str = Field(description="The domain its staff use for email, such as example.com.")
    city: City = Field(
        description="The city of the office that fits. Suburbs count as their city: Gurugram and "
        "Noida are in Delhi NCR, Navi Mumbai and Thane are in Mumbai."
    )
    sector: str = Field(
        description="What the company does, in two to four words. Always filled in."
    )
    role: str = Field(description="A current opening that fits. Empty if you didn't find one.")
    role_url: str = Field(description="The page that lists the opening, or empty.")
    reason: str = Field(description="Why it fits the search, in one short sentence.")


class FoundCompanies(BaseModel):
    companies: list[FoundCompany]
    notes: str = Field(
        description="Two short sentences to help the next search: where good matches turned up, "
        "and what wasn't worth looking at."
    )


class FoundPerson(BaseModel):
    company: str = Field(description="The company's domain, as given.")
    name: str = Field(
        description=f'Their full name, or "{HIRING_TEAM}" for a shared address for applications.'
    )
    title: str = Field(description="Their current job title.")
    kind: Literal["leader", "hiring"] = Field(
        description="leader for founders and executives, hiring for HR and recruiting."
    )
    email: str = Field(description="An address published on the web. Never guess: leave it empty.")
    source_url: str = Field(description="The page that shows they hold this job now.")


class FoundPeople(BaseModel):
    people: list[FoundPerson]


class EmailDomain(BaseModel):
    domain: str = Field(description="Such as example.com. Empty if you can't confirm it.")


class Scout:
    def __init__(self, store: Store, claude: Claude, workspace: Workspace) -> None:
        self._store = store
        self._claude = claude
        self._workspace = workspace
        self._blocked = workspace.settings().blocked_domains

    def find_companies(self, search: Search, job: Job) -> None:
        job.total = search.limit
        cities = search.cities or list(City)
        memory = self._memory(job)
        search_id = self._store.add_search(search)

        prompt = f"""\
Find companies for this job search:

<search>
{search.prompt}
</search>

Each one needs an office in one of these cities, and any opening has to be based there: \
{", ".join(cities)}.

Put companies with a current opening that fits first. Then add companies that plausibly hire for \
this kind of work, even if nothing is listed today. Check that each one is still operating.

{memory}

Start with {min(_COMPANIES_AT_ONCE, search.limit)} companies. I'll ask for more."""
        conversation = None
        # A few more rounds than needed, to replace companies that can't be used.
        for _ in range(search.limit // _COMPANIES_AT_ONCE + 3):
            found, conversation = self._claude.ask(
                prompt, FoundCompanies, job, tools=_WEB, conversation=conversation
            )
            self._store.save_notes(search_id, found.notes)
            problems = []
            for company in found.companies:
                if job.done < search.limit and (problem := self._save(company, cities, job)):
                    problems.append(f"- {company.name}: {problem}")
            if job.done >= search.limit or not found.companies:
                return
            wanted = min(_COMPANIES_AT_ONCE, search.limit - job.done)
            prompt = f"Find {wanted} more. If there are no more good matches, return an empty list."
            if problems:
                prompt += "\n\nThese couldn't be used:\n" + "\n".join(problems)

    def find_people(self, companies: list[Company], job: Job) -> None:
        """Look up who to write to at each company, several companies per conversation."""
        job.total = len(companies)
        profile = self._profile(job)
        groups = [
            companies[start : start + _COMPANIES_AT_ONCE]
            for start in range(0, len(companies), _COMPANIES_AT_ONCE)
        ]
        with ThreadPoolExecutor(_PARALLEL_LOOKUPS) as pool:
            for count in pool.map(lambda group: self._find_people_at(group, profile, job), groups):
                job.done += count

    def find_domain(self, company: str, job: Job) -> str:
        """Find the domain a company's staff use for email."""
        prompt = f"Which domain do staff at {company} use for email?"
        found, _ = self._claude.ask(prompt, EmailDomain, job, tools=_WEB)
        domain, _ = self._check_domain(found.domain)
        if not domain:
            raise JawbberError(f"Couldn't find the email domain for {company}. Enter it yourself.")
        return domain

    def _save(self, company: FoundCompany, cities: list[City], job: Job) -> str | None:
        """Save a company. Returns the reason if it can't be used."""
        if company.city not in cities:
            return f"it isn't in {', '.join(cities)}."
        domain, problem = self._check_domain(company.domain)
        if not domain:
            return problem
        saved = self._store.add_company(
            company.name,
            domain,
            city=company.city,
            sector=company.sector,
            role=company.role,
            role_url=_web_link(company.role_url),
            reason=company.reason,
        )
        if not saved:
            return "it's already saved."
        job.done += 1
        job.log(f"Found {company.name}: {company.role or 'no listed opening'}")
        return None

    def _find_people_at(self, companies: list[Company], profile: str, job: Job) -> int:
        listed = "\n".join(
            f"- {company.name} ({company.domain}), {company.city}: {company.sector}."
            + (f" Opening: {company.role}." if company.role else "")
            for company in companies
        )
        prompt = f"""\
Find who a job applicant should write to at each of these companies:

{listed}

For each company:
- Up to three leaders: founders, the CEO, the CTO, or the head of the team that would hire them.
- Up to two people in HR or talent acquisition.
- The address it publishes for job applications, if it has one.

Only list people a source shows in that job today.

{profile}"""
        found, _ = self._claude.ask(prompt, FoundPeople, job, tools=_WEB)
        by_domain = {company.domain: company for company in companies}
        for person in found.people:
            if company := by_domain.get(addresses.clean_domain(person.company) or ""):
                self._save_person(person, company, job)
        for company in companies:
            self._store.mark_researched(company.id)
        return len(companies)

    def _save_person(self, person: FoundPerson, company: Company, job: Job) -> None:
        # An address elsewhere could be a mistake, or a trap in a web page.
        published = person.email.strip().lower()
        email = published if addresses.belongs_to(published, company.domain) else ""
        if person.name.strip().lower() == HIRING_TEAM.lower():
            if email:
                self._store.save_contact(company.id, HIRING_TEAM, ContactKind.HIRING, email=email)
                job.log(f"{company.name}: {email}")
        elif addresses.name_parts(person.name):
            self._store.save_contact(
                company.id,
                person.name.strip(),
                ContactKind(person.kind),
                title=person.title,
                email=email,
                source_url=_web_link(person.source_url),
            )
            job.log(f"{company.name}: {person.name}, {person.title}")

    def _check_domain(self, text: str) -> tuple[str, str]:
        """Return the cleaned domain, or an empty one and the reason it can't be used."""
        domain = addresses.clean_domain(text)
        if not domain:
            return "", "that isn't the company's own domain."
        if any(addresses.belongs_to(domain, blocked) for blocked in self._blocked):
            return "", "the job seeker doesn't want to contact this company."
        if not addresses.accepts_mail(domain):
            return "", f"{domain} doesn't receive email. Find the domain its staff use."
        return domain, ""

    def _memory(self, job: Job) -> str:
        """What Claude should know from before, kept short so that every search stays cheap."""
        companies = self._store.companies()
        # Companies added for a recruiter have no reason, and were never ticked.
        unticked = [c for c in companies if not c.included and c.reason]
        searches = [
            f'- "{past.search.prompt}": {past.notes}'
            for past in self._store.past_searches(_SEARCHES_REMEMBERED)
            if past.notes
        ]
        parts = [self._profile(job)]
        if searches:
            parts.append("Notes from earlier searches, newest first:\n" + "\n".join(searches))
        if unticked:
            names = ", ".join(f"{c.name} ({c.sector})" for c in unticked)
            parts.append(f"The job seeker turned these down, so avoid similar ones: {names}.")
        if companies:
            parts.append("Already saved, so skip: " + ", ".join(c.name for c in companies) + ".")
        return "\n\n".join(part for part in parts if part)

    def _profile(self, job: Job) -> str:
        """Claude's summary of the resume. Claude reads each resume once, then reuses this."""
        resume, profile = self._workspace.resume, self._workspace.profile
        if not profile.exists():
            if not resume.exists():
                return ""
            job.log("Reading your resume")
            prompt = f"""\
Read {resume.name} in this folder. In at most 150 words, summarize what matters for finding this \
person a job: their field, skills, experience, education, and the work they'd suit. Leave out \
their name, contact details and current employer."""
            answer, _ = self._claude.ask(prompt, Profile, job, tools=["Read"])
            profile.write_text(answer.summary, encoding="utf-8")
        return f"About the job seeker: {profile.read_text(encoding='utf-8')}"


def _web_link(url: str) -> str:
    """Keep web links only. The dashboard turns these into links, so `javascript:` must not pass."""
    return url if url.startswith(("https://", "http://")) else ""
