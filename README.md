# invette-base

**Minimal Claude Code shell dla audytów MarTech — Google Ads, GA4, GTM, Sheets bez BDOS-a.**

> Wersja: **0.1.0** · License: MIT · Repo: [andrzejczyk-adrian/invette-base](https://github.com/andrzejczyk-adrian/invette-base)

---

## Co to jest

`invette-base` to projekt-szkielet dla Claude Code, który zapewnia minimum infrastruktury potrzebne do hostowania addonów Invette (np. [BDOS_ITSL](https://github.com/andrzejczyk-adrian/invette/tree/main/BDOS_ITSL) — audyt MarTech). Daje Ci:

- Python package `invette` z read-only API do **Google Ads (GAQL)**, **GA4** (Admin + Data), **GTM** (Tag Manager) i **Google Sheets**
- CLI `invette` z komendami: `accounts`, `auth`, `query`, `doctor`, `ga4`, `gtm`
- Setup wizard (`setup.ps1` / `setup.sh`) prowadzący przez OAuth flow
- Strukturę folderów kompatybilną z addonami: `my/skills/`, `my/commands/`, `my/data/`
- Plik marker `.invette_base` dla install scripts addonów

## Czym NIE jest

- **NIE jest klonem BDOS-a.** [BDOS](https://bdos.ai/) to osobny, komercyjny produkt do zarządzania kampaniami Google Ads (mutations, bidding, bucketing, daily/monthly review, PMax tools itp.). invette-base **nie zawiera** żadnej z tych funkcjonalności i nie ma na nie ambicji.
- **NIE jest konkurencją dla BDOS-a.** Jeśli zarządzasz kampaniami → kup BDOS. invette-base jest dla osób, które chcą tylko **audytować** stan MarTech klientów (np. agencja robiąca audyty otwarcia), bez pełnego stosu BDOS-a.
- **NIE ma mutations.** Wszystkie integracje są **read-only**. Możesz pobrać dane z Google Ads / GA4 / GTM, ale nie możesz nic zmodyfikować przez invette.

## Quick start

**Wymagane:** Python 3.12+, [uv](https://docs.astral.sh/uv/), Node.js 18+ (dla MCP servers w addonach).

```powershell
git clone https://github.com/andrzejczyk-adrian/invette-base.git
cd invette-base
.\setup.ps1
```

macOS/Linux:

```bash
git clone https://github.com/andrzejczyk-adrian/invette-base.git
cd invette-base
bash setup.sh
```

Setup wizard:
1. Tworzy venv przez `uv sync`
2. Pyta o developer_token Google Ads i client_secret.json z GCP
3. Uruchamia OAuth flow w przeglądarce → refresh_token
4. Zapisuje do `~/.invette/credentials.yaml`
5. Test connection

Po setup:
```bash
invette doctor                     # diagnostyka
invette accounts add               # dodaj pierwsze konto
invette query 'SELECT campaign.name FROM campaign LIMIT 5' -a alias
```

## Zainstaluj addon BDOS_ITSL

```powershell
cd ..
git clone https://github.com/andrzejczyk-adrian/invette.git
cd invette\BDOS_ITSL
.\install.ps1 -BdosRoot ..\..\invette-base
```

W Claude Code (otwartym w `invette-base/`):
```
/martech_short <alias-konta>
```

Pełna instrukcja: [docs/INSTALL.md](docs/INSTALL.md) | Dodawanie addonów: [docs/ADD_ADDON.md](docs/ADD_ADDON.md)

## Architektura

```
invette-base/
├── invette/                       # Python package (clean room implementation)
│   ├── core/                      # connect(), Registry, Account, Credentials
│   ├── integrations/              # google_ads, ga4, gtm, sheets (READ-ONLY)
│   ├── cli.py                     # Typer CLI
│   └── data/claude/CLAUDE_BASE.md
├── my/                            # user-side (addony tu instalują)
│   ├── skills/                    # addon skille (np. ITSL_*)
│   ├── commands/                  # addon slash commands
│   ├── data/                      # addon knowledge bases
│   └── CLAUDE.md                  # markery dla addonów
├── .mcp.json.example              # template MCP servers (ga4-admin, ga4-data, gtm)
├── setup.ps1 / setup.sh           # OAuth wizard
├── pyproject.toml                 # invette package definition
└── docs/                          # INSTALL, ADD_ADDON, ARCHITECTURE, TROUBLESHOOTING
```

**Storage user-side:**
- `~/.invette/accounts.yaml` — lista kont
- `~/.invette/credentials.yaml` — OAuth (developer_token, refresh_token)

**Kompatybilność z addonami:** invette-base posiada plik marker `.invette_base` w roocie. Install scripts addonów (np. BDOS_ITSL ≥ 0.2.0) walidują ten marker jako alternatywę dla `bdos/updater.py`. Skille addonów wywołują `from invette import connect` (analog BDOS-owego `from bdos import connect`) — to ten sam kontrakt, inna implementacja.

Szczegóły: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Czym różni się od BDOS-a — szybka tabela

| Funkcja | BDOS | invette-base |
|---|---|---|
| Google Ads — query (GAQL) | ✓ | ✓ (read-only) |
| Google Ads — mutations (create/edit kampanie) | ✓ | ✗ (intencjonalnie) |
| GA4 (Data + Admin API) | ✓ | ✓ |
| GTM (Tag Manager API) | przez MCP | ✓ (native Python) |
| Google Sheets | ✓ | ✓ |
| Daily check, monthly review, bucketing, branding, PDF reports | ✓ | ✗ (BDOS-specific) |
| Hostowanie addonów (BDOS_ITSL, inne) | ✓ | ✓ |
| `bdos update --regenerate` mechanizm | ✓ | ✗ (addony piszą bezpośrednio do `.claude/`) |
| Custom diagnostic rules YAML | ✓ | ✗ |
| License | Proprietary | MIT |

**Kiedy używać invette-base zamiast BDOS-a:**
- Robisz tylko audyty MarTech, nie zarządzasz kampaniami przez Claude Code
- Nie potrzebujesz BDOS-owej automatyzacji kampanii
- Chcesz minimalistyczny shell bez 26 dodatkowych skilli

**Kiedy używać BDOS-a:**
- Aktywnie zarządzasz kampaniami Google Ads
- Chcesz pełną automatyzację (PMax bucketing, bidding strategies, daily/monthly review)
- Pracujesz dla agencji marketingowej i kupiłeś BDOS-a

## Status

**v0.1.0 (bootstrap)** — pełna struktura, Python core, integracje, CLI, setup wizard, dokumentacja.

Kolejne wersje:
- v0.2: automated OAuth wizard, integration tests w CI
- v0.3: kompatybilność z BDOS_ITSL ≥ 0.2.0 (po update walidacji install.ps1)
- v1.0: stabilizacja API po feedbacku z pierwszych instalacji

## License

[MIT](LICENSE) © 2026 Adrian Andrzejczyk

## Autor

**Adrian Andrzejczyk** · [hello@andrzejczyk.com.pl](mailto:hello@andrzejczyk.com.pl) · [andrzejczyk.com.pl](https://andrzejczyk.com.pl)
