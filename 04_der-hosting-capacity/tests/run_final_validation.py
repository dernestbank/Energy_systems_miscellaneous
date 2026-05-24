from pathlib import Path
import json,subprocess,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
report={}
r=subprocess.run([sys.executable,str(ROOT/"tests"/"test_hosting_capacity.py")],cwd=str(ROOT),text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
report["unittest_exit_code"]=r.returncode; report["unittest_output"]=r.stdout.strip()
d=json.loads((ROOT/"artifacts"/"hosting_study.json").read_text(encoding="utf-8"))
report["unity_hosting_kw"]=d["cases"]["unity_pf"]["hosting_capacity_kw"]
report["reactive_hosting_kw"]=d["cases"]["absorbing_vars_pf_minus_0_95"]["hosting_capacity_kw"]
report["unity_first_fail_kw"]=d["cases"]["unity_pf"]["first_failing_case"]["pv_kw"]
report["reactive_first_fail_kw"]=d["cases"]["absorbing_vars_pf_minus_0_95"]["first_failing_case"]["pv_kw"]
report["thresholds_pass"]=(report["unity_hosting_kw"]==1500 and report["unity_first_fail_kw"]==1550 and report["reactive_hosting_kw"]==3100 and report["reactive_first_fail_kw"]==3150)
try:
 ET.parse(ROOT/"figures"/"hosting_capacity_summary.svg"); report["svg_parse_pass"]=True
except Exception as e:
 report["svg_parse_pass"]=False; report["svg_error"]=str(e)
report["success"]=(r.returncode==0 and report["thresholds_pass"] and report["svg_parse_pass"])
(ROOT/"artifacts"/"final_validation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
(ROOT/"artifacts"/"final_validation.txt").write_text(f"UNITTEST_EXIT_CODE={r.returncode}\n{r.stdout}\nTHRESHOLDS_PASS={report['thresholds_pass']}\nSVG_PARSE_PASS={report['svg_parse_pass']}\nFINAL_VALIDATION_SUCCESS={report['success']}\n",encoding="utf-8")
print(json.dumps(report,indent=2))
raise SystemExit(0 if report["success"] else 1)
