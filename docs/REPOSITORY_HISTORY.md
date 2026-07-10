# Energy Systems Research Repository — Development Timeline

This document maps the intended six-month research narrative (March–August 2026) for the `Energy_systems_miscellaneous` repository. Commits are organized around **experiments, models, analyses, figures, and documented results**—not workspace scaffolding.

## Principles

1. **Research-first commits** — The first substantive commit defines the hybrid dispatch study scope and model contract, not tooling.
2. **Progressive materialization** — Core modules land as structural shells, then complete implementations with validation and figures.
3. **Evidence gates** — Each study adds tests, artifacts, and a technical memo before promotion.
4. **Reproducible data boundary** — Large third-party raw bundles stay out of git; manifests and processed tables are versioned.

## Study sequence (recommended)

| Period | Project | Research focus |
|--------|---------|----------------|
| Mar 2026 | `01_hybrid-solar-battery-dispatch` | Heuristic + LP dispatch, public SMARD/NYISO acquisition, forecast-error sensitivity |
| Apr 2026 | `02_renewable-interconnection-queue-screening` | LBNL queue ingest, screening metrics, workbook reconciliation |
| May 2026 | `03_resource-adequacy-elcc` | Monte Carlo ELCC, analytical validation, profile sensitivity |
| Jun 2026 | `04_der-hosting-capacity` | OpenDSS feeder probes, thermal limits, hosting headroom |
| Jul 2026 | `10_industrial-decarbonization-macc` | MACC construction, pathway optimizer, evidence artifacts |
| Aug 2026 | `05`–`14` (planning) | Model specs, source contracts, decision logs for future studies |

## Rebuilding history locally

```powershell
cd D:\obsidian_notes\Course-notes\_Projects\02_Energy_Systems
.\scripts\Build-ResearchHistory.ps1
```

Verify:

```powershell
git log --graph --oneline --date=short --pretty=format:"%h %ad %s" -n 20
git log --stat --oneline -n 5
```

## Remote

- **Origin:** `https://github.com/dernestbank/Energy_systems_miscellaneous.git`
- Push only after local verification: `git push -u origin main --force` (rewrites remote history).
