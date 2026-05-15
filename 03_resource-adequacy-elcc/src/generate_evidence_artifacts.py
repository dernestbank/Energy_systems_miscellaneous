from pathlib import Path
import csv
import json

ROOT=Path(__file__).resolve().parents[1]
summary=json.loads((ROOT/"artifacts"/"synthetic_ra_summary.json").read_text(encoding="utf-8-sig"))
stability=json.loads((ROOT/"artifacts"/"stability_validation.json").read_text(encoding="utf-8"))

cases=[
    ("Firm only",summary["firm_only"]),
    ("+300 MW solar",summary["plus_300mw_solar"]),
    ("+300 MW wind",summary["plus_300mw_wind"]),
    ("+300 MW solar + wind",summary["plus_300mw_solar_300mw_wind"]),
]
base_eue=cases[0][1]["eue_mwh_per_year"]
base_lole=cases[0][1]["lole_days_per_year"]

rows=[]
for name,r in cases:
    rows.append({
        "case":name,
        "lole_days_per_year":r["lole_days_per_year"],
        "eue_mwh_per_year":r["eue_mwh_per_year"],
        "lole_reduction_pct":100*(1-r["lole_days_per_year"]/base_lole),
        "eue_reduction_pct":100*(1-r["eue_mwh_per_year"]/base_eue),
    })

with (ROOT/"artifacts"/"validated_case_comparison.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

moment=stability["capacity_moment_reconciliation"]
ms=stability["multi_seed_reliability"]
elcc=stability["multi_seed_elcc"]

# Dependency-free SVG.
W,H=1300,820
max_eue=max(r["eue_mwh_per_year"] for _,r in cases)
bar_x0=110
bar_y0=390
bar_h=42
gap=28
bar_max_w=610
bars=[]
for i,(name,r) in enumerate(cases):
    y=bar_y0+i*(bar_h+gap)
    width=bar_max_w*r["eue_mwh_per_year"]/max_eue
    bars.append(
        f'<text x="110" y="{y-9}" class="lab">{name}</text>'
        f'<rect x="{bar_x0}" y="{y}" width="{width:.1f}" height="{bar_h}" class="bar"/>'
        f'<text x="{bar_x0+width+15:.1f}" y="{y+28}" class="val">{r["eue_mwh_per_year"]:.1f} MWh EUE | {r["lole_days_per_year"]:.3f} LOLE-days</text>'
    )

svg=f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
text {{font-family: Arial, sans-serif; fill:#111}}
.h1 {{font-size:34px;font-weight:700}}
.sub {{font-size:17px}}
.card {{fill:#fff;stroke:#222;stroke-width:2;rx:12}}
.k {{font-size:17px;font-weight:700}}
.big {{font-size:28px;font-weight:700}}
.lab {{font-size:17px;font-weight:700}}
.val {{font-size:15px}}
.bar {{fill:#fff;stroke:#111;stroke-width:2}}
.note {{font-size:14px}}
</style>
<text x="55" y="55" class="h1">Resource Adequacy + ELCC Monte Carlo — Synthetic Validation Case</text>
<text x="55" y="87" class="sub">13-unit independent-outage fleet | 8,760-hour synthetic load/solar/wind | LOLE-days, EUE and simplified EUE-matched ELCC</text>

<rect x="55" y="125" width="365" height="190" class="card"/>
<text x="80" y="160" class="k">Outage-model reconciliation</text>
<text x="80" y="205" class="big">{moment["mean_available_mw"]:.2f} MW</text>
<text x="80" y="230" class="sub">sampled mean vs {moment["analytical_mean_available_mw"]:.2f} MW analytical</text>
<text x="80" y="270" class="big">{moment["std_available_mw"]:.2f} MW</text>
<text x="80" y="295" class="sub">sampled std vs {moment["analytical_std_available_mw"]:.2f} MW analytical</text>

<rect x="455" y="125" width="365" height="190" class="card"/>
<text x="480" y="160" class="k">Multi-seed reliability stability</text>
<text x="480" y="205" class="big">{ms["lole_days_per_year"]["mean"]:.3f} d/y</text>
<text x="480" y="230" class="sub">LOLE mean; CV {100*ms["lole_days_per_year"]["cv"]:.2f}% across 5 seeds</text>
<text x="480" y="270" class="big">{ms["eue_mwh_per_year"]["mean"]:.1f} MWh/y</text>
<text x="480" y="295" class="sub">EUE mean; CV {100*ms["eue_mwh_per_year"]["cv"]:.2f}% across 5 seeds</text>

<rect x="855" y="125" width="390" height="190" class="card"/>
<text x="880" y="160" class="k">Simplified EUE-matched ELCC stability</text>
<text x="880" y="205" class="big">{elcc["solar_elcc_mw"]["mean"]:.2f} MW solar</text>
<text x="880" y="230" class="sub">range {elcc["solar_elcc_mw"]["min"]:.2f}–{elcc["solar_elcc_mw"]["max"]:.2f} MW</text>
<text x="880" y="270" class="big">{elcc["wind_elcc_mw"]["mean"]:.2f} MW wind</text>
<text x="880" y="295" class="sub">range {elcc["wind_elcc_mw"]["min"]:.2f}–{elcc["wind_elcc_mw"]["max"]:.2f} MW</text>

<text x="55" y="355" class="k">Primary 1,000-trial incremental-resource comparison — lower EUE is better</text>
{''.join(bars)}

<text x="55" y="715" class="note">Primary case: firm-only {base_lole:.3f} LOLE-days/y, {base_eue:.1f} MWh/y EUE. Combined solar+wind reduces synthetic EUE by {100*(1-cases[3][1]["eue_mwh_per_year"]/base_eue):.1f}%.</text>
<text x="55" y="742" class="note">Evidence boundary: synthetic method-development case only; independent hourly outages; no chronological outage durations, transmission, maintenance, storage, correlated weather/outages, or ISO/RTO accreditation claim.</text>
<text x="55" y="769" class="note">ELCC is simplified EUE-matched capacity value using common random numbers, not a production accreditation result.</text>
</svg>"""
(ROOT/"figures"/"ra_reliability_summary.svg").write_text(svg,encoding="utf-8")
print("generated validated_case_comparison.csv")
print("generated ra_reliability_summary.svg")
