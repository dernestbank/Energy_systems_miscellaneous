from pathlib import Path
import json
import sys

from opendssdirect import dss

ROOT=Path(__file__).resolve().parents[1]
MASTER=ROOT/"data"/"raw"/"electricdss-tst"/"Version8"/"Distrib"/"IEEETestCases"/"13Bus"/"IEEE13Nodeckt.dss"

def compile_case():
    dss.Text.Command("Clear")
    dss.Text.Command(f'Redirect "{MASTER}"')
    dss.Solution.Solve()
    return bool(dss.Solution.Converged())

def bus_voltage_summary():
    rows=[]
    for bus in dss.Circuit.AllBusNames():
        dss.Circuit.SetActiveBus(bus)
        vals=dss.Bus.puVmagAngle()
        mags=[float(vals[i]) for i in range(0,len(vals),2) if float(vals[i])>1e-6]
        if mags:
            rows.append({"bus":bus,"min_pu":min(mags),"max_pu":max(mags)})
    return rows

def line_loading_summary():
    rows=[]
    i=dss.Lines.First()
    while i:
        name=dss.Lines.Name()
        dss.Circuit.SetActiveElement(f"Line.{name}")
        vals=dss.CktElement.CurrentsMagAng()
        mags=[float(vals[j]) for j in range(0,len(vals),2)]
        norm=float(dss.Lines.NormAmps())
        max_a=max(mags) if mags else 0.0
        rows.append({
            "line":name,
            "norm_amps":norm,
            "max_current_a":max_a,
            "loading_pct":(100*max_a/norm) if norm>0 else None,
        })
        i=dss.Lines.Next()
    return rows

ok=compile_case()
volt=bus_voltage_summary()
lines=line_loading_summary()
losses=dss.Circuit.Losses()
power=dss.Circuit.TotalPower()
payload={
    "success":ok,
    "engine_version":str(dss.Version()),
    "master_file":str(MASTER),
    "bus_count":len(dss.Circuit.AllBusNames()),
    "element_count":len(dss.Circuit.AllElementNames()),
    "min_bus_voltage_pu":min(r["min_pu"] for r in volt),
    "max_bus_voltage_pu":max(r["max_pu"] for r in volt),
    "min_voltage_bus":min(volt,key=lambda r:r["min_pu"]),
    "max_voltage_bus":max(volt,key=lambda r:r["max_pu"]),
    "max_line_loading":max((r for r in lines if r["loading_pct"] is not None),key=lambda r:r["loading_pct"]),
    "total_power_kw_kvar":[float(power[0]),float(power[1])],
    "losses_w_var":[float(losses[0]),float(losses[1])],
    "bus_voltages":volt,
    "line_loadings":lines,
}
out=ROOT/"artifacts"/"baseline_probe.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(payload,indent=2),encoding="utf-8")
print(json.dumps(payload,indent=2))
raise SystemExit(0 if ok else 1)
