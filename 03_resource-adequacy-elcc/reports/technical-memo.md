# Technical Memo — Resource Adequacy + Simplified ELCC Monte Carlo Study

## 1. Purpose
This independent portfolio study demonstrates a transparent single-area probabilistic resource-adequacy workflow using fully synthetic inputs. It quantifies expected shortfall risk with LOLE-days/year and EUE MWh/year, adds solar and wind incrementally, estimates simplified EUE-matched ELCC, and validates the stochastic fleet representation against an analytical capacity-outage benchmark.

## 2. Evidence boundary
All load, solar, wind and unit-outage assumptions are synthetic method-development inputs. No result is an estimate of an actual utility/ISO reliability level, accredited capacity value, or production planning study.

The model intentionally excludes transmission constraints, maintenance scheduling, outage-duration chronology, correlated outages, correlated weather/outages, storage, demand response, unit commitment, multi-area assistance and formal ISO/RTO accreditation rules.

## 3. Model
- Time resolution: 8,760 hourly intervals.
- Firm fleet: 13 synthetic independent two-state units — ten 100 MW units plus three 150 MW units; 1,450 MW installed.
- Forced outage rate: 2.5% per unit, explicitly synthetic.
- Variable resources: synthetic hourly solar and wind capacity-factor profiles.
- Reliability metrics:
  - LOLE-days/year = expected number of calendar days containing at least one shortfall hour.
  - EUE MWh/year = expected annual unserved energy.
- ELCC method: simplified EUE-matched bisection using common random numbers; not a production accreditation method.

## 4. Analytical outage-model reconciliation
For independent Bernoulli two-state units, expected available capacity and variance are calculable directly.

Analytical targets:
- Installed capacity: 1,450 MW.
- Expected available capacity: 1,413.750 MW.
- Standard deviation of available capacity: 63.8969 MW.

A separate 500,000-state Monte Carlo check produced:
- Sampled mean: 1,413.8105 MW — absolute error 0.0605 MW.
- Sampled standard deviation: 63.8645 MW — absolute error 0.0324 MW.

Both passed the predeclared ±0.50 MW reconciliation gates.

## 5. Primary 1,000-trial synthetic reliability results
| Case | LOLE-days/year | EUE MWh/year |
|---|---:|---:|
| Firm only | 14.223 | 674.011 |
| +300 MW solar | 8.585 | 401.284 |
| +300 MW wind | 1.650 | 71.245 |
| +300 MW solar + 300 MW wind | 1.004 | 42.181 |

Relative to the firm-only synthetic case:
- Solar reduced EUE by about 40.5%.
- Wind reduced EUE by about 89.4%.
- Combined solar + wind reduced EUE by about 93.7%.

These percentages are outcomes of this synthetic profile/fleet design only.

## 6. Simplified ELCC
Primary 1,000-trial EUE-matched results:
- 300 MW solar: 24.316 MW ELCC.
- 300 MW wind: 99.902 MW ELCC.

Three-seed 500-trial stability:
- Solar ELCC mean: 23.730 MW; range 23.145–24.316 MW; CV 2.47%.
- Wind ELCC mean: 100.098 MW; range 99.902–100.488 MW; CV 0.34%.

## 7. Multi-seed reliability stability
Across five independent outage seeds with 500 trials each:
- LOLE mean: 14.1356 days/year.
- LOLE standard deviation across seeds: 0.1387 days/year.
- LOLE CV: 0.98%.
- EUE mean: 661.975 MWh/year.
- EUE standard deviation across seeds: 6.092 MWh/year.
- EUE CV: 0.92%.

This is sufficiently stable for a portfolio methods demonstration while remaining far below the rigor expected for production reliability accreditation.

## 8. Synthetic weather/load sensitivity
Three independently seeded synthetic 8,760-hour profile realizations were run using paired outage random numbers within each scenario.

Firm-only EUE ranged from 656.45 to 661.23 MWh/year. Across all three synthetic years:
- +300 MW solar reduced EUE to roughly 391–404 MWh/year.
- +300 MW wind reduced EUE to roughly 62.8–68.0 MWh/year.
- combined solar + wind reduced EUE to roughly 38.0–40.7 MWh/year.
- every added-resource case was non-worsening versus the paired firm-only case.

## 9. Validation
Final durable validation record:
- pytest: 8/8 tests passed.
- Analytical fleet-moment assertions: passed.
- 500,000-state sampled-vs-analytical reconciliation: passed.
- Generated comparison CSV: passed.
- Recruiter-facing SVG parse check: passed.
- Three-profile resource non-worsening EUE check: passed.

Software:
- Python 3.13.5.
- NumPy 2.4.1.
- pytest 8.4.2.

## 10. Key artifacts
- `artifacts/synthetic_ra_summary.json`
- `artifacts/stability_validation.json`
- `artifacts/profile_sensitivity.json`
- `artifacts/profile_sensitivity.csv`
- `artifacts/validated_case_comparison.csv`
- `artifacts/final_validation.json`
- `figures/ra_reliability_summary.svg`
- `src/reliability.py`
- `src/run_study.py`
- `src/run_stability_validation.py`
- `src/run_profile_sensitivity.py`
- `tests/test_reliability.py`

## 11. Recommendation
The project is suitable as portfolio evidence for probabilistic resource-adequacy modeling, Monte Carlo validation, LOLE/EUE analysis, scenario sensitivity and simplified ELCC methodology. Any real planning application should replace all synthetic inputs, model chronological/correlated outage behavior, represent storage and transmission where relevant, and use the exact accreditation/risk metric required by the governing utility or ISO/RTO.
