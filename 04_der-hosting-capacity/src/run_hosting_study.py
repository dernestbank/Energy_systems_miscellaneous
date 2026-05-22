from pathlib import Path
import csv,json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from hosting_capacity import hosting_sweep,evaluate,pv_command,storage_command,ev_command

cases={
 "unity_pf":hosting_sweep(pf=1.0),
 "absorbing_vars_pf_minus_0_95":hosting_sweep(pf=-0.95,max_kw=6000),
 "bess_charging_500kw":hosting_sweep(pf=1.0,storage_charge_kw=500),
 "ev_load_500kw":hosting_sweep(pf=1.0,ev_kw=500),
}
# Explicit element behavior probes on fresh solves.
probes={
 "pv_500kw":evaluate([pv_command(500)]),
 "bess_charge_500kw":evaluate([storage_command(500,True)]),
 "bess_discharge_500kw":evaluate([storage_command(500,False)]),
 "ev_500kw":evaluate([ev_command(500)]),
}
payload={"input_label":"PUBLIC IEEE 13-NODE FEEDER + SYNTHETIC DER SCENARIOS","cases":cases,"element_probes":probes}
(ROOT/"artifacts"/"hosting_study.json").write_text(json.dumps(payload,indent=2),encoding="utf-8")
with (ROOT/"artifacts"/"hosting_sweep.csv").open("w",newline="",encoding="utf-8") as f:
    fields=["case","pv_kw","pf","storage_charge_kw","ev_kw","overall_pass","voltage_pass","thermal_pass","downstream_min_pu","downstream_max_pu","max_voltage_bus"]
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
    for name,c in cases.items():
        for r in c["rows"]: w.writerow({k:(name if k=="case" else r.get(k)) for k in fields})
print(json.dumps({k:{"hosting_capacity_kw":v["hosting_capacity_kw"],"first_failing_case":v["first_failing_case"]} for k,v in cases.items()},indent=2))
