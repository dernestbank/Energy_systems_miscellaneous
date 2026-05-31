from pathlib import Path
import csv
import json
import math

ROOT=Path(__file__).resolve().parents[1]
s=json.loads((ROOT/"artifacts"/"synthetic_macc_summary.json").read_text(encoding="utf-8"))
positive=[m for m in s["measures"] if m["abatement_tco2e_y"]>0]
positive=sorted(positive,key=lambda m:m["macc_usd_tco2e"])
nonabat=[m for m in s["measures"] if m["abatement_tco2e_y"]<=0]

roadmaps=[
    {"roadmap":"Capital <= USD 3.0M",**s["capital_constrained_3m"]},
    {"roadmap":"Annual net cost <= USD 300k/y",**s["annual_cost_constrained_300k"]},
    {"roadmap":"Minimum cost for >=40% baseline reduction",**s["minimum_cost_40pct_target"]},
]
with (ROOT/"artifacts"/"roadmaps.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=["roadmap","measures","capex_usd","annual_net_cost_usd_y","abatement_tco2e_y"])
    w.writeheader()
    for r in roadmaps:
        row=dict(r); row["measures"]=";".join(row["measures"]); w.writerow(row)

W,H=1350,900
zero_x=500
scale=0.55
items=[]
for i,m in enumerate(positive):
    y=180+i*75
    val=m["macc_usd_tco2e"]
    x2=zero_x+val*scale
    if val>=0:
        x=min(zero_x,x2); width=max(abs(x2-zero_x),2)
    else:
        x=x2; width=max(abs(x2-zero_x),2)
    items.append(
