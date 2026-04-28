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
