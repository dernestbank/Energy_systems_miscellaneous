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
            'missing_poi_pct':float(a['poi_name'].isna().mean()*100),
            'missing_developer_pct':float(a['developer'].isna().mean()*100)}


def maturity_score(phase):
    p=str(phase).strip()
    return {'IA Executed':1.00,'Construction':0.95,'IA Pending':0.85,'Facility Study':0.75,
            'System Impact Study':0.65,'Cluster Study':0.55,'Feasibility Study':0.45,
            'In Progress (unknown study)':0.40,'Not Started':0.20,'Suspended':0.10}.get(p,0.30)

def proposed_date_score(year):
    if pd.isna(year): return 0.35
    y=int(year)
    if 2026<=y<=2030: return 1.0
    if 2031<=y<=2035: return 0.70
    if y>2035: return 0.45
    return 0.25

def service_score(s):
    return {'NRIS':1.0,'NRIS/ERIS':0.9,'ERIS':0.7,'Other':0.5}.get(str(s).strip(),0.4)

def completeness_score(r):
    vals=[r['fips_code'],r['poi_name'],r['developer'],r['ia_date'],r['prop_date']]
    return sum(not pd.isna(v) for v in vals)/len(vals)


def screening_table(df):
    a=df[df['q_status']=='active'].copy()
    # renewable/storage components; exclude fossil-only/non-generation requests
    mask=a[['type_1','type_2','type_3']].apply(lambda row:any((x in RENEWABLE_TYPES or x in STORAGE_TYPES) for x in row.dropna()),axis=1)
    a=a[mask & (a['total_mw']>0)].copy()
    maxlog=np.log1p(a['total_mw']).quantile(.99)
    a['maturity_score']=a['IA_phase_clean'].map(maturity_score)
    a['proposed_date_score']=a['prop_year'].map(proposed_date_score)
    a['service_score']=a['service'].map(service_score)
    a['completeness_score']=a.apply(completeness_score,axis=1)
    a['capacity_score']=np.minimum(np.log1p(a['total_mw'])/maxlog,1.0)
    a['screen_score_0_100']=100*(.35*a['maturity_score']+.20*a['proposed_date_score']+.15*a['service_score']+
                                  .15*a['completeness_score']+.15*a['capacity_score'])
    return a.sort_values(['screen_score_0_100','total_mw'],ascending=False)


def historical_diagnostics(df):
    resolved=df[(df['q_year'].between(2000,2020)) & (df['q_status'].isin(['operational','withdrawn']))].copy()
    resolved['operational']=(resolved['q_status']=='operational')
    # capacity-weighted and project-count completion by selected strata
    tech=resolved.groupby('type_clean',dropna=False).agg(projects=('unique_id','size'),operational_projects=('operational','sum'),capacity_mw=('total_mw','sum'))
    opcap=resolved[resolved['operational']].groupby('type_clean')['total_mw'].sum()
    tech['project_completion_pct']=100*tech['operational_projects']/tech['projects']
    tech['capacity_completion_pct']=100*opcap.reindex(tech.index).fillna(0)/tech['capacity_mw'].replace(0,np.nan)
    region=resolved.groupby('region',dropna=False).agg(projects=('unique_id','size'),operational_projects=('operational','sum'),capacity_mw=('total_mw','sum'))
    opcap_r=resolved[resolved['operational']].groupby('region')['total_mw'].sum()
    region['project_completion_pct']=100*region['operational_projects']/region['projects']
    region['capacity_completion_pct']=100*opcap_r.reindex(region.index).fillna(0)/region['capacity_mw'].replace(0,np.nan)
    built2025=df[(df['q_status']=='operational') & (df['on_date'].dt.year==2025) & df['q_date'].notna() & df['on_date'].notna()].copy()
    built2025['ir_to_cod_years']=(built2025['on_date']-built2025['q_date']).dt.days/365.25
    return tech.sort_values('capacity_mw',ascending=False),region.sort_values('capacity_mw',ascending=False),{
        'built_2025_n':int(len(built2025)),
        'built_2025_median_ir_to_cod_years':float(built2025['ir_to_cod_years'].median()) if len(built2025) else None}

if __name__=='__main__':
    df=load_queue(); a=active_summary(df); cohort=completion_capacity_cohort(df); s=screening_table(df); tech,region,built=historical_diagnostics(df)
    print('ROWS',len(df),'UNIQUE_ID_DUPLICATES',int(df['unique_id'].duplicated().sum()))
    print('ACTIVE',a)
    print('COHORT',cohort)
    print('SCREEN_ROWS',len(s),'TOP10')
    print(s[['unique_id','region','state','type_clean','total_mw','IA_phase_clean','service','prop_year','queue_age_years','screen_score_0_100']].head(10).to_string(index=False))
    print('BUILT2025',built)
    print('TOP_TECH_COMPLETION')
    print(tech.head(12).to_string())
    print('REGION_COMPLETION')
    print(region.to_string())
