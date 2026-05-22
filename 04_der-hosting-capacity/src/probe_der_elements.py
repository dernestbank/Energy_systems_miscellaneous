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

# PV probes
pv=[]
for pf in [1.0,0.95,-0.95]:
    fresh()
    dss.Text.Command(f"New PVSystem.PVTEST phases=3 bus1=675 kV=4.16 kVA=500 Pmpp=500 pf={pf}")
    dss.Solution.Solve()
    dss.Circuit.SetActiveElement("PVSystem.PVTEST")
    powers=list(map(float,dss.CktElement.Powers()))
    pv.append({
        "pf":pf,
        "converged":bool(dss.Solution.Converged()),
        "bus675":bus_info("675"),
        "source_kw_kvar":source_kw(),
        "pv_terminal_powers":powers,
    })
out["pv_probes"]=pv

# EV proxy
fresh()
dss.Text.Command("New Load.EVTEST phases=3 bus1=680 conn=wye kV=4.16 kW=500 kvar=0 model=1")
dss.Solution.Solve()
out["ev_probe"]={
    "converged":bool(dss.Solution.Converged()),
    "bus680":bus_info("680"),
    "source_kw_kvar":source_kw(),
}

# Storage sign/state probes
storage=[]
for state,kw in [("charging",500),("discharging",500)]:
    fresh()
    dss.Text.Command(
        f"New Storage.BESSTEST phases=3 bus1=675 kV=4.16 kWRated=500 kWhRated=1000 "
        f"%stored=50 state={state} kW={kw}"
    )
    dss.Solution.Solve()
    dss.Circuit.SetActiveElement("Storage.BESSTEST")
    storage.append({
        "state":state,
        "converged":bool(dss.Solution.Converged()),
        "bus675":bus_info("675"),
        "source_kw_kvar":source_kw(),
        "storage_terminal_powers":list(map(float,dss.CktElement.Powers())),
    })
out["storage_probes"]=storage

path=ROOT/"artifacts"/"der_element_probe.json"
path.write_text(json.dumps(out,indent=2),encoding="utf-8")
print(json.dumps(out,indent=2))
