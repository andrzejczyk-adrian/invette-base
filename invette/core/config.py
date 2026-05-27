"""Konfiguracja paths invette — gdzie żyją accounts.yaml, credentials.yaml, cache.

Convention:
    ~/.invette/accounts.yaml      — lista kont użytkownika
    ~/.invette/credentials.yaml   — OAuth credentials (developer_token, refresh_token itp.)
    ~/.invette/cache.db           — SQLite cache dla query results (opcjonalnie, MVP może być no-op)

Wszystko jest **user-side** (nie commitowane do repo invette-base).
"""
from __future__ import annotations

import os
from pathlib import Path


def invette_home() -> Path:
    """Zwróć katalog ~/.invette/ (tworzy jeśli brak)."""
    override = os.environ.get("INVETTE_HOME")
    if override:
        path = Path(override).expanduser().resolve()
    else:
        path = Path.home() / ".invette"
    path.mkdir(parents=True, exist_ok=True)
    return path


def accounts_file() -> Path:
    """Ścieżka do accounts.yaml."""
    return invette_home() / "accounts.yaml"


def credentials_file() -> Path:
    """Ścieżka do credentials.yaml."""
    return invette_home() / "credentials.yaml"


def cache_file() -> Path:
    """Ścieżka do cache.db (SQLite cache; może być no-op w v0.1)."""
    return invette_home() / "cache.db"


def project_root() -> Path:
    """Znajdź root projektu invette-base (gdzie jest pyproject.toml + invette/).

    Primary: pozycja tego pliku.
    Fallback: walk-up od cwd.
    """
    from_file = Path(__file__).resolve().parent.parent.parent
    if (from_file / "pyproject.toml").exists() and (from_file / "invette").is_dir():
        return from_file

    current = Path.cwd()
    for parent in [current, *current.parents]:
        if (parent / "pyproject.toml").exists() and (parent / "invette").is_dir():
            return parent

    raise RuntimeError(
        f"Nie mogę znaleźć root projektu invette-base. "
        f"Sprawdzałem: {from_file}, cwd walk-up. "
        f"Uruchom z katalogu projektu lub jego podkatalogu."
    )
