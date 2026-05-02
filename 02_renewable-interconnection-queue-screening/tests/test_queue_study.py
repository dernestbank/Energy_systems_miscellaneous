import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from queue_study import (
    load_raw,add_capacity_fields,qa_summary,raw_headline_reconciliation,
    fit_historical_propensity,region_queue_pressure,score_active_clean_projects,
    weight_robustness,schedule_score,RAW
)

@pytest.fixture(scope="session")
def data():
    return add_capacity_fields(load_raw())

def test_raw_schema_and_rows(data):
    assert len(data)==38201
    assert data.uid.nunique()==38201
    assert data.queue_key.nunique()==38066
    assert int(data.queue_key.duplicated(keep=False).sum())==270
    assert set(data.q_status.dropna().unique()) >= {"active","withdrawn","operational"}

def test_capacity_nonnegative(data):
    assert (data.reported_capacity_mw>=0).all()
    assert (data.reported_generation_mw>=0).all()
    assert (data.reported_storage_mw>=0).all()

def test_generation_headline_reconciles(data):
    r=raw_headline_reconciliation(data)
    assert abs(r["raw_active_generation_gw"]-1312.0)<0.05
    assert r["raw_minus_published_active_rows"]==269
    assert r["ercot_raw_active_rows"]-r["ercot_published_summary_active_rows"]==269

def test_storage_gap_is_visible(data):
    r=raw_headline_reconciliation(data)
    assert r["raw_active_storage_gw_reported_only"] < 749
    assert int(data[data.q_status.eq("active")].missing_type_capacity_count.sum())>0

def test_outcome_model_time_holdout(data):
    model,m=fit_historical_propensity(data)
    assert m["test_rows"]>500
    assert .5 <= m["roc_auc"] <= 1
    assert m["brier_score"] < .30

def test_active_score_bounds_and_order(data):
    model,_=fit_historical_propensity(data)
    s=score_active_clean_projects(data,model)
    assert len(s)>1000
    assert s.priority_score.between(0,1).all()
    assert s.capacity_score.between(0,1).all()
    assert s.data_quality_score.between(0,1).all()
    assert s.priority_rank.iloc[0]==1
    assert s.priority_score.is_monotonic_decreasing

def test_weight_robustness_bounds(data):
    model,_=fit_historical_propensity(data)
    s=score_active_clean_projects(data,model).head(500)
    r=weight_robustness(s,n_draws=100,seed=1)
    assert r.top_decile_frequency.between(0,1).all()

def test_schedule_score_behavior():
    assert schedule_score(pd.Timestamp("2027-01-01"))==1
    assert schedule_score(pd.Timestamp("2036-01-01"))<1
    assert schedule_score(pd.Timestamp("2020-01-01"))<.1
    assert schedule_score(pd.NaT)==.25

def test_bad_weights_rejected(data):
    model,_=fit_historical_propensity(data)
    with pytest.raises(ValueError):
        score_active_clean_projects(data,model,{"phase":1,"propensity":1,"schedule":0,"pressure":0})
