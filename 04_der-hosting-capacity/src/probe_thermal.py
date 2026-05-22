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
        "norm_amps":float(dss.Lines.NormAmps()),
        "emerg_amps":float(dss.Lines.EmergAmps()),
        "max_current_a":max(mags) if mags else 0.0,
    })
    i=dss.Lines.Next()

xf=[]
i=dss.Transformers.First()
while i:
    name=dss.Transformers.Name()
    dss.Circuit.SetActiveElement(f"Transformer.{name}")
    powers=dss.CktElement.Powers()
    ncond=dss.CktElement.NumConductors()
    p=sum(float(powers[j]) for j in range(0,min(len(powers),2*ncond),2))
    q=sum(float(powers[j]) for j in range(1,min(len(powers),2*ncond),2))
    kva=(p*p+q*q)**0.5
    xf.append({
        "transformer":name,
        "kva_rating":float(dss.Transformers.kVA()),
        "terminal1_kva":kva,
        "loading_pct":100*kva/float(dss.Transformers.kVA()) if dss.Transformers.kVA()>0 else None,
    })
    i=dss.Transformers.Next()

payload={"lines":lines,"transformers":xf}
(ROOT/"artifacts"/"thermal_probe.json").write_text(json.dumps(payload,indent=2),encoding="utf-8")
print(json.dumps(payload,indent=2))
