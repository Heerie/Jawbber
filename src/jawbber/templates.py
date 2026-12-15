"""Email templates and the placeholders they can use."""

import re

from pydantic import BaseModel

from jawbber.errors import JawbberError
from jawbber.models import ContactKind

PLACEHOLDERS = ("first_name", "company", "role", "sender_name", "phone", "link")
_PLACEHOLDER = re.compile(r"{(\w+)}")


class Template(BaseModel):
    subject: str
    body: str

    def check(self) -> None:
        """Raise if the template uses a placeholder that doesn't exist."""
        used = set(_PLACEHOLDER.findall(self.subject + self.body))
        if unknown := sorted(used.difference(PLACEHOLDERS)):
            raise JawbberError(f"Unknown placeholder: {{{unknown[0]}}}")

    def render(self, values: dict[str, str]) -> tuple[str, str]:
        """Return the finished subject and body. Lines left empty by a blank value are dropped."""

        def fill(text: str) -> str:
            return _PLACEHOLDER.sub(lambda match: values[match[1]], text)

        lines = [(line, fill(line)) for line in self.body.splitlines()]
        body = "\n".join(filled for raw, filled in lines if filled.strip() or not raw.strip())
        return fill(self.subject).strip(), body.strip() + "\n"


_SIGNATURE = "{sender_name}\n{phone}\n{link}"

DEFAULT_TEMPLATES = {
    ContactKind.LEADER: Template(
        subject="{role} interested in {company}",
        body=f"""\
Hi {{first_name}},

I'll keep this short, since your inbox probably doesn't need another essay.

I'm {{sender_name}}, and I'd love to work on what {{company}} is building. Rather than disappear \
into a job portal, I thought I'd just ask: is there room on your team? The role I have in mind \
is {{role}}.

My resume's attached. If it looks like a fit, I'd be glad to chat whenever suits you. If not, a \
one-line "not right now" would honestly still make my day.

Thanks for reading this far,
{_SIGNATURE}""",
    ),
    ContactKind.HIRING: Template(
        subject="Application: {role} at {company}",
        body=f"""\
Hello {{first_name}},

Consider this a polite knock on the front door: I'd like to apply to {{company}}. The role I have \
in mind is {{role}}.

My resume is attached. I'm happy to fill out a form, take an assessment or come in for a chat, \
whichever fits your process. And if this isn't the right inbox for applications, I'd be grateful \
for a nudge in the right direction.

Best regards,
{_SIGNATURE}""",
    ),
    ContactKind.RECRUITER: Template(
        subject="{role} at {company}: application from {sender_name}",
        body=f"""\
Hi {{first_name}},

I'm {{sender_name}}, and I'm interested in joining {{company}}. The role I have in mind is \
{{role}}. My resume's attached, and it should take less time than your coffee.

If there's a fit, I'd love a quick call. If not, I'd still be really grateful if you could point \
me to whoever's hiring.

Thanks a ton,
{_SIGNATURE}""",
    ),
}
