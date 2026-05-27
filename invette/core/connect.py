"""connect() — entry point dla skilli i kodu użytkownika.

Użycie:
    from invette import connect
    ctx = connect("alias-konta")
    rows = ctx.ads.query("SELECT campaign.name FROM campaign LIMIT 10")
"""
from __future__ import annotations

import io
import sys

from invette.core.context import InvetteContext
from invette.core.registry import Registry


def connect(alias: str) -> InvetteContext:
    """Zbuduj InvetteContext dla aliasu konta.

    Args:
        alias: alias zarejestrowany w ~/.invette/accounts.yaml

    Returns:
        InvetteContext z lazy-loaded `ads`, `ga4`, `gtm`, `sheets` properties.

    Raises:
        KeyError: brak konta o tym aliasie (lista dostępnych w błędzie)
        FileNotFoundError: brak credentials.yaml (uruchom `invette auth setup`)
    """
    # UTF-8 stdout (dla polskich znaków w outputach)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, io.UnsupportedOperation):
        pass  # stdout jest pipe/przekierowany

    reg = Registry()
    account = reg.get(alias)  # raises KeyError jeśli brak

    return InvetteContext(
        account=account,
        reg=reg,
        customer_id=account.customer_id,
        ga4_property_id=account.profile.ga4_property,
        gtm_container_id=account.profile.gtm_container,
        mcc_id=account.mcc_id,
    )
