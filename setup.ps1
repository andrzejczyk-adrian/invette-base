<#
.SYNOPSIS
    invette-base setup wizard - Python venv + OAuth + .mcp.json.

.DESCRIPTION
    Kroki:
      1. Sprawdza prerequisity (Python >= 3.12, uv)
      2. Tworzy venv przez `uv sync` (instaluje invette + zależności)
      3. Pyta o credentials Google Ads (developer_token, client_secret.json)
      4. Uruchamia OAuth flow → refresh_token z full INVETTE_SCOPES
      5. Zapisuje do ~/.invette/credentials.yaml
      6. Kopiuje .mcp.json.example -> .mcp.json (jeśli nie istnieje)
      7. Wykonuje test connection (list_accessible_customers)

.PARAMETER SkipPython
    Pomiń instalację Python venv (gdy juz mam invette zainstalowany).

.PARAMETER SkipOAuth
    Pomiń OAuth flow (zostaw stare ~/.invette/credentials.yaml).

.EXAMPLE
    .\setup.ps1
#>
[CmdletBinding()]
param(
    [switch]$SkipPython,
    [switch]$SkipOAuth
)

$ErrorActionPreference = 'Stop'
$RepoRoot = $PSScriptRoot

function Write-Step($msg) { Write-Host "==> $msg" -ForegroundColor Cyan }
function Write-Info($msg) { Write-Host "    $msg" -ForegroundColor Gray }
function Write-OK($msg)   { Write-Host "    [OK] $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "    [WARN] $msg" -ForegroundColor Yellow }
function Write-Err($msg)  { Write-Host "    [ERR] $msg" -ForegroundColor Red }

Write-Host ""
Write-Host "=== invette-base setup wizard ===" -ForegroundColor White
Write-Host ""

# ───────────────────────────────────────────────────────────────────
# 1. Prerequisity
# ───────────────────────────────────────────────────────────────────

Write-Step "Sprawdzam prerequisity"

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Err "Python nie znaleziony w PATH. Zainstaluj Python 3.12+: https://www.python.org/downloads/"
    exit 1
}
$pythonVersion = & python --version 2>&1
Write-Info "Python: $pythonVersion"

$uv = Get-Command uv -ErrorAction SilentlyContinue
if (-not $uv) {
    Write-Warn "uv nie znaleziony - instaluje przez pip"
    & python -m pip install --user uv
    if ($LASTEXITCODE -ne 0) {
        Write-Err "Instalacja uv padla. Zainstaluj manualnie: pip install uv"
        exit 1
    }
}
Write-OK "Prerequisity OK"

# ───────────────────────────────────────────────────────────────────
# 2. Venv + invette install
# ───────────────────────────────────────────────────────────────────

if (-not $SkipPython) {
    Write-Step "Instaluje invette w venv (uv sync)"
    Push-Location $RepoRoot
    try {
        & uv sync
        if ($LASTEXITCODE -ne 0) {
            Write-Err "uv sync padlo. Sprawdz pyproject.toml."
            exit 1
        }
        Write-OK "venv + invette zainstalowane"
    } finally {
        Pop-Location
    }
} else {
    Write-Warn "SkipPython - pomijam uv sync"
}

# ───────────────────────────────────────────────────────────────────
# 3. OAuth setup
# ───────────────────────────────────────────────────────────────────

if (-not $SkipOAuth) {
    Write-Step "OAuth setup"
    Write-Info "Aby wygenerowac refresh_token, potrzebujesz:"
    Write-Info "  1. Google Ads developer_token (Tools -> API Center w panelu Ads)"
    Write-Info "  2. OAuth client typu 'Desktop' w GCP Console -> Credentials"
    Write-Info "  3. Pobrany client_secret.json z GCP"
    Write-Info ""
    Write-Info "Szczegoly: docs\INSTALL.md sekcje B-D"
    Write-Info ""

    $confirm = Read-Host "Masz wszystko gotowe i chcesz uruchomic OAuth flow teraz? [t/N]"
    if ($confirm -ne 't' -and $confirm -ne 'T') {
        Write-Warn "Pominieto OAuth. Uruchom pozniej: invette auth setup"
    } else {
        Push-Location $RepoRoot
        try {
            & uv run invette auth setup
            if ($LASTEXITCODE -ne 0) {
                Write-Err "OAuth setup padl. Sprawdz client_secret.json i polaczenie internetowe."
                exit 1
            }
            Write-OK "OAuth setup OK"
        } finally {
            Pop-Location
        }
    }
} else {
    Write-Warn "SkipOAuth - pomijam OAuth flow"
}

# ───────────────────────────────────────────────────────────────────
# 4. .mcp.json
# ───────────────────────────────────────────────────────────────────

Write-Step "Konfiguruje .mcp.json"
$mcpExample = Join-Path $RepoRoot '.mcp.json.example'
$mcpTarget = Join-Path $RepoRoot '.mcp.json'

if (Test-Path $mcpTarget) {
    Write-Info ".mcp.json juz istnieje - pomijam (zachowuje uzytkownika konfiguracje)"
} elseif (Test-Path $mcpExample) {
    Copy-Item $mcpExample $mcpTarget
    Write-OK ".mcp.json utworzony z .mcp.json.example"
    Write-Info "  Edytuj .mcp.json jesli chcesz zmienic MCP servers (ga4-admin/data, gtm)"
} else {
    Write-Warn "Brak .mcp.json.example - pomijam"
}

# ───────────────────────────────────────────────────────────────────
# 5. Test
# ───────────────────────────────────────────────────────────────────

Write-Step "Test instalacji"
Push-Location $RepoRoot
try {
    & uv run invette doctor
} finally {
    Pop-Location
}

Write-Host ""
Write-Host "=== Setup zakonczony ===" -ForegroundColor Green
Write-Host ""
Write-Host "Nastepne kroki:" -ForegroundColor White
Write-Host "  invette accounts add               # dodaj pierwsze konto Google Ads"
Write-Host "  invette accounts list              # pokaz zarejestrowane konta"
Write-Host "  invette query 'SELECT campaign.name FROM campaign LIMIT 5' -a alias"
Write-Host ""
Write-Host "Aby zainstalowac addon BDOS_ITSL:"
Write-Host "  cd ..\invette\BDOS_ITSL"
Write-Host "  .\install.ps1 -BdosRoot ..\..\invette-base"
Write-Host ""
