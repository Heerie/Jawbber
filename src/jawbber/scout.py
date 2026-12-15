"""Claude reads the resume, then searches the web for companies that fit and the people there.

One search is one conversation: Claude finds a few companies at a time, hears which ones couldn't be
used and why, and carries on until it runs out of good matches. Between searches it gets a short
memory instead of old conversations, which would use more of the user's Claude plan every time.
"""

from concurrent.futures import ThreadPoolExecutor
from typing import Literal

from pydantic import BaseModel, Field

from jawbber import addresses
from jawbber.claude import Claude
from jawbber.errors import JawbberError
from jawbber.jobs import Job
from jawbber.models import City, Company, ContactKind, Profile, Search
from jawbber.store import HIRING_TEAM, Store
from jawbber.workspace import Workspace

_WEB = ("WebSearch", "WebFetch")
_COMPANIES_AT_ONCE = 5
_PARALLEL_LOOKUPS = 2
_SEARCHES_REMEMBERED = 5


class ResumeReading(BaseModel):
    summary: str = Field(
        description="At most 200 words for someone looking for employers on their behalf: skills "
        "and tools, the domains and problems they've worked on, level of experience, education, "
        "and the industries and kinds of companies where this background is valued. Leave out "
        "their name, contact details and the names of employers."
    )
    roles: list[str] = Field(description="Three to five job titles this person fits.")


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
    fit_role: str = Field(description="Which of the job seeker's roles fits best, as written.")
    opening: str = Field(
        description="The job title of a current opening that fits, as listed. Empty if none."
    )
    opening_url: str = Field(description="The page that lists the opening, or empty.")
    reason: str = Field(description="Why it fits this person, in one short sentence.")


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

    def read_resume(self, job: Job) -> Profile:
        """Have Claude read the resume once. The result steers every search after that."""
        resume = self._workspace.resume
        if not resume.exists():
            raise JawbberError("Add your resume in Settings first.")
        job.log("Reading your resume")
        prompt = f"Read {resume.name} in this folder, and describe this person's background."
        reading, _ = self._claude.ask(prompt, ResumeReading, job, tools=["Read"])
        profile = Profile(summary=reading.summary, roles=reading.roles[:10])
        self._workspace.save_profile(profile)
        return profile

    def find_openings(self, search: Search, job: Job) -> None:
        """Find companies that fit, then the people to write to at each of them."""
        if not self._workspace.resume.exists():
            raise JawbberError("Upload your resume first.")
        found = self.find_companies(search, job)
        if found and not job.stopped:
            job.label = "Finding people"
            self.find_people(found, job)

    def find_companies(self, search: Search, job: Job) -> list[Company]:
        """Find companies that fit until there are no more good matches, or the search's limit.

        Returns the companies it added.
        """
        job.total = search.limit
        before = {company.id for company in self._store.companies()}
        cities = search.cities or list(City)
        memory = self._memory(job)
        search_id = self._store.add_search(search)
        details = f"\nAlso: {search.details}\n" if search.details.strip() else ""

        prompt = f"""\
Find every company that's a good fit for this job seeker.

They want to work as: {"; ".join(search.roles)}.
The job has to be in one of these cities: {", ".join(cities)}.
{details}
{memory}

Look for them in this order:
1. Companies with a current opening for one of these roles in one of these cities.
2. Companies whose work fits this person's background and that hire for these roles, even if \
nothing is listed today.

Check that each one is still operating. Start with {min(_COMPANIES_AT_ONCE, search.limit)} \
companies. I'll ask for more."""
        conversation = None
        # A few more rounds than needed, to replace companies that can't be used.
        for _ in range(search.limit // _COMPANIES_AT_ONCE + 3):
            if job.done >= search.limit:
                break
            found, conversation = self._claude.ask(
                prompt, FoundCompanies, job, tools=_WEB, conversation=conversation
            )
            self._store.save_notes(search_id, found.notes)
            problems = []
            for company in found.companies:
                problem = self._save(company, search, cities, job)
                if problem and job.done < search.limit:
                    problems.append(f"- {company.name}: {problem}")
            if not found.companies:
                break
            wanted = min(_COMPANIES_AT_ONCE, search.limit - job.done)
            prompt = f"Find {wanted} more. When there are no more good matches, return none."
            if problems:
                prompt += "\n\nThese couldn't be used:\n" + "\n".join(problems)
        return [company for company in self._store.companies() if company.id not in before]

    def find_people(self, companies: list[Company], job: Job) -> None:
        """Look up who to write to at each company, several companies per conversation."""
        job.done, job.total = 0, len(companies)
        background = self._background(job)
        groups = [
            companies[start : start + _COMPANIES_AT_ONCE]
            for start in range(0, len(companies), _COMPANIES_AT_ONCE)
        ]
        with ThreadPoolExecutor(_PARALLEL_LOOKUPS) as pool:
            work = pool.map(lambda group: self._find_people_at(group, background, job), groups)
            for count in work:
                job.done += count

    def find_domain(self, company: str, job: Job) -> str:
        """Find the domain a company's staff use for email."""
        prompt = f"Which domain do staff at {company} use for email?"
        found, _ = self._claude.ask(prompt, EmailDomain, job, tools=_WEB)
        domain, _ = self._check_domain(found.domain)
        if not domain:
            raise JawbberError(f"Couldn't find the email domain for {company}. Enter it yourself.")
        return domain

    def _save(
        self, company: FoundCompany, search: Search, cities: list[City], job: Job
    ) -> str | None:
        """Save a company. Returns the reason if it can't be used."""
        if job.done >= search.limit:
            return None
        if company.city not in cities:
            return f"it isn't in {', '.join(cities)}."
        domain, problem = self._check_domain(company.domain)
        if not domain:
            return problem
        # Claude may reword the role. Fall back to the first one, which the user put first.
        wanted = {role.casefold(): role for role in search.roles}
        saved = self._store.add_company(
            company.name,
            domain,
            city=company.city,
            sector=company.sector,
            opening=company.opening,
            opening_url=_web_link(company.opening_url),
            fit_role=wanted.get(company.fit_role.strip().casefold(), search.roles[0]),
            reason=company.reason,
        )
        if not saved:
            return "it's already saved."
        job.done += 1
        job.log(f"Found {company.name}: {company.opening or 'no listed opening'}")
        return None

    def _find_people_at(self, companies: list[Company], background: str, job: Job) -> int:
        listed = "\n".join(
            f"- {company.name} ({company.domain}), {company.city}: {company.sector}. "
            + (f"Opening: {company.opening}." if company.opening else f"For: {company.fit_role}.")
            for company in companies
        )
        prompt = f"""\
Find who a job applicant should write to at each of these companies:

{listed}

For each company:
- Up to three leaders: founders, the CEO, the CTO, or the head of the team that would hire for \
the role.
- Up to two people in HR or talent acquisition.
- The address it publishes for job applications, if it has one.

Only list people a source shows in that job today.

{background}"""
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
            f"- {'; '.join(past.search.roles)}: {past.notes}"
            for past in self._store.past_searches(_SEARCHES_REMEMBERED)
            if past.notes
        ]
        parts = [self._background(job)]
        if searches:
            parts.append("Notes from earlier searches, newest first:\n" + "\n".join(searches))
        if unticked:
            names = ", ".join(f"{c.name} ({c.sector})" for c in unticked)
            parts.append(f"The job seeker turned these down, so avoid similar ones: {names}.")
        if companies:
            parts.append("Already saved, so skip: " + ", ".join(c.name for c in companies) + ".")
        return "\n\n".join(part for part in parts if part)

    def _background(self, job: Job) -> str:
        """The person's background, from the resume. Claude reads it the first time it's needed."""
        profile = self._workspace.profile()
        if profile is None and self._workspace.resume.exists():
            profile = self.read_resume(job)
        return f"About the job seeker: {profile.summary}" if profile else ""


def _web_link(url: str) -> str:
    """Keep web links only. The dashboard turns these into links, so `javascript:` must not pass."""
    return url if url.startswith(("https://", "http://")) else ""
