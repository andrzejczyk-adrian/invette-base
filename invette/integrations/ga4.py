"""Google Analytics 4 — Data API v1beta + Admin API v1beta (READ-ONLY).

Realtime, raporty, lista properties.
Używa wspólnych OAuth credentials z invette.core.registry.Credentials.

Architektura inspirowana BDOS-em (bdos/integrations/analytics.py), implementacja własna.
"""
from __future__ import annotations

import logging
from typing import Any

from invette.core.auth import build_oauth_credentials_for_google_apis

log = logging.getLogger(__name__)

_SCOPE_HINT = """\
GA4 API nie ma dostępu. Twój refresh_token nie zawiera scope 'analytics.readonly'.

Jak naprawić:
1. Włącz GA4 Data API i GA4 Admin API w GCP Console (ten sam projekt co Google Ads):
   - https://console.cloud.google.com/apis/library/analyticsdata.googleapis.com
   - https://console.cloud.google.com/apis/library/analyticsadmin.googleapis.com
2. Re-run OAuth: `invette auth refresh` (lub setup.ps1) — flow zawiera wszystkie INVETTE_SCOPES.
"""


class GA4Client:
    """Read-only client dla GA4 Data + Admin API.

    Example:
        ctx = connect("modnakiecka")
        # Listing properties dostępnych dla użytkownika
        props = ctx.ga4.list_properties()
        # Run report dla konkretnego property
        rows = ctx.ga4.run_report(
            property_id="properties/123456789",
            dimensions=["country"],
            metrics=["sessions", "totalUsers"],
            date_from="2026-05-01",
            date_to="2026-05-27",
        )
    """

    def __init__(self, credentials, property_id: str | None = None) -> None:
        """
        Args:
            credentials: invette.core.registry.Credentials
            property_id: opcjonalny default GA4 property (numer bez "properties/")
        """
        self._credentials = credentials
        self.property_id = property_id  # może być None — wtedy wszystkie wywołania wymagają explicit
        self._admin = None
        self._data = None

    def _google_creds(self):
        return build_oauth_credentials_for_google_apis(
            client_id=self._credentials.client_id,
            client_secret=self._credentials.client_secret,
            refresh_token=self._credentials.refresh_token,
        )

    def _admin_client(self):
        if self._admin is None:
            from google.analytics.admin_v1beta import AnalyticsAdminServiceClient
            self._admin = AnalyticsAdminServiceClient(credentials=self._google_creds())
        return self._admin

    def _data_client(self):
        if self._data is None:
            from google.analytics.data_v1beta import BetaAnalyticsDataClient
            self._data = BetaAnalyticsDataClient(credentials=self._google_creds())
        return self._data

    def _resolve_property(self, property_id: str | None) -> str:
        """Zbuduj 'properties/<id>' z różnych formatów."""
        pid = property_id or self.property_id
        if not pid:
            raise ValueError(
                "Brak property_id. Podaj w wywołaniu metody lub ustaw w accounts.yaml: "
                "profile.ga4_property."
            )
        return pid if str(pid).startswith("properties/") else f"properties/{pid}"

    # ─────────────────────────────────────────────────────────────────
    # Admin API — properties, streams, conversion events
    # ─────────────────────────────────────────────────────────────────

    def list_properties(self) -> list[dict[str, str]]:
        """Lista wszystkich GA4 properties dostępnych dla użytkownika.

        Returns:
            [{account, account_name, property_id, property_name}, ...]
        """
        admin = self._admin_client()
        try:
            summaries = admin.list_account_summaries()
        except Exception as exc:
            self._maybe_scope_error(exc)
            raise

        properties = []
        for summary in summaries:
            for prop in summary.property_summaries:
                properties.append({
                    "account": summary.account,
                    "account_name": summary.display_name,
                    "property_id": prop.property.split("/")[-1],
                    "property_name": prop.display_name,
                })
        return properties

    def list_data_streams(self, property_id: str | None = None) -> list[dict[str, Any]]:
        """Lista data streams dla property (Web / iOS / Android)."""
        admin = self._admin_client()
        try:
            from google.analytics.admin_v1beta import ListDataStreamsRequest
            request = ListDataStreamsRequest(parent=self._resolve_property(property_id))
            response = admin.list_data_streams(request=request)
        except Exception as exc:
            self._maybe_scope_error(exc)
            raise

        streams = []
        for stream in response:
            streams.append({
                "name": stream.name,
                "display_name": stream.display_name,
                "type": stream.type_.name if hasattr(stream.type_, "name") else str(stream.type_),
                "create_time": str(stream.create_time) if stream.create_time else None,
            })
        return streams

    def list_google_ads_links(self, property_id: str | None = None) -> list[dict[str, Any]]:
        """Lista połączeń GA4 → Google Ads dla property."""
        admin = self._admin_client()
        try:
            from google.analytics.admin_v1beta import ListGoogleAdsLinksRequest
            request = ListGoogleAdsLinksRequest(parent=self._resolve_property(property_id))
            response = admin.list_google_ads_links(request=request)
        except Exception as exc:
            self._maybe_scope_error(exc)
            raise

        links = []
        for link in response:
            links.append({
                "name": link.name,
                "customer_id": link.customer_id,
                "ads_personalization_enabled": link.ads_personalization_enabled,
                "create_time": str(link.create_time) if link.create_time else None,
            })
        return links

    # ─────────────────────────────────────────────────────────────────
    # Data API — Run Report
    # ─────────────────────────────────────────────────────────────────

    def run_report(
        self,
        dimensions: list[str],
        metrics: list[str],
        date_from: str = "30daysAgo",
        date_to: str = "today",
        property_id: str | None = None,
        dimension_filter: dict | None = None,
        limit: int = 10_000,
    ) -> list[dict[str, Any]]:
        """Wykonaj GA4 Run Report.

        Args:
            dimensions: lista nazw wymiarów (np. ["country", "deviceCategory"])
            metrics: lista nazw metryk (np. ["sessions", "totalUsers"])
            date_from: data początkowa ("2026-05-01" lub "30daysAgo")
            date_to: data końcowa
            property_id: GA4 property (default: self.property_id)
            dimension_filter: opcjonalny filtr {"dimension": "country", "values": ["Poland"]}
            limit: max wierszy

        Returns:
            Lista dictów z kluczami = nazwy dimensions + metrics.
        """
        from google.analytics.data_v1beta.types import (
            DateRange, Dimension, Metric, RunReportRequest, Filter, FilterExpression,
        )

        data = self._data_client()

        request = RunReportRequest(
            property=self._resolve_property(property_id),
            dimensions=[Dimension(name=d) for d in dimensions],
            metrics=[Metric(name=m) for m in metrics],
            date_ranges=[DateRange(start_date=date_from, end_date=date_to)],
            limit=limit,
        )

        if dimension_filter:
            dim = dimension_filter["dimension"]
            values = dimension_filter["values"]
            request.dimension_filter = FilterExpression(
                filter=Filter(
                    field_name=dim,
                    in_list_filter=Filter.InListFilter(values=values),
                )
            )

        try:
            response = data.run_report(request)
        except Exception as exc:
            self._maybe_scope_error(exc)
            raise

        # Build rows
        rows = []
        dim_names = [d.name for d in request.dimensions]
        met_names = [m.name for m in request.metrics]
        for r in response.rows:
            row = {}
            for i, dv in enumerate(r.dimension_values):
                row[dim_names[i]] = dv.value
            for i, mv in enumerate(r.metric_values):
                # Spróbuj sparsować jako float, fallback do string
                try:
                    row[met_names[i]] = float(mv.value)
                except (ValueError, AttributeError):
                    row[met_names[i]] = mv.value
            rows.append(row)
        return rows

    def run_realtime_report(
        self,
        dimensions: list[str],
        metrics: list[str],
        property_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Realtime Report — co dzieje się NA STRONIE TERAZ (ostatnie 30 minut).

        Mniej elastyczne wymiary/metryki — patrz https://developers.google.com/analytics/devguides/reporting/data/v1/realtime-api-schema.
        """
        from google.analytics.data_v1beta.types import (
            Dimension, Metric, RunRealtimeReportRequest,
        )
        data = self._data_client()

        request = RunRealtimeReportRequest(
            property=self._resolve_property(property_id),
            dimensions=[Dimension(name=d) for d in dimensions],
            metrics=[Metric(name=m) for m in metrics],
        )
        try:
            response = data.run_realtime_report(request)
        except Exception as exc:
            self._maybe_scope_error(exc)
            raise

        rows = []
        dim_names = [d.name for d in request.dimensions]
        met_names = [m.name for m in request.metrics]
        for r in response.rows:
            row = {}
            for i, dv in enumerate(r.dimension_values):
                row[dim_names[i]] = dv.value
            for i, mv in enumerate(r.metric_values):
                try:
                    row[met_names[i]] = float(mv.value)
                except (ValueError, AttributeError):
                    row[met_names[i]] = mv.value
            rows.append(row)
        return rows

    # ─────────────────────────────────────────────────────────────────
    # Error handling
    # ─────────────────────────────────────────────────────────────────

    def _maybe_scope_error(self, exc: Exception) -> None:
        msg = str(exc)
        if "SCOPE" in msg.upper() or "authentication scopes" in msg.lower():
            raise PermissionError(_SCOPE_HINT) from exc
        if "has not been used" in msg or "is disabled" in msg:
            raise PermissionError(
                "GA4 Data API lub Admin API jest wyłączone w GCP Console.\n"
                "Włącz: https://console.cloud.google.com/apis/library/analyticsdata.googleapis.com\n"
                "Włącz: https://console.cloud.google.com/apis/library/analyticsadmin.googleapis.com"
            ) from exc
