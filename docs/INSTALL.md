# INSTALL — invette-base setup od zera

Pełna instrukcja konfiguracji od OAuth flow do działającego `invette query`.

---

## Prerequisity

- **Python 3.12+** — [download](https://www.python.org/downloads/)
- **uv** — `pip install uv` lub [docs.astral.sh/uv](https://docs.astral.sh/uv/)
- **Node.js 18+** (tylko jeśli używasz MCP servers w addonach) — [nodejs.org](https://nodejs.org/)
- **git** — [git-scm.com](https://git-scm.com/)

---

## Sekcja A: Manager Account Google Ads

Jeśli **nie masz** jeszcze Manager Account (MCC):

1. Wejdź na [ads.google.com](https://ads.google.com/)
2. Klikaj Create → Manager Account
3. Wybierz typ "To manage accounts for other people"
4. Podaj nazwę i strefę czasową

Zapisz **Manager Account ID** (format: `123-456-7890`) — będzie potrzebny jako `login_customer_id`.

> **Uwaga:** jeśli pracujesz tylko z jednym kontem klienta i nie potrzebujesz Managera, możesz pominąć ten krok — w `setup.ps1` na pytanie o `login_customer_id` daj Enter.

---

## Sekcja B: Developer Token

Token developera Google Ads API musisz dostać od Google (1-7 dni review).

1. W panelu Google Ads → **Tools & Settings** → **Setup** → **API Center**
2. Kliknij **Apply for API access**
3. Wypełnij formularz:
   - **Company name**: nazwa Twojej firmy / agencji
   - **Use case**: "Reading account data for audit and analysis purposes (read-only)"
   - **Tools used**: "Python google-ads SDK via custom client (invette)"
   - **Geographic regions**: dostosuj do swojego kraju
4. Wyślij wniosek
5. Czekaj na odpowiedź Google (1-7 dni)
6. Po zatwierdzeniu — wróć do **API Center** → skopiuj **Developer token**

> Token wygląda jak `abc123XYZ_def456` (zazwyczaj 22 znaki).

---

## Sekcja C: OAuth Client w GCP

OAuth client to "klucz" pozwalający aplikacji invette pytać Google o dostęp do Twojego konta.

1. Wejdź na [console.cloud.google.com](https://console.cloud.google.com/)
2. **Wybierz projekt** lub utwórz nowy (np. "invette-personal")
3. **APIs & Services** → **Library** — włącz następujące API:
   - **Google Ads API**
   - **Google Analytics Data API**
   - **Google Analytics Admin API**
   - **Google Tag Manager API**
   - **Google Sheets API**
4. **APIs & Services** → **Credentials** → **+ Create Credentials** → **OAuth client ID**
5. Typ aplikacji: **Desktop app**
6. Nazwa: `invette-base`
7. Po utworzeniu kliknij **Download JSON** — to Twój `client_secret.json`. Zapisz w bezpiecznym miejscu (np. `~/Documents/secrets/client_secret.json`).

> **Ważne:** plik `client_secret.json` jest **wrażliwy**. NIE commituj go do gita. NIE udostępniaj. `.gitignore` invette-base już go ignoruje.

### OAuth Consent Screen (jednorazowo per projekt GCP)

Jeśli to pierwszy OAuth client w projekcie GCP, musisz najpierw skonfigurować OAuth consent:

1. **APIs & Services** → **OAuth consent screen**
2. User Type: **External** (dla osobistego użytku) lub **Internal** (jeśli masz Workspace)
3. App name: `invette-base`, User support email: Twój email
4. **Scopes** → **Add or remove scopes** → dodaj:
   - `https://www.googleapis.com/auth/adwords`
   - `https://www.googleapis.com/auth/analytics.readonly`
   - `https://www.googleapis.com/auth/tagmanager.readonly`
   - `https://www.googleapis.com/auth/spreadsheets.readonly`
5. Test users → dodaj swój email (dla External, póki app jest w "Testing")
6. Zapisz

---

## Sekcja D: Refresh Token

Refresh token to "długoterminowy klucz" — pozwala invette odświeżać access_token bez ponownego logowania.

invette generuje go automatycznie przez setup wizard. Manualny krok niepotrzebny — w sekcji E uruchamiasz `setup.ps1`.

> **Background:** OAuth flow w setup wizard:
> 1. Otwiera browser na URL Google OAuth
> 2. Logujesz się Twoim kontem Google (tym samym co Google Ads)
> 3. Akceptujesz scopes (adwords, analytics.readonly, tagmanager.readonly, spreadsheets.readonly)
> 4. Google przekierowuje na lokalny serwer invette
> 5. invette otrzymuje `refresh_token` i zapisuje do `~/.invette/credentials.yaml`

---

## Sekcja E: Uruchomienie setup.ps1

Mając:
- ✓ developer_token z sekcji B
- ✓ client_secret.json z sekcji C
- ✓ (opcjonalnie) login_customer_id MCC z sekcji A

Uruchom:

```powershell
git clone https://github.com/andrzejczyk-adrian/invette-base.git
cd invette-base
.\setup.ps1
```

Wizard:
1. Sprawdza Python i uv (instaluje uv jeśli brak)
2. `uv sync` — tworzy venv i instaluje invette
3. Pyta o:
   - **Developer token** (z sekcji B)
   - **Ścieżkę do client_secret.json** (z sekcji C)
   - **login_customer_id** (z sekcji A, opcjonalnie)
4. Otwiera browser dla OAuth flow → akceptujesz dostęp
5. Zapisuje wszystko do `~/.invette/credentials.yaml`
6. Kopiuje `.mcp.json.example` → `.mcp.json`
7. Test: `invette doctor`

Output końcowy:
```
=== Setup zakonczony ===

Nastepne kroki:
  invette accounts add               # dodaj pierwsze konto Google Ads
  invette accounts list              # pokaz zarejestrowane konta
  invette query 'SELECT campaign.name FROM campaign LIMIT 5' -a alias
```

---

## Sekcja F: Dodanie pierwszego konta

```powershell
invette accounts add
```

Pyta o:
- **Alias** — krótka nazwa (np. `modnakiecka`)
- **Pełna nazwa** klienta (np. `Modnakiecka.pl Sp. z o.o.`)
- **Customer ID** (np. `123-456-7890`)
- **Waluta** (default: PLN)
- **MCC ID** (opcjonalnie, jeśli inne niż w credentials)
- **GA4 property ID** (opcjonalnie — sam numer, np. `123456789`)
- **GTM container ID** (opcjonalnie, np. `GTM-NXP6BJW`)

Zapisuje do `~/.invette/accounts.yaml`.

**Test:**
```powershell
invette query "SELECT customer.id, customer.descriptive_name FROM customer" -a modnakiecka
```

---

## Sekcja G: Troubleshooting

Częste błędy i rozwiązania → [TROUBLESHOOTING.md](TROUBLESHOOTING.md).
