from __future__ import annotations
from pathlib import Path
import math
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/"data"/"raw"/"lbnl_ix_queue_data_file_thru2025.xlsx"
SNAPSHOT=pd.Timestamp("2025-12-31")
RAW_SHA256="794582D3281C6A305E9615FCFEC3FAE9DC85BE2165216D33760B677E976A08B6"

RENEWABLE_STORAGE={"Solar","Wind","Offshore Wind","Battery","Other Storage","Hydro","Geothermal"}
FOSSIL={"Gas","Coal","Oil","Diesel"}
STORAGE={"Battery","Other Storage"}

PHASE_SCORE={
    "Construction":1.00,
    "IA Executed":0.95,
    "IA Pending":0.85,
    "Facility Study":0.75,
    "System Impact Study":0.60,
    "Cluster Study":0.50,
    "Feasibility Study":0.40,
    "In Progress (unknown study)":0.35,
    "Not Started":0.20,
    "Suspended":0.05,
}

def load_raw(path=RAW):
    df=pd.read_excel(path,sheet_name="03. Complete Queue Data",header=1)
    expected={"q_id","q_status","q_date","prop_date","on_date","wd_date","ia_date",
              "IA_phase_clean","state","region","entity","service","project_type",
              "type_1","type_2","type_3","type_clean","mw_1","mw_2","mw_3","q_year","prop_year"}
    missing=expected-set(df.columns)
    if missing:
        raise ValueError(f"missing required columns: {sorted(missing)}")
    for c in ("q_date","prop_date","on_date","wd_date","ia_date"):
        df[c]=pd.to_datetime(df[c],errors="coerce")
    for c in ("mw_1","mw_2","mw_3","q_year","prop_year"):
        df[c]=pd.to_numeric(df[c],errors="coerce")
    df["queue_key"]=df["entity"].astype("string").fillna("MISSING")+"|"+df["q_id"].astype("string").fillna("MISSING")
    # The source contains 135 entity|q_id collisions (270 rows), so queue_key is
    # auditable but not unique. Excel source-row number is retained to create a
    # deterministic row-level identifier without deleting or merging source records.
    df["source_row_id"]=np.arange(3,3+len(df))
    df["uid"]=df["queue_key"]+"|row:"+df["source_row_id"].astype("string")
    return df

def add_capacity_fields(df):
    x=df.copy()
    # Preserve raw signed values for source reconciliation. Negative MW values exist
    # in the authoritative workbook; they are flagged and excluded from analytical
    # "plant capacity" because the codebook defines MW as rated capacity and gives no
    # negative-capacity convention.
    x["negative_capacity_count"]=0
    for i in (1,2,3):
        mw=pd.to_numeric(x[f"mw_{i}"],errors="coerce")
        neg=mw<0
        x["negative_capacity_count"] += neg.astype(int)
        x[f"mw_{i}_clean"]=mw.where(~neg,np.nan)

    x["reported_capacity_mw"]=sum(x[f"mw_{i}_clean"].fillna(0.0) for i in (1,2,3))
    x["reported_storage_mw"]=sum(
        x[f"mw_{i}_clean"].fillna(0.0).where(x[f"type_{i}"].isin(STORAGE),0.0)
        for i in (1,2,3)
    )
    x["reported_generation_mw"]=sum(
        x[f"mw_{i}_clean"].fillna(0.0).where(~x[f"type_{i}"].isin(STORAGE),0.0)
        for i in (1,2,3)
    )
    x["missing_type_capacity_count"]=sum(
        (x[f"type_{i}"].notna() & x[f"mw_{i}_clean"].isna()).astype(int)
        for i in (1,2,3)
    )
    types=x[["type_1","type_2","type_3"]]
    x["has_renewable_storage"]=types.isin(RENEWABLE_STORAGE).any(axis=1)
    x["has_fossil"]=types.isin(FOSSIL).any(axis=1)
    x["clean_energy_candidate"]=x["has_renewable_storage"] & ~x["has_fossil"]
    return x

def qa_summary(df):
    dupe=int(df["uid"].duplicated().sum())
    queue_key_collision_rows=int(df["queue_key"].duplicated(keep=False).sum())
    queue_key_collision_keys=int(df.loc[df["queue_key"].duplicated(keep=False),"queue_key"].nunique())
    neg_dates={}
    pairs=[("q_date","wd_date"),("q_date","ia_date"),("q_date","on_date")]
    for a,b in pairs:
        neg_dates[f"{b}_before_{a}"]=int(((df[b]-df[a]).dt.total_seconds()<0).fillna(False).sum())
    return {
        "rows":int(len(df)),
        "unique_uid":int(df["uid"].nunique()),
        "duplicate_uid_rows":dupe,
        "queue_key_collision_rows":queue_key_collision_rows,
        "queue_key_collision_keys":queue_key_collision_keys,
        "missing_q_date":int(df["q_date"].isna().sum()),
        "missing_prop_date":int(df["prop_date"].isna().sum()),
        "missing_state":int(df["state"].isna().sum()),
        "missing_type_clean":int(df["type_clean"].isna().sum()),
        "missing_reported_capacity_rows":int((df["reported_capacity_mw"]<=0).sum()),
        "type_present_but_mw_missing_or_invalid_cells":int(df["missing_type_capacity_count"].sum()),
        "negative_capacity_cells":int(df["negative_capacity_count"].sum()),
        "rows_with_negative_capacity":int((df["negative_capacity_count"]>0).sum()),
        **neg_dates,
    }

def raw_headline_reconciliation(df):
    active=df[df.q_status.eq("active")].copy()
    # Reconcile headlines using the workbook's signed raw MW values because that is
    # what the report summary is derived from. Analytical screening uses cleaned,
    # nonnegative plant-capacity fields separately.
    signed_storage=sum(
        active[f"mw_{i}"].fillna(0.0).where(active[f"type_{i}"].isin(STORAGE),0.0)
        for i in (1,2,3)
    )
    signed_generation=sum(
        active[f"mw_{i}"].fillna(0.0).where(~active[f"type_{i}"].isin(STORAGE),0.0)
        for i in (1,2,3)
    )
    return {
        "raw_active_rows":int(len(active)),
        "raw_active_generation_gw":float(signed_generation.sum()/1000),
        "raw_active_storage_gw_reported_only":float(signed_storage.sum()/1000),
        "clean_active_generation_gw":float(active["reported_generation_mw"].sum()/1000),
        "clean_active_storage_gw_reported_only":float(active["reported_storage_mw"].sum()/1000),
        "published_regional_summary_active_projects":8244,
        "published_generation_gw":1312.0,
        "published_generation_diff_gw":float(signed_generation.sum()/1000-1312.0),
        "raw_minus_published_active_rows":int(len(active)-8244),
        "ercot_raw_active_rows":int((active.region=="ERCOT").sum()),
        "ercot_published_summary_active_rows":1527,
    }

def outcome_dataset(df):
    x=df[
        df["q_status"].isin(["operational","withdrawn"]) &
        df["q_year"].between(2000,2020,inclusive="both")
    ].copy()
    x["outcome_operational"]=(x.q_status=="operational").astype(int)
    x["log_capacity"]=np.log1p(x["reported_capacity_mw"].clip(lower=0))
    return x

NUM=["log_capacity"]
CAT=["region","type_clean","project_type","service"]

def _model():
    prep=ColumnTransformer([
        ("num",Pipeline([("imp",SimpleImputer(strategy="median")),("scale",StandardScaler())]),NUM),
        ("cat",Pipeline([("imp",SimpleImputer(strategy="most_frequent")),
                         ("oh",OneHotEncoder(handle_unknown="ignore",min_frequency=10))]),CAT),
    ])
    return Pipeline([
        ("prep",prep),
        ("model",LogisticRegression(max_iter=2000,C=1.0)),
    ])

def fit_historical_propensity(df):
    hist=outcome_dataset(df)
    train=hist[hist.q_year<=2016].copy()
    test=hist[hist.q_year.between(2017,2020,inclusive="both")].copy()
    if train.outcome_operational.nunique()<2 or test.outcome_operational.nunique()<2:
        raise ValueError("insufficient outcome classes")
    m=_model(); m.fit(train[NUM+CAT],train["outcome_operational"])
    pred=m.predict_proba(test[NUM+CAT])[:,1]
    auc=float(roc_auc_score(test.outcome_operational,pred))
    brier=float(brier_score_loss(test.outcome_operational,pred))
    base=float(test.outcome_operational.mean())
    base_brier=float(brier_score_loss(test.outcome_operational,np.full(len(test),base)))
    final=_model(); final.fit(hist[NUM+CAT],hist["outcome_operational"])
    metrics={
        "train_rows":int(len(train)),"test_rows":int(len(test)),
        "train_year_max":2016,"test_year_min":2017,"test_year_max":2020,
        "test_operational_rate":base,
        "roc_auc":auc,"brier_score":brier,"constant_rate_brier":base_brier,
        "note":"Known-outcome cohorts only; not a build-probability estimate because of censoring/selection and process changes.",
    }
    return final,metrics

def region_queue_pressure(df):
    clean=df[df.clean_energy_candidate].copy()
    a=clean[clean.q_status.eq("active")].groupby("region").reported_capacity_mw.sum()
    o=clean[clean.q_status.eq("operational")].groupby("region").reported_capacity_mw.sum()
    z=pd.DataFrame({"active_mw":a,"operational_mw":o}).fillna(0)
    z["pressure_ratio"]=z.active_mw/z.operational_mw.replace(0,np.nan)
    # Lower pressure = higher screening score. Rank avoids a single extreme ratio dominating.
    z["pressure_score"]=1-z["pressure_ratio"].rank(pct=True,method="average")
    z["pressure_score"]=z["pressure_score"].fillna(0)
    return z.reset_index()

def schedule_score(prop_date):
    if pd.isna(prop_date):
        return 0.25
    years=(prop_date-SNAPSHOT).days/365.25
    if 0 <= years <= 5:
        return 1.0
    if years < 0:
        return float(max(0.0,math.exp(years/2.0)))
    return float(max(0.0,math.exp(-(years-5)/3.0)))

def data_quality_score(row):
    checks=[
        pd.notna(row.q_date),pd.notna(row.prop_date),pd.notna(row.state),
        row.reported_capacity_mw>0,row.missing_type_capacity_count==0,
    ]
    return sum(checks)/len(checks)

def score_active_clean_projects(df,model=None,weights=None):
    if weights is None:
        weights={"phase":0.35,"capacity":0.20,"schedule":0.20,"pressure":0.15,"data_quality":0.10}
    if abs(sum(weights.values())-1)>1e-9:
        raise ValueError("weights must sum to 1")
    x=df[df.q_status.eq("active") & df.clean_energy_candidate].copy()
    x["log_capacity"]=np.log1p(x.reported_capacity_mw.clip(lower=0))
    cap99=float(x["log_capacity"].quantile(.99))
    x["capacity_score"]=(x["log_capacity"]/cap99).clip(0,1) if cap99>0 else 0.0
    x["phase_score"]=x.IA_phase_clean.map(PHASE_SCORE).fillna(0.15)
    x["schedule_score"]=x.prop_date.apply(schedule_score)
    rp=region_queue_pressure(df)[["region","pressure_score","pressure_ratio"]]
    x=x.merge(rp,on="region",how="left")
    x["pressure_score"]=x.pressure_score.fillna(0)
    x["data_quality_score"]=x.apply(data_quality_score,axis=1)
    x["priority_score"]=(
        weights["phase"]*x.phase_score+
        weights["capacity"]*x.capacity_score+
        weights["schedule"]*x.schedule_score+
        weights["pressure"]*x.pressure_score+
        weights["data_quality"]*x.data_quality_score
    )
    x=x.sort_values(["priority_score","reported_capacity_mw"],ascending=False).reset_index(drop=True)
    x["priority_rank"]=np.arange(1,len(x)+1)
    return x

def weight_robustness(scored,n_draws=5000,seed=20260829):
    rng=np.random.default_rng(seed)
    comps=scored[["phase_score","capacity_score","schedule_score","pressure_score","data_quality_score"]].to_numpy(float)
    w=rng.dirichlet(np.ones(5),size=n_draws)
    top_n=max(1,int(math.ceil(len(scored)*0.10)))
    counts=np.zeros(len(scored),int)
    for wi in w:
        s=comps@wi
        idx=np.argpartition(s,-top_n)[-top_n:]
        counts[idx]+=1
    out=scored[["uid","q_id","entity","region","state","type_clean","reported_capacity_mw",
                "priority_score","priority_rank","data_quality_score"]].copy()
    out["top_decile_frequency"]=counts/n_draws
    return out.sort_values("top_decile_frequency",ascending=False)

def state_summary(scored):
    return scored.groupby("state",dropna=False).agg(
        active_projects=("uid","size"),
        reported_capacity_mw=("reported_capacity_mw","sum"),
        median_priority_score=("priority_score","median"),
        median_data_quality=("data_quality_score","median"),
    ).reset_index().sort_values("reported_capacity_mw",ascending=False)
