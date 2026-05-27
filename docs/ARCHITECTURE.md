# ARCHITECTURE — invette-base

Dokument dla deweloperów addonów i osób które chcą zrozumieć dlaczego invette-base istnieje i jak działa.

## Pozycjonowanie

```
┌─────────────────────────────────────────────────────────────────┐
│                       Claude Code                                │
│  (slash commands, skille, MCP servers — runtime Anthropic)       │
└──────────────────┬──────────────────────────────────────────────┘
                   │
       ┌───────────┴───────────┐
       │                       │
       ▼                       ▼
┌──────────────┐       ┌──────────────────┐
│  BDOS        │       │  invette-base     │
│  (Proprietary)│       │  (MIT, this repo)│
│   v2.3.0     │       │     v0.1.0       │
└──────┬───────┘       └────────┬─────────┘
       │                        │
       │  Hostuje               │  Hostuje
       │                        │
       ▼                        ▼
┌────────────────────────────────────────────────────┐
│  Addony Invette (BDOS_ITSL i inne)                  │
│  Skille audytu MarTech, knowledge bases, templates  │
└────────────────────────────────────────────────────┘
```

invette-base i BDOS są **alternatywnymi shellami** dla addonów Invette. Nie wykluczają się — ten sam addon (BDOS_ITSL ≥ 0.2.0) może działać na obu.

## Warstwy invette-base

```
invette-base/
├── invette/                          # Python package (clean room rewrite)
│   ├── core/
│   │   ├── config.py                 # paths: ~/.invette/, project root
│   │   ├── registry.py               # Account + Credentials + accounts.yaml mgmt
│   │   ├── context.py                # InvetteContext z lazy clients
│   │   ├── connect.py                # connect(alias) factory
│   │   └── auth.py                   # OAuth flow helpers (google-auth-oauthlib)
│   ├── integrations/                 # READ-ONLY API wrappers
│   │   ├── google_ads.py             # google-ads SDK, query() GAQL
│   │   ├── ga4.py                    # google-analytics-data + admin
│   │   ├── gtm.py                    # googleapiclient (tagmanager v2)
│   │   └── sheets.py                 # googleapiclient (sheets v4)
│   ├── cli.py                        # Typer-based CLI (`invette` command)
│   └── data/claude/CLAUDE_BASE.md    # template dla CLAUDE.md
│
├── my/                               # USER-side (addony tu instalują)
│   ├── skills/                       # addon skille (np. ITSL_*)
│   ├── commands/                     # addon slash commands
│   ├── data/                         # addon knowledge bases (np. martech-kb)
│   └── CLAUDE.md                     # markery dla addonów
│
├── .claude/                          # generowane przez addon install + Claude Code
│   ├── skills/                       # active skille (kopia z my/skills/)
│   └── commands/                     # active komendy (kopia z my/commands/)
│
├── .mcp.json                         # MCP servers (ga4-admin, ga4-data, gtm; user-side)
├── .invette_base                     # marker dla addon install scripts
└── ~/.invette/                       # user data outside repo
    ├── accounts.yaml
    └── credentials.yaml
```

## Storage model

| Warstwa | Lokalizacja | Co tam |
|---|---|---|
| Code | `invette-base/invette/` | Python package, commitowany |
| User config | `~/.invette/accounts.yaml`, `~/.invette/credentials.yaml` | NIE w repo (per-machine) |
| Addony | `invette-base/my/skills/`, `my/commands/`, `my/data/` | NIE w repo invette-base (per-instalacja) |
| Active layer | `invette-base/.claude/` | NIE w repo (regenerated) |
| MCP config | `invette-base/.mcp.json` | NIE w repo (per-instalacja, zawiera per-user env vars) |

## Kontrakt z addonami

Addon musi:

1. **Walidować obecność marker'a** `.invette_base` w target directory (lub `bdos/updater.py` jeśli wspiera oba)
2. **Pisać do `my/`** — `my/skills/<MyAddon_*>/`, `my/commands/<my_*>.md`, `my/data/<my-addon-namespace>/`
3. **Po zapisie do `my/`, bezpośrednio skopiować do `.claude/`** — invette-base nie ma `bdos update --regenerate`. Patrz `docs/ADD_ADDON.md` sekcja "Pisanie własnego addonu" step 4.
4. **Mergeować** (nie nadpisywać) `.mcp.json` — dodawać tylko brakujące klucze
5. **Doczepiać sekcje** do `my/CLAUDE.md` między markerami `<!-- ADDON:<NazwaAddonu>:BEGIN/END -->`
6. **Tworzyć manifest** `my/.<addon-name>_manifest.json` z wersją, datą instalacji, listą zainstalowanych elementów (do uninstall)
7. **Wspierać uninstall** symetrycznie do install (`uninstall.ps1` / `.sh`)

## API kontrakt

Skille addonów wywołują:

```python
from invette import connect
ctx = connect("alias-konta")
```

Sygnatura `connect()`:
```python
def connect(alias: str) -> InvetteContext: ...
```

`InvetteContext` atrybuty:
- `account: Account` — model konta z accounts.yaml
- `reg: Registry` — dostęp do credentials i innych kont
- `customer_id: str` — ID bez myślników
- `ga4_property_id: str | None`
- `gtm_container_id: str | None`
- `mcc_id: str | None`

`InvetteContext` lazy properties (nie wywołują się jeśli skill ich nie używa):
- `ctx.ads` → `GoogleAdsClient` (read-only GAQL)
- `ctx.ga4` → `GA4Client` (Admin + Data API)
- `ctx.gtm` → `GTMClient` (Tag Manager v2)
- `ctx.sheets` → `SheetsClient` (Sheets v4)

## Czego invette-base nie zawiera (świadomie)

- **Mutations** — brak modyfikacji w Google Ads / GA4 / GTM
- **Mechanizm regenerate** typu `bdos update --regenerate` — Adrian wprost prosił o brak (decyzja architektoniczna). Addony piszą bezpośrednio do `.claude/`
- **BDOS-specific features** — bucketing, branding, daily/monthly review, PMax tools, bid strategy automation, feed optimization
- **Rule engine z YAML** — diagnostic rules to feature BDOS-a, w invette skille bezpośrednio czytają KB i wywołują API
- **Mutations log, todos, holidays** — narzędzia BDOS-a niezwiązane z audytem

## Comparison z BDOS-em (clean room rewrite)

| BDOS | invette-base | Powód |
|---|---|---|
| `bdos.connect()` | `invette.connect()` | clean room name |
| `BdosContext` | `InvetteContext` | jw. |
| `~/.bdos/accounts.yaml` | `~/.invette/accounts.yaml` | jw. |
| `Account` (z `safety`, `rules`, `mutations_log`) | `Account` (bez tych pól — read-only) | uproszczenie |
| `AdsClient` w `bdos/core/client.py` (z mutations) | `GoogleAdsClient` w `invette/integrations/google_ads.py` (read-only) | rozdział + brak mutations |
| `QueryEngine` (GAQL builder + SCHEMA + cache) | `query()` inline w `GoogleAdsClient` | brak cache w v0.1 (MVP) |
| `bdos update --regenerate` | brak | addony piszą bezpośrednio |
| Hooki (`change_guard`, `pre_tool_guard`, `statusline`) | brak | niepotrzebne dla read-only audytu |
| `bdos/integrations/analytics.py` (GA4) | `invette/integrations/ga4.py` | clean rewrite |
| `bdos/integrations/sheets.py` | `invette/integrations/sheets.py` | clean rewrite |
| (brak GTM w BDOS) | `invette/integrations/gtm.py` | nowość |

## Roadmap

- **v0.1.0** (obecna) — bootstrap z pełną strukturą, Python core, integracje, CLI, setup wizard
- **v0.2.0** — kompatybilność z BDOS_ITSL ≥ 0.2.0, CI z smoke tests, automated OAuth wizard
- **v0.3.0** — SQLite query cache (analog `bdos store.db`), pagination dla dużych GAQL queries
- **v1.0** — stabilizacja API, semver guarantees, performance benchmarks
