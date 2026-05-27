# invette-base — relokowany

> ⚠️ **Ten projekt został przeniesiony do monorepo invette.**
>
> Nowa lokalizacja: **[github.com/andrzejczyk-adrian/invette/tree/main/invette-base](https://github.com/andrzejczyk-adrian/invette/tree/main/invette-base)**
>
> Dlaczego: invette-base i BDOS_ITSL są ściśle powiązane (addon hostowany na shellu), więc trzymamy je w jednym monorepo dla wspólnego lifecycle wersji i jednego git clone.

## Migracja

Stary klon:
```
git clone https://github.com/andrzejczyk-adrian/invette-base.git
```

Nowy klon:
```
git clone https://github.com/andrzejczyk-adrian/invette.git
cd invette/invette-base
```

Wszystkie funkcjonalności (Python package `invette`, setup.ps1, integracje) zostały zachowane 1:1. Workflow setup nie zmienia się — tylko ścieżka klonowania.

To repo (`invette-base`) jest archiwum. Nie będzie aktualizowane. Issues, PR-y i development idą do monorepo invette.

— Adrian Andrzejczyk
