"""Where one user's data lives: a private folder for files, the system keychain for secrets."""

import os
from pathlib import Path

import keyring
from keyring.errors import KeyringError
from platformdirs import user_data_path
from pydantic import BaseModel, Field, field_validator

from jawbber.claude import PLAN_DEFAULT
from jawbber.errors import JawbberError
from jawbber.models import ContactKind, Profile, Window
from jawbber.templates import DEFAULT_TEMPLATES, Template

_KEYCHAIN_SERVICE = "jawbber"
_MAX_RESUME_BYTES = 10 * 1024 * 1024


class Settings(BaseModel):
    full_name: str = ""
    phone: str = ""
    link: str = ""
    gmail_address: str = ""
    model: str = PLAN_DEFAULT
    # Gmail allows 500 a day; staying far below that keeps a personal account out of trouble.
    daily_limit: int = Field(default=40, ge=1, le=100)
    blocked_domains: list[str] = []
    send_window: Window | None = None  # The one used last. None means right away.
    templates: dict[ContactKind, Template] = DEFAULT_TEMPLATES

    @field_validator("templates")
    @classmethod
    def _keep_every_kind(
        cls, templates: dict[ContactKind, Template]
    ) -> dict[ContactKind, Template]:
        return DEFAULT_TEMPLATES | templates


class Workspace:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or Path(
            os.environ.get("JAWBBER_HOME") or user_data_path("jawbber", appauthor=False)
        )
        self.root.mkdir(parents=True, exist_ok=True)
        self.database = self.root / "jawbber.db"
        self.resume = self.root / "resume.pdf"
        self._profile = self.root / "profile.json"
        # An earlier version's summary, which had no suggested roles. Claude reads the resume again.
        (self.root / "profile.txt").unlink(missing_ok=True)
        self._settings = self.root / "settings.json"

    def settings(self) -> Settings:
        if not self._settings.exists():
            return Settings()
        return Settings.model_validate_json(self._settings.read_text(encoding="utf-8"))

    def save_settings(self, settings: Settings) -> None:
        draft = self._settings.with_suffix(".tmp")
        draft.write_text(settings.model_dump_json(indent=2), encoding="utf-8")
        draft.replace(self._settings)

    def save_resume(self, pdf: bytes) -> None:
        if not pdf.startswith(b"%PDF"):
            raise JawbberError("Your resume needs to be a PDF file.")
        if len(pdf) > _MAX_RESUME_BYTES:
            raise JawbberError("Your resume is over 10 MB. Export a smaller PDF.")
        self.resume.write_bytes(pdf)
        self._profile.unlink(missing_ok=True)  # It described the old resume.

    def profile(self) -> Profile | None:
        if not self._profile.exists():
            return None
        return Profile.model_validate_json(self._profile.read_text(encoding="utf-8"))

    def save_profile(self, profile: Profile) -> None:
        self._profile.write_text(profile.model_dump_json(indent=2), encoding="utf-8")


class Secret:
    """A password in the system keychain. An environment variable, if set, takes priority."""

    def __init__(self, name: str, env: str) -> None:
        self._name = name
        self._env = env

    def get(self) -> str | None:
        if value := os.environ.get(self._env):
            return value
        try:
            return keyring.get_password(_KEYCHAIN_SERVICE, self._name)
        except KeyringError:
            return None

    def set(self, value: str) -> None:
        try:
            keyring.set_password(_KEYCHAIN_SERVICE, self._name, value)
        except KeyringError as error:
            raise JawbberError(
                f"This computer has no keychain to store it in. Set {self._env} instead."
            ) from error


GMAIL_APP_PASSWORD = Secret("gmail-app-password", env="JAWBBER_GMAIL_APP_PASSWORD")
