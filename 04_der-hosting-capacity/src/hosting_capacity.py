"""OpenDSS IEEE-13-node DER hosting-capacity screening model.

Reference feeder is public DSS-Extensions electricdss-tst. DER placements and sizes are
synthetic portfolio scenarios. Results are screening outputs, not utility planning limits.
"""
from __future__ import annotations
from pathlib import Path
from opendssdirect import dss

ROOT=Path(__file__).resolve().parents[1]
MASTER=ROOT/"data"/"raw"/"electricdss-tst"/"Version8"/"Distrib"/"IEEETestCases"/"13Bus"/"IEEE13Nodeckt.dss"
EXCLUDED_VOLTAGE_BUSES={"sourcebus","650","rg60"}
V_MIN=0.95
V_MAX=1.05
THERMAL_WORSENING_PP=1.0


def fresh_solve(extra_commands=()):
    dss.Text.Command("Clear")
    dss.Text.Command(f'Redirect "{MASTER}"')
    for cmd in extra_commands:
        dss.Text.Command(cmd)
    dss.Solution.Solve()
    if not dss.Solution.Converged():
        raise RuntimeError("OpenDSS power flow did not converge")


def voltage_rows():
    rows=[]
    for bus in dss.Circuit.AllBusNames():
        dss.Circuit.SetActiveBus(bus)
        vals=dss.Bus.puVmagAngle()
        mags=[float(vals[i]) for i in range(0,len(vals),2) if float(vals[i])>1e-6]
        if mags:
            rows.append({"bus":bus.lower(),"min_pu":min(mags),"max_pu":max(mags)})
    return rows


def thermal_rows():
    rows=[]
    i=dss.Lines.First()
    while i:
        name=dss.Lines.Name()
        dss.Circuit.SetActiveElement(f"Line.{name}")
        mags=[float(x) for x in dss.CktElement.CurrentsMagAng()[::2]]
        rating=float(dss.Lines.NormAmps())
        loading=100*max(mags)/rating if rating>0 and mags else 0.0
        rows.append({"element":f"Line.{name}","loading_pct":loading,"rating_basis":"NormAmps"})
        i=dss.Lines.Next()
    i=dss.Transformers.First()
    while i:
        name=dss.Transformers.Name()
        dss.Circuit.SetActiveElement(f"Transformer.{name}")
        powers=dss.CktElement.Powers(); ncond=dss.CktElement.NumConductors()
        p=sum(float(powers[j]) for j in range(0,min(len(powers),2*ncond),2))
        q=sum(float(powers[j]) for j in range(1,min(len(powers),2*ncond),2))
        kva=(p*p+q*q)**0.5; rating=float(dss.Transformers.kVA())
        rows.append({"element":f"Transformer.{name}","loading_pct":100*kva/rating if rating>0 else 0.0,"rating_basis":"kVA"})
        i=dss.Transformers.Next()
    return rows


def evaluate(extra_commands=(), baseline_thermal=None):
    fresh_solve(extra_commands)
    volts=voltage_rows(); therm=thermal_rows()
    downstream=[r for r in volts if r["bus"] not in EXCLUDED_VOLTAGE_BUSES]
    vmin=min(r["min_pu"] for r in downstream); vmax=max(r["max_pu"] for r in downstream)
    vmin_bus=min(downstream,key=lambda r:r["min_pu"])["bus"]
    vmax_bus=max(downstream,key=lambda r:r["max_pu"])["bus"]
    voltage_pass=(vmin>=V_MIN and vmax<=V_MAX)
    thermal_pass=True; limiting=None; worst_delta=-1e9
    if baseline_thermal is not None:
        base={r["element"]:r["loading_pct"] for r in baseline_thermal}
        for r in therm:
            b=base[r["element"]]; s=r["loading_pct"]
            allowed=(100.0 if b<=100.0 else b+THERMAL_WORSENING_PP)
            delta=s-allowed
            if delta>worst_delta:
                worst_delta=delta; limiting={**r,"baseline_loading_pct":b,"allowed_loading_pct":allowed}
            if s>allowed+1e-9: thermal_pass=False
    total=dss.Circuit.TotalPower()
    return {"converged":True,"voltage_pass":voltage_pass,"thermal_pass":thermal_pass,
            "overall_pass":voltage_pass and thermal_pass,"downstream_min_pu":vmin,"downstream_max_pu":vmax,
            "min_voltage_bus":vmin_bus,"max_voltage_bus":vmax_bus,
            "total_power_kw_kvar":[float(total[0]),float(total[1])],"thermal":therm,"limiting_thermal":limiting}


def pv_command(pv_kw, pf=1.0, bus="675"):
    kva=max(float(pv_kw)/max(abs(pf),1e-6)*1.02,1.0)
    return f"New PVSystem.PORTFOLIOPV phases=3 bus1={bus} kV=4.16 kVA={kva:.6f} Pmpp={float(pv_kw):.6f} pf={float(pf):.6f}"


def storage_command(kw, charging=True, bus="675"):
    # OpenDSS snapshot Storage uses signed kW; negative kW charges, positive discharges.
    signed=-abs(float(kw)) if charging else abs(float(kw))
    return f"New Storage.PORTFOLIOBESS phases=3 bus1={bus} kV=4.16 kVA={abs(float(kw))*1.05:.6f} kWRated={abs(float(kw)):.6f} kWhRated={max(abs(float(kw))*2,1):.6f} %stored=50 state=idling kW={signed:.6f}"


def ev_command(kw, bus="680"):
    return f"New Load.PORTFOLIOEV phases=3 bus1={bus} conn=wye kV=4.16 kW={float(kw):.6f} kvar=0 model=1"


def hosting_sweep(step_kw=50, max_kw=3000, pf=1.0, storage_charge_kw=0.0, ev_kw=0.0):
    baseline=evaluate(); base_thermal=baseline["thermal"]
    rows=[]
    for pv_kw in range(0,int(max_kw)+1,int(step_kw)):
        cmds=[]
        if pv_kw>0: cmds.append(pv_command(pv_kw,pf))
        if storage_charge_kw>0: cmds.append(storage_command(storage_charge_kw,True))
        if ev_kw>0: cmds.append(ev_command(ev_kw))
        r=evaluate(cmds,base_thermal)
        rows.append({"pv_kw":pv_kw,"pf":pf,"storage_charge_kw":storage_charge_kw,"ev_kw":ev_kw,
                     "overall_pass":r["overall_pass"],"voltage_pass":r["voltage_pass"],"thermal_pass":r["thermal_pass"],
                     "downstream_min_pu":r["downstream_min_pu"],"downstream_max_pu":r["downstream_max_pu"],
                     "max_voltage_bus":r["max_voltage_bus"],"limiting_thermal":r["limiting_thermal"]})
        if not r["overall_pass"]:
            break
    passing=[r for r in rows if r["overall_pass"]]
    return {"baseline":baseline,"rows":rows,"hosting_capacity_kw":max(r["pv_kw"] for r in passing) if passing else None,
            "first_failing_case":next((r for r in rows if not r["overall_pass"]),None),"step_kw":step_kw}
