import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'src'))
from optimize_dispatch import optimize, OptimizationCase
from dispatch import solar_only

def test_solver_terminal_soc_and_bounds():
    r=optimize()
    assert abs(r['final_soc_mwh']-2.0)<1e-7
    for row in r['rows']:
        assert -1e-8 <= row[5] <= 4.0+1e-8
        assert -1e-8 <= row[6] <= 3.0+1e-8

def test_optimized_case_improves_revenue_and_curtailment():
    r=optimize(); base_rev,base_curt=solar_only()
    assert r['revenue_usd'] > base_rev
    assert r['curtailment_mwh'] < base_curt

def test_mismatch_fails():
    try:
        optimize(prices=[1,2],solar=[1])
    except ValueError:
        return
    raise AssertionError('expected ValueError')

def test_infeasible_terminal_soc_fails():
    try:
        optimize(case=OptimizationCase(terminal_soc_mwh=10.0))
    except RuntimeError:
        return
    raise AssertionError('expected RuntimeError')
