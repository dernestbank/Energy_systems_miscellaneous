# Model Specification — Hybrid Solar + Battery Dispatch

## Planning / market decision

Estimate the **energy-only wholesale value uplift** from co-located battery storage on a hypothetical hybrid PV+BESS asset, compared with a solar-only export baseline, using public hourly market and generation data. Secondary question: how much value is lost when dispatch is scheduled against an official day-ahead PV forecast and then recoursed against realized PV?

## System boundary

| Element | In scope | Out of scope |
|---------|----------|--------------|
| Asset | Hypothetical 4.5 MW PV proxy + 2 MW / 4 MWh BESS | Site-specific resource assessment, actual plant PPA |
| Market | DE/LU day-ahead energy price (SMARD); energy-only revenue | Capacity, ancillary services, imbalance settlement, fees/taxes |
| Time | Hourly resolution; daily MILP with terminal SOC reset | Multi-day inter-temporal arbitrage |
| Battery | Round-trip efficiency, power/energy limits, throughput degradation proxy | Electrochemical SOH, calendar aging |

## Data and time resolution

- **Primary case:** SMARD 2025 hourly realized PV, day-ahead PV forecast, and DE/LU day-ahead price (8,760 h).
- **Scaling:** National PV shape normalized to 4.5 MW peak; export limit 3 MW.
- **Legacy/synthetic:** 24-hour toy vectors in `dispatch.py` for fast unit tests.
- **Provenance:** Raw extracts preserved under `data/raw/` with SHA-256 manifests (`data/raw_manifest*.csv`).

## Variables, constraints, assumptions

### Heuristic dispatch (`dispatch.py`)

- State: SOC (MWh), bounded `[0, E_max]`.
- Controls per hour: charge, discharge (MW), subject to `P_max` and PV excess.
- Rule-based thresholds on price (e.g., charge below €25/MWh, discharge above €55/MWh).
- Energy balance: `PV + discharge = export + charge + curtailment` (no grid import in primary case).

### LP dispatch (`optimize_dispatch.py`)

Per-hour variables: charge, discharge, SOC, export, import, curtailment.

- **Objective:** maximize energy revenue minus degradation and curtailment penalty.
- **Equality:** site energy balance; SOC dynamics with `η_charge`, `η_discharge`.
- **Inequality:** power limits, SOC bounds, optional grid-charge disable.
- **Solver:** `scipy.optimize.linprog` (HiGHS).

### Battery defaults

| Parameter | Value |
|-----------|-------|
| Power | 2.0 MW |
| Energy | 4.0 MWh |
| η_charge / η_discharge | 0.95 |
| Initial SOC | 2.0 MWh |
| Degradation proxy | €5/MWh throughput |

## Validation criteria

1. Hourly length consistency (price vs. solar vs. PV).
2. SOC remains within bounds; terminal SOC matches initial (daily case).
3. Charge/discharge mutual exclusivity in LP formulation.
4. Solar-only baseline revenue matches independent sum.
5. SMARD annual reconciliation: PV TWh, mean price, negative-price hour count vs. published summary.
6. Forecast-recourse scenario: realized value ≤ perfect-foresight value.
7. Monotonicity: higher degradation cost → lower value; larger storage → lower curtailment.

## Evidence artifacts

- Figures: `figures/smard_*.svg`
- Tables: `artifacts/smard_2025_*.csv`, `artifacts/smard_2025_summary.json`
- Tests: `tests/test_*.py` (38 tests project-wide at evidence gate)
