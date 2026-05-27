# invette-base — execution log

Log przebiegu projektu invette-base. Faza po fazie.

## Status

| Faza | Status | Data |
|---|---|---|
| Sekcja 0: Design Review | ✅ done | 2026-05-27 |
| 1: Deep analysis BDOS | ✅ done | 2026-05-27 |
| 2: Architecture decisions | ✅ done | 2026-05-27 |
| 3: Scaffolding repo | ✅ done | 2026-05-27 |
| 4: Python core | ✅ done | 2026-05-27 |
| 5: Python integrations | ✅ done | 2026-05-27 |
| 6: CLI + setup scripts | ✅ done | 2026-05-27 |
| 7: Docs + smoke + push | 🟡 in progress | 2026-05-27 |

## Decyzje architektoniczne (final)

1. **Clean room rewrite** — żaden plik nie jest kopią kodu BDOS-a. Wszystkie nazwy klas, paths, signatury są własne (analog do BDOS-owych, ale czysta implementacja).
2. **License: MIT** — invette-base jest open source dla społeczności.
3. **Read-only design** — brak mutations Google Ads / GA4 / GTM. Audyt only.
4. **Bez `updater.py`** — addony piszą bezpośrednio do `.claude/skills/` (zgodnie z prośbą Adriana).
5. **Lazy clients w `InvetteContext`** — `ctx.ads`, `ctx.ga4`, `ctx.gtm`, `ctx.sheets` są property — tworzone on-demand. Skill może użyć tylko części, bez wymuszania OAuth scope dla całości.
6. **Marker `.invette_base`** w roocie — addony rozpoznają invette-base po tym pliku.
7. **Storage `~/.invette/`** — analog do `~/.bdos/`. Account + Credentials w YAML.
8. **CLI: Typer + Rich** — analog konwencji BDOS, ale prostsze (4 sub-commands zamiast 9+).
9. **Setup wizard** — interactive OAuth flow przez `google-auth-oauthlib` (`InstalledAppFlow.run_local_server`). Generuje refresh_token automatycznie po przejściu user przez browser.

## Anti-pattern audit

| # | Anty-wzorzec | Status | Dowód |
|---|---|---|---|
| 1 | Kopiowanie kodu BDOS (Proprietary) | ✅ unikniete | Wszystkie moduły invette/ napisane od zera. Inne nazwy klas, signatury, paths. |
| 2 | Brak rozdziału core / integracji / CLI | ✅ unikniete | `core/`, `integrations/`, `cli.py` są osobne. |
| 3 | Wymóg pełnego OAuth dla pojedynczego użycia | ✅ unikniete | Lazy clients — `ctx.ga4` nie wymusza scope `analytics.readonly` dopóki nie wywołasz. |
| 4 | Hardcoded paths bez user override | ✅ unikniete | `INVETTE_HOME` env var override w `core/config.py`. |
| 5 | Brak walidacji credentials | ✅ unikniete | `Credentials.is_complete` + error message z linkiem do dokumentacji. |
| 6 | Console output po angielsku w polskim projekcie | ✅ unikniete | Wszystkie komunikaty w PL (zgodne z BDOS-em). |
| 7 | Brak testów | 🟡 częściowo | `tests/smoke/test_imports.py` (Python) + `verify_structure.ps1`. Integration tests TBD. |
| 8 | Brak CI/CD | ⏳ TBD | Planowane na v0.2. |

## Pliki finalne (Faza 7)

```
invette-base/
├── .gitignore, .invette_base, .mcp.json.example
├── LICENSE, README.md, VERSION
├── pyproject.toml
├── setup.ps1, setup.sh
├── invette/
│   ├── __init__.py, cli.py
│   ├── core/
│   │   ├── __init__.py, config.py, registry.py, context.py, connect.py, auth.py
│   ├── integrations/
│   │   ├── __init__.py, google_ads.py, ga4.py, gtm.py, sheets.py
│   └── data/claude/CLAUDE_BASE.md
├── my/
│   ├── skills/.gitkeep, commands/.gitkeep, data/.gitkeep
│   └── CLAUDE.md
├── docs/
│   ├── INSTALL.md, ADD_ADDON.md, ARCHITECTURE.md, TROUBLESHOOTING.md
│   └── dev/
│       ├── DESIGN_REVIEW.md, BDOS_ANALYSIS.md, execution-log.md
└── tests/smoke/
    ├── test_imports.py, verify_structure.ps1
```

## Liczby

- Plików Python: 13
- Linii Python kodu (ok.): ~1,500
- Plików dokumentacji: 7
- Linii dokumentacji (ok.): ~1,500
- Zero plików skopiowanych z BDOS-a — wszystkie napisane od zera

## Następne kroki

- Commit + push do `andrzejczyk-adrian/invette-base` (Faza 7 final step)
- BDOS_ITSL v0.2 — modyfikacja install.ps1:
  - Walidacja: akceptuje `.invette_base` LUB `bdos/updater.py`
  - Bezpośredni copy do `.claude/skills/` jeśli brak `bdos` CLI
  - Adapter w skillach: `try: from invette import connect; except: from bdos import connect`
- v0.2 invette-base: CI z GitHub Actions, automated OAuth (jeśli istnieje gotowy package)
