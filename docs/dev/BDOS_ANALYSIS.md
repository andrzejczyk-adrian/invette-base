# BDOS — analiza architektoniczna (referencja dla invette-base)

> Cel: zrozumieć BDOS na tyle dokładnie, żeby napisać invette-base jako **clean room equivalent** — podobną architekturę, ale samodzielny kod. Co replikujemy, co upraszczamy, czego nie kopiujemy.

**Wersja BDOS analizowana:** 2.3.0 (commit z dnia 2026-05-27)
**License BDOS:** `Proprietary` (Krzysztof Bycina) — nie wolno kopiować kodu.

---

## A. Struktura modułów BDOS

```
bdos/
├── __init__.py                # connect(), BdosContext
├── cli.py                     # Typer CLI (entry point `bdos`)
├── updater.py                 # Regeneruje .claude/ z bdos/data/claude/ + my/ ← INVETTE NIE BĘDZIE MIAŁ
├── change_guard.py            # Blokady safety
├── intent_check.py, intent_remind.py
├── pre_tool_guard.py          # Hooki PreToolUse
├── startup.py, statusline.py
├── core/
│   ├── registry.py            # ~/.bdos/accounts.yaml + credentials.yaml
│   ├── client.py              # AdsClient — google-ads SDK wrapper z MUTATIONS
│   ├── store.py               # SQLite cache
│   ├── config.py              # label_prefix, bucketing_prefix
│   ├── mutations.py           # MUTATIONS (300+ funkcji)        ← INVETTE NIE POTRZEBUJE
│   ├── preview.py             # PreviewBuilder dla dry_run        ← NIE POTRZEBUJE
│   ├── onboarding.py          # ensure_account_folder, seasonality
│   ├── geo_targets.py
│   ├── formatter.py
│   ├── bucketing.py           # BDOS feature                      ← NIE POTRZEBUJE
│   └── review.py              # review-log.yaml                   ← NIE POTRZEBUJE
├── engine/
│   ├── query_engine.py        # GAQL builder + SCHEMA + cache
│   ├── rule_engine.py         # YAML rules → DiagnosticReport     ← NIE POTRZEBUJE
│   └── gaql_validator.py
├── integrations/
│   ├── analytics.py           # GA4 Data + Admin API              ← REPLIKUJEMY
│   ├── merchant.py            # Merchant Center                   ← NIE POTRZEBUJE
│   ├── sheets.py              # Google Sheets API                 ← REPLIKUJEMY
│   ├── pdf.py                 # PDF reports                       ← NIE POTRZEBUJE (BDOS_ITSL używa MD)
│   ├── feed_optimizer.py      # Feed optimization                 ← NIE POTRZEBUJE
│   ├── pricing.py             # Price Panda                       ← NIE POTRZEBUJE
│   ├── branding.py            # Agency branding                   ← NIE POTRZEBUJE
│   └── bucketing_feed.py
├── tools/
│   ├── mutations_log.py       # mutations-log.yaml                 ← NIE POTRZEBUJE
│   ├── todos.py               # todo lists                         ← NIE POTRZEBUJE
│   ├── bucketing_state.py     ← NIE POTRZEBUJE
│   ├── seasonality.py
│   ├── holidays.py
│   ├── generate_field_reference.py
│   └── schema_validator.py
└── data/
    └── claude/
        ├── CLAUDE_BASE.md     # Template głównego CLAUDE.md
        ├── skills/bdos-*/     # 26 bazowych skilli
        ├── commands/, scripts/, templates/, assets/
        ├── knowledge-*.md     # Knowledge files
        └── field_reference.json
```

---

## B. Kluczowe kontrakty BDOS (które invette-base musi replicate)

### B.1 `BdosContext` dataclass

```python
@dataclass
class BdosContext:
    account: Account
    client: AdsClient         # Google Ads SDK wrapper
    engine: QueryEngine       # GAQL helper
    store: Store              # SQLite cache
    reg: Registry             # Accounts + Credentials
    customer_id: str          # acc.id bez myślników
    ga4_property_id: str | None = None

    @property
    def registry(self) -> Registry: ...   # alias dla reg
    @property
    def context(self) -> str: ...         # Sformatowany string z preferencjami/todos
```

**Invette equivalent:** `InvetteContext` — analogiczna struktura, prostsza (bez store/engine — to inline w clients).

### B.2 `connect(alias)` factory

```python
def connect(alias: str) -> BdosContext:
    reg = Registry()
    acc = reg.get(alias)
    store = Store()
    client = AdsClient(account=acc, credentials=reg.credentials, store=store)
    engine = QueryEngine(client=client, store=store)
    customer_id = acc.id.replace("-", "")
    # ...
    return BdosContext(...)
```

**Invette equivalent:** `connect(alias)` z lazy loading — `ctx.ads`, `ctx.ga4`, `ctx.gtm` jako properties tworzące clients on-demand (żeby brak refresh tokena dla GA4 nie blokował połączenia Google Ads).

### B.3 Account model

BDOS używa Pydantic `BaseModel`:
```python
class Account(BaseModel):
    alias: str
    name: str
    id: str                # "123-456-7890" lub "1234567890"
    currency: str = "PLN"
    mcc_id: str | None = None
    profile: AccountProfile
    rules: list[DiagnosticRule]
    safety: SafetyLimits           # ← niepotrzebne w invette (read-only)
    diagnostics: DiagnosticsConfig
    # +metadata: mutations_log, price_sheet_id, etc.
```

**Invette equivalent:** prostszy. Bez safety/rules/diagnostics — bo audyt-only, bez mutations. Pola `alias`, `name`, `id`, `currency`, `mcc_id`, `profile` (z `ga4_property`, `gtm_container`, notatki).

### B.4 Credentials i OAuth flow

```python
class Credentials(BaseModel):
    developer_token: str
    client_id: str
    client_secret: str
    refresh_token: str
    login_customer_id: str | None = None
```

Czytane z `~/.bdos/credentials.yaml`. Te same credentials używane do Google Ads + GA4 + Sheets + GTM (różnią się tylko scope-em w OAuth flow).

**Invette equivalent:** identyczna struktura, czytane z `~/.invette/credentials.yaml`. OAuth scopes: `adwords`, `analytics.readonly`, `spreadsheets.readonly`, `tagmanager.readonly`.

### B.5 Storage layout

```
~/.bdos/
├── accounts.yaml
├── credentials.yaml
└── store.db                    # SQLite cache dla GAQL queries
```

**Invette equivalent:**
```
~/.invette/
├── accounts.yaml
├── credentials.yaml
└── cache.db                    # SQLite cache (lub w ogóle pomijamy w v0.1)
```

### B.6 Integration patterns

Każda integracja w `bdos/integrations/*.py`:
1. Buduje `Credentials` z `Registry.credentials`
2. Buduje API service (Google Sheets, GA4 Data, GA4 Admin, Tag Manager)
3. Wystawia funkcje `query_*`, `get_*`, `list_*` (read-only)

**Invette equivalent:** ten sam pattern. `invette/integrations/*.py` każdy:
1. `_build_credentials(reg)` → Google `Credentials` obj
2. `_build_service()` → API client
3. Funkcje query / get / list

---

## C. Czego NIE replikujemy w invette-base

| Element BDOS | Powód odpuszczenia |
|---|---|
| `bdos/updater.py` + `bdos update --regenerate` | Adrian wyraźnie poprosił: NIE dodawaj. Skille addonów (BDOS_ITSL `my/skills/*`) muszą być dostępne dla Claude Code bezpośrednio. Strategia: addony zapisują **bezpośrednio do `.claude/skills/`** w invette-base (zamiast `my/skills/` → regenerate jak BDOS). |
| `bdos/core/mutations.py` (300+ funkcji) | Invette-base = audyt-only. Brak mutations. |
| `bdos/core/preview.py`, `SafetyLimits`, `SafetyViolation`, `change_guard.py` | jw. — bez mutations. |
| `bdos/core/bucketing.py`, `tools/bucketing_state.py` | BDOS feature poza audytem. |
| `bdos/engine/rule_engine.py` + `rules: list[DiagnosticRule]` w Account | Custom diagnostic rules — niepotrzebne dla audytu MarTech. |
| `bdos/integrations/merchant.py` | Merchant Center management — poza scope. |
| `bdos/integrations/pdf.py` | BDOS_ITSL generuje MD, nie PDF. |
| `bdos/integrations/feed_optimizer.py`, `pricing.py`, `branding.py`, `bucketing_feed.py` | BDOS-specific features. |
| `bdos/tools/mutations_log.py`, `todos.py` | Nie potrzebne. |
| `bdos/data/claude/skills/bdos-*` (26 skilli) | To core BDOS skille — invette-base **NIE ma własnych skilli bazowych**. Skille przychodzą z addonów. |
| `bdos/data/claude/knowledge-*.md` (8 plików) | BDOS-specific knowledge dla zarządzania Google Ads. |
| Hooki BDOS: `change_guard.py`, `pre_tool_guard.py`, `intent_check.py`, `intent_remind.py`, `statusline.py`, `startup.py` | Workflow hooki BDOS-a — invette-base nie ma odpowiedników. |

---

## D. Co replikujemy w invette-base

| BDOS | invette-base | Status |
|---|---|---|
| `bdos/__init__.py` `connect()` + `BdosContext` | `invette/__init__.py` `connect()` + `InvetteContext` | **Replikujemy** (own code) |
| `bdos/core/registry.py` Registry + Account + Credentials | `invette/core/registry.py` Registry + Account + Credentials (prostsze modele) | **Replikujemy** |
| `bdos/core/config.py` paths | `invette/core/config.py` paths (~/.invette/) | **Replikujemy** |
| `bdos/core/client.py` AdsClient (read parts) | `invette/integrations/google_ads.py` GoogleAdsClient (READ-ONLY, brak mutations) | **Replikujemy** |
| `bdos/integrations/analytics.py` GA4 | `invette/integrations/ga4.py` | **Replikujemy** |
| `bdos/integrations/sheets.py` Sheets | `invette/integrations/sheets.py` | **Replikujemy** |
| GTM (BDOS nie ma — uses MCP) | `invette/integrations/gtm.py` | **Nowy** (clean implementation) |
| `bdos/cli.py` (Typer) | `invette/cli.py` (Typer) — minimalne komendy: accounts, query, auth, doctor | **Replikujemy** |
| `INSTALUJ.bat` / `INSTALUJ.sh` | `setup.ps1` / `setup.sh` — bardziej focused na OAuth | **Replikujemy** (uproszczone) |
| `bdos/data/claude/CLAUDE_BASE.md` template | `invette/data/claude/CLAUDE_BASE.md` minimalny template | **Replikujemy** (uproszczone) |

---

## E. Kontrakt addon (kompatybilność z BDOS_ITSL)

BDOS_ITSL `install.ps1` aktualnie:
1. Wymaga `<root>/bdos/updater.py` (linia 56) ← **PROBLEM** w invette-base
2. Kopiuje do `<root>/my/skills/`, `<root>/my/commands/`, `<root>/my/data/martech-kb/`
3. Mergeuje `<root>/.mcp.json`
4. Doczepia sekcję do `<root>/my/CLAUDE.md` z markerami `<!-- BDOS_ITSL:BEGIN/END -->`
5. Wywołuje `bdos update --regenerate`  ← **PROBLEM** w invette-base (brak `bdos` CLI)

**Strategia kompatybilności (zalecenie):**

a) Invette-base ma plik marker `.invette_base` w roocie.

b) BDOS_ITSL `install.ps1` musi być **zmodyfikowane** (osobny task, bump 0.1.0 → 0.2.0):
   - Walidacja: akceptuje `bdos/updater.py` LUB `.invette_base`
   - Po skopiowaniu: jeśli istnieje `bdos` CLI → wywołaj `bdos update --regenerate`. Jeśli nie (invette-base) → bezpośrednio kopiuj `my/skills/*` → `.claude/skills/` (krok który robił `bdos update --regenerate`).

c) Skille BDOS_ITSL używające `from bdos import connect`:
   - **Adapter:** modyfikujemy skille (BDOS_ITSL v0.2) do:
     ```python
     try:
         from invette import connect  # invette-base
     except ImportError:
         from bdos import connect     # BDOS
     ```
   - Albo: invette eksportuje moduł `bdos` jako proxy (lekki kod ~20 linii) **w opcji "więcej kopiowania"** — Adrian woli minimum, więc preferujemy adapter w BDOS_ITSL.

---

## F. Dependencies invette-base (pyproject.toml)

Minimum (analog BDOS-owego stosu):

```toml
[project]
name = "invette"
version = "0.1.0"
requires-python = ">=3.12"
license = {text = "MIT"}
dependencies = [
    "google-ads>=25.0.0,<30.0.0",
    "google-api-python-client>=2.0.0,<3.0.0",
    "google-auth-oauthlib>=1.0.0,<2.0.0",
    "google-analytics-data>=0.18.0,<1.0.0",
    "google-analytics-admin>=0.22.0,<1.0.0",
    "typer>=0.12.0,<1.0.0",
    "pydantic>=2.0.0,<3.0.0",
    "pyyaml>=6.0,<7.0",
    "rich>=13.0.0,<14.0.0",
]
```

Brak: `pdfkit`, `weasyprint`, `pandas` (BDOS niektóre ma dla PDF/raporty) — niepotrzebne w invette-base.

---

## G. Wnioski

1. **Replikujemy ~30% modułów BDOS-a** — wszystko związane z auth, query (read-only), Account model, integration patterns.
2. **Pomijamy ~70%** — wszystko związane z mutations, BDOS-specific features (bucketing, branding, feed, pricing), hooki workflow, regenerate mechanism.
3. **Architektura jest "po-BDOS-owa"** w sensie patternów (Registry → Credentials → integration services), ale każdy plik to **own code** — żaden plik nie jest kopią. Inne nazwy klas (`InvetteContext`), inne paths (`~/.invette/`), inne API CLI (`invette` zamiast `bdos`).
4. **Kontrakt z addonami** wymaga modyfikacji BDOS_ITSL install.ps1 — niezależny task, bump v0.2.0.
5. **Brak `updater.py`** zgodnie z prośbą Adriana — addony piszą bezpośrednio do `.claude/skills/` i `.claude/commands/`. Strukturę `my/` zostawiamy jako opcjonalną (dla zachowania konwencji), ale nie wymagamy.
