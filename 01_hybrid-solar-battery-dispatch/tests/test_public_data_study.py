import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from public_data_study import (
    BatteryCase,prepare_public_subset,solar_only_day,optimize_day,
    annual_study,forecast_bias_study,breakeven_capex_eur,DERIVED
)

@pytest.fixture(scope="session")
def public_df():
    if not DERIVED.exists():
        prepare_public_subset()
    return pd.read_csv(DERIVED,parse_dates=["utc_timestamp"])

def test_public_subset_complete(public_df):
    assert len(public_df)==362*24
    assert public_df[["DE_LU_price_day_ahead","DE_solar_profile"]].isna().sum().sum()==0
    assert public_df["DE_solar_profile"].between(0,1).all()

def test_negative_price_solar_only_curtails():
    p=np.ones(24)*50; p[0]=-20
    pv=np.zeros(24); pv[0]=1
    r=solar_only_day(p,pv,3)
    assert r["market_revenue_eur"]==0 and r["curtailment_mwh"]==1

def test_milp_physical_constraints():
    p=np.array([20]*8+[50]*8+[100]*8,float)
    pv=np.array([0]*6+[1,2,4,4,4,4,3,2,1,0]+[0]*8,float)
    r=optimize_day(p,pv)
    assert "optimal" in r["solver_status"].lower()
    assert abs(r["terminal_soc_mwh"]-2)<1e-6
    for x in r["rows"]:
        assert -1e-7 <= x["soc_mwh"] <= 4+1e-7
        assert not (x["charge_mw"]>1e-6 and x["discharge_mw"]>1e-6)
        assert x["grid_mw"] >= -1e-7
        bal=x["charge_mw"]-x["discharge_mw"]+x["grid_mw"]+x["curtailment_mw"]-x["solar_mw"]
        assert abs(bal)<1e-6

def test_colocated_dominates_solar_only_one_day(public_df):
    g=next(iter(public_df.groupby("date")))[1].sort_values("utc_timestamp")
    case=BatteryCase()
    p=g["DE_LU_price_day_ahead"].to_numpy(float)
    pv=g["DE_solar_profile"].to_numpy(float)*case.pv_nameplate_mw
    assert optimize_day(p,pv,case,False)["net_revenue_eur"] >= solar_only_day(p,pv,case.export_limit_mw)["net_revenue_eur"]-1e-6

def test_grid_charge_relaxes_feasible_set(public_df):
    g=next(iter(public_df.groupby("date")))[1].sort_values("utc_timestamp")
    case=BatteryCase()
    p=g["DE_LU_price_day_ahead"].to_numpy(float)
    pv=g["DE_solar_profile"].to_numpy(float)*case.pv_nameplate_mw
    co=optimize_day(p,pv,case,False)
    me=optimize_day(p,pv,case,True)
    assert me["net_revenue_eur"] >= co["net_revenue_eur"]-1e-6

def test_annual_study_reconciles(public_df):
    daily,s=annual_study(public_df)
    assert len(daily)==362 and s["days"]==362
    assert s["colocated_net_eur"] >= s["solar_only_net_eur"]-1e-5
    assert s["merchant_net_eur"] >= s["colocated_net_eur"]-1e-5
    assert s["colocated_curtailment_mwh"] <= s["solar_only_curtailment_mwh"]+1e-6

def test_forecast_bias_study_runs(public_df):
    f=forecast_bias_study(public_df,biases=(-.1,0,.1))
    assert len(f)==3
    perfect=float(f.loc[f.solar_forecast_bias==0,"realized_net_value_eur"].iloc[0])
    assert abs(float(f.loc[f.solar_forecast_bias==0,"value_loss_vs_perfect_eur"].iloc[0]))<1e-8
    assert (f["imbalance_mwh"]>=-1e-9).all()
    assert (f.loc[f.solar_forecast_bias!=0,"realized_net_value_eur"] <= perfect+1e-5).all()
    assert (f.loc[f.solar_forecast_bias!=0,"value_loss_vs_perfect_eur"] >= -1e-5).all()

def test_invalid_battery_rejected():
    with pytest.raises(ValueError):
        optimize_day(np.ones(24),np.zeros(24),BatteryCase(energy_mwh=-1))

def test_bad_vector_rejected():
    with pytest.raises(ValueError):
        optimize_day([1],[0])

def test_breakeven_capex_monotonic():
    assert breakeven_capex_eur(20000)>breakeven_capex_eur(10000)>0
