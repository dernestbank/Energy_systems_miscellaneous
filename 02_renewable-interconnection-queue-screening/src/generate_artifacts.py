import json,sys
from pathlib import Path
import pandas as pd
import plotly.express as px

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from queue_study import (
    load_raw,add_capacity_fields,qa_summary,raw_headline_reconciliation,
    fit_historical_propensity,region_queue_pressure,score_active_clean_projects,
    weight_robustness,state_summary,RAW_SHA256
)
ART=ROOT/"artifacts"; ART.mkdir(exist_ok=True)
FIG=ROOT/"figures"; FIG.mkdir(exist_ok=True)
DER=ROOT/"data"/"derived"; DER.mkdir(parents=True,exist_ok=True)

d=add_capacity_fields(load_raw())
q=qa_summary(d); rec=raw_headline_reconciliation(d)
model,metrics=fit_historical_propensity(d)
scored=score_active_clean_projects(d,model)
rob=weight_robustness(scored,5000,20260829)
states=state_summary(scored)
pressure=region_queue_pressure(d)

cols=["uid","q_id","q_status","q_date","prop_date","ia_date","IA_phase_clean","county","state",
      "fips_code","poi_name","region","project_name","utility","entity","developer","service",
      "project_type","type_clean","reported_capacity_mw","reported_generation_mw",
      "reported_storage_mw","missing_type_capacity_count","phase_score","capacity_score",
      "schedule_score","pressure_ratio","pressure_score","data_quality_score","priority_score","priority_rank"]
scored[cols].to_csv(ART/"active_clean_energy_screening.csv",index=False)
rob.to_csv(ART/"weight_robustness.csv",index=False)
states.to_csv(ART/"active_clean_energy_by_state.csv",index=False)
pressure.to_csv(ART/"region_queue_pressure.csv",index=False)

# Historical outcome descriptive cohorts, keeping censoring visible.
hist=d[d.q_year.between(2000,2020,inclusive="both") & d.q_status.isin(["active","operational","withdrawn","suspended"])].copy()
cohort=hist.groupby(["q_year","q_status"]).agg(projects=("uid","size"),reported_mw=("reported_capacity_mw","sum")).reset_index()
cohort.to_csv(ART/"historical_outcome_cohorts_2000_2020.csv",index=False)

# Phase / region results
phase=scored.groupby(["region","IA_phase_clean"],dropna=False).agg(projects=("uid","size"),reported_mw=("reported_capacity_mw","sum")).reset_index()
phase.to_csv(ART/"active_phase_by_region.csv",index=False)

summary={
    "raw_sha256":RAW_SHA256,
    "qa":q,
    "headline_reconciliation":rec,
    "historical_propensity_model":metrics,
    "active_clean_energy_rows":int(len(scored)),
    "active_clean_energy_reported_gw":float(scored.reported_capacity_mw.sum()/1000),
    "active_clean_energy_missing_capacity_rows":int((scored.reported_capacity_mw<=0).sum()),
    "median_queue_age_years":float(((pd.Timestamp("2025-12-31")-scored.q_date).dt.days/365.25).median()),
    "median_priority_score":float(scored.priority_score.median()),
    "top_decile_count":int((scored.priority_rank<=int(len(scored)*.1+0.999)).sum()),
    "robust_top_decile_frequency_ge_80pct":int((rob.top_decile_frequency>=.8).sum()),
}
(ART/"queue_research_summary.json").write_text(json.dumps(summary,indent=2,default=str),encoding="utf-8")

# Interactive state choropleth. This is geographic queue concentration, not transmission feasibility.
plot_states=states[states.state.astype(str).str.len()==2].copy()
fig=px.choropleth(plot_states,locations="state",locationmode="USA-states",scope="usa",
                  color="reported_capacity_mw",hover_name="state",
                  hover_data={"active_projects":True,"median_priority_score":":.3f",
                              "reported_capacity_mw":":.0f"},
                  title="Active clean-energy interconnection queue capacity by state (reported MW)")
fig.write_html(FIG/"active_queue_state_map.html",include_plotlyjs="cdn")

# Research-readable SVG top regions.
reg=scored.groupby("region").agg(projects=("uid","size"),mw=("reported_capacity_mw","sum")).reset_index().sort_values("mw",ascending=False)
maxv=reg.mw.max()
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="760" viewBox="0 0 1100 760">',
'<rect width="1100" height="760" fill="white"/>',
'<text x="40" y="42" font-family="Arial" font-size="26" font-weight="bold">Queued Up 2026: active clean-energy screening research</text>',
f'<text x="40" y="75" font-family="Arial" font-size="14">{len(scored):,} active non-fossil renewable/storage requests | {scored.reported_capacity_mw.sum()/1000:,.1f} GW reported capacity</text>',
'<text x="40" y="105" font-family="Arial" font-size="13">Raw workbook fields; no imputation of Berkeley Lab missing hybrid-storage MW. Score is multi-criteria prioritization, not a build probability.</text>']
for i,row in enumerate(reg.itertuples()):
    y=145+i*58; w=560*row.mw/maxv
    svg.append(f'<text x="40" y="{y+20}" font-family="Arial" font-size="14">{row.region} ({row.projects:,})</text>')
    svg.append(f'<rect x="280" y="{y}" width="{w:.1f}" height="27" fill="#4b7bec"/>')
    svg.append(f'<text x="{295+w:.1f}" y="{y+19}" font-family="Arial" font-size="13">{row.mw/1000:,.1f} GW</text>')
svg += [
f'<text x="40" y="690" font-family="Arial" font-size="13">Historical non-leaky known-outcome model time-holdout ROC AUC: {metrics["roc_auc"]:.3f}; Brier {metrics["brier_score"]:.3f}.</text>',
'<text x="40" y="718" font-family="Arial" font-size="12">Physical transmission feasibility, upgrade cost, deliverability, land/control, financing, and permitting require separate diligence.</text>',
'</svg>']
(FIG/"queue_research_summary.svg").write_text("\n".join(svg),encoding="utf-8")
print(json.dumps(summary,indent=2,default=str))
