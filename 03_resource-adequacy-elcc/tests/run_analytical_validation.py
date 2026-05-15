import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"src"))
from reliability import analytical_capacity_moments

fleet={"unit_capacities_mw":[100]*10+[150]*3,"forced_outage_rates":[.025]*13}
r=analytical_capacity_moments(**fleet)
assert abs(r["mean_available_mw"]-1413.75)<1e-12
assert abs(r["std_available_mw"]-63.89688959566029)<1e-10
try:
    analytical_capacity_moments([100,100],[.02])
except ValueError:
    invalid_ok=True
else:
    invalid_ok=False
assert invalid_ok
print(f"ANALYTICAL_MEAN_MW={r['mean_available_mw']:.6f}")
print(f"ANALYTICAL_STD_MW={r['std_available_mw']:.6f}")
print("ANALYTICAL_ASSERTS_PASS=True")
