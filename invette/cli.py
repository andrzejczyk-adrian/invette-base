"""invette CLI — entry point dla CLI commands (`invette accounts`, `invette auth`, ...).

Komendy:
    invette version                      Pokaż wersję
    invette doctor                       Diagnostyka konfiguracji
    invette accounts list                Lista zarejestrowanych kont
    invette accounts add                 Interaktywne dodanie konta
    invette accounts remove <alias>      Usuń konto z accounts.yaml
    invette auth setup                   Interactive OAuth setup (refresh_token)
    invette auth status                  Sprawdź czy credentials działają
    invette query <gaql> [--account ALIAS]   Wykonaj GAQL query
    invette ga4 list-properties [--account ALIAS]
    invette gtm list-accounts [--account ALIAS]
"""
from __future__ import annotations

import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from invette import __version__
from invette.core.config import accounts_file, credentials_file, invette_home
from invette.core.registry import Account, AccountProfile, Credentials, Registry

app = typer.Typer(
    name="invette",
    help="Minimal Claude Code shell dla Invette MarTech audit addons.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()

accounts_app = typer.Typer(help="Zarządzanie kontami w accounts.yaml")
auth_app = typer.Typer(help="OAuth setup i weryfikacja")
ga4_app = typer.Typer(help="GA4 read-only operations")
gtm_app = typer.Typer(help="GTM read-only operations")

app.add_typer(accounts_app, name="accounts")
app.add_typer(auth_app, name="auth")
app.add_typer(ga4_app, name="ga4")
app.add_typer(gtm_app, name="gtm")


# ═══════════════════════════════════════════════════════════════════
# Top-level
# ═══════════════════════════════════════════════════════════════════


@app.command()
def version() -> None:
    """Pokaż wersję invette."""
    console.print(f"invette [bold]{__version__}[/bold]")
    console.print(f"Python: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")


@app.command()
def doctor() -> None:
    """Diagnostyka konfiguracji: pliki, credentials, dostępy."""
    console.print("[bold cyan]invette doctor[/bold cyan]\n")

    home = invette_home()
    console.print(f"  ~/.invette/ = {home}  {'[green]✓[/green]' if home.exists() else '[red]✗[/red]'}")

    acc_file = accounts_file()
    if acc_file.exists():
        try:
            reg = Registry()
            accounts = reg.all()
            console.print(f"  accounts.yaml  [green]✓[/green]  ({len(accounts)} kont: {', '.join(a.alias for a in accounts) or '(puste)'})")
        except Exception as exc:
            console.print(f"  accounts.yaml  [red]✗[/red]  ({exc})")
    else:
        console.print(f"  accounts.yaml  [yellow]⚠[/yellow]  brak — uruchom `invette accounts add`")

    creds_file = credentials_file()
    if creds_file.exists():
        try:
            reg = Registry()
            _ = reg.credentials  # raises jeśli niekompletne
            console.print("  credentials.yaml  [green]✓[/green]  (komplet)")
        except Exception as exc:
            console.print(f"  credentials.yaml  [red]✗[/red]  ({exc})")
    else:
        console.print(f"  credentials.yaml  [yellow]⚠[/yellow]  brak — uruchom `invette auth setup`")

    # Test connection
    if acc_file.exists() and creds_file.exists():
        try:
            reg = Registry()
            accounts = reg.all()
            if accounts:
                console.print("\n[dim]Test connection — pierwsza konto:[/dim]")
                acc = accounts[0]
                from invette import connect
                ctx = connect(acc.alias)
                customers = ctx.ads.list_accessible_customers()
                console.print(f"  Google Ads  [green]✓[/green]  ({len(customers)} dostępnych kont)")
        except Exception as exc:
            console.print(f"  Google Ads  [red]✗[/red]  ({exc})")


# ═══════════════════════════════════════════════════════════════════
# accounts
# ═══════════════════════════════════════════════════════════════════


@accounts_app.command("list")
def accounts_list() -> None:
    """Lista zarejestrowanych kont."""
    reg = Registry()
    accounts = reg.all()
    if not accounts:
        console.print("[yellow]Brak kont. Dodaj: `invette accounts add`[/yellow]")
        return

    table = Table(title="Zarejestrowane konta")
    table.add_column("Alias", style="cyan")
    table.add_column("Nazwa", style="white")
    table.add_column("Customer ID", style="dim")
    table.add_column("MCC", style="dim")
    table.add_column("Waluta", style="dim")
    table.add_column("GA4 / GTM", style="green")

    for a in accounts:
        ga4 = a.profile.ga4_property or "—"
        gtm = a.profile.gtm_container or "—"
        table.add_row(a.alias, a.name, a.id, a.mcc_id or "—", a.currency, f"{ga4} / {gtm}")

    console.print(table)


@accounts_app.command("add")
def accounts_add(
    alias: str = typer.Option(..., prompt="Alias (krótka nazwa)"),
    name: str = typer.Option(..., prompt="Pełna nazwa klienta"),
    customer_id: str = typer.Option(..., prompt="Customer ID (np. 123-456-7890)"),
    currency: str = typer.Option("PLN", prompt="Waluta"),
    mcc_id: str = typer.Option("", prompt="MCC ID (Enter = brak)"),
    ga4_property: str = typer.Option("", prompt="GA4 property ID (Enter = brak)"),
    gtm_container: str = typer.Option("", prompt="GTM container ID (Enter = brak)"),
) -> None:
    """Interaktywne dodanie konta."""
    reg = Registry()
    if alias in reg.aliases():
        if not typer.confirm(f"Alias '{alias}' już istnieje. Nadpisać?"):
            console.print("[yellow]Anulowano.[/yellow]")
            raise typer.Exit(0)

    account = Account(
        alias=alias,
        name=name,
        id=customer_id,
        currency=currency,
        mcc_id=mcc_id or None,
        profile=AccountProfile(
            ga4_property=ga4_property or None,
            gtm_container=gtm_container or None,
        ),
    )
    reg.add_account(account)
    console.print(f"[green]✓[/green] Dodano konto '{alias}' do {accounts_file()}")


@accounts_app.command("remove")
def accounts_remove(alias: str) -> None:
    """Usuń konto z accounts.yaml."""
    reg = Registry()
    if alias not in reg.aliases():
        console.print(f"[red]Brak konta '{alias}'.[/red]")
        raise typer.Exit(1)
    if not typer.confirm(f"Usunąć konto '{alias}'?"):
        console.print("[yellow]Anulowano.[/yellow]")
        raise typer.Exit(0)
    # noqa - reuse internal
    reg._load_accounts()
    del reg._accounts[alias]
    reg._save_accounts()
    console.print(f"[green]✓[/green] Usunięto '{alias}'.")


# ═══════════════════════════════════════════════════════════════════
# auth
# ═══════════════════════════════════════════════════════════════════


@auth_app.command("setup")
def auth_setup(
    client_secret: str = typer.Option(..., prompt="Ścieżka do client_secret.json z GCP"),
    developer_token: str = typer.Option(..., prompt="Google Ads developer_token"),
    login_customer_id: str = typer.Option("", prompt="MCC ID dla login_customer_id (Enter = brak)"),
) -> None:
    """Interactive OAuth setup — generuje refresh_token przez lokalny serwer."""
    from invette.core.auth import start_local_oauth_flow

    secret_path = Path(client_secret).expanduser().resolve()
    if not secret_path.exists():
        console.print(f"[red]Plik nie istnieje: {secret_path}[/red]")
        raise typer.Exit(1)

    console.print("[cyan]Otwieram przeglądarkę dla OAuth flow...[/cyan]")
    creds_dict = start_local_oauth_flow(secret_path)

    creds = Credentials(
        developer_token=developer_token,
        client_id=creds_dict["client_id"],
        client_secret=creds_dict["client_secret"],
        refresh_token=creds_dict["refresh_token"],
        login_customer_id=login_customer_id or None,
    )

    reg = Registry()
    reg.save_credentials(creds)
    console.print(f"[green]✓[/green] Zapisano credentials do {credentials_file()}")
    console.print("[dim]Test: invette doctor[/dim]")


@auth_app.command("status")
def auth_status() -> None:
    """Sprawdź czy credentials są obecne i kompletne."""
    try:
        reg = Registry()
        creds = reg.credentials
        console.print("[green]✓[/green] Credentials są kompletne.")
        console.print(f"  client_id: {creds.client_id[:20]}...")
        console.print(f"  login_customer_id: {creds.login_customer_id or '(brak)'}")
    except Exception as exc:
        console.print(f"[red]✗[/red] {exc}")
        raise typer.Exit(1)


# ═══════════════════════════════════════════════════════════════════
# query (Google Ads)
# ═══════════════════════════════════════════════════════════════════


@app.command()
def query(
    gaql: str = typer.Argument(..., help="Zapytanie GAQL"),
    account: str = typer.Option(..., "-a", "--account", help="Alias konta"),
    limit_print: int = typer.Option(20, "--limit", help="Max wierszy do wyświetlenia"),
) -> None:
    """Wykonaj GAQL query na koncie Google Ads."""
    from invette import connect

    ctx = connect(account)
    rows = ctx.ads.query(gaql)
    console.print(f"[dim]Otrzymano {len(rows)} wierszy[/dim]")

    if not rows:
        return

    table = Table()
    for key in rows[0].keys():
        table.add_column(key)
    for row in rows[:limit_print]:
        table.add_row(*[str(v) for v in row.values()])
    if len(rows) > limit_print:
        console.print(f"[dim]...pokazano {limit_print} z {len(rows)}[/dim]")
    console.print(table)


# ═══════════════════════════════════════════════════════════════════
# ga4
# ═══════════════════════════════════════════════════════════════════


@ga4_app.command("list-properties")
def ga4_list_properties(account: str = typer.Option(..., "-a", "--account")) -> None:
    """Lista GA4 properties dostępnych dla użytkownika."""
    from invette import connect
    ctx = connect(account)
    properties = ctx.ga4.list_properties()
    if not properties:
        console.print("[yellow]Brak dostępnych GA4 properties.[/yellow]")
        return

    table = Table(title="GA4 Properties")
    table.add_column("Property ID")
    table.add_column("Property Name")
    table.add_column("Account")
    for p in properties:
        table.add_row(p["property_id"], p["property_name"], p["account_name"])
    console.print(table)


# ═══════════════════════════════════════════════════════════════════
# gtm
# ═══════════════════════════════════════════════════════════════════


@gtm_app.command("list-accounts")
def gtm_list_accounts(account: str = typer.Option(..., "-a", "--account")) -> None:
    """Lista GTM accounts dostępnych dla użytkownika."""
    from invette import connect
    ctx = connect(account)
    accounts = ctx.gtm.list_accounts()
    if not accounts:
        console.print("[yellow]Brak dostępnych GTM accounts.[/yellow]")
        return

    table = Table(title="GTM Accounts")
    table.add_column("Account ID")
    table.add_column("Name")
    for a in accounts:
        table.add_row(a["accountId"], a["name"])
    console.print(table)


if __name__ == "__main__":
    app()
