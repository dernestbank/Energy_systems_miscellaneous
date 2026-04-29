from __future__ import annotations
from pathlib import Path
import hashlib, json, math
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data'/'raw'/'lbnl_ix_queue_data_file_thru2025.xlsx'
PROC=ROOT/'data'/'processed'; ART=ROOT/'artifacts'; FIG=ROOT/'figures'
for p in (PROC,ART,FIG): p.mkdir(parents=True,exist_ok=True)
SNAPSHOT=pd.Timestamp('2025-12-31')
EXPECTED_SHA256='794582d3281c6a305e9615fcfec3fae9dc85be2165216d33760b677e976a08b6'
RESOURCE_FIELDS=['type_1','type_2','type_3']
MW_FIELDS=['mw_1','mw_2','mw_3']
STORAGE={'Battery','Other Storage'}
CLEAN_RESOURCES={'Solar','Wind','Offshore Wind','Battery','Other Storage','Hydro','Geothermal'}
MATURITY={
 'IA Executed':1.00,'Construction':0.95,'IA Pending':0.85,'Facility Study':0.75,
 'System Impact Study':0.65,'Cluster Study':0.55,'Feasibility Study':0.45,
 'In Progress (unknown study)':0.35,'Not Started':0.15,'Suspended':0.0,'Withdrawn':0.0
}
REQUIRED={'q_id','q_status','q_date','prop_date','IA_phase_clean','county','state','fips_code','poi_name','region','entity','service','type_1','type_2','type_3','type_clean','mw_1','mw_2','mw_3','q_year'}

def sha256(path=RAW):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()

def load_queue(path=RAW):
 d=pd.read_excel(path,sheet_name='03. Complete Queue Data',header=1)
 missing=REQUIRED-set(d.columns)
 if missing: raise ValueError(f'missing required fields: {sorted(missing)}')
 d=d.dropna(how='all').copy()
 for c in ['q_date','prop_date','on_date','wd_date','ia_date']:
  if c in d: d[c]=pd.to_datetime(d[c],errors='coerce')
 for c in MW_FIELDS: d[c]=pd.to_numeric(d[c],errors='coerce')
 d['has_negative_capacity']=d[MW_FIELDS].fillna(0).lt(0).any(axis=1)
 # Negative values are preserved as source-recorded capacity reductions/de-rates.
 # They remain in aggregate reconciliation but are excluded from new-build screening.
 d['capacity_mw']=d[MW_FIELDS].fillna(0).sum(axis=1)
 d['queue_age_years']=(SNAPSHOT-d['q_date']).dt.days/365.25
 d.loc[d.queue_age_years<0,'queue_age_years']=np.nan
 d['is_active']=d.q_status.astype(str).str.lower().eq('active')
 d['is_clean_candidate']=d[RESOURCE_FIELDS].apply(lambda r:any(x in CLEAN_RESOURCES for x in r.dropna()),axis=1)
 return d

def component_capacity(d):
 gen=stor=0.0
 for t,m in zip(RESOURCE_FIELDS,MW_FIELDS):
  vals=d[m].fillna(0)
  isstor=d[t].isin(STORAGE)
  stor+=float(vals[isstor].sum()); gen+=float(vals[~isstor].sum())
 return gen,stor

def maturity_score(s): return s.map(MATURITY).fillna(0.25).astype(float)

def age_score(age):
 a=np.asarray(age,float); out=np.full(len(a),0.2)
 out[(a>=0)&(a<2)]=0.60; out[(a>=2)&(a<=6)]=1.00
 out[(a>6)&(a<=10)]=0.70; out[a>10]=0.35
 out[~np.isfinite(a)]=0.20
 return out

def timing_score(prop):
 y=pd.to_datetime(prop,errors='coerce').dt.year.to_numpy(float); out=np.full(len(y),0.2)
 out[y<=2025]=0.50; out[(y>=2026)&(y<=2029)]=1.00
 out[(y>=2030)&(y<=2032)]=0.80; out[y>2032]=0.60
 return out

def score_candidates(d):
 g=d[d.is_active & d.is_clean_candidate & (d.capacity_mw>0)].copy()
 cap=np.clip(np.log1p(g.capacity_mw)/np.log1p(1000),0,1)
 complete=g[['state','county','poi_name','service','prop_date','entity']].notna().mean(axis=1).to_numpy()
 g['score_maturity']=maturity_score(g.IA_phase_clean).to_numpy()
 g['score_capacity']=cap
 g['score_timing']=timing_score(g.prop_date)
 g['score_queue_age']=age_score(g.queue_age_years)
 g['score_completeness']=complete
 g['screening_score']=100*(.40*g.score_maturity+.20*g.score_capacity+.20*g.score_timing+.10*g.score_queue_age+.10*g.score_completeness)
 return g.sort_values(['screening_score','capacity_mw'],ascending=[False,False])

def historical_outcome_capacity(d,start=2000,end=2020):
 h=d[d.q_year.between(start,end,inclusive='both') & (d.capacity_mw>0)].copy()
 total=float(h.capacity_mw.sum())
 by=h.groupby(h.q_status.astype(str).str.lower()).capacity_mw.sum().to_dict()
 return {'cohort_capacity_gw':total/1000,'operational_pct':100*by.get('operational',0)/total,'withdrawn_pct':100*by.get('withdrawn',0)/total,'active_pct':100*by.get('active',0)/total,'suspended_pct':100*by.get('suspended',0)/total}

def analyze():
 d=load_queue(); active=d[d.is_active].copy(); gen,stor=component_capacity(active); candidates=score_candidates(d)
 region=active.groupby('region',dropna=False).agg(active_projects=('q_id','size'),active_capacity_mw=('capacity_mw','sum')).reset_index().sort_values('active_capacity_mw',ascending=False)
 state=active.groupby('state',dropna=False).agg(active_projects=('q_id','size'),active_capacity_mw=('capacity_mw','sum')).reset_index().sort_values('active_capacity_mw',ascending=False)
 hist=historical_outcome_capacity(d)
 summary={
  'raw_workbook_bytes':RAW.stat().st_size,'raw_sha256':sha256(),'rows_total':len(d),
  'source_rows_with_negative_component_capacity':int(d.has_negative_capacity.sum()),
  'active_projects':len(active),'active_total_component_capacity_gw':(gen+stor)/1000,
  'active_generation_gw':gen/1000,'active_storage_gw':stor/1000,
  'published_active_projects_approx':8200,'published_generation_gw':1312,'published_storage_gw_approx':749,
  'active_clean_screening_candidates':len(candidates),'regions':int(active.region.nunique()),'states':int(active.state.nunique()),
  'median_active_queue_age_years':float(active.queue_age_years.median()),
  'historical_2000_2020_capacity_outcomes':hist,
  'score_definition':{'maturity':0.40,'capacity_log_scaled_to_1000MW':0.20,'proposed_online_timing':0.20,'queue_age_band':0.10,'data_completeness':0.10},
 }
 d.to_csv(PROC/'queue_clean.csv',index=False)
 d[d.has_negative_capacity].to_csv(ART/'negative_capacity_source_rows.csv',index=False)
 candidates.to_csv(ART/'active_clean_project_screening.csv',index=False)
 candidates.head(50).to_csv(ART/'top50_screening.csv',index=False)
 region.to_csv(ART/'active_capacity_by_region.csv',index=False)
 state.to_csv(ART/'active_capacity_by_state.csv',index=False)
 (ART/'queue_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
 return d,active,candidates,region,state,summary

if __name__=='__main__':
 *_,s=analyze(); print(json.dumps(s,indent=2))
