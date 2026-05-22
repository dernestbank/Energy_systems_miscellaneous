from pathlib import Path
import json
from opendssdirect import dss

ROOT=Path(__file__).resolve().parents[1]
MASTER=ROOT/"data"/"raw"/"electricdss-tst"/"Version8"/"Distrib"/"IEEETestCases"/"13Bus"/"IEEE13Nodeckt.dss"
dss.Text.Command("Clear")
dss.Text.Command(f'Redirect "{MASTER}"')
dss.Solution.Solve()

lines=[]
i=dss.Lines.First()
while i:
    name=dss.Lines.Name()
    dss.Circuit.SetActiveElement(f"Line.{name}")
    mags=[float(x) for x in dss.CktElement.CurrentsMagAng()[::2]]
    lines.append({
        "line":name,
