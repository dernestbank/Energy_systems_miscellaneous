import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'src'))
from reliability import synthetic_profiles,simulate_fleet,elcc_bisection_fleet,analytical_capacity_moments

def fleet(): return {'unit_capacities_mw':[100]*10+[150]*3,'forced_outage_rates':[.025]*13}
def test_profiles_lengths_bounds():
 l,s,w=synthetic_profiles(8760,42); assert len(l)==len(s)==len(w)==8760; assert s.min()>=0 and s.max()<=1 and w.min()>=0 and w.max()<=1
def test_reproducible():
 l,s,w=synthetic_profiles(240,1); a=simulate_fleet(l,**fleet(),solar_cf=s,solar_mw=200,trials=20,seed=3); b=simulate_fleet(l,**fleet(),solar_cf=s,solar_mw=200,trials=20,seed=3); assert a==b
def test_more_capacity_reduces_eue_common_random_numbers():
 l,_,_=synthetic_profiles(720,2); a=simulate_fleet(l,[100]*10,[.03]*10,trials=100,seed=4); b=simulate_fleet(l,[100]*15,[.03]*15,trials=100,seed=4); assert b['eue_mwh_per_year']<=a['eue_mwh_per_year']
def test_invalid_for_rejected():
 l,_,_=synthetic_profiles(24,1)
 try: simulate_fleet(l,[100],[1.2])
 except ValueError:return
 raise AssertionError('expected ValueError')
def test_elcc_nonnegative_and_bounded():
 l,s,_=synthetic_profiles(720,5); r=elcc_bisection_fleet(l,fleet(),{'solar_cf':s,'solar_mw':300},trials=100,seed=8,tol_mw=5); assert 0<=r['elcc_mw']<=300
def test_added_resource_does_not_increase_eue():
 l,s,w=synthetic_profiles(8760,42); a=simulate_fleet(l,**fleet(),trials=100,seed=9); b=simulate_fleet(l,**fleet(),wind_cf=w,wind_mw=300,trials=100,seed=9); assert b['eue_mwh_per_year']<=a['eue_mwh_per_year']

def test_analytical_capacity_moments_match_documented_fleet():
 r=analytical_capacity_moments(**fleet()); assert abs(r['mean_available_mw']-1413.75)<1e-12; assert abs(r['std_available_mw']-63.89688959566029)<1e-10

def test_analytical_capacity_moments_reject_bad_inputs():
 try: analytical_capacity_moments([100,100],[.02])
 except ValueError:return
 raise AssertionError('expected ValueError')
