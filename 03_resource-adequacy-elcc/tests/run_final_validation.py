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
    [sys.executable,"-m","pytest",str(ROOT/"tests"/"test_reliability.py"),"-q"],
    cwd=str(ROOT),
    text=True,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
)
report["pytest_exit_code"]=completed.returncode
report["pytest_output"]=completed.stdout.strip()

sys.path.insert(0,str(ROOT/"src"))
from reliability import analytical_capacity_moments
fleet={"unit_capacities_mw":[100]*10+[150]*3,"forced_outage_rates":[.025]*13}
mom=analytical_capacity_moments(**fleet)
report["analytical_capacity_moments"]=mom
report["analytical_asserts_pass"]=(
    abs(mom["mean_available_mw"]-1413.75)<1e-12
    and abs(mom["std_available_mw"]-63.89688959566029)<1e-10
)

stability=json.loads((ART/"stability_validation.json").read_text(encoding="utf-8"))
cap=stability["capacity_moment_reconciliation"]
report["sampled_capacity_gate_pass"]=bool(cap["mean_gate_pass"] and cap["std_gate_pass"])

with (ART/"validated_case_comparison.csv").open(newline="",encoding="utf-8") as f:
    rows=list(csv.DictReader(f))
report["comparison_rows"]=len(rows)
report["comparison_artifact_pass"]=len(rows)==4

profile=json.loads((ART/"profile_sensitivity.json").read_text(encoding="utf-8"))
report["profile_sensitivity_pass"]=bool(profile.get("validation_all_resource_cases_nonworsening_eue")) and len(profile.get("scenarios",{}))==3

try:
    ET.parse(ROOT/"figures"/"ra_reliability_summary.svg")
    report["svg_parse_pass"]=True
except Exception as exc:
    report["svg_parse_pass"]=False
    report["svg_error"]=f"{type(exc).__name__}: {exc}"

report["success"]=all([
    completed.returncode==0,
    report["analytical_asserts_pass"],
    report["sampled_capacity_gate_pass"],
    report["comparison_artifact_pass"],
    report["profile_sensitivity_pass"],
    report["svg_parse_pass"],
])
(ART/"final_validation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
text=[
    f"PYTEST_EXIT_CODE={report['pytest_exit_code']}",
    report["pytest_output"],
    f"ANALYTICAL_ASSERTS_PASS={report['analytical_asserts_pass']}",
    f"SAMPLED_CAPACITY_GATE_PASS={report['sampled_capacity_gate_pass']}",
    f"COMPARISON_ARTIFACT_PASS={report['comparison_artifact_pass']}",
    f"PROFILE_SENSITIVITY_PASS={report['profile_sensitivity_pass']}",
    f"SVG_PARSE_PASS={report['svg_parse_pass']}",
    f"FINAL_VALIDATION_SUCCESS={report['success']}",
]
(ART/"final_validation.txt").write_text("\n".join(text)+"\n",encoding="utf-8")
print("\n".join(text))
raise SystemExit(0 if report["success"] else 1)
