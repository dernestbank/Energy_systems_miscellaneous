from pathlib import Path
import pandas as pd
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data'/'raw'/'lbnl_ix_queue_data_file_thru2025.xlsx'
SNAPSHOT=pd.Timestamp('2025-12-31')
STORAGE_TYPES={'Battery','Other Storage'}
RENEWABLE_TYPES={'Solar','Wind','Offshore Wind','Hydro','Geothermal'}


def load_queue():
    df=pd.read_excel(RAW,sheet_name='03. Complete Queue Data',header=1)
    df=df.dropna(how='all').copy()
    for c in ('q_date','prop_date','on_date','wd_date','ia_date'):
        df[c]=pd.to_datetime(df[c],errors='coerce')
    for c in ('mw_1','mw_2','mw_3','q_year','prop_year','fips_code'):
        df[c]=pd.to_numeric(df[c],errors='coerce')
    df['q_status']=df['q_status'].astype(str).str.strip().str.lower()
    df['unique_id']=df['entity'].astype(str).str.strip()+'::'+df['q_id'].astype(str).str.strip()
    df['total_mw']=df[['mw_1','mw_2','mw_3']].fillna(0).sum(axis=1)
    df['queue_age_years']=(SNAPSHOT-df['q_date']).dt.days/365.25
    df['hybrid']=df[['type_2','type_3']].notna().any(axis=1)
    return df


def component_capacity(df):
    gen=0.0; storage=0.0
    for tcol,mcol in [('type_1','mw_1'),('type_2','mw_2'),('type_3','mw_3')]:
        t=df[tcol]; mw=df[mcol].fillna(0)
        storage += mw[t.isin(STORAGE_TYPES)].sum()
        gen += mw[t.notna() & ~t.isin(STORAGE_TYPES)].sum()
    return float(gen),float(storage)


def completion_capacity_cohort(df,start=2000,end=2020):
    c=df[df['q_year'].between(start,end,inclusive='both')].copy()
    denom=c['total_mw'].sum()
    by=c.groupby('q_status')['total_mw'].sum().sort_values(ascending=False)
    return {'denom_mw':float(denom),'shares_pct':{k:float(v/denom*100) for k,v in by.items()}}


def active_summary(df):
    a=df[df['q_status']=='active'].copy()
    gen,storage=component_capacity(a)
    return {'active_requests':int(len(a)),'generation_gw':gen/1000,'storage_gw':storage/1000,
            'total_component_gw':(gen+storage)/1000,'median_queue_age_years':float(a['queue_age_years'].median()),
            'missing_fips_pct':float(a['fips_code'].isna().mean()*100),
