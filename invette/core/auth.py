"""OAuth flow helpers — uzyskanie refresh tokena dla Google API.

Manualny flow w MVP (v0.1):
    1. Użytkownik tworzy OAuth client w GCP Console (z .json file)
    2. Wywołujesz `start_local_oauth_flow(scopes, client_secret_path)` →
       otwiera browser, czeka na callback, zwraca refresh_token.
    3. Token jest zapisywany do credentials.yaml.

Wymagane Google scopes dla invette (wszystko READ-ONLY):
    - https://www.googleapis.com/auth/adwords
    - https://www.googleapis.com/auth/analytics.readonly
    - https://www.googleapis.com/auth/tagmanager.readonly
    - https://www.googleapis.com/auth/spreadsheets.readonly
"""
from __future__ import annotations

from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

# Scopes które invette REQUIRES (jeden refresh_token na wszystko)
INVETTE_SCOPES = [
    "https://www.googleapis.com/auth/adwords",
    "https://www.googleapis.com/auth/analytics.readonly",
    "https://www.googleapis.com/auth/tagmanager.readonly",
    "https://www.googleapis.com/auth/spreadsheets.readonly",
]


def start_local_oauth_flow(
    client_secret_path: Path | str,
    scopes: list[str] | None = None,
    port: int = 0,
) -> dict[str, str]:
    """Uruchom OAuth flow w przeglądarce, zwróć credentials.

    Args:
        client_secret_path: ścieżka do client_secret.json z GCP Console
        scopes: lista scope-ów (default: INVETTE_SCOPES)
        port: port lokalnego serwera callback (0 = wybór auto)

    Returns:
        dict z kluczami: client_id, client_secret, refresh_token
    """
    flow = InstalledAppFlow.from_client_secrets_file(
        str(client_secret_path),
        scopes=scopes or INVETTE_SCOPES,
    )
    credentials = flow.run_local_server(port=port, prompt="consent", open_browser=True)

    if not credentials.refresh_token:
        raise RuntimeError(
            "OAuth flow nie zwrócił refresh_token. "
            "Sprawdź czy OAuth client w GCP jest typu 'Desktop' (nie 'Web'), "
            "i czy w flow został zaakceptowany 'offline access'."
        )

    return {
        "client_id": credentials.client_id,
        "client_secret": credentials.client_secret,
        "refresh_token": credentials.refresh_token,
    }


def build_oauth_credentials_for_google_apis(
    client_id: str,
    client_secret: str,
    refresh_token: str,
):
    """Zbuduj Google OAuth2 Credentials object do użycia w API klientach.

    Used internally by integrations (ga4.py, gtm.py, sheets.py) — wszystkie one
    używają standardowego google.oauth2.credentials.Credentials.
    """
    from google.oauth2.credentials import Credentials as GoogleCredentials

    return GoogleCredentials(
        token=None,  # access_token będzie odświeżony automatycznie z refresh_token
        refresh_token=refresh_token,
        client_id=client_id,
        client_secret=client_secret,
        token_uri="https://oauth2.googleapis.com/token",
    )
