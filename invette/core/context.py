"""InvetteContext — wszystko czego potrzebuje skill do audytu, w jednym obiekcie.

Lazy-loading clientów: `ctx.ads`, `ctx.ga4`, `ctx.gtm`, `ctx.sheets` są tworzone
on-demand. Brak refresh tokena dla jednej integracji nie blokuje innych.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from invette.core.registry import Account, Registry

if TYPE_CHECKING:
    from invette.integrations.ga4 import GA4Client
    from invette.integrations.google_ads import GoogleAdsClient
    from invette.integrations.gtm import GTMClient
    from invette.integrations.sheets import SheetsClient


@dataclass
class InvetteContext:
    """Kontekst sesji audytowej dla jednego konta.

    Attributes:
        account: dane konta z accounts.yaml
        reg: Registry (do dostępu do credentials i innych kont)
        customer_id: ID konta bez myślników (do Google Ads API)
        ga4_property_id: GA4 property ID jeśli skonfigurowane (z profile.ga4_property)
        gtm_container_id: GTM container ID jeśli skonfigurowane (z profile.gtm_container)
        mcc_id: MCK ID jeśli konto pod managerem

    Lazy properties:
        ads: GoogleAdsClient — READ-ONLY zapytania GAQL
        ga4: GA4Client — GA4 Data API + Admin API
        gtm: GTMClient — Tag Manager API
        sheets: SheetsClient — Google Sheets API
    """

    account: Account
    reg: Registry
    customer_id: str
    ga4_property_id: str | None = None
    gtm_container_id: str | None = None
    mcc_id: str | None = None

    # Lazy-loaded clients (None until first access)
    _ads: Any = field(default=None, repr=False)
    _ga4: Any = field(default=None, repr=False)
    _gtm: Any = field(default=None, repr=False)
    _sheets: Any = field(default=None, repr=False)

    @property
    def ads(self) -> "GoogleAdsClient":
        """Google Ads client (lazy)."""
        if self._ads is None:
            from invette.integrations.google_ads import GoogleAdsClient
            self._ads = GoogleAdsClient(account=self.account, credentials=self.reg.credentials)
        return self._ads

    @property
    def ga4(self) -> "GA4Client":
        """GA4 Admin + Data API client (lazy)."""
        if self._ga4 is None:
            from invette.integrations.ga4 import GA4Client
            self._ga4 = GA4Client(credentials=self.reg.credentials, property_id=self.ga4_property_id)
        return self._ga4

    @property
    def gtm(self) -> "GTMClient":
        """Tag Manager API client (lazy)."""
        if self._gtm is None:
            from invette.integrations.gtm import GTMClient
            self._gtm = GTMClient(credentials=self.reg.credentials, container_id=self.gtm_container_id)
        return self._gtm

    @property
    def sheets(self) -> "SheetsClient":
        """Google Sheets API client (lazy)."""
        if self._sheets is None:
            from invette.integrations.sheets import SheetsClient
            self._sheets = SheetsClient(credentials=self.reg.credentials)
        return self._sheets

    @property
    def context(self) -> str:
        """Krótkie podsumowanie konfiguracji konta — do prezentacji w skillu."""
        parts = [f"{self.account.name}", f"ID: {self.account.id}", f"waluta: {self.account.currency}"]
        if self.ga4_property_id:
            parts.append(f"GA4: properties/{self.ga4_property_id}")
        else:
            parts.append("GA4: niepodłączone")
        if self.gtm_container_id:
            parts.append(f"GTM: {self.gtm_container_id}")
        if self.mcc_id:
            parts.append(f"MCC: {self.mcc_id}")
        if self.account.profile.notes:
            parts.append(f"notes: {self.account.profile.notes}")
        if self.account.profile.preferences:
            parts.append(f"preferencje: {', '.join(self.account.profile.preferences)}")
        return " | ".join(parts)
