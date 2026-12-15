import pytest

from jawbber.addresses import belongs_to, clean_domain, person_guesses


def locals_for(name: str, **kwargs: object) -> list[str]:
    return [guess.address.split("@")[0] for guess in person_guesses(name, "x.com", **kwargs)]


def test_likeliest_addresses_come_first() -> None:
    assert locals_for("Asha Rao")[:4] == ["asha", "asha.rao", "asharao", "arao"]


def test_titles_accents_and_single_names() -> None:
    assert locals_for("Dr. José Núñez")[:2] == ["jose", "jose.nunez"]
    assert locals_for("Madonna") == ["madonna"]
    assert locals_for("李雷") == []


def test_middle_names_add_combinations() -> None:
    assert "krishna.teja" in locals_for("Krishna Teja Rao")
    assert "krishna.teja" not in locals_for("Krishna Rao")


def test_shared_inboxes_and_initials_are_never_guessed() -> None:
    assert "pr" not in locals_for("Priya R")
    assert "sales" not in locals_for("Sales Person")


def test_learns_from_colleagues() -> None:
    assert locals_for("Asha Rao", known_pattern="{f}{last}")[0] == "arao"
    assert locals_for("Asha Rao", failed={"{first}"})[-1] == "asha"


@pytest.mark.parametrize(
    ("text", "domain"),
    [
        ("https://www.Example.com/jobs", "example.com"),
        ("hello@example.co.in", "example.co.in"),
        ("gmail.com", None),
        ("not a domain", None),
        ("", None),
    ],
)
def test_clean_domain(text: str, domain: str | None) -> None:
    assert clean_domain(text) == domain


def test_belongs_to_is_not_fooled_by_lookalikes() -> None:
    assert belongs_to("a@mail.acme.com", "acme.com")
    assert not belongs_to("a@notacme.com", "acme.com")
    assert not belongs_to("a@acme.com.evil.io", "acme.com")
