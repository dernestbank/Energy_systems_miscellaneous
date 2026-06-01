from pathlib import Path
import csv
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from macc import (
    Facility, baseline, evaluate_measures, ranked_macc, grid_sensitivity,
    optimize_max_abatement, optimize_min_cost_for_target, to_dicts
)

f=Facility()
b=baseline(f)
results=evaluate_measures(f)
ranked=ranked_macc(f)
target=0.40*b["total_emissions_tco2e_y"]

payload={
    "input_label":"SYNTHETIC REPRESENTATIVE INDUSTRIAL FACILITY",
    "baseline":b,
    "facility_assumptions":f.__dict__,
    "measures":to_dicts(results),
    "ranked_macc_keys":[r.key for r in ranked],
    "capital_constrained_3m":optimize_max_abatement(results,capex_limit_usd=3_000_000),
    "annual_cost_constrained_300k":optimize_max_abatement(results,annual_net_cost_limit_usd_y=300_000),
    "minimum_cost_40pct_target":optimize_min_cost_for_target(results,target),
    "target_40pct_tco2e_y":target,
    "grid_sensitivity":grid_sensitivity(),
}
(ROOT/"artifacts"/"synthetic_macc_summary.json").write_text(json.dumps(payload,indent=2),encoding="utf-8")

with (ROOT/"artifacts"/"macc_measures.csv").open("w",newline="",encoding="utf-8") as fcsv:
    rows=to_dicts(ranked)
    w=csv.DictWriter(fcsv,fieldnames=rows[0].keys())
    w.writeheader(); w.writerows(rows)

with (ROOT/"artifacts"/"grid_sensitivity.csv").open("w",newline="",encoding="utf-8") as fcsv:
    rows=payload["grid_sensitivity"]
    w=csv.DictWriter(fcsv,fieldnames=rows[0].keys())
    w.writeheader(); w.writerows(rows)

print(json.dumps(payload,indent=2))
