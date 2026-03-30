import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from public_data_study import (
    BatteryCase,prepare_public_subset,annual_study,forecast_bias_study,
    breakeven_capex_eur,DERIVED
)

ART=ROOT/"artifacts"; ART.mkdir(exist_ok=True)
FIG=ROOT/"figures"; FIG.mkdir(exist_ok=True)

df,qa=prepare_public_subset()
case=BatteryCase()
daily,s=annual_study(df)
daily.to_csv(ART/"public_2019_daily_results.csv",index=False)
forecast=forecast_bias_study(df)
forecast.to_csv(ART/"forecast_bias_sensitivity.csv",index=False)

# Small sizing/degradation experiment on representative seasonal weeks to avoid pretending full investment optimization.
sample_dates=[]
for m in (1,4,7,10):
    ds=pd.to_datetime(df["date"].unique())
    choices=ds[ds.month==m]
    sample_dates += [str(choices[len(choices)//2].date())]
sub=df[df["date"].isin(sample_dates)].copy()
# annual_study intentionally enforces the 362-day evidence sample; use a dedicated loop here
# for the four representative seasonal days.
rows=[]
from public_data_study import _daily_inputs,solar_only_day,optimize_day
for power,energy in ((1,2),(2,4),(2,8),(3,6)):
    for deg in (0,5,15):
        c=BatteryCase(power_mw=power,energy_mwh=energy,initial_soc_mwh=energy/2,
                      degradation_eur_per_mwh_throughput=deg,import_limit_mw=power)
        sol=co=curt0=curt1=cycles=0
        for _,p,pv in _daily_inputs(sub,c):
            a=solar_only_day(p,pv,c.export_limit_mw); b=optimize_day(p,pv,c,False)
            sol+=a["net_revenue_eur"]; co+=b["net_revenue_eur"]; curt0+=a["curtailment_mwh"]; curt1+=b["curtailment_mwh"]; cycles+=b["equivalent_full_cycles"]
        rows.append({"power_mw":power,"energy_mwh":energy,"duration_h":energy/power,
                     "degradation_eur_per_mwh":deg,"sample_days":len(sample_dates),
                     "solar_only_eur":sol,"colocated_eur":co,"uplift_eur":co-sol,
                     "curtailment_reduction_mwh":curt0-curt1,"cycles":cycles})
pd.DataFrame(rows).to_csv(ART/"storage_sensitivity_representative_days.csv",index=False)

breakeven=breakeven_capex_eur(s["colocated_uplift_eur"],15,.07,.025)
summary={**s,
 "data_rows":int(len(df)),
 "complete_days":362,
 "excluded_dates":["2019-03-31","2019-12-30","2019-12-31"],
 "raw_sha256":"6A7F2BC571314CBF9C321CC03437691CD4BE95C3A6F075E60FF99E8035C704C8",
 "battery_case":{"power_mw":2.0,"energy_mwh":4.0,"duration_h":2.0,"eta_charge":.95,"eta_discharge":.95,
                 "degradation_eur_per_mwh":5.0,"export_limit_mw":3.0,"pv_nameplate_mw":4.5},
 "breakeven_capex_eur_15y_7pct_2p5pct_fom":breakeven,
 "breakeven_capex_eur_per_kwh":breakeven/(case.energy_mwh*1000),
}
(ART/"public_2019_summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")

# research-readable SVG
vals=[s["solar_only_net_eur"],s["colocated_net_eur"],s["merchant_net_eur"]]
labels=["Solar only","Co-located BESS","Merchant grid-charge enabled"]
maxv=max(vals)
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="680" viewBox="0 0 1100 680">',
'<rect width="1100" height="680" fill="white"/>',
'<text x="40" y="44" font-family="Arial" font-size="26" font-weight="bold">2019 DE-LU solar + BESS dispatch study (362 complete days)</text>',
'<text x="40" y="77" font-family="Arial" font-size="14">OPSD/ENTSO-E day-ahead prices + German solar profile; 4.5 MW PV, 3 MW export, 2 MW / 4 MWh BESS</text>']
for i,(lab,val) in enumerate(zip(labels,vals)):
    y=125+i*90; w=680*val/maxv
    svg.append(f'<text x="40" y="{y+23}" font-family="Arial" font-size="15">{lab}</text>')
    svg.append(f'<rect x="285" y="{y}" width="{w:.1f}" height="34" fill="#4b7bec"/>')
    svg.append(f'<text x="{300+w:.1f}" y="{y+24}" font-family="Arial" font-size="14">EUR {val:,.0f}</text>')
svg += [
f'<text x="40" y="440" font-family="Arial" font-size="15">Co-located uplift: EUR {s["colocated_uplift_eur"]:,.0f} over 362 days</text>',
f'<text x="40" y="470" font-family="Arial" font-size="15">Curtailment reduction: {s["curtailment_reduction_mwh"]:.1f} MWh ({s["curtailment_reduction_pct"]:.1f}%)</text>',
f'<text x="40" y="500" font-family="Arial" font-size="15">Co-located equivalent full cycles: {s["colocated_equivalent_full_cycles"]:.1f}</text>',
f'<text x="40" y="530" font-family="Arial" font-size="15">15-y breakeven installed CAPEX under explicit 7%/2.5% assumptions: EUR {summary["breakeven_capex_eur_per_kwh"]:.0f}/kWh</text>',
'<text x="40" y="590" font-family="Arial" font-size="12">Research screening only: historical European energy-market revenues; no ancillary-service capacity, imbalance, tax, network charge, PPA or subsidy revenue.</text>',
'<text x="40" y="615" font-family="Arial" font-size="12">Three source-data days were excluded rather than imputed. Grid-charge case expands the feasible set and is reported separately from co-located solar-only charging.</text>',
'</svg>']
(FIG/"public_2019_research_summary.svg").write_text("\n".join(svg),encoding="utf-8")
print(json.dumps(summary,indent=2))
