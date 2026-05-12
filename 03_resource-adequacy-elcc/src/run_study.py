import json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from reliability import synthetic_profiles,simulate_fleet,elcc_bisection_fleet
load,solar,wind=synthetic_profiles(8760,42)
# Synthetic diversified fleet: 10 x 100 MW + 3 x 150 MW = 1450 MW.
base={'unit_capacities_mw':[100]*10+[150]*3,'forced_outage_rates':[0.025]*13}
cases={'firm_only':{},'plus_300mw_solar':{'solar_cf':solar,'solar_mw':300},'plus_300mw_wind':{'wind_cf':wind,'wind_mw':300},'plus_300mw_solar_300mw_wind':{'solar_cf':solar,'solar_mw':300,'wind_cf':wind,'wind_mw':300}}
results={'input_label':'SYNTHETIC METHOD-DEVELOPMENT CASE','fleet':base}
for name,kw in cases.items(): results[name]=simulate_fleet(load,trials=1000,seed=11,**base,**kw)
results['solar_elcc']=elcc_bisection_fleet(load,base,{'solar_cf':solar,'solar_mw':300},trials=1000,seed=11,tol_mw=1)
results['wind_elcc']=elcc_bisection_fleet(load,base,{'wind_cf':wind,'wind_mw':300},trials=1000,seed=11,tol_mw=1)
results['convergence']={}
for trials in [100,250,500,1000]:
    results['convergence'][str(trials)]=simulate_fleet(load,trials=trials,seed=19,**base)
out=Path(__file__).parents[1]/'artifacts'/'synthetic_ra_summary.json'; out.write_text(json.dumps(results,indent=2)); print(json.dumps(results,indent=2))
