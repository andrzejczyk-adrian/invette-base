"""Google Ads READ-ONLY client.

Wrapper na google-ads Python SDK. Wystawia tylko query (GAQL) — bez mutations.
Architektura inspirowana wzorcem BDOS-a, ale samodzielnie napisana.
"""
from __future__ import annotations

import logging
from typing import Any, Iterator

log = logging.getLogger(__name__)

# Pola w "micros" (dziel przez 1_000_000 dla wartości w walucie/sekundach)
MICROS_FIELDS_SUFFIX = "_micros"
EXTRA_MICROS_FIELDS = {"average_cpc", "cost_per_conversion"}


class GoogleAdsClient:
    """Read-only client dla Google Ads API.

    Buduje google-ads SDK client z OAuth credentials i wystawia metodę `query(gaql, customer_id)`.

    Example:
        from invette import connect
        ctx = connect("modnakiecka")
        rows = ctx.ads.query("SELECT campaign.name, metrics.cost_micros FROM campaign WHERE metrics.cost_micros > 0")
    """

    def __init__(self, account, credentials) -> None:
        """
        Args:
            account: invette.core.registry.Account
            credentials: invette.core.registry.Credentials
        """
        self.account = account
        self._credentials = credentials
        self._client = None

    def _build_client(self):
        """Lazy-build google-ads SDK client."""
        if self._client is not None:
            return self._client

        try:
            from google.ads.googleads.client import GoogleAdsClient as SDKClient
        except ImportError as exc:
            raise RuntimeError(
                "google-ads SDK nie jest zainstalowany. Uruchom: uv sync (lub pip install -e .)"
            ) from exc

        config = {
            "developer_token": self._credentials.developer_token,
            "client_id": self._credentials.client_id,
            "client_secret": self._credentials.client_secret,
            "refresh_token": self._credentials.refresh_token,
            "use_proto_plus": True,
        }
        if self._credentials.login_customer_id:
            config["login_customer_id"] = str(self._credentials.login_customer_id).replace("-", "")

        self._client = SDKClient.load_from_dict(config)
        return self._client

    def query(
        self,
        gaql: str,
        customer_id: str | None = None,
        page_size: int = 10_000,
    ) -> list[dict[str, Any]]:
        """Wykonaj zapytanie GAQL i zwróć listę dictów.

        Args:
            gaql: zapytanie GAQL (`SELECT ... FROM campaign WHERE ...`)
            customer_id: ID konta (bez myślników). Default: account.customer_id
            page_size: rozmiar strony (default 10k — domyślny limit Google)

        Returns:
            Lista dictów z polami z SELECT. Pola *_micros są automatycznie
            konwertowane na float (dzielone przez 1_000_000).
        """
        client = self._build_client()
        cid = (customer_id or self.account.customer_id).replace("-", "")

        service = client.get_service("GoogleAdsService")
        try:
            response = service.search(customer_id=cid, query=gaql, page_size=page_size)
        except Exception as exc:
            from google.ads.googleads.errors import GoogleAdsException
            if isinstance(exc, GoogleAdsException):
                errors = "\n".join(
                    f"  {err.error_code} {err.message}"
                    for err in exc.failure.errors
                )
                raise RuntimeError(f"GoogleAdsException w query:\n{errors}\n\nGAQL:\n{gaql}") from exc
            raise

        return [self._row_to_dict(row) for row in response]

    def query_iter(
        self,
        gaql: str,
        customer_id: str | None = None,
        page_size: int = 10_000,
    ) -> Iterator[dict[str, Any]]:
        """Iteracyjna wersja query — yield jeden wiersz na raz (oszczędność pamięci)."""
        client = self._build_client()
        cid = (customer_id or self.account.customer_id).replace("-", "")
        service = client.get_service("GoogleAdsService")
        response = service.search(customer_id=cid, query=gaql, page_size=page_size)
        for row in response:
            yield self._row_to_dict(row)

    def list_accessible_customers(self) -> list[str]:
        """Lista customer IDs dostępnych dla bieżącego OAuth tokena.

        Używane do walidacji setup'a i pokazywania użytkownikowi co ma w portfolio.

        Returns:
            Lista resource names typu "customers/1234567890" (bez myślników).
        """
        client = self._build_client()
        service = client.get_service("CustomerService")
        try:
            response = service.list_accessible_customers()
        except Exception as exc:
            raise RuntimeError(
                f"Nie można pobrać listy dostępnych kont: {exc}\n"
                "Sprawdź developer_token i refresh_token w ~/.invette/credentials.yaml"
            ) from exc
        return list(response.resource_names)

    # ─────────────────────────────────────────────────────────────────
    # Internal — proto → dict
    # ─────────────────────────────────────────────────────────────────

    def _row_to_dict(self, row) -> dict[str, Any]:
        """Konwertuj proto-buf row na flat dict z konwersją micros → waluta."""
        result: dict[str, Any] = {}
        # google-ads proto-plus exposes row as nested object. Flatten do dict
        # przez walk po atrybutach.
        self._walk_proto(row, "", result)

        # Konwersja micros
        for key in list(result.keys()):
            if key.endswith(MICROS_FIELDS_SUFFIX) and isinstance(result[key], (int, float)):
                clean_key = key[: -len(MICROS_FIELDS_SUFFIX)]
                result[clean_key] = result[key] / 1_000_000
        # Dodatkowe nie-micros pola w micros
        for key in EXTRA_MICROS_FIELDS:
            if key in result and isinstance(result[key], (int, float)):
                result[key] = result[key] / 1_000_000

        return result

    def _walk_proto(self, obj, prefix: str, out: dict[str, Any]) -> None:
        """Recursive flatten proto → dict z dotted keys."""
        # Proto messages w google-ads mają .DESCRIPTOR i .ListFields()
        try:
            fields = obj._pb.ListFields()  # proto-plus _pb access
        except AttributeError:
            # Scalar value — store directly
            out[prefix.rstrip(".")] = obj
            return

        for field_descriptor, value in fields:
            key = f"{prefix}{field_descriptor.name}"
            if field_descriptor.message_type and not field_descriptor.label == 3:
                # Nested message — recurse
                nested = getattr(obj, field_descriptor.name)
                self._walk_proto(nested, key + ".", out)
            elif field_descriptor.enum_type:
                # Enum — store both numeric and string name
                out[key] = field_descriptor.enum_type.values_by_number[value].name
            elif field_descriptor.label == 3:
                # Repeated — store as list
                out[key] = list(value) if value else []
            else:
                out[key] = value
