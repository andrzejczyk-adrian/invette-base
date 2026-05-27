# invette-base — kontekst dla Claude Code

Ten plik jest bazowym CLAUDE.md projektu invette-base. Addon instally doczepiają swoje sekcje do `my/CLAUDE.md` (między markerami `<!-- ADDON:<nazwa>:BEGIN/END -->`).

## Co to jest

**invette-base** = minimalna infrastruktura do uruchamiania addonów Invette (audyt MarTech) bez konieczności zakupu BDOS-a.

## Co dostarcza

- Python package `invette` z `connect(alias)` factory — analog do `bdos.connect()`
- Read-only integracje: Google Ads (GAQL), GA4 (Admin + Data), GTM, Sheets
- CLI: `invette accounts list`, `invette query`, `invette doctor`, `invette auth setup`
- Marker `.invette_base` dla install scripts addonów (zamiast wymaganego `bdos/updater.py`)
- Struktura `my/skills/`, `my/commands/`, `my/data/` — addony piszą tam (bez mechanizmu regeneracji jak `bdos update`)

## Co NIE dostarcza (intencjonalnie)

- Mutations Google Ads — invette jest read-only (audyt, nie zarządzanie kampaniami)
- Zarządzanie kampaniami, bid strategy, bucketing, branding — to są BDOS-features, użyj BDOS
- Mechanizmu `bdos update --regenerate` — addony piszą bezpośrednio do `.claude/skills/`

## Python API

```python
from invette import connect

ctx = connect("alias-konta")

# Google Ads (read-only GAQL)
rows = ctx.ads.query("SELECT campaign.name, metrics.cost_micros FROM campaign WHERE metrics.cost_micros > 0")

# GA4 Admin + Data
properties = ctx.ga4.list_properties()
report = ctx.ga4.run_report(
    dimensions=["country"],
    metrics=["sessions"],
    date_from="2026-05-01",
    date_to="2026-05-27",
)

# Google Tag Manager
gtm_accounts = ctx.gtm.list_accounts()

# Google Sheets
spreadsheet = ctx.sheets.get_spreadsheet("1ABC...XYZ")
rows = ctx.sheets.get_values_as_dicts("1ABC...XYZ", "Sheet1!A1:Z1000")
```

## CLI quick reference

```
invette version
invette doctor                          # diagnostyka konfiguracji
invette accounts list / add / remove
invette auth setup                      # interactive OAuth (refresh_token)
invette query 'SELECT ...' -a alias
invette ga4 list-properties -a alias
invette gtm list-accounts -a alias
```

## Storage

- `~/.invette/accounts.yaml` — lista kont (alias, customer_id, GA4 property, GTM container)
- `~/.invette/credentials.yaml` — OAuth credentials (developer_token, refresh_token)
- Dane addonów: `my/data/<addon-namespace>/`
- Raporty addonów: `reports/<addon>/...`

## Addony

Zainstalowane addony są listowane przez marker w `my/CLAUDE.md`:
```
<!-- ADDON:BDOS_ITSL:BEGIN -->
...
<!-- ADDON:BDOS_ITSL:END -->
```
