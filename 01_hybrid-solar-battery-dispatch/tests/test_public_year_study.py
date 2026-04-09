import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from public_month_study import Plant, irradiance_to_pv, optimize_day
from public_year_study import parse_nasa_utc, parse_nyiso_local_days, aligned_days, analyze_year, build_summary, representative_days, sensitivity_panel

DATA, ALIGN_EXCLUDED=aligned_days()
ROWS, EXCLUDED=analyze_year()
SUMMARY=build_summary(ROWS,EXCLUDED)
REPS, DEG, SIZES, FCAST=sensitivity_panel()

def test_public_input_coverage_and_dst():
    assert len(parse_nasa_utc())==8784
    ny,ex=parse_nyiso_local_days()
    assert len(ny)==363 and ex=={'2025-03-09':23,'2025-11-02':25}

def test_aligned_days_are_24h_and_nonnegative():
    assert len(DATA)==363
    assert all(len(v['prices'])==24 and len(v['pv'])==24 for v in DATA.values())
    assert all(np.all(v['pv']>=0) for v in DATA.values())

def test_pv_proxy_limits_and_assumptions():
    p=Plant(); out=irradiance_to_pv([0,1000,2000],p)
    assert out[0]==0 and np.all(out<=p.pv_ac_limit_mw+1e-12)
    assert abs(p.pv_dc_mw/p.pv_ac_limit_mw-1.5)<1e-12

def test_milp_physics_one_day():
    case=DATA['2025-08-04']; p=Plant(); r=optimize_day(case['prices'],case['pv'],p,False)
    assert abs(r['final_soc_mwh']-p.terminal_soc_mwh)<1e-7 and r['import_mwh']<1e-8
    assert np.all(np.minimum(r['charge'],r['discharge'])<1e-7)
    assert np.all(np.minimum(r['export'],r['import'])<1e-7)
    balance=case['pv']+r['discharge']+r['import']-r['export']-r['charge']-r['curtail']
    assert np.max(np.abs(balance))<1e-7

def test_annual_result_reconciliation():
    s=SUMMARY
    assert s['analyzed_days']==363 and s['analyzed_hours']==8712
    assert abs(s['renewable_only_revenue_usd']-s['solar_only_revenue_usd']-s['renewable_only_uplift_usd'])<1e-6
    assert s['renewable_only_curtailment_mwh']<s['solar_only_curtailment_mwh']
    assert s['days_positive_renewable_uplift']>340

def test_representative_panel_has_all_months():
    assert len(REPS)==12 and sorted({int(x[5:7]) for x in REPS})==list(range(1,13))

def test_degradation_sensitivity_monotonic():
    u=[r['representative_12day_renewable_uplift_usd'] for r in DEG]
    assert all(a>=b-1e-6 for a,b in zip(u,u[1:]))

def test_sizing_more_energy_reduces_curtailment_for_2mw():
    r=sorted([x for x in SIZES if x['power_mw']==2],key=lambda x:x['energy_mwh'])
    c=[x['representative_12day_curtailment_mwh'] for x in r]
    assert all(a>=b-1e-7 for a,b in zip(c,c[1:]))

def test_forecast_overprediction_causes_unintended_import():
    neg=[x for x in FCAST if x['solar_forecast_bias']<0]; pos=[x for x in FCAST if x['solar_forecast_bias']>0]
    assert sum(x['unintended_import_mwh'] for x in neg)<1e-8
    assert sum(x['unintended_import_mwh'] for x in pos)>0

def test_invalid_pv_efficiency_rejected():
    try:
        irradiance_to_pv([500],Plant(inverter_efficiency=1.2)); assert False
    except ValueError: pass
