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
