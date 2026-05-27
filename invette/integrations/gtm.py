"""Google Tag Manager API v2 (READ-ONLY).

Wystawia accounts → containers → tags / triggers / variables.
Używa scope: https://www.googleapis.com/auth/tagmanager.readonly.
"""
from __future__ import annotations

import logging
from typing import Any

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from invette.core.auth import build_oauth_credentials_for_google_apis

log = logging.getLogger(__name__)

_SCOPE_HINT = """\
GTM API nie ma dostępu. Refresh token nie zawiera scope 'tagmanager.readonly'.

Jak naprawić:
1. Włącz Tag Manager API w GCP Console:
   https://console.cloud.google.com/apis/library/tagmanager.googleapis.com
2. Re-run OAuth: `invette auth refresh` (z full INVETTE_SCOPES).
"""


class GTMClient:
    """Read-only client dla Tag Manager API v2.

    Example:
        ctx = connect("modnakiecka")
        accounts = ctx.gtm.list_accounts()
        for account in accounts:
            for container in ctx.gtm.list_containers(account["accountId"]):
                print(container["publicId"])  # GTM-XXXXXX
    """

    def __init__(self, credentials, container_id: str | None = None) -> None:
        self._credentials = credentials
        self.container_id = container_id  # default GTM container z account profile
        self._service = None

    def _service_client(self):
        if self._service is None:
            creds = build_oauth_credentials_for_google_apis(
                client_id=self._credentials.client_id,
                client_secret=self._credentials.client_secret,
                refresh_token=self._credentials.refresh_token,
            )
            self._service = build("tagmanager", "v2", credentials=creds, cache_discovery=False)
        return self._service

    def _execute(self, request) -> Any:
        try:
            return request.execute()
        except HttpError as exc:
            if exc.resp.status in (403, 401):
                raise PermissionError(_SCOPE_HINT) from exc
            raise

    # ─────────────────────────────────────────────────────────────────
    # Listings
    # ─────────────────────────────────────────────────────────────────

    def list_accounts(self) -> list[dict[str, Any]]:
        """Lista wszystkich GTM accounts dla użytkownika.

        Returns:
            [{accountId, name, ...}, ...]
        """
        svc = self._service_client()
        response = self._execute(svc.accounts().list())
        return response.get("account", [])

    def list_containers(self, account_id: str) -> list[dict[str, Any]]:
        """Lista containers w danym account.

        Args:
            account_id: numeric account ID (np. "12345678")
        """
        svc = self._service_client()
        parent = f"accounts/{account_id}"
        response = self._execute(svc.accounts().containers().list(parent=parent))
        return response.get("container", [])

    def list_workspaces(self, account_id: str, container_id: str) -> list[dict[str, Any]]:
        """Lista workspaces (środowisk pracy) w containerze.

        Args:
            account_id: numeric account ID
            container_id: numeric container ID (NIE GTM-XXXXXX — to publicId)
        """
        svc = self._service_client()
        parent = f"accounts/{account_id}/containers/{container_id}"
        response = self._execute(svc.accounts().containers().workspaces().list(parent=parent))
        return response.get("workspace", [])

    def list_tags(self, account_id: str, container_id: str, workspace_id: str) -> list[dict[str, Any]]:
        """Lista tagów w workspace.

        Args:
            account_id, container_id, workspace_id: numeric IDs
        """
        svc = self._service_client()
        parent = f"accounts/{account_id}/containers/{container_id}/workspaces/{workspace_id}"
        response = self._execute(svc.accounts().containers().workspaces().tags().list(parent=parent))
        return response.get("tag", [])

    def list_triggers(self, account_id: str, container_id: str, workspace_id: str) -> list[dict[str, Any]]:
        """Lista triggerów (reguł) w workspace."""
        svc = self._service_client()
        parent = f"accounts/{account_id}/containers/{container_id}/workspaces/{workspace_id}"
        response = self._execute(svc.accounts().containers().workspaces().triggers().list(parent=parent))
        return response.get("trigger", [])

    def list_variables(self, account_id: str, container_id: str, workspace_id: str) -> list[dict[str, Any]]:
        """Lista variables w workspace."""
        svc = self._service_client()
        parent = f"accounts/{account_id}/containers/{container_id}/workspaces/{workspace_id}"
        response = self._execute(svc.accounts().containers().workspaces().variables().list(parent=parent))
        return response.get("variable", [])

    def get_container_versions(self, account_id: str, container_id: str) -> list[dict[str, Any]]:
        """Wersje containera (Published versions)."""
        svc = self._service_client()
        parent = f"accounts/{account_id}/containers/{container_id}"
        response = self._execute(svc.accounts().containers().versionHeaders().list(parent=parent))
        return response.get("containerVersionHeader", [])

    def find_container_by_public_id(self, public_id: str) -> dict[str, Any] | None:
        """Znajdź container po publicId (GTM-XXXXXX) wśród wszystkich accounts.

        Args:
            public_id: np. "GTM-NXP6BJW"

        Returns:
            dict z polami accountId, containerId, publicId, ... lub None jeśli nie znaleziono
        """
        accounts = self.list_accounts()
        for account in accounts:
            account_id = account["accountId"]
            for container in self.list_containers(account_id):
                if container.get("publicId") == public_id:
                    return container
        return None
