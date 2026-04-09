from pathlib import Path
import hashlib, json, sys
import numpy as np
import pandas as pd
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from smard_public_study import load_smard, source_reconciliation, CASE, PV_SCALE_MW_PER_SOURCE_MWH
from public_data_study import solar_only_day, optimize_day

def sha256(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def test_smard_source_files_match_manifest_hashes():
    m=json.loads((ROOT/"data"/"SMARD_2025_MANIFEST.json").read_text())
    assert m["license"]=="CC BY 4.0"
    for key,meta in m["series"].items():
        p=ROOT/"data"/"raw"/"smard_2025"/f"{key}_2025_hourly.csv"
        assert p.exists()
        assert sha256(p)==meta["sha256"]

def test_smard_annual_coverage_and_public_benchmark_reconciliation():
    d=load_smard()
    r=source_reconciliation(d)
    assert len(d)==8760
    assert not d[["pv_actual","pv_forecast","day_ahead_price"]].isna().any().any()
    assert r["negative_price_hours"]==573
    assert abs(r["mean_day_ahead_price_eur_mwh"]-89.32)<0.02
    assert abs(r["solar_relative_diff_pct_vs_74p1"])<1.0

def test_proxy_scaling_is_explicit_and_bounded():
    d=load_smard()
    assert PV_SCALE_MW_PER_SOURCE_MWH>0
    assert d["pv_actual_proxy_mw"].max()==pytest.approx(4.5,abs=1e-12)
    assert d["pv_actual_proxy_mw"].min()>=0
    assert d["pv_forecast_proxy_mw"].between(0,4.5).all()

def test_one_day_milp_physical_balance_and_terminal_soc():
    d=load_smard()
    g=d[d["date"].eq("2025-08-31")].sort_values("timestamp_utc")
    p=g["day_ahead_price"].to_numpy(float)
    pv=g["pv_actual_proxy_mw"].to_numpy(float)
    r=optimize_day(p,pv,CASE,False)
    rows=pd.DataFrame(r["rows"])
    balance=pv+rows["discharge_mw"].to_numpy()-rows["charge_mw"].to_numpy()-rows["grid_mw"].to_numpy()-rows["curtailment_mw"].to_numpy()
    assert np.max(np.abs(balance))<1e-7
    assert r["terminal_soc_mwh"]==pytest.approx(CASE.initial_soc_mwh,abs=1e-7)
    assert np.max(np.minimum(rows["charge_mw"],rows["discharge_mw"]))<1e-7
    assert r["import_mwh"]<1e-8

def test_annual_dispatch_artifact_reconciles():
    s=json.loads((ROOT/"artifacts"/"smard_2025_summary.json").read_text())
    d=s["dispatch"]
    assert d["days"]==365 and d["hours"]==8760
    assert d["perfect_dispatch_net_eur"]-d["solar_only_net_eur"]==pytest.approx(d["perfect_dispatch_uplift_eur"],abs=1e-6)
    assert d["perfect_dispatch_curtailment_mwh"]<d["solar_only_curtailment_mwh"]
    assert d["curtailment_reduction_pct"]>0
    assert d["days_positive_uplift"]>=360
    assert 300<d["equivalent_full_cycles"]<350

def test_official_forecast_scenario_has_realized_value_penalty():
    s=json.loads((ROOT/"artifacts"/"smard_2025_summary.json").read_text())
    f=s["forecast_scenario"]
    assert abs(f["perfect_forecast_imbalance_mwh"])<1e-8
    assert f["official_forecast_imbalance_mwh"]>100
    assert f["forecast_value_loss_eur"]>0
    assert f["official_forecast_recourse_net_eur"]<f["perfect_recourse_net_eur"]

def test_forecast_error_metric_is_nontrivial():
    s=json.loads((ROOT/"artifacts"/"smard_2025_summary.json").read_text())
    r=s["source_reconciliation"]
    assert 5<r["forecast_wMAPE_pct_daylight_proxy"]<15
    assert r["forecast_MAE_GW_all_hours"]>0

def test_degradation_cost_reduces_representative_uplift():
    d=pd.read_csv(ROOT/"artifacts"/"smard_degradation_sensitivity.csv").sort_values("degradation_eur_per_mwh")
    vals=d["representative_12day_uplift_eur"].to_numpy()
    assert np.all(vals[:-1]>=vals[1:]-1e-7)

def test_storage_energy_reduces_curtailment_at_fixed_power():
    d=pd.read_csv(ROOT/"artifacts"/"smard_storage_sensitivity.csv")
    for power,g in d.groupby("power_mw"):
        g=g.sort_values("energy_mwh")
        c=g["curtailment_mwh"].to_numpy()
        assert np.all(c[:-1]>=c[1:]-1e-7)

def test_battery_parameter_validation_rejects_bad_efficiency():
    from public_data_study import BatteryCase
    with pytest.raises(ValueError):
        BatteryCase(eta_charge=1.1).validate()
