# Technical Memo — Hybrid Solar + Battery Dispatch & Forecast-Risk Study

**Date:** 2026-08-29  
**Evidence status:** VALIDATED / RESUME-READY  
**Boundary:** Public market/time-series inputs with a hypothetical scaled hybrid asset; not a forecast of project profitability.

## Executive summary
A reproducible dispatch study was built using 8,760 hourly observations from Germany’s official SMARD platform for calendar year 2025: realized photovoltaic generation, day-ahead photovoltaic forecast, and DE/LU day-ahead wholesale price. The raw extracts are CC BY 4.0, preserved with SHA-256 hashes, and independently reconciled against Bundesnetzagentur’s published 2025 market summary.

The national PV series is normalized to a hypothetical 4.5 MW PV proxy and paired with a 2 MW / 4 MWh battery, 95% one-way efficiencies, a 3 MW export limit and €5/MWh throughput degradation proxy. Daily MILPs enforce PV/grid balance, SOC dynamics, charge/discharge exclusivity, power/energy limits and terminal SOC equal to initial SOC. Grid charging is disabled in the primary co-located case.

Across the 365 daily studies, the modeled solar-only energy value is €311,487.61 and the perfect-foresight solar+BESS value is €414,521.79, a €103,034.18 model uplift. Curtailment falls from 1,664.17 to 1,338.18 MWh, a 19.59% reduction. The battery completes 319.89 equivalent full cycles under the modeled dispatch.

## Public-data reconciliation
The downloaded hourly data produce:
- 73.78384 TWh summed realized PV generation versus SMARD’s published rounded 74.1 TWh (-0.427% difference);
- €89.3283/MWh mean day-ahead price versus published €89.32/MWh;
- exactly 573 negative-price hours, matching the published count.

These checks validate that the API extraction represents the intended 2025 series within publication rounding.

## Forecast-error analysis
SMARD’s official PV forecast differs from realized PV by:
- 0.6773 GW all-hour MAE;
- 1.3381 GW all-hour RMSE;
- 8.04% annual weighted absolute percentage error;
- 7.96% weighted error on the project’s daylight proxy.

A scenario schedules the battery against the official day-ahead PV forecast and then physically re-optimizes against realized PV while penalizing deviation from the scheduled grid exchange at an assumed €100/MWh. This is a portfolio stress test, **not Germany’s actual imbalance-settlement rule**.

Under that assumption, annual realized modeled value is €383,722.62 versus €414,521.79 under perfect forecast, a €30,799.17 forecast-value loss with 224.55 MWh aggregate schedule deviation. Daily PV forecast MAE and modeled value loss have Spearman rho = 0.6185. The largest modeled daily value loss is €584.25 on 2025-10-10.

## Validation
Dedicated SMARD tests: **10/10 passed**. Full project regression suite: **38/38 passed**.

Validation covers:
- immutable source-file SHA-256 hashes;
- exactly 8,760 complete hourly observations;
- official annual price/PV/negative-price reconciliation;
- explicit and bounded 4.5 MW PV scaling;
- hourly energy balance;
- charge/discharge mutual exclusivity;
- terminal SOC reconciliation;
- absence of grid imports in the primary co-located case;
- annual value/curtailment arithmetic;
- forecast-scenario directionality;
- degradation-cost monotonicity;
- storage-size/curtailment monotonicity;
- invalid battery-efficiency rejection.

Three recruiter figures were generated in both SVG/PNG where applicable; all three SMARD SVGs passed XML parsing.

## Limitations
- Germany-wide PV output is used as a temporal-shape proxy; it is not site-specific irradiance or plant metering.
- Scaling the national maximum to 4.5 MW preserves temporal shape but does not reproduce a specific plant’s capacity factor or clipping design.
- Energy-only wholesale value excludes capacity, ancillary-service, congestion, taxes, fees and actual imbalance-market mechanics.
- Daily terminal SOC reset prevents inter-day energy shifting; this is intentionally conservative/simple for a transparent daily operating study.
- Battery degradation is represented by a constant throughput penalty, not electrochemical state-of-health physics.
- Perfect-foresight value is an upper-bound benchmark, not achievable operating revenue.
- The €100/MWh deviation penalty is a sensitivity assumption.

## Recruiter artifacts
- `figures/smard_2025_monthly_value.svg`
- `figures/smard_forecast_error_value_loss.svg`
- `figures/smard_representative_dispatch.svg`
- `artifacts/smard_2025_summary.json`
- `artifacts/smard_2025_daily_dispatch.csv`
- `artifacts/smard_2025_forecast_recourse.csv`
- `artifacts/smard_degradation_sensitivity.csv`
- `artifacts/smard_storage_sensitivity.csv`
- `artifacts/pytest_smard.txt`
- `artifacts/pytest_all.txt`
