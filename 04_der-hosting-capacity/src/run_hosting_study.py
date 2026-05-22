from pathlib import Path
import csv,json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from hosting_capacity import hosting_sweep,evaluate,pv_command,storage_command,ev_command

cases={
 "unity_pf":hosting_sweep(pf=1.0),
 "absorbing_vars_pf_minus_0_95":hosting_sweep(pf=-0.95,max_kw=6000),
 "bess_charging_500kw":hosting_sweep(pf=1.0,storage_charge_kw=500),
 "ev_load_500kw":hosting_sweep(pf=1.0,ev_kw=500),
