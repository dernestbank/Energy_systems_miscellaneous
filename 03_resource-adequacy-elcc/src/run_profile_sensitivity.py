from pathlib import Path
import csv
import json
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from reliability import synthetic_profiles,simulate_fleet

fleet={"unit_capacities_mw":[100]*10+[150]*3,"forced_outage_rates":[.025]*13}
profile_seeds=[42,84,126]
trials=300
outage_seed=101
rows=[]
details={}

for i,pseed in enumerate(profile_seeds,1):
    label=f"Synthetic Year {i}"
    load,solar,wind=synthetic_profiles(8760,pseed)
    cases={
        "firm_only":{},
        "plus_300mw_solar":{"solar_cf":solar,"solar_mw":300},
        "plus_300mw_wind":{"wind_cf":wind,"wind_mw":300},
        "plus_300mw_solar_300mw_wind":{"solar_cf":solar,"solar_mw":300,"wind_cf":wind,"wind_mw":300},
    }
    details[label]={
        "profile_seed":pseed,
        "mean_load_mw":float(np.mean(load)),
        "peak_load_mw":float(np.max(load)),
        "mean_solar_cf":float(np.mean(solar)),
        "mean_wind_cf":float(np.mean(wind)),
        "trials":trials,
        "outage_seed":outage_seed,
        "cases":{},
    }
    for name,kw in cases.items():
        r=simulate_fleet(load,trials=trials,seed=outage_seed,**fleet,**kw)
        details[label]["cases"][name]=r
        rows.append({
            "synthetic_year":label,
            "profile_seed":pseed,
            "case":name,
            "mean_load_mw":float(np.mean(load)),
            "peak_load_mw":float(np.max(load)),
            "mean_solar_cf":float(np.mean(solar)),
            "mean_wind_cf":float(np.mean(wind)),
            "lole_days_per_year":r["lole_days_per_year"],
            "eue_mwh_per_year":r["eue_mwh_per_year"],
        })

# Validation: added resources must not worsen EUE under paired outage random numbers.
checks=[]
for label,d in details.items():
    b=d["cases"]["firm_only"]["eue_mwh_per_year"]
    checks.append(d["cases"]["plus_300mw_solar"]["eue_mwh_per_year"]<=b)
    checks.append(d["cases"]["plus_300mw_wind"]["eue_mwh_per_year"]<=b)
    checks.append(d["cases"]["plus_300mw_solar_300mw_wind"]["eue_mwh_per_year"]<=b)

payload={
    "input_label":"SYNTHETIC WEATHER/LOAD SENSITIVITY",
    "description":"Three deterministic synthetic 8760-hour profile realizations; same outage random-number seed used within each scenario for paired resource comparison.",
    "validation_all_resource_cases_nonworsening_eue":all(checks),
    "scenarios":details,
}
(ROOT/"artifacts"/"profile_sensitivity.json").write_text(json.dumps(payload,indent=2),encoding="utf-8")
with (ROOT/"artifacts"/"profile_sensitivity.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

print(json.dumps(payload,indent=2))
if not all(checks):
    raise SystemExit(2)
