import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"src"))
from macc import (
    Facility, baseline, crf, evaluate_measures, grid_sensitivity,
    optimize_max_abatement, optimize_min_cost_for_target
)

def by_key(results):
    return {r.key:r for r in results}

def test_baseline_reconciliation():
    b=baseline()
    assert abs(b["electricity_emissions_tco2e_y"]-7600.0)<1e-9
    assert abs(b["natural_gas_emissions_tco2_y"]-5306.0)<1e-9
    assert abs(b["waste_emissions_tco2e_y"]-900.0)<1e-9
    assert abs(b["total_emissions_tco2e_y"]-13806.0)<1e-9
    assert abs(b["total_energy_waste_cost_usd_y"]-2_150_000.0)<1e-9

def test_epa_gas_factor_is_explicit():
    assert Facility().natural_gas_factor_tco2_mmbtu==0.05306

def test_crf_known_case():
    assert abs(crf(0.08,20)-0.1018522088)<1e-8

def test_base_grid_direct_electrification_is_negative_abatement():
    r=by_key(evaluate_measures())["process_electrification"]
    assert r.abatement_tco2e_y < 0
    assert r.macc_usd_tco2e is None

def test_grid_decarbonization_changes_electrification_sign():
    rows=grid_sensitivity((0.38,0.20))
    assert rows[0]["process_electrification_abatement_tco2e_y"] < 0
    assert rows[1]["process_electrification_abatement_tco2e_y"] > 0

def test_positive_measures_have_finite_macc():
    results=evaluate_measures()
    for r in results:
        if r.abatement_tco2e_y>0:
            assert r.macc_usd_tco2e is not None

def test_capex_optimizer_respects_constraint_and_excludes_negative_abatement():
    results=evaluate_measures()
    opt=optimize_max_abatement(results,capex_limit_usd=3_000_000)
    assert opt["capex_usd"] <= 3_000_000
    assert "process_electrification" not in opt["measures"]
    assert opt["abatement_tco2e_y"]>0

def test_annual_cost_optimizer_respects_constraint():
    results=evaluate_measures()
    opt=optimize_max_abatement(results,annual_net_cost_limit_usd_y=300_000)
    assert opt["annual_net_cost_usd_y"]<=300_000+1e-9
    assert "process_electrification" not in opt["measures"]

def test_target_optimizer_meets_40pct_baseline_target():
    b=baseline()
    target=0.40*b["total_emissions_tco2e_y"]
    opt=optimize_min_cost_for_target(evaluate_measures(),target)
    assert opt["abatement_tco2e_y"]>=target

def test_invalid_facility_rejected():
    try:
        baseline(Facility(electricity_mwh_y=-1))
    except ValueError:
        return
    raise AssertionError("expected ValueError")
