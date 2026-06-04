# Technical Memo — Industrial Decarbonization MACC + Pathway Optimizer

## Purpose
Build a transparent screening MACC for a representative **synthetic** industrial facility and compare decarbonization pathways under capital, annual-cost and carbon-reduction constraints.

## Baseline
Synthetic annual facility inputs:
- 20,000 MWh electricity.
- 100,000 MMBtu natural gas.
- 2,000 t landfilled waste.
- USD 70/MWh electricity.
- USD 6/MMBtu natural gas.
- USD 75/t landfill disposal.
- 0.38 tCO2e/MWh synthetic grid factor.
- 0.45 tCO2e/t synthetic waste factor.
- 0.05306 t CO2/MMBtu natural gas from EPA.

Validated baseline:
- Electricity emissions: 7,600 tCO2e/y.
- Natural-gas emissions: 5,306 tCO2/y.
- Waste emissions: 900 tCO2e/y.
- Total emissions: **13,806 tCO2e/y**.
- Total modeled energy+waste cost: **USD 2.150M/y**.

## Measures
Eight independently screened measures were implemented: electricity efficiency, passive heat recovery, direct process electrification, industrial heat pump, renewable electricity procurement, lower-carbon fuel switching, green-hydrogen substitution, and waste reduction/diversion.

All technology CAPEX, O&M, fuel premiums and performance assumptions are synthetic portfolio assumptions.

## Ranked MACC — base synthetic grid
Positive-abatement measures rank as:
1. Electricity efficiency: **-20.7 USD/tCO2e**, 608 t/y.
2. Waste reduction: **9.7 USD/tCO2e**, 360 t/y.
3. Renewable electricity: **26.3 USD/tCO2e**, 3,800 t/y.
4. Passive heat recovery: **75.6 USD/tCO2e**, 636.7 t/y.
5. Lower-carbon fuel switching: **250.8 USD/tCO2e**, 557.1 t/y.
6. Industrial heat pump: **434.5 USD/tCO2e**, 350.4 t/y.
7. Green hydrogen: **828.2 USD/tCO2e**, 795.9 t/y.

Direct process electrification is deliberately excluded from the positive-abatement MACC under the base synthetic 0.38 t/MWh grid because it **increases** modeled emissions by 838.8 tCO2e/y.

## Grid-carbon sensitivity
Direct electrification replaces 20,000 MMBtu/y gas with 5,000 MWh/y electricity.
- At 0.38 tCO2e/MWh: -838.8 tCO2e/y abatement.
- At 0.20 tCO2e/MWh: +61.2 tCO2e/y abatement.
- At 0.05 tCO2e/MWh: +811.2 tCO2e/y abatement.

The implied screening break-even grid intensity is about **0.212 tCO2e/MWh**. This validates that electrification should not be treated as automatically low-carbon without considering electricity supply.

## Optimized roadmaps
### Capital-constrained — CAPEX <= USD 3.0M
Selected: efficiency, heat recovery, renewable electricity, lower-carbon fuel, green hydrogen, waste reduction.
- CAPEX: **USD 2.55M**.
- Abatement: **6,757.75 tCO2e/y**.
- Annual net cost: **USD 937,922/y**.

### Annual-cost-constrained — net cost <= USD 300k/y
Selected: efficiency, heat recovery, renewable electricity, lower-carbon fuel, waste reduction.
- CAPEX: **USD 2.05M**.
- Abatement: **5,961.85 tCO2e/y**.
- Annual net cost: **USD 278,777/y**.

### Minimum-cost pathway for >=40% baseline reduction
Target: 5,522.4 tCO2e/y.
Selected: efficiency, heat recovery, renewable electricity, lower-carbon fuel.
- CAPEX: **USD 1.80M**.
- Abatement: **5,601.85 tCO2e/y**.
- Annual net cost: **USD 275,273/y**.

## Method
Capital is annualized with an 8% discount rate and measure-specific synthetic lifetimes. MACC equals annualized net cost divided by annual emissions abatement. The optimizer exhaustively evaluates all subsets of positive-abatement measures, so the selected pathway is globally auditable within the independent-measure screening model.

## Validation
Final durable validation:
- 10/10 pytest tests passed.
- Baseline emissions and cost reconciliation passed.
- Capital, annual-cost and target roadmap constraints passed.
- Negative-abatement direct electrification case retained.
- Grid-decarbonization sign-change test passed.
- Eight-row MACC CSV passed.
- Three-row roadmap CSV passed.
- Recruiter-facing SVG parsed successfully.

## Limitations
This is not an investment-grade energy audit, vendor quote, lifecycle assessment or detailed engineering design. Measure interactions are treated independently; upstream emissions for alternative fuels/hydrogen are excluded; grid and waste factors are synthetic; incentives, taxes, depreciation, financing structures, implementation sequencing and production impacts are excluded.

## Recommendation
Use the project as evidence of MACC construction, industrial decarbonization screening, constrained pathway optimization and sensitivity analysis. In a real facility study, replace every synthetic facility/technology assumption with audited utility/process data, site-specific emission factors and vendor/engineering estimates before investment decisions.
