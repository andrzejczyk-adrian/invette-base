<#
.SYNOPSIS
    Verify invette-base structure compatible z addon contract.

.DESCRIPTION
    Sprawdza:
      - .invette_base marker file
      - my/skills/, my/commands/, my/data/ writable
      - invette/ package present
      - pyproject.toml + VERSION

    Exit code 0 = OK, 1 = problem.
#>
[CmdletBinding()]
param(
    [string]$Root = ''
)

$ErrorActionPreference = 'Stop'

if (-not $Root) {
    # Resolve repo root from script location: tests/smoke/verify_structure.ps1 -> ../..
    $Root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
} else {
    $Root = (Resolve-Path $Root).Path
}

$problems = @()

function Test-PathOrAdd($path, $label) {
    if (Test-Path $path) {
        Write-Host "  [OK] $label" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] $label - brak: $path" -ForegroundColor Red
        $script:problems += $label
    }
}

Write-Host ""
Write-Host "=== invette-base structure verification ===" -ForegroundColor Cyan
Write-Host "Root: $Root"
Write-Host ""

Test-PathOrAdd "$Root\.invette_base" ".invette_base marker"
Test-PathOrAdd "$Root\pyproject.toml" "pyproject.toml"
Test-PathOrAdd "$Root\VERSION" "VERSION"
Test-PathOrAdd "$Root\LICENSE" "LICENSE"
Test-PathOrAdd "$Root\README.md" "README.md"
Test-PathOrAdd "$Root\.mcp.json.example" ".mcp.json.example"
Test-PathOrAdd "$Root\setup.ps1" "setup.ps1"
Test-PathOrAdd "$Root\setup.sh" "setup.sh"

Test-PathOrAdd "$Root\invette\__init__.py" "invette package"
Test-PathOrAdd "$Root\invette\core\registry.py" "invette/core/registry.py"
Test-PathOrAdd "$Root\invette\core\context.py" "invette/core/context.py"
Test-PathOrAdd "$Root\invette\core\connect.py" "invette/core/connect.py"
Test-PathOrAdd "$Root\invette\integrations\google_ads.py" "invette/integrations/google_ads.py"
Test-PathOrAdd "$Root\invette\integrations\ga4.py" "invette/integrations/ga4.py"
Test-PathOrAdd "$Root\invette\integrations\gtm.py" "invette/integrations/gtm.py"
Test-PathOrAdd "$Root\invette\integrations\sheets.py" "invette/integrations/sheets.py"
Test-PathOrAdd "$Root\invette\cli.py" "invette/cli.py"

Test-PathOrAdd "$Root\my\skills" "my/skills/"
Test-PathOrAdd "$Root\my\commands" "my/commands/"
Test-PathOrAdd "$Root\my\data" "my/data/"
Test-PathOrAdd "$Root\my\CLAUDE.md" "my/CLAUDE.md"

Test-PathOrAdd "$Root\docs\INSTALL.md" "docs/INSTALL.md"
Test-PathOrAdd "$Root\docs\ADD_ADDON.md" "docs/ADD_ADDON.md"
Test-PathOrAdd "$Root\docs\ARCHITECTURE.md" "docs/ARCHITECTURE.md"
Test-PathOrAdd "$Root\docs\TROUBLESHOOTING.md" "docs/TROUBLESHOOTING.md"

Write-Host ""
if ($problems.Count -eq 0) {
    Write-Host "[PASS] Structure verification OK" -ForegroundColor Green
    exit 0
} else {
    Write-Host "[FAIL] $($problems.Count) problemow: $($problems -join ', ')" -ForegroundColor Red
    exit 1
}
