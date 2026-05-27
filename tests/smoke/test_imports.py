"""Smoke test: czy invette package i wszystkie moduły importują się bez błędów.

Uruchom: `uv run pytest tests/smoke/`
"""
from __future__ import annotations


def test_top_level_imports():
    """invette package i top-level eksporty."""
    import invette
    assert invette.__version__
    assert hasattr(invette, "connect")
    assert hasattr(invette, "Account")
    assert hasattr(invette, "Credentials")
    assert hasattr(invette, "Registry")


def test_core_imports():
    """invette.core moduły."""
    from invette.core import config, registry, context, connect, auth
    assert config.invette_home
    assert registry.Account
    assert registry.Credentials
    assert registry.Registry
    assert context.InvetteContext
    assert connect.connect
    assert auth.INVETTE_SCOPES


def test_integrations_imports():
    """invette.integrations moduły — bez wywołań API."""
    from invette.integrations import google_ads, ga4, gtm, sheets
    assert google_ads.GoogleAdsClient
    assert ga4.GA4Client
    assert gtm.GTMClient
    assert sheets.SheetsClient


def test_cli_imports():
    """invette.cli — Typer app."""
    from invette.cli import app
    assert app


def test_invette_scopes():
    """OAuth scopes są kompletne i poprawne."""
    from invette.core.auth import INVETTE_SCOPES
    expected = {
        "https://www.googleapis.com/auth/adwords",
        "https://www.googleapis.com/auth/analytics.readonly",
        "https://www.googleapis.com/auth/tagmanager.readonly",
        "https://www.googleapis.com/auth/spreadsheets.readonly",
    }
    assert set(INVETTE_SCOPES) == expected


def test_account_model():
    """Account model z minimalnymi polami."""
    from invette import Account
    a = Account(alias="test", name="Test Client", id="123-456-7890")
    assert a.alias == "test"
    assert a.customer_id == "1234567890"
    assert a.folder_name == "test-1234567890"
    assert a.currency == "PLN"


def test_credentials_model():
    """Credentials model + is_complete check."""
    from invette import Credentials
    c = Credentials(
        developer_token="abc",
        client_id="cid",
        client_secret="cs",
        refresh_token="rt",
    )
    assert c.is_complete

    incomplete = Credentials(
        developer_token="",
        client_id="cid",
        client_secret="cs",
        refresh_token="rt",
    )
    assert not incomplete.is_complete


def test_invette_context_lazy_loading():
    """InvetteContext nie wywołuje API przy starcie."""
    from invette import Account
    from invette.core.context import InvetteContext
    from invette.core.registry import Registry

    a = Account(alias="t", name="Test", id="1234567890")
    reg = Registry()  # nie ładuje accounts.yaml dopóki nie zapyta

    ctx = InvetteContext(
        account=a, reg=reg, customer_id="1234567890",
    )
    assert ctx.account.alias == "t"
    assert ctx.customer_id == "1234567890"
    assert ctx._ads is None  # lazy: nie utworzone
    assert ctx._ga4 is None
    assert ctx._gtm is None
    assert ctx._sheets is None
