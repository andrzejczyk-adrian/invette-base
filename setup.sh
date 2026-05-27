#!/usr/bin/env bash
# setup.sh — invette-base setup wizard dla macOS/Linux/Git Bash.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKIP_PYTHON=0
SKIP_OAUTH=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        --skip-python) SKIP_PYTHON=1; shift ;;
        --skip-oauth) SKIP_OAUTH=1; shift ;;
        --help|-h) echo "Uzycie: $0 [--skip-python] [--skip-oauth]"; exit 0 ;;
        *) echo "Nieznana opcja: $1"; exit 1 ;;
    esac
done

step() { printf "\e[36m==> %s\e[0m\n" "$1"; }
info() { printf "    %s\n" "$1"; }
ok()   { printf "    \e[32m[OK] %s\e[0m\n" "$1"; }
warn() { printf "    \e[33m[WARN] %s\e[0m\n" "$1"; }
err()  { printf "    \e[31m[ERR] %s\e[0m\n" "$1"; }

echo
echo "=== invette-base setup wizard ==="
echo

# 1. Prerequisites
step "Sprawdzam prerequisity"
command -v python3 >/dev/null || { err "python3 not in PATH"; exit 1; }
PY_VERSION=$(python3 --version)
info "Python: $PY_VERSION"

if ! command -v uv >/dev/null; then
    warn "uv not found — installing"
    python3 -m pip install --user uv
fi
ok "Prerequisity OK"

# 2. venv + invette install
if [[ $SKIP_PYTHON -eq 0 ]]; then
    step "Instaluje invette (uv sync)"
    cd "$REPO_ROOT"
    uv sync
    ok "venv + invette zainstalowane"
else
    warn "SkipPython"
fi

# 3. OAuth setup
if [[ $SKIP_OAUTH -eq 0 ]]; then
    step "OAuth setup"
    info "Wymagane: developer_token (Google Ads -> Tools -> API Center)"
    info "         client_secret.json (GCP Console -> Credentials -> Desktop OAuth client)"
    info "Szczegoly: docs/INSTALL.md sekcje B-D"
    read -p "    Masz wszystko gotowe i chcesz uruchomic OAuth teraz? [t/N] " confirm
    if [[ "$confirm" == "t" || "$confirm" == "T" ]]; then
        cd "$REPO_ROOT"
        uv run invette auth setup
        ok "OAuth setup OK"
    else
        warn "Pominieto. Uruchom pozniej: invette auth setup"
    fi
else
    warn "SkipOAuth"
fi

# 4. .mcp.json
step "Konfiguruje .mcp.json"
MCP_EX="$REPO_ROOT/.mcp.json.example"
MCP_T="$REPO_ROOT/.mcp.json"
if [[ -f "$MCP_T" ]]; then
    info ".mcp.json juz istnieje - pomijam"
elif [[ -f "$MCP_EX" ]]; then
    cp "$MCP_EX" "$MCP_T"
    ok ".mcp.json utworzony z example"
else
    warn "Brak .mcp.json.example"
fi

# 5. Test
step "Test instalacji"
cd "$REPO_ROOT"
uv run invette doctor

echo
echo "=== Setup zakonczony ==="
echo
echo "Nastepne kroki:"
echo "  invette accounts add               # dodaj pierwsze konto Google Ads"
echo "  invette accounts list              # pokaz zarejestrowane konta"
echo "  invette query 'SELECT campaign.name FROM campaign LIMIT 5' -a alias"
echo
echo "Aby zainstalowac addon BDOS_ITSL:"
echo "  cd ../invette/BDOS_ITSL"
echo "  bash install.sh --bdos-root ../../invette-base"
echo
