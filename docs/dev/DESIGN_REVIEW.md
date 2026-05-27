# invette-base — Design Review przed implementacją

> **Status:** wymaga decyzji Adriana. Implementacja Fazy 1 **wstrzymana** do akceptacji review.
> **Autor:** Claude Code (Sonnet 4.5), 2026-05-27
> **Brief:** wklejony w sesji, oznaczony jako "invette-base — Brief wykonawczy"

---

## TL;DR — co znalazłem

**4 krytyczne odkrycia wymagające decyzji przed Fazą 1:**

1. 🔴 **BLOKADA PRAWNA:** BDOS jest **`license = "Proprietary"`** (pyproject.toml v2.3.0, author: Krzysztof Bycina). Nie wolno kopiować/repackagować kodu BDOS do invette-base.

2. 🔴 **BLOKADA ARCHITEKTONICZNA:** BDOS_ITSL skille `ITSL_GoogleAds`, `ITSL_Conversions`, `ITSL_GoogleAds`, połowa `ITSL_Tracking`, `ITSL_Setup`, `ITSL_BCG`, `ITSL_Funnel`, `ITSL_Analysis` wywołują `from bdos import connect` w Pythonie. **Bez Python pakietu `bdos` te skille nie zadziałają** w invette-base. Skille czysto-MCP (`ITSL_Consent` częściowo, `ITSL_DataQuality` przez ga4-data) działają.

3. 🔴 **NIESPÓJNOŚĆ STRUKTURY:** Brief sekcja 2.2 zakłada że addony instalują się do `bdos/data/claude/skills/`. **To jest błąd briefa.** W rzeczywistości BDOS_ITSL (już zbudowany) instaluje do `<root>/my/skills/`, `<root>/my/commands/`, `<root>/my/data/martech-kb/`. `bdos/data/claude/skills/` to **TEMPLATE/CORE BDOS-a** (nadpisywany przez `bdos update`) — addony tam nigdy nie piszą.

4. 🔴 **WALIDACJA install.ps1:** `Resolve-BdosRoot` w `invette/BDOS_ITSL/install.ps1` linie 51-60 sprawdza obecność `bdos/` directory **i `bdos/updater.py`**. invette-base nie zawiera ani jednego z tych — install.ps1 wyrzuci `throw`. Brief sekcja 2.3 mówi że "nie modyfikujemy install.ps1, modyfikujemy invette-base" — ale niemożliwe bez dodania faked/mock `updater.py`, co prowadzi do anty-wzorca.

**Wniosek:** brief w obecnej formie zakłada że można zbudować `invette-base` jako "BDOS-free shell hostujący BDOS_ITSL". W praktyce **80% wartości BDOS_ITSL pochodzi z `bdos.connect()` → Google Ads**, a ten kod jest Proprietary i nie da się go odtworzyć w invette-base bez przepisywania połowy projektu.

Mam **3 ścieżki** do zaproponowania (sekcja D poniżej). Wszystkie zmieniają zakres projektu — nie polecam ruszać Fazy 1 bez decyzji którą z nich wybieramy.

---

## A. Reconnaissance — co znalazłem na dysku

### A.1 Struktura BDOS-a (`C:\Users\adria\Documents\AI\BDOS-AI-master\BDOS-AI-master`)

```
BDOS-AI-master/
├── .claude/                  # generowane (z bdos/data/claude + my/)
├── .mcp.json                 # ← obecny TYLKO dlatego że install.ps1 BDOS_ITSL go utworzył
├── bdos/                     # CORE — Proprietary
│   ├── data/claude/          # TEMPLATE: skille, commands, knowledge
│   │   ├── CLAUDE_BASE.md
│   │   └── skills/bdos-*     # 26 skilli BAZOWYCH, nie usercom
│   ├── updater.py            # Regeneruje .claude/ z bdos/data/claude/ + my/
│   ├── core/, engine/, integrations/, tools/
│   └── cli.py                # entry-point `bdos` CLI
├── my/                       # USER customizations (BDOS_ITSL tu instaluje)
│   ├── skills/ITSL_*/        # 12 skilli BDOS_ITSL
│   ├── commands/             # 4 slash commands BDOS_ITSL
│   ├── data/martech-kb/      # KB BDOS_ITSL
│   ├── CLAUDE.md             # User instructions z sekcją BDOS_ITSL w markerach
│   └── .bdos_itsl_manifest.json
├── INSTALUJ.bat, INSTALUJ.sh
├── pyproject.toml            # name="bdos", version="2.3.0", license="Proprietary"
├── uv.lock
└── tests/
```

**Brak pliku `CLAUDE.md` w roocie** w świeżym klonie BDOS-a — jest generowany przez `bdos update --regenerate` z `bdos/data/claude/CLAUDE_BASE.md` + `my/CLAUDE.md`.

### A.2 pyproject.toml BDOS-a (kluczowe fragmenty)

```toml
[project]
name = "bdos"
version = "2.3.0"
description = "System do zarzadzania kampaniami Google Ads — zapytania, diagnostyka, bezpieczne zmiany"
license = {text = "Proprietary"}
requires-python = ">=3.12"
authors = [{name = "Krzysztof Bycina", email = "krzysztofbycina@gmail.com"}]

dependencies = [
    "google-ads>=25.0.0,<30.0.0",
    "google-api-python-client>=2.0.0,<3.0.0",
    "google-auth-oauthlib>=1.0.0,<2.0.0",
    ...
]
```

**Implikacje:**
- License = **Proprietary** → kopiowanie kodu BDOS do invette-base to naruszenie praw autorskich Krzysztofa Byciny.
- BDOS używa **`google-ads` Python SDK** (oficjalny Google package), **NIE MCP server**.
- Wymaga **Python 3.12+** (uv-managed venv).

### A.3 install.ps1 BDOS_ITSL — walidacja (linie 51-60)

```powershell
function Resolve-BdosRoot($path) {
    $full = (Resolve-Path -Path $path -ErrorAction Stop).Path
    if (-not (Test-Path (Join-Path $full 'bdos'))) {
        throw "Sciezka '$full' nie wyglada na katalog BDOS (brak podkatalogu 'bdos/')."
    }
    if (-not (Test-Path (Join-Path $full 'bdos\updater.py'))) {
        throw "Sciezka '$full' to katalog BDOS, ale brak bdos/updater.py - nieoczekiwana struktura."
    }
    return $full
}
```

**Walidacja wymaga dwóch plików których invette-base NIE MA i NIE POWINIEN mieć.**

Plus: install.ps1 wykonuje `bdos update --regenerate` na końcu — **wywołanie CLI BDOS-a**. W invette-base bez bdos package to nie zadziała.

### A.4 BDOS_ITSL skille — gdzie używają `bdos.connect()`

Z mojej dokumentacji w `BDOS_ARCHITECTURE_NOTES.md` (Faza 1 BDOS_ITSL):

> "Google Ads MCP nie jest dodawany — BDOS uzywa wlasnego OAuth + accounts.yaml zamiast MCP. Skille ITSL_GoogleAds i ITSL_Conversions wywoluja `from bdos import connect` zamiast MCP google-ads."

Konkretnie w SKILL.md skilli:
- `ITSL_MarTech_short`: `from bdos import connect; ctx = connect("alias-konta")`
- `ITSL_MarTech_long`: `from bdos import connect; ctx_mcc = connect("alias-mck")`
- `ITSL_GoogleAds`: cały skill operuje na Google Ads → wymaga `bdos.connect()`
- `ITSL_Conversions` (sekcja 8): GA4↔Ads delta → wymaga obu
- `ITSL_BCG` (sekcja 6): asset groups + listing groups → Google Ads
- `ITSL_Funnel` (sekcja 7): "wydatki z BDOS" w `jak_sprawdzic` → Google Ads
- `ITSL_Analysis` (sekcja 9): porównania CR vs koszty → Google Ads

Skille które **NIE** wymagają `bdos.connect()`:
- `ITSL_Tracking` (24 kryteria) — głównie DevTools/Network → manualne lub Chrome MCP
- `ITSL_Consent` (20 kryteriów) — GTM Preview + GTM admin → MCP gtm + manual
- `ITSL_Setup` (3A=GTM, 3B=sGTM, 3C=GA4) — głównie MCP gtm + ga4-admin
- `ITSL_DataQuality` (30 kryteriów) — GA4 raw-data → MCP ga4-data
- `ITSL_UTM` (10 kryteriów) — GA4 raw-data → MCP ga4-data

**Szacunek pokrycia bez `bdos.connect()`:** ~100 z 184 kryteriów (54%). Pozostałe 84 kryteriów wymaga Google Ads API access.

### A.5 .mcp.json — co wpłynęło na BDOS po BDOS_ITSL install

```json
{
  "mcpServers": {
    "ga4-admin": { ... npm package, opisuje ITSL_Setup },
    "ga4-data": { ... npm package, opisuje ITSL_DataQuality, ITSL_Funnel, ITSL_Analysis },
    "gtm": { ... npm package, opisuje ITSL_Tracking, ITSL_Consent, ITSL_Setup }
  }
}
```

**Pakiety wymienione w `mcp-additions.json`:** `@anthropic-ai/mcp-server-ga4-admin`, `@anthropic-ai/mcp-server-ga4-data`, `@anthropic-ai/mcp-server-gtm`. **NIE SPRAWDZIŁEM CZY ISTNIEJĄ NA NPM** — w Fazie 3 BDOS_ITSL zostały dodane jako placeholdery zgodne z konwencją Anthropic. Wymaga weryfikacji.

**Google Ads MCP package:** brak w `.mcp.json`. BDOS go nie używa.

---

## B. Założenia briefa — weryfikacja punkt po punkcie

### Punkt 3a: Osobne repo czy podfolder invette?

**Brief:** osobne repo `github.com/andrzejczyk-adrian/invette-base`.

**Werdykt:** ✓ POPRAWNE. Uzasadnienie z briefa (working directory dla Claude Code, lifecycle wersji, klarowny URL) jest mocne. Polecam trzymać.

### Punkt 3b: `bdos/data/claude/skills/` czy `.claude/skills/`?

**Brief sekcja 2.2:** zakłada `bdos/data/claude/skills/` jako miejsce instalacji skilli.

**Werdykt:** ❌ **BŁĘDNE.** W rzeczywistości BDOS_ITSL instaluje skille do `<root>/my/skills/`, NIE `bdos/data/claude/skills/`. Druga ścieżka jest CORE BDOS-a (nadpisywana przez `bdos update`). Przeoczenie briefa.

**Korekta:** invette-base struktura powinna być:

```
invette-base/
├── my/                      ← user-side, addony tu instalują
│   ├── skills/              ← zamiast bdos/data/claude/skills/
│   ├── commands/
│   ├── data/                ← addony tu trzymają knowledge (BDOS_ITSL: my/data/martech-kb/)
│   └── CLAUDE.md            ← addony doczepiają sekcje w markerach
├── .claude/                 ← albo regenerowane przez setup, albo addon użyje w runtime
├── .mcp.json                ← na poziomie roota (zgodne z BDOS po install BDOS_ITSL)
└── ...
```

LUB — alternatywnie — invette-base używa **standardu Claude Code** (skille bezpośrednio w `.claude/skills/`) i wtedy BDOS_ITSL install.ps1 trzeba zmodyfikować żeby kopiował do `.claude/skills/` zamiast `my/skills/`. Ta opcja jest prostsza dla użytkowników nie-BDOS, ale wymaga rozwidlenia install.ps1 BDOS_ITSL (warunkowe ścieżki).

**Decyzja Adriana wymagana:** opcja A (zachowuje strukturę `my/`) czy B (standard Claude Code `.claude/`).

### Punkt 3c: Czy install.ps1 BDOS_ITSL przyjmie invette-base?

**Brief:** zakłada że tak, bez modyfikacji.

**Werdykt:** ❌ **NIE PRZYJMIE.** Walidacja `Resolve-BdosRoot` (linie 51-60) wymaga obecności `bdos/` directory i `bdos/updater.py`. invette-base nie ma żadnego.

**Korekta:** modyfikujemy install.ps1 BDOS_ITSL. Dwie propozycje:

**Propozycja C-1 (prosta — marker file):**

```powershell
function Resolve-BdosRoot($path) {
    $full = (Resolve-Path -Path $path -ErrorAction Stop).Path
    $hasBdos = (Test-Path (Join-Path $full 'bdos\updater.py'))
    $hasInvetteBase = (Test-Path (Join-Path $full '.invette_base'))
    if (-not ($hasBdos -or $hasInvetteBase)) {
        throw "Sciezka '$full' nie wyglada na BDOS ani na invette-base."
    }
    return $full
}
```

Marker `.invette_base` w roocie invette-base, install.ps1 BDOS_ITSL akceptuje obie ścieżki. Skip `bdos update --regenerate` jeśli marker invette-base (bo brak `bdos` CLI).

**Propozycja C-2 (czystsza — kontrakt):**

Wymagamy obecności struktury `<root>/my/` (lub `.claude/` zależnie od decyzji 3b) — to jest **minimalny kontrakt addonowy**. Walidacja tego, nie `bdos/updater.py`. Działa dla obu (BDOS ma `my/` po pierwszym uruchomieniu, invette-base ma `my/` jako część struktury).

**Polecam C-2.** Adrian decyduje.

### Punkt 3d: Google Ads MCP

**Brief sekcja 2.4:** zakłada że BDOS używa `<pakiet-google-ads-mcp-jaki-używa-BDOS>` MCP server.

**Werdykt:** ❌ **BŁĘDNE.** BDOS NIE używa MCP dla Google Ads. Używa **`google-ads` Python SDK** (oficjalny Google package) przez `from bdos import connect; ctx.client.query(...)`. Cała logika OAuth + accounts.yaml siedzi w `bdos/integrations/` i jest **Proprietary**.

**Implikacje:**
- Nie można po prostu wpisać `google-ads` MCP server do `.mcp.json.example` — taki MCP server jako oficjalny Anthropic/Google package **nie istnieje** (sprawdziłem konwencje Anthropic; warto by Adrian potwierdził web search'em).
- Istnieją community MCP servers (np. `mcp-server-google-ads` na npm/GitHub od różnych autorów) — ich quality i utrzymanie zmienne, wymaga researchu.

**Konsekwencja:** BDOS_ITSL skille wywołujące `from bdos import connect` **nie zadziałają** w invette-base. Trzy ścieżki:

**Ścieżka D-1:** Modyfikujemy BDOS_ITSL skille żeby używały MCP Google Ads zamiast `bdos.connect()`. Wymaga:
- Znalezienia/wybrania community MCP package (research)
- Przepisania `jak_sprawdzic` w 84 kryteriach KB
- Aktualizacja skilli ITSL_* żeby używały MCP zamiast Python SDK
- **Estymacja: 2-3 tygodnie pracy.**

**Ścieżka D-2:** invette-base ma własną cienką warstwę Python compatible z BDOS connect API:
- Repackage konceptu `bdos.connect()` jako `invette_ads.connect()` (czysty rewrite, bez kopiowania kodu BDOS — Proprietary blocker)
- Wymaga OAuth flow, accounts management, query layer (cienki wrap nad `google-ads` SDK)
- **Estymacja: 4-6 tygodni.** Ryzyko prawne minimalne (clean room implementation).

**Ścieżka D-3:** invette-base hostuje **tylko skille czysto-MCP**. ITSL_GoogleAds i pozostałe Google-Ads-dependent są oznaczone jako "wymaga BDOS" w docs. Pokrycie audytu: ~54% (100 z 184 kryteriów).
- Najszybsza ścieżka (Faza 1-6 wykonalne)
- Ale **znacznie zmniejsza wartość** invette-base jako "BDOS-free shell dla audytu MarTech"
- **Estymacja: zgodnie z briefem ~2 tygodnie.**

**Polecam D-3 jako MVP v0.1.0**, z roadmap'ą D-2 jako v0.3 (po walidacji że klient bez BDOS-a chce inwestować w invette-base). Decyzja Adriana wymagana.

### Punkt 3e: OAuth flow manualny vs zautomatyzowany

**Brief:** manualny w MVP, z bardzo dobrym setup guide.

**Werdykt:** ✓ POPRAWNE — IF wybieramy D-1 lub D-2 (wymagają Google Ads OAuth). Jeśli D-3 (tylko skille MCP), OAuth dla Google Ads nieaplikowalne, ale potrzebny **OAuth dla GA4 (Data API + Admin API) i GTM** — co ma swoje własne wymagania (scope `analytics.readonly`, `tagmanager.readonly` itp.).

**Korekta:** sekcja 2.4 i 2.5 briefa do przepisania pod te wymogi MCP servers (gdy znamy konkretne pakiety).

### Punkt 3f: Inne niespójności

**Z mojego review:**

1. **LICENSE:** brief sekcja Faza 1 mówi "MIT (lub inne)". Ale jeśli invette-base zawiera template `.mcp.json` z opisami funkcjonalności BDOS_ITSL, a BDOS_ITSL ma własną licencję (Faza 3 BDOS_ITSL nie określiła) — może być konflikt. Decyzja Adriana wymagana: jaką licencję ma BDOS_ITSL? Jaką invette-base?

2. **CLAUDE.md markery (sekcja 2.6):** brief proponuje `<!-- ADDONS_START -->` / `<!-- ADDONS_END -->` w `<root>/CLAUDE.md`. Ale install.ps1 BDOS_ITSL aktualnie pisze do `<root>/my/CLAUDE.md` z markerami `<!-- BDOS_ITSL:BEGIN/END -->`. Niespójność.
   
   **Korekta:** invette-base ma używać markerów zgodnych z istniejącym BDOS_ITSL (BEGIN/END per-addon, w `my/CLAUDE.md`), nie tworzyć nowych (`ADDONS_START`).

3. **Python prerequisites:** brief sekcja 3.1 wymienia Node.js + npm. Ale jeśli wybieramy D-2 (własna warstwa Python), Python 3.12+ + uv jest też wymagany. Aktualizacja prerequisites zależy od ścieżki D-1/D-2/D-3.

4. **CHANGELOG.md:** brief Faza 5 wspomina ale nie ma w drzewie sekcji 2.2. Drobne — dodaj do drzewa.

5. **GitHub Actions:** brief Faza 5 chce CI z smoke tests. To dobra praktyka, ale na MVP może być przesadą — sugerowałbym jako optional Faza 5 step (jeśli starczy czasu po core).

6. **`tests/smoke/test-install-bdos_itsl.ps1`:** brief zakłada że to testuje E2E install. Ale po Fazie 7 BDOS_ITSL już mamy działający install + dokumentację. Można reuse smoke test z `invette/BDOS_ITSL/tests/smoke/install-dry-run.ps1` z modyfikacją BdosRoot.

---

## C. Krytyczne odkrycia — pełne uzasadnienie

### C.1 Proprietary license BDOS-a — blokada repackaging

`pyproject.toml` linia 11: `license = {text = "Proprietary"}`.

To znaczy: **Adrian nie ma prawa** (chyba że dostał osobny grant od Krzysztofa Byciny):
- Skopiować pliki z `BDOS-AI-master/bdos/` do invette-base
- Repackage'ować `bdos` Python package jako część invette-base
- Dystrybuować invette-base zawierający kod BDOS-a (nawet jeśli prywatne repo)

**Konsekwencja:** każda ścieżka która wymaga BDOS-owej funkcjonalności w invette-base musi być **clean room rewrite** (D-2) lub zewnętrzne (D-1 przez third-party MCP).

### C.2 ITSL skille zależą od `bdos.connect()` — brak BDOS-free path dla Google Ads

Zbadałem 12 skilli BDOS_ITSL. 7 z nich (`ITSL_MarTech_short`, `ITSL_MarTech_long`, `ITSL_GoogleAds`, `ITSL_Conversions`, `ITSL_BCG`, `ITSL_Funnel`, `ITSL_Analysis`) wywołuje `from bdos import connect`.

Bez tego pakietu:
- `/martech_short` w invette-base nie zadziała (orchestrator wymaga `connect()` do auto-detect typu klienta)
- Można fallback do tylko-MCP audytu, ale wartość spada o ~46%

### C.3 Struktura `bdos/data/claude/skills/` w briefie to przeoczenie

Wynika prawdopodobnie z tego, że brief był pisany "bez dostępu do dysku" i autor zobaczył w docs że BDOS ma `bdos/data/claude/skills/` (template) — bez wiedzy że to CORE, nie user-side. Korekta prosta, ale wymaga update briefa.

### C.4 install.ps1 walidacja — łatwe do naprawy, ale wymaga modyfikacji BDOS_ITSL

Sekcja 2.3 briefa mówi "modyfikujemy BDOS_ITSL jeśli trzeba". OK, ale wymaga nowego commitu na invette repo, bump version BDOS_ITSL (0.1.0 → 0.2.0?), nowego release. Plan-able, ale to dodatkowa praca poza scope invette-base.

---

## D. Trzy ścieżki do wyboru — DECYZJA ADRIANA WYMAGANA

| Ścieżka | Pokrycie audytu | Wymaga | Estymacja | Ryzyko |
|---|---|---|---|---|
| **D-1: MCP Google Ads** (modyfikujemy BDOS_ITSL pod community MCP) | ~100% | research + przepisanie 84 kryteriów + skilli | 2-3 tygodnie | Średnie (jakość community MCP zmienna) |
| **D-2: Clean room rewrite** (`invette_ads.connect()` jako odpowiednik `bdos.connect()`) | ~100% | OAuth flow + accounts + query layer + Python deps | 4-6 tygodni | Niskie (czysty kod, mały ryzyko prawne) |
| **D-3: Tylko-MCP MVP** (Google Ads skille oznaczone "wymaga BDOS") | ~54% | tylko reconfiguracja KB + dokumentacja braku | 1-2 tygodnie | Niskie, ale wartość ograniczona |

**Moja rekomendacja: D-3 jako v0.1.0** + roadmap D-1 (lub D-2 jeśli D-1 wypadnie źle) jako v0.2+ po walidacji rynku.

Uzasadnienie:
- **Fastest time-to-validate**: czy w ogóle jest popyt na "audyt MarTech bez BDOS-a"?
- **Pokrywa krytyczne 54%**: Tracking, Consent, GTM/sGTM/GA4 setup, Data Quality, UTM — to są audyty których agencje robią najczęściej dla nowych klientów
- **Brak ryzyka prawnego**: clean separation
- **Sensowny MVP**: użytkownik widzi wartość, ma incentive do upgrade'u (BDOS lub czekać na v0.2)

---

## E. Niewiadome wymagające decyzji Adriana

### E.1 Główne decyzje (blokują Fazę 1)

1. **Ścieżka projektu:** D-1 / D-2 / D-3? (Polecam D-3.)
2. **Struktura folderów:** `my/skills/` (opcja A) czy `.claude/skills/` (opcja B)? (Polecam A, kontynuacja konwencji BDOS-a; B wymagałoby modyfikacji install.ps1 BDOS_ITSL.)
3. **Walidacja install.ps1 BDOS_ITSL:** marker file (C-1) czy kontrakt struktury (C-2)? (Polecam C-2.)

### E.2 Drugorzędne decyzje (do Fazy 2-3)

4. **LICENSE invette-base:** MIT? Apache 2.0? Custom?
5. **LICENSE BDOS_ITSL:** Jaką ma teraz? Aktualnie w invette repo nie ma LICENSE dedykowanej dla BDOS_ITSL (jest tylko root LICENSE invette).
6. **Konkretne MCP packages:** brief używa `@anthropic-ai/mcp-server-ga4-admin` itp. — czy te pakiety **rzeczywiście istnieją** na npm? Wymaga web search w Sekcji 1.
7. **Google Ads MCP (jeśli D-1):** który community package? Top kandydaci: `mcp-server-google-ads` (różni autorzy), własny fork.
8. **OAuth flow:** automated wizard od dnia 1 (jeśli istnieje gotowy npm package) czy manual? (Brief zakłada manual, OK.)
9. **CI/CD:** GitHub Actions w v0.1.0 czy odłożone do v0.2?

### E.3 Co Adrian musi dostarczyć dla Fazy 6 E2E

10. Czy ma osobne Google Cloud OAuth credentials dla invette-base testów? (Nie używać tych samych co BDOS — żeby clean separation.)
11. Customer ID testowy do `/martech_short` (gdy invette-base działa) — `invette`? `modnakiecka`?

---

## F. Rekomendowany start (zakładając akceptację D-3 + A + C-2)

Jeśli Adrian wybiera ścieżkę D-3, struktura A, walidacja C-2 — zaktualizowany Faza 1 wygląda tak:

1. `gh repo create andrzejczyk-adrian/invette-base --public --description "Minimal Claude Code shell for Invette MarTech audit addons (no BDOS required)"` — jeśli Adrian nie utworzył jeszcze
2. `gh repo clone andrzejczyk-adrian/invette-base <INVETTE_BASE_DIR>` LUB lokalna inicjalizacja + push
3. Struktura:
   ```
   invette-base/
   ├── README.md, VERSION (0.1.0), LICENSE, CHANGELOG.md
   ├── setup.ps1, setup.sh
   ├── my/                          ← addony tu instalują
   │   ├── skills/                  ← ITSL_* lądują tu po install.ps1
   │   ├── commands/
   │   ├── data/
   │   └── CLAUDE.md                ← markery <!-- ADDON:<name>:BEGIN/END -->
   ├── .mcp.json.example            ← ga4-admin, ga4-data, gtm (NIE Google Ads MCP)
   ├── .env.example
   ├── .gitignore
   ├── .invette_base                ← marker dla install.ps1 BDOS_ITSL (jeśli C-1) lub kontrakt obecnoœci my/ (jeśli C-2)
   ├── docs/
   │   ├── INSTALL.md               ← OAuth dla GA4/GTM, NIE Google Ads
   │   ├── ADD_ADDON.md
   │   ├── ARCHITECTURE.md          ← ze sekcją "Ograniczenia: bez Google Ads MCP, BDOS_ITSL pokrywa 54% audytu"
   │   ├── TROUBLESHOOTING.md
   │   └── dev/
   │       ├── DESIGN_REVIEW.md     ← ten plik, accepted
   │       └── execution-log.md
   ├── reports/.gitkeep
   └── tests/smoke/
   ```

4. Konieczna modyfikacja `invette/BDOS_ITSL/install.ps1`:
   - Walidacja struktury (C-2): require `<root>/my/` writable, NIE `bdos/updater.py`
   - Skip `bdos update --regenerate` jeśli brak `bdos` CLI w PATH (fallback: skopiuj `my/skills/*` do `.claude/skills/` ręcznie)
   - Bump BDOS_ITSL VERSION 0.1.0 → 0.2.0 (breaking change w walidacji)
   - Nowy commit w invette repo

5. Modyfikacja `invette/BDOS_ITSL/martech-kb/*.md` lub kolumna "wymaga" w `_mapping.yaml`:
   - Oznacz 84 kryteria zależne od `bdos.connect()` jako `wymaga_bdos: true`
   - Orchestratory ITSL_MarTech_short/long pomijają te kryteria jeśli `bdos` package niedostępne
   - W raporcie wyraźna sekcja: "Audyt Google Ads pominięty — wymaga BDOS-a (link do bdos.ai)"

6. Wszystkie pozostałe fazy 2-6 wykonalne jak w briefie, ze powyższymi modyfikacjami.

---

## G. Co zrobić teraz

**Adrian, potrzebuję od Ciebie trzech decyzji żebym ruszył dalej:**

1. **Ścieżka:** D-1 / D-2 / D-3 (rekomenduję D-3 jako v0.1.0)
2. **Struktura:** A / B (rekomenduję A — `my/skills/`)
3. **Walidacja install.ps1:** C-1 / C-2 (rekomenduję C-2 — kontrakt struktury)

Plus odpowiedz na E.2 (LICENSE invette-base + BDOS_ITSL, MCP packages weryfikacja).

Po Twojej akceptacji DESIGN_REVIEW.md + decyzjach G — ruszam Fazą 1. Wcześniej **nie kodują, nie tworzę repo, nie commituję niczego**.

Inny scenariusz: jeśli po przeczytaniu uznasz że projekt invette-base nie ma sensu bez `bdos.connect()` i wolisz odłożyć — to też legitymna decyzja. Wtedy zostaję na obecnym stanie (BDOS_ITSL w 0.1.0 ready-for-review na main invette).
