from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/"artifacts"/"hosting_study.json").read_text(encoding="utf-8"))
u=d["cases"]["unity_pf"]; q=d["cases"]["absorbing_vars_pf_minus_0_95"]
uv=u["first_failing_case"]; qf=q["first_failing_case"]
W,H=1200,650
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>text{{font-family:Arial,sans-serif;fill:#111}} .h{{font-size:31px;font-weight:700}} .s{{font-size:17px}} .k{{font-size:20px;font-weight:700}} .b{{fill:#fff;stroke:#111;stroke-width:2}} .bar{{fill:#fff;stroke:#111;stroke-width:3}}</style>
<text x="50" y="55" class="h">DER Hosting Capacity — IEEE 13-Node OpenDSS Screening Case</text>
<text x="50" y="87" class="s">Public reference feeder + synthetic DER placements | 0.95–1.05 pu downstream voltage | no-new/materially-worse thermal gate</text>
<rect x="50" y="125" width="510" height="180" class="b"/><text x="75" y="165" class="k">Unity-PF PV</text><text x="75" y="215" class="h">{u['hosting_capacity_kw']/1000:.2f} MW</text><text x="75" y="250" class="s">50-kW-step hosting estimate at bus 675</text><text x="75" y="280" class="s">First fail: {uv['pv_kw']/1000:.2f} MW, Vmax {uv['downstream_max_pu']:.5f} pu at bus {uv['max_voltage_bus']}</text>
<rect x="640" y="125" width="510" height="180" class="b"/><text x="665" y="165" class="k">PV absorbing vars at PF = -0.95</text><text x="665" y="215" class="h">{q['hosting_capacity_kw']/1000:.2f} MW</text><text x="665" y="250" class="s">+{100*(q['hosting_capacity_kw']/u['hosting_capacity_kw']-1):.0f}% vs unity-PF screening result</text><text x="665" y="280" class="s">First fail: {qf['pv_kw']/1000:.2f} MW; thermal at {qf['limiting_thermal']['element']}</text>
<text x="50" y="355" class="k">Hosting-capacity comparison</text>
<text x="50" y="405" class="s">Unity PF</text><rect x="220" y="380" width="{u['hosting_capacity_kw']/q['hosting_capacity_kw']*760:.1f}" height="40" class="bar"/><text x="{240+u['hosting_capacity_kw']/q['hosting_capacity_kw']*760:.1f}" y="407" class="s">{u['hosting_capacity_kw']/1000:.2f} MW</text>
<text x="50" y="480" class="s">PF -0.95</text><rect x="220" y="455" width="760" height="40" class="bar"/><text x="1000" y="482" class="s">{q['hosting_capacity_kw']/1000:.2f} MW</text>
<text x="50" y="555" class="s">Negative finding retained: 500-kW EV load and 500-kW BESS charging each materially worsen a pre-existing line overload under the frozen gate.</text>
<text x="50" y="590" class="s">Evidence boundary: snapshot screening only; synthetic DER siting/sizes; reference feeder already contains thermal exceedances; not a utility interconnection limit.</text>
</svg>'''
(ROOT/"figures"/"hosting_capacity_summary.svg").write_text(svg,encoding="utf-8")
print("generated figures/hosting_capacity_summary.svg")
