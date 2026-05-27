# TROUBLESHOOTING — invette-base

Częste problemy i rozwiązania.

## Setup / OAuth

### `OAuth flow nie zwrócił refresh_token`

**Przyczyna:** OAuth client w GCP jest typu **Web**, nie **Desktop**.

**Fix:** w GCP Console → Credentials utwórz NOWY OAuth client typu **Desktop app**. Pobierz nowy `client_secret.json`. Uruchom `invette auth setup` ponownie.

### `Sciezka 'client_secret.json' nie istnieje`

Sprawdź ścieżkę w setup.ps1 prompt. Use forward slashes nawet na Windows (Python obsługuje obie konwencje, ale Windows PowerShell czasem łyka backslashe nieoczekiwanie).

### Browser zablokowany przy OAuth flow

OAuth flow otwiera `http://localhost:<port>` jako callback. Twój firewall może blokować lokalne porty. Próby:
1. Tymczasowo wyłącz firewall na czas OAuth
2. Lub: ustaw `port` parameter w `invette auth setup` na znany port (np. 8080)

---

## Google Ads API

### `GoogleAdsException: USER_PERMISSION_DENIED`

Twoje konto Google (z którym przeszedłeś OAuth) **nie ma dostępu** do konta klienta o danym customer_id.

**Fix:**
1. W Google Ads zaproś swoje konto Google jako użytkownika do konta klienta (lub jako Manager).
2. Sprawdź czy `customer_id` w `accounts.yaml` jest poprawny.

### `GoogleAdsException: DEVELOPER_TOKEN_NOT_APPROVED`

Twój `developer_token` jest jeszcze w fazie review przez Google (1-7 dni).

**Fix:** poczekaj na email od Google. Status możesz sprawdzić w **Tools & Settings** → **API Center** w panelu Google Ads.

### `GoogleAdsException: LOGIN_CUSTOMER_ID_REQUIRED`

Próbujesz dostać się do sub-konta MCC ale `login_customer_id` nie jest ustawione.

**Fix:** w `~/.invette/credentials.yaml` dodaj:
```yaml
login_customer_id: "1234567890"   # MCC ID bez myślników
```

---

## GA4 API

### `PermissionError: GA4 API nie ma dostępu`

Twój refresh_token nie zawiera scope `analytics.readonly`.

**Fix:** uruchom OAuth flow ponownie z pełnym INVETTE_SCOPES:
```powershell
invette auth setup     # ponownie, zostanie regenerated z wszystkimi scopes
```

### `Property 'properties/...' not found`

Twoje konto Google nie ma uprawnień Viewer/Analyst do tej GA4 property.

**Fix:** w GA4 Admin → **Property Access Management** → zaproś swoje konto Google.

### `GA4 Data API has not been used`

API jest wyłączone w GCP Console.

**Fix:** włącz:
- https://console.cloud.google.com/apis/library/analyticsdata.googleapis.com
- https://console.cloud.google.com/apis/library/analyticsadmin.googleapis.com

---

## GTM API

### `Tag Manager API has not been used`

**Fix:** https://console.cloud.google.com/apis/library/tagmanager.googleapis.com — włącz dla swojego projektu GCP.

### `User does not have sufficient permissions for container`

Twoje konto Google nie jest dodane jako user do GTM container.

**Fix:** w GTM → **Admin** → **User Management** → zaproś swoje konto Google (minimum View permission).

---

## Sheets API

### `Sheets API has not been used`

**Fix:** https://console.cloud.google.com/apis/library/sheets.googleapis.com — włącz.

### `403 Forbidden` na konkretny spreadsheet

Twoje konto Google nie ma dostępu do tego arkusza. Sprawdź sharing settings arkusza w Google Drive.

---

## Python / venv

### `BDOS wymaga Python 3.12 lub nowszego` (lub equivalent w invette)

Twój Python to < 3.12.

**Fix:** Windows → install latest from python.org. macOS → `brew install python@3.12`. Linux → `apt install python3.12` (or equivalent).

### `uv: command not found`

`uv` nie zainstalowany lub nie w PATH.

**Fix:** `pip install --user uv`, potem dodaj `~/.local/bin` (Linux/Mac) lub `%APPDATA%\Python\Scripts` (Windows) do PATH.

### `ModuleNotFoundError: No module named 'google.ads'`

`uv sync` nie wykonał się.

**Fix:**
```powershell
cd invette-base
uv sync
```

---

## Addony

### `install.ps1: Sciezka '...' nie wyglada na BDOS ani na invette-base`

Brak markera `.invette_base` w root invette-base (lub install.ps1 BDOS_ITSL jest starej wersji bez walidacji invette-base).

**Fix:**
1. Sprawdź czy plik `.invette_base` istnieje w `invette-base/` (powinien być commitowany)
2. Sprawdź wersję BDOS_ITSL — musi być ≥ 0.2.0 (z support dla invette-base)

### Skille `ITSL_*` nie widoczne w Claude Code

Brak `.claude/skills/`. invette-base nie ma `bdos update --regenerate` więc install.ps1 BDOS_ITSL powinien bezpośrednio kopiować.

**Fix (workaround):**
```powershell
# W katalogu invette-base
mkdir .claude/skills
Copy-Item -Recurse my/skills/* .claude/skills/
mkdir .claude/commands
Copy-Item my/commands/* .claude/commands/
```

(Future: install.ps1 BDOS_ITSL ≥ 0.2.0 ma to robić automatycznie.)

---

## Diagnostyka

W razie wątpliwości:
```powershell
invette doctor
```

Pokazuje:
- Czy `~/.invette/` istnieje
- Czy `accounts.yaml` jest poprawny
- Czy `credentials.yaml` jest kompletny
- Test connection do Google Ads (`list_accessible_customers`)
