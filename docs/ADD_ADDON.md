# ADD_ADDON — jak zainstalować addon Invette w invette-base

Główny addon obecnie: **BDOS_ITSL** (audyt MarTech, 184 kryteria).

## Wymaganie kompatybilności

Addon musi rozpoznawać invette-base. Konwencja:

1. Plik marker `.invette_base` w roocie invette-base (już jest)
2. Install script addonu sprawdza obecność tego markera (zamiast wymaganego `bdos/updater.py`)
3. Addon pisze do `<root>/my/skills/`, `<root>/my/commands/`, `<root>/my/data/<addon-name>/`
4. Po zapisaniu do `my/`, addon **bezpośrednio kopiuje** `my/skills/*` → `.claude/skills/` (bo invette-base nie ma `bdos update --regenerate`)

Addony zgodne z invette-base muszą obsługiwać tę różnicę warunkowo.

## BDOS_ITSL (przykład)

### Wymagana wersja
BDOS_ITSL ≥ **0.2.0** (obecnie 0.1.0 — wymaga update walidacji install.ps1 + adapter `from invette import connect`).

> **Status na dzień:** BDOS_ITSL 0.1.0 wymaga `bdos/updater.py` (linia 56 install.ps1). Bez modyfikacji walidacji install.ps1 padnie z `throw`. Zobacz `docs/dev/BDOS_ANALYSIS.md` sekcja E.

### Instalacja (gdy BDOS_ITSL ≥ 0.2.0 będzie gotowe)

```powershell
cd ..
git clone https://github.com/andrzejczyk-adrian/invette.git
cd invette\BDOS_ITSL
.\install.ps1 -BdosRoot ..\..\invette-base
```

Co zrobi:
1. Walidacja: szuka `.invette_base` lub `bdos/updater.py` (akceptuje oba)
2. Kopiuje `addon/skills/ITSL_*/` → `<invette-base>/my/skills/ITSL_*/`
3. Kopiuje `addon/commands/*.md` → `<invette-base>/my/commands/`
4. Kopiuje `martech-kb/` → `<invette-base>/my/data/martech-kb/`
5. Mergeuje `addon/mcp-additions.json` → `<invette-base>/.mcp.json`
6. Doczepia sekcję do `<invette-base>/my/CLAUDE.md` (markery `<!-- ADDON:BDOS_ITSL:BEGIN/END -->`)
7. **Bezpośrednio** kopiuje `my/skills/*` → `.claude/skills/` (bo brak `bdos update`)
8. Tworzy `my/.bdos_itsl_manifest.json`

### Aktywacja w Claude Code

W katalogu `invette-base/` otwórz Claude Code:

```
/itsl_doctor                    # weryfikacja
/martech_short <alias-konta>    # pierwszy audyt
```

Skille `/martech_short` wywołają `from invette import connect` (zamiast `from bdos import connect`) — dlatego potrzeba BDOS_ITSL ≥ 0.2.0 z adapterem.

## Pisanie własnego addonu

Konwencja:
1. Twój addon to **osobne repo** (np. `invette-myaudit`)
2. Plik `install.ps1` (lub `install.sh`) w korzeniu addonu:
   - Walidacja: szuka `.invette_base` w `-BdosRoot` (target)
   - Kopiuje `skills/*` do `<target>/my/skills/`
   - Kopiuje `commands/*` do `<target>/my/commands/`
   - Mergeuje MCP servers (jeśli używasz) do `<target>/.mcp.json`
   - Bezpośrednio kopiuje skille do `<target>/.claude/skills/`
   - Zapisuje manifest `<target>/my/.myaudit_manifest.json`
3. Twoje skille `SKILL.md` w `skills/<NazwaSkilla>/SKILL.md` z frontmatter `description`
4. Skille mogą używać `from invette import connect` żeby dostać context z Google Ads / GA4 / GTM / Sheets

Przykład:
```python
# skills/MyAudit_Tracking/SKILL.md (część Python bloku)
from invette import connect

ctx = connect("alias-konta")
campaigns = ctx.ads.query("SELECT campaign.name FROM campaign WHERE campaign.status = 'ENABLED'")
```

## Wyladowanie addonu

Każdy addon **musi mieć** `uninstall.ps1` / `uninstall.sh` które:
1. Usuwa skille z `my/skills/<addon-prefix>*` i `.claude/skills/<addon-prefix>*`
2. Usuwa komendy
3. Usuwa wpisy MCP z `.mcp.json`
4. Usuwa sekcję między markerami w `my/CLAUDE.md`
5. Usuwa manifest

Konwencja idempotentna — kolejny uninstall na czystym setupie zwraca "nic do zrobienia".
