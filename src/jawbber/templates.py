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

    @property
    def written(self) -> bool:
        return bool(self.subject.strip() and self.body.strip())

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


# Empty on purpose: people write their own emails, since an email that sounds like a person works
# better than one a machine wrote.
DEFAULT_TEMPLATES = {kind: Template(subject="", body="") for kind in ContactKind}
