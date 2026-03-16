import sys
sys.path.insert(0,r'D:\obsidian_notes\Course-notes\_Projects\02_Energy_Systems\01_hybrid-solar-battery-dispatch\src')
from dispatch import dispatch,solar_only,Battery

def test_soc_bounds():
    r=dispatch(); assert all(0<=x[5]<=4 for x in r['rows'])
def test_revenue_uplift():
    r=dispatch(); assert r['revenue_usd']>solar_only()[0]
def test_length_failure():
    try: dispatch(prices=[1],solar=[0,1]); assert False
    except ValueError: pass
def test_final_soc_nonnegative():
    assert dispatch()['final_soc_mwh']>=0

def run():
    tests=[test_soc_bounds,test_revenue_uplift,test_length_failure,test_final_soc_nonnegative]
    for t in tests: t(); print('PASS',t.__name__)
if __name__=='__main__': run()