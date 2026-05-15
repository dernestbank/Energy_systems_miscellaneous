from __future__ import annotations
import json
import sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from reliability import synthetic_profiles, simulate_fleet, elcc_bisection_fleet

CAPS=np.array([100.0]*10+[150.0]*3)
FORS=np.array([0.025]*13)
ANALYTICAL_MEAN=float(np.sum(CAPS*(1-FORS)))
ANALYTICAL_VAR=float(np.sum((CAPS**2)*FORS*(1-FORS)))
ANALYTICAL_STD=float(np.sqrt(ANALYTICAL_VAR))

# Predeclared validation gates.
MEAN_ABS_TOL_MW=0.50
STD_ABS_TOL_MW=0.50
RELIABILITY_TRIALS=500
SEEDS=[11,19,23,31,47]

def sample_capacity_moments(samples=500_000, seed=20260829, chunk=50_000):
    rng=np.random.default_rng(seed)
    n=0
    s1=0.0
    s2=0.0
    while n < samples:
        m=min(chunk,samples-n)
        states=rng.random((m,len(CAPS))) >= FORS
        available=states @ CAPS
        s1 += float(available.sum())
        s2 += float(np.square(available).sum())
        n += m
    mean=s1/n
    var=max(s2/n-mean**2,0.0)
    return {"samples":n,"mean_available_mw":mean,"std_available_mw":float(np.sqrt(var))}

def summarize(vals):
    a=np.asarray(vals,float)
    return {
        "mean":float(a.mean()),
        "std_across_seeds":float(a.std(ddof=1)),
        "min":float(a.min()),
        "max":float(a.max()),
        "cv":float(a.std(ddof=1)/a.mean()) if a.mean()!=0 else None,
    }

load,solar,wind=synthetic_profiles(8760,42)
base={"unit_capacities_mw":CAPS.tolist(),"forced_outage_rates":FORS.tolist()}

moments=sample_capacity_moments()
moments["analytical_mean_available_mw"]=ANALYTICAL_MEAN
moments["analytical_std_available_mw"]=ANALYTICAL_STD
moments["mean_abs_error_mw"]=abs(moments["mean_available_mw"]-ANALYTICAL_MEAN)
moments["std_abs_error_mw"]=abs(moments["std_available_mw"]-ANALYTICAL_STD)
moments["mean_gate_pass"]=moments["mean_abs_error_mw"] <= MEAN_ABS_TOL_MW
moments["std_gate_pass"]=moments["std_abs_error_mw"] <= STD_ABS_TOL_MW

runs=[]
for seed in SEEDS:
    r=simulate_fleet(load,trials=RELIABILITY_TRIALS,seed=seed,**base)
    runs.append({"seed":seed,**r})

lole=[r["lole_days_per_year"] for r in runs]
eue=[r["eue_mwh_per_year"] for r in runs]
stability={
    "trials_per_seed":RELIABILITY_TRIALS,
    "seeds":SEEDS,
    "runs":runs,
    "lole_days_per_year":summarize(lole),
    "eue_mwh_per_year":summarize(eue),
}

# ELCC stability is reported separately across three seeds because each value
# requires repeated common-random-number Monte Carlo solves.
elcc_runs=[]
for seed in [11,23,47]:
    solar_elcc=elcc_bisection_fleet(load,base,{"solar_cf":solar,"solar_mw":300},trials=500,seed=seed,tol_mw=1)
    wind_elcc=elcc_bisection_fleet(load,base,{"wind_cf":wind,"wind_mw":300},trials=500,seed=seed,tol_mw=1)
    elcc_runs.append({"seed":seed,"solar_elcc_mw":solar_elcc["elcc_mw"],"wind_elcc_mw":wind_elcc["elcc_mw"]})
elcc={
    "runs":elcc_runs,
    "solar_elcc_mw":summarize([r["solar_elcc_mw"] for r in elcc_runs]),
    "wind_elcc_mw":summarize([r["wind_elcc_mw"] for r in elcc_runs]),
}

out={
    "input_label":"SYNTHETIC METHOD-DEVELOPMENT CASE",
    "validation_gates":{
        "capacity_mean_abs_tolerance_mw":MEAN_ABS_TOL_MW,
        "capacity_std_abs_tolerance_mw":STD_ABS_TOL_MW,
    },
    "capacity_moment_reconciliation":moments,
    "multi_seed_reliability":stability,
    "multi_seed_elcc":elcc,
}
path=ROOT/"artifacts"/"stability_validation.json"
path.write_text(json.dumps(out,indent=2),encoding="utf-8")
print(json.dumps(out,indent=2))
if not (moments["mean_gate_pass"] and moments["std_gate_pass"]):
    raise SystemExit(2)
