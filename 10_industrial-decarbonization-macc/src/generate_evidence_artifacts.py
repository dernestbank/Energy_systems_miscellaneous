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
        f'<text x="50" y="{y+23}" class="lab">{m["name"]}</text>'
        f'<rect x="{x:.1f}" y="{y}" width="{width:.1f}" height="34" class="bar"/>'
        f'<text x="{max(x+width+10,zero_x+10):.1f}" y="{y+23}" class="val">{val:.1f} USD/t | {m["abatement_tco2e_y"]:.0f} t/y</text>'
    )

elect=next(m for m in nonabat if m["key"]=="process_electrification")
sens=s["grid_sensitivity"]
at38=next(r for r in sens if r["grid_factor_tco2e_mwh"]==0.38)
at20=next(r for r in sens if r["grid_factor_tco2e_mwh"]==0.20)
target=s["minimum_cost_40pct_target"]

svg=f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
text {{font-family:Arial,sans-serif;fill:#111}}
.h1 {{font-size:34px;font-weight:700}}
.sub {{font-size:17px}}
.lab {{font-size:16px;font-weight:700}}
.val {{font-size:15px}}
.bar {{fill:#fff;stroke:#111;stroke-width:2}}
.axis {{stroke:#111;stroke-width:2}}
.card {{fill:#fff;stroke:#222;stroke-width:2;rx:12}}
.k {{font-size:18px;font-weight:700}}
.big {{font-size:25px;font-weight:700}}
.note {{font-size:14px}}
</style>
<text x="50" y="52" class="h1">Industrial Decarbonization MACC + Pathway Screening</text>
<text x="50" y="84" class="sub">Synthetic representative facility | EPA natural-gas CO2 factor | all technology costs/performance are screening assumptions</text>
<line x1="{zero_x}" y1="145" x2="{zero_x}" y2="695" class="axis"/>
<text x="{zero_x-42}" y="132" class="note">0 USD/t</text>
{''.join(items)}

<rect x="850" y="150" width="440" height="190" class="card"/>
<text x="875" y="185" class="k">40% reduction target roadmap</text>
<text x="875" y="225" class="big">{target["abatement_tco2e_y"]:.0f} tCO2e/y</text>
<text x="875" y="253" class="sub">abatement vs {s["target_40pct_tco2e_y"]:.0f} t target</text>
<text x="875" y="288" class="sub">CAPEX USD {target["capex_usd"]/1e6:.2f}M</text>
<text x="875" y="315" class="sub">Annual net cost USD {target["annual_net_cost_usd_y"]/1000:.0f}k/y</text>

<rect x="850" y="370" width="440" height="210" class="card"/>
<text x="875" y="405" class="k">Context-sensitive electrification</text>
<text x="875" y="445" class="big">{elect["abatement_tco2e_y"]:.0f} tCO2e/y</text>
<text x="875" y="473" class="sub">abatement at synthetic grid factor 0.38 t/MWh</text>
<text x="875" y="510" class="big">{at20["process_electrification_abatement_tco2e_y"]:.1f} tCO2e/y</text>
<text x="875" y="538" class="sub">abatement at grid factor 0.20 t/MWh</text>
<text x="875" y="565" class="note">Screening break-even is approximately 0.212 tCO2e/MWh.</text>

<text x="50" y="745" class="note">MACC = annualized net cost / annual emissions abatement. Negative MACC denotes modeled annual savings exceeding annualized cost.</text>
<text x="50" y="772" class="note">Direct electrification is excluded from the base MACC ranking because it increases emissions under the synthetic 0.38 t/MWh grid assumption.</text>
<text x="50" y="799" class="note">Boundary: independent measure screening; no vendor quotes, incentives, lifecycle fuel emissions, detailed engineering, taxes, depreciation or measure-interaction model.</text>
</svg>"""
(ROOT/"figures"/"macc_pathway_summary.svg").write_text(svg,encoding="utf-8")
print("generated roadmaps.csv")
print("generated macc_pathway_summary.svg")
