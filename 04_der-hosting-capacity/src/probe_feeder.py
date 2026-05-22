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
