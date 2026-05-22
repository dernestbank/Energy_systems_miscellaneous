from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/"artifacts"/"hosting_study.json").read_text(encoding="utf-8"))
u=d["cases"]["unity_pf"]; q=d["cases"]["absorbing_vars_pf_minus_0_95"]
uv=u["first_failing_case"]; qf=q["first_failing_case"]
W,H=1200,650
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
