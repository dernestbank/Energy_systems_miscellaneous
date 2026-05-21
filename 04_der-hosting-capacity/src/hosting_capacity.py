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
