"""Google Sheets API (READ + minimal write).

W MVP używamy głównie READ (dla sync KB w BDOS_ITSL).
Scope: https://www.googleapis.com/auth/spreadsheets.readonly
"""
from __future__ import annotations

import logging
from typing import Any

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from invette.core.auth import build_oauth_credentials_for_google_apis

log = logging.getLogger(__name__)

_SCOPE_HINT = """\
Sheets API nie ma dostępu. Refresh token nie zawiera scope 'spreadsheets.readonly'.

Jak naprawić:
1. Włącz Google Sheets API w GCP Console:
   https://console.cloud.google.com/apis/library/sheets.googleapis.com
2. Re-run OAuth: `invette auth refresh`.
"""


class SheetsClient:
    """Read-only client dla Google Sheets API.

    Example:
        ctx = connect("modnakiecka")
        spreadsheet = ctx.sheets.get_spreadsheet("1ABC...XYZ")
        rows = ctx.sheets.get_values("1ABC...XYZ", "Sheet1!A1:Z1000")
    """

    def __init__(self, credentials) -> None:
        self._credentials = credentials
        self._service = None

    def _service_client(self):
        if self._service is None:
            creds = build_oauth_credentials_for_google_apis(
                client_id=self._credentials.client_id,
                client_secret=self._credentials.client_secret,
                refresh_token=self._credentials.refresh_token,
            )
            self._service = build("sheets", "v4", credentials=creds, cache_discovery=False)
        return self._service

    def _execute(self, request) -> Any:
        try:
            return request.execute()
        except HttpError as exc:
            if exc.resp.status in (403, 401):
                raise PermissionError(_SCOPE_HINT) from exc
            raise

    def get_spreadsheet(self, spreadsheet_id: str) -> dict[str, Any]:
        """Pełne metadata spreadsheetu — title, sheets (z gid + nazwa), ...

        Returns:
            dict zgodny z Sheets API: properties (title, locale, ...), sheets (list).
        """
        svc = self._service_client()
        return self._execute(svc.spreadsheets().get(spreadsheetId=spreadsheet_id))

    def list_sheets(self, spreadsheet_id: str) -> list[dict[str, str]]:
        """Lista zakładek (kart) arkusza.

        Returns:
            [{sheet_id, title, index}, ...]
        """
        ss = self.get_spreadsheet(spreadsheet_id)
        return [
            {
                "sheet_id": str(s["properties"]["sheetId"]),
                "title": s["properties"]["title"],
                "index": s["properties"].get("index", 0),
            }
            for s in ss.get("sheets", [])
        ]

    def get_values(
        self,
        spreadsheet_id: str,
        range_a1: str,
        value_render_option: str = "FORMATTED_VALUE",
    ) -> list[list[Any]]:
        """Pobierz wartości z zakresu A1 notation.

        Args:
            spreadsheet_id: ID arkusza
            range_a1: zakres typu "Sheet1!A1:Z1000" lub "A:Z" (cały arkusz)
            value_render_option: FORMATTED_VALUE | UNFORMATTED_VALUE | FORMULA

        Returns:
            Lista wierszy (każdy wiersz = lista cel; brak cel = krótszy wiersz).
        """
        svc = self._service_client()
        response = self._execute(svc.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range=range_a1,
            valueRenderOption=value_render_option,
        ))
        return response.get("values", [])

    def get_values_as_dicts(
        self,
        spreadsheet_id: str,
        range_a1: str,
    ) -> list[dict[str, Any]]:
        """Pobierz wiersze jako list[dict] — pierwsza linia to nagłówki.

        Convenience wrapper na get_values dla typowego "tabela z nagłówkami".
        """
        rows = self.get_values(spreadsheet_id, range_a1)
        if not rows:
            return []
        headers = rows[0]
        result = []
        for row in rows[1:]:
            # padding pustych komórek
            padded = list(row) + [""] * (len(headers) - len(row))
            result.append(dict(zip(headers, padded)))
        return result
