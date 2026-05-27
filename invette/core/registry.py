"""Registry — wczytywanie kont z ~/.invette/accounts.yaml + credentials z ~/.invette/credentials.yaml.

Architektura czysto inspirowana wzorcem BDOS-a (Registry → Credentials → integration services),
ale wszystkie modele i logika napisane od zera.
"""
from __future__ import annotations

import logging
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from invette.core.config import accounts_file, credentials_file

log = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════
# Models
# ═══════════════════════════════════════════════════════════════════


class AccountProfile(BaseModel):
    """Profil konta — preferencje, GA4 property, GTM container, notatki.

    Wszystkie pola opcjonalne — invette używa ich jako kontekstu dla audytu,
    ale nie wymaga konkretnych wartości.
    """
    model_config = ConfigDict(extra="ignore")

    notes: str = ""                            # dowolne notatki użytkownika
    ga4_property: str | None = None            # GA4 property ID (sam numer, "123456789")
    gtm_container: str | None = None           # GTM container ID ("GTM-XXXXXX")
    preferences: list[str] = Field(default_factory=list)
    onboarded_at: str = ""                     # ISO date

    @field_validator("notes", "onboarded_at", mode="before")
    @classmethod
    def _none_to_empty(cls, v: Any) -> str:
        return v if v is not None else ""


class Account(BaseModel):
    """Konto Google Ads zarejestrowane w invette.

    Read-only — invette nie modyfikuje kont, audytuje.
    """
    model_config = ConfigDict(extra="ignore")

    alias: str                                  # krótki alias do `connect("alias")`
    name: str                                   # czytelna nazwa klienta
    id: str                                     # customer ID ("123-456-7890" lub "1234567890")
    currency: str = "PLN"
    mcc_id: str | None = None                  # MCK manager account ID
    profile: AccountProfile = Field(default_factory=AccountProfile)

    @property
    def customer_id(self) -> str:
        """Customer ID bez myślników (do Google Ads API)."""
        return self.id.replace("-", "")

    @property
    def folder_name(self) -> str:
        """Nazwa folderu dla danych konta: '<alias>-<id_bez_myślników>'."""
        return f"{self.alias}-{self.customer_id}"


class Credentials(BaseModel):
    """OAuth credentials wspólne dla wszystkich Google API.

    Jeden refresh_token z wieloma scope'ami — Google Ads + GA4 + Sheets + GTM.
    """
    model_config = ConfigDict(extra="ignore")

    developer_token: str
    client_id: str
    client_secret: str
    refresh_token: str
    login_customer_id: str | None = None       # MCK ID jeśli operujesz przez Manager

    # Scope-y nie są zapisywane — wynikają z OAuth flow (sprawdzane tokenem)
    @property
    def is_complete(self) -> bool:
        return bool(self.developer_token and self.client_id
                    and self.client_secret and self.refresh_token)


# ═══════════════════════════════════════════════════════════════════
# Registry — centralny katalog kont + credentials
# ═══════════════════════════════════════════════════════════════════


class Registry:
    """Wczytuje konta i credentials z ~/.invette/.

    Idempotentne — można tworzyć wielokrotnie. Cache na lazy load.
    """

    def __init__(self) -> None:
        self._accounts: dict[str, Account] | None = None
        self._credentials: Credentials | None = None

    # --- Accounts ---

    def _load_accounts(self) -> dict[str, Account]:
        path = accounts_file()
        if not path.exists():
            return {}
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            raise RuntimeError(f"Nieprawidłowy YAML w {path}: {exc}") from exc

        accounts: dict[str, Account] = {}
        for alias, account_data in data.get("accounts", {}).items():
            account_data = dict(account_data or {})
            account_data["alias"] = alias  # alias zawsze z klucza
            accounts[alias] = Account(**account_data)
        return accounts

    def all(self) -> list[Account]:
        """Lista wszystkich zarejestrowanych kont."""
        if self._accounts is None:
            self._accounts = self._load_accounts()
        return list(self._accounts.values())

    def aliases(self) -> list[str]:
        """Same aliasy (do walidacji `connect()`)."""
        return [a.alias for a in self.all()]

    def get(self, alias: str) -> Account:
        """Pobierz konto po aliasie — błąd z listą dostępnych aliasów jeśli brak."""
        if self._accounts is None:
            self._accounts = self._load_accounts()
        if alias not in self._accounts:
            available = ", ".join(sorted(self._accounts.keys())) or "(brak kont)"
            raise KeyError(
                f"Nie ma konta o aliasie '{alias}'.\n"
                f"Dostępne: {available}\n"
                f"Dodaj nowe: `invette accounts add` lub edytuj {accounts_file()}"
            )
        return self._accounts[alias]

    def add_account(self, account: Account) -> None:
        """Dodaj/zaktualizuj konto i zapisz do accounts.yaml."""
        if self._accounts is None:
            self._accounts = self._load_accounts()
        self._accounts[account.alias] = account
        self._save_accounts()

    def _save_accounts(self) -> None:
        path = accounts_file()
        data = {
            "accounts": {
                a.alias: a.model_dump(exclude={"alias"}, exclude_none=True)
                for a in self._accounts.values()
            }
        }
        path.write_text(
            yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )

    # --- Credentials ---

    @property
    def credentials(self) -> Credentials:
        """Wczytaj credentials z ~/.invette/credentials.yaml.

        Raises:
            FileNotFoundError jeśli plik nie istnieje (uruchom `invette auth setup`)
            ValueError jeśli plik niekompletny
        """
        if self._credentials is not None:
            return self._credentials
        path = credentials_file()
        if not path.exists():
            raise FileNotFoundError(
                f"Brak {path}.\n"
                "Uruchom: `invette auth setup` lub `setup.ps1` w katalogu invette-base."
            )
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            raise RuntimeError(f"Nieprawidłowy YAML w {path}: {exc}") from exc

        creds = Credentials(**data)
        if not creds.is_complete:
            raise ValueError(
                f"Niekompletne credentials w {path}. "
                f"Brak: {', '.join(k for k in ['developer_token', 'client_id', 'client_secret', 'refresh_token'] if not getattr(creds, k))}"
            )
        self._credentials = creds
        return creds

    def save_credentials(self, creds: Credentials) -> None:
        """Zapisz credentials do ~/.invette/credentials.yaml (overwrites)."""
        path = credentials_file()
        path.write_text(
            yaml.safe_dump(creds.model_dump(exclude_none=True), sort_keys=False),
            encoding="utf-8",
        )
        # Restrict permissions on Unix (0600 — owner read/write only)
        try:
            import os
            os.chmod(path, 0o600)
        except (OSError, AttributeError):
            pass  # Windows nie obsługuje POSIX permissions
        self._credentials = creds
