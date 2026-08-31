---
title: "Electricity-Market Forecasting + Dispatch/Bid Optimization"
type: source-specification
track: Energy Systems, Grid & Quantitative Energy
status: planned
created: 2026-08-26
updated: 2026-08-26
tags: [research, reproducibility]
---
# Source Specification


The block below is the project-specific scope of record.

## [ ] Electricity-Market Forecasting + Dispatch/Bid Optimization
**Technical scope:** direct ISO/RTO data, production-style electricity-market optimization, solver workflow, forecasting/backtesting.
**Existing foundation:** Python, SQL, optimization, **Pyomo coursework/projects**, **pymoo / multi-objective optimization coursework**, regression, Monte Carlo, market-data APIs.
**Build:** public PJM/ERCOT/CAISO/NYISO price/load data → data QA/features → short-horizon forecast → battery/flexible-load scheduling or bidding model → historical backtest.
**Preferred tools:** Python, pandas, scikit-learn/statsmodels, Pyomo, an open solver such as HiGHS after real use, SQL.
**Evidence:** objective/constraints, solver status, forecast metric, benchmark, economic result, sensitivity to forecast error, reproducible README/notebook.
**Planned technical capabilities:** electricity markets, day-ahead/real-time, dispatch optimization, solver-based optimization, time-series forecasting, backtesting, ISO/RTO market data.
