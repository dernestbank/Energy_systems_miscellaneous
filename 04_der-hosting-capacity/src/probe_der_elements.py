from pathlib import Path
import json
from opendssdirect import dss

ROOT=Path(__file__).resolve().parents[1]
MASTER=ROOT/"data"/"raw"/"electricdss-tst"/"Version8"/"Distrib"/"IEEETestCases"/"13Bus"/"IEEE13Nodeckt.dss"

def fresh():
    dss.Text.Command("Clear")
    dss.Text.Command(f'Redirect "{MASTER}"')
    dss.Solution.Solve()
    if not dss.Solution.Converged():
        raise RuntimeError("baseline did not converge")

def bus_info(bus):
    dss.Circuit.SetActiveBus(bus)
    return {
        "bus":bus,
        "kvbase":float(dss.Bus.kVBase()),
        "pu":list(map(float,dss.Bus.puVmagAngle())),
    }

def source_kw():
    p=dss.Circuit.TotalPower()
    return [float(p[0]),float(p[1])]

out={"buses":{}}
fresh()
for b in ["671","675","680"]:
    out["buses"][b]=bus_info(b)
out["baseline_total_power_kw_kvar"]=source_kw()

