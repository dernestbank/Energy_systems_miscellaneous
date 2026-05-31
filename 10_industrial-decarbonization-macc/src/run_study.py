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
