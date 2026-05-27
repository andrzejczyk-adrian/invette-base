"""invette — minimal Claude Code shell for Invette MarTech audit addons.

Quick start:
    from invette import connect
    ctx = connect("alias-konta")
    # ctx.ads — Google Ads client (read-only GAQL queries)
    # ctx.ga4 — GA4 Admin + Data API
    # ctx.gtm — Tag Manager API
    # ctx.sheets — Google Sheets API
"""
from __future__ import annotations

import sys

# Python version guard (PRZED importami z 3.12 składnią)
if sys.version_info < (3, 12):
    raise SystemExit(
        f"\n  invette wymaga Python 3.12 lub nowszego.\n"
        f"  Masz: Python {sys.version_info.major}.{sys.version_info.minor}\n\n"
        "  Pobierz: https://www.python.org/downloads/\n"
    )

__version__ = "0.1.0"

from invette.core.connect import connect
from invette.core.context import InvetteContext
from invette.core.registry import Account, Credentials, Registry

__all__ = [
    "connect",
    "InvetteContext",
    "Account",
    "Credentials",
    "Registry",
    "__version__",
]
