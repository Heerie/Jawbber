import pytest

from jawbber.errors import JawbberError
from jawbber.templates import DEFAULT_TEMPLATES, PLACEHOLDERS, Template


def test_blank_values_leave_no_empty_lines() -> None:
    template = Template(subject="Hi {company}", body="Hello\n\nBye\n{phone}\n{link}")
    values = {"company": "Acme", "phone": "", "link": "site.com"}
    assert template.render(values) == ("Hi Acme", "Hello\n\nBye\nsite.com\n")


def test_values_are_not_treated_as_placeholders() -> None:
    template = Template(subject="{company}", body="{company}")
    assert template.render({"company": "{phone}"})[0] == "{phone}"


def test_unknown_placeholder_is_reported() -> None:
    with pytest.raises(JawbberError, match=r"\{salary\}"):
        Template(subject="Hi", body="{salary}").check()


def test_default_templates_are_complete() -> None:
    for template in DEFAULT_TEMPLATES.values():
        template.check()
        subject, body = template.render(dict.fromkeys(PLACEHOLDERS, "value"))
        assert "{" not in subject + body
