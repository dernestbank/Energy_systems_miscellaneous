from pathlib import Path
import csv
import json
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/"artifacts"
report={"success":False}

completed=subprocess.run(
    [sys.executable,"-m","pytest",str(ROOT/"tests"/"test_macc.py"),"-q"],
    cwd=str(ROOT),text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT
)
report["pytest_exit_code"]=completed.returncode
report["pytest_output"]=completed.stdout.strip()

summary=json.loads((ART/"synthetic_macc_summary.json").read_text(encoding="utf-8"))
report["baseline_emissions_pass"]=abs(summary["baseline"]["total_emissions_tco2e_y"]-13806.0)<1e-9
report["baseline_cost_pass"]=abs(summary["baseline"]["total_energy_waste_cost_usd_y"]-2150000.0)<1e-9
report["capital_constraint_pass"]=summary["capital_constrained_3m"]["capex_usd"]<=3_000_000+1e-9
report["annual_cost_constraint_pass"]=summary["annual_cost_constrained_300k"]["annual_net_cost_usd_y"]<=300_000+1e-9
report["target_constraint_pass"]=summary["minimum_cost_40pct_target"]["abatement_tco2e_y"]+1e-9>=summary["target_40pct_tco2e_y"]
report["negative_electrification_preserved"]=next(m for m in summary["measures"] if m["key"]=="process_electrification")["abatement_tco2e_y"]<0
sens=summary["grid_sensitivity"]
report["grid_break_even_direction_pass"]=(
    next(r for r in sens if r["grid_factor_tco2e_mwh"]==0.38)["process_electrification_abatement_tco2e_y"]<0
    and next(r for r in sens if r["grid_factor_tco2e_mwh"]==0.20)["process_electrification_abatement_tco2e_y"]>0
)
with (ART/"macc_measures.csv").open(newline="",encoding="utf-8") as f:
    report["macc_csv_rows"]=len(list(csv.DictReader(f)))
report["macc_csv_pass"]=report["macc_csv_rows"]==8
with (ART/"roadmaps.csv").open(newline="",encoding="utf-8") as f:
    report["roadmap_rows"]=len(list(csv.DictReader(f)))
report["roadmaps_pass"]=report["roadmap_rows"]==3
try:
    ET.parse(ROOT/"figures"/"macc_pathway_summary.svg")
    report["svg_parse_pass"]=True
except Exception as exc:
    report["svg_parse_pass"]=False
    report["svg_error"]=f"{type(exc).__name__}: {exc}"

report["success"]=all([
    completed.returncode==0,
    report["baseline_emissions_pass"],
    report["baseline_cost_pass"],
    report["capital_constraint_pass"],
    report["annual_cost_constraint_pass"],
    report["target_constraint_pass"],
    report["negative_electrification_preserved"],
    report["grid_break_even_direction_pass"],
    report["macc_csv_pass"],
    report["roadmaps_pass"],
    report["svg_parse_pass"],
])
(ART/"validation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
(ART/"validation.txt").write_text(
    "\n".join([
        f"PYTEST_EXIT_CODE={report['pytest_exit_code']}",
        report["pytest_output"],
        f"BASELINE_EMISSIONS_PASS={report['baseline_emissions_pass']}",
        f"BASELINE_COST_PASS={report['baseline_cost_pass']}",
        f"CAPITAL_CONSTRAINT_PASS={report['capital_constraint_pass']}",
        f"ANNUAL_COST_CONSTRAINT_PASS={report['annual_cost_constraint_pass']}",
        f"TARGET_CONSTRAINT_PASS={report['target_constraint_pass']}",
        f"NEGATIVE_ELECTRIFICATION_PRESERVED={report['negative_electrification_preserved']}",
        f"GRID_BREAK_EVEN_DIRECTION_PASS={report['grid_break_even_direction_pass']}",
        f"MACC_CSV_PASS={report['macc_csv_pass']}",
        f"ROADMAPS_PASS={report['roadmaps_pass']}",
        f"SVG_PARSE_PASS={report['svg_parse_pass']}",
        f"FINAL_VALIDATION_SUCCESS={report['success']}",
    ])+"\n",encoding="utf-8"
)
print((ART/"validation.txt").read_text(encoding="utf-8"))
raise SystemExit(0 if report["success"] else 1)
