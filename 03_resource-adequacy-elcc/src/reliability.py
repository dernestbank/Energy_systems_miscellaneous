"""Transparent single-area resource-adequacy screening model.

All default/demo inputs are synthetic. Outputs are calculated, not empirical claims.
"""
from __future__ import annotations
import numpy as np


def synthetic_profiles(hours: int = 8760, seed: int = 42):
    rng = np.random.default_rng(seed); t=np.arange(hours); hod=t%24; doy=(t//24)%365
    seasonal=1.0+0.12*np.cos(2*np.pi*(doy-205)/365); daily=1.0+0.10*np.cos(2*np.pi*(hod-18)/24)
    load=np.maximum(1000.0*seasonal*daily+rng.normal(0,25,hours),650.0)
    solar_shape=np.maximum(0.0,np.sin(np.pi*(hod-6)/12)); solar_season=0.78+0.22*np.cos(2*np.pi*(doy-172)/365)
    solar_cf=np.clip(solar_shape*solar_season,0,1)
    wind_cf=np.clip(0.38+0.12*np.sin(2*np.pi*t/(24*5.7))+rng.normal(0,0.10,hours),0,0.9)
    return load,solar_cf,wind_cf


def analytical_capacity_moments(unit_capacities_mw, forced_outage_rates):
    """Analytical mean/std of available capacity for independent two-state units."""
    caps=np.asarray(unit_capacities_mw,float); fors=np.asarray(forced_outage_rates,float)
    if caps.ndim!=1 or len(caps)==0 or len(caps)!=len(fors): raise ValueError("unit arrays must be nonempty and equal length")
    if np.any(caps<0) or np.any((fors<0)|(fors>=1)): raise ValueError("invalid fleet")
    mean=float(np.sum(caps*(1.0-fors)))
    variance=float(np.sum((caps**2)*fors*(1.0-fors)))
    return {"mean_available_mw":mean,"std_available_mw":float(np.sqrt(variance))}


def _vg(n, solar_cf=None, solar_mw=0.0, wind_cf=None, wind_mw=0.0):
    g=np.zeros(n)
    if solar_cf is not None: g += solar_mw*np.asarray(solar_cf,float)
    if wind_cf is not None: g += wind_mw*np.asarray(wind_cf,float)
    return g


def simulate_fleet(load, unit_capacities_mw, forced_outage_rates, solar_cf=None, solar_mw=0.0,
                   wind_cf=None, wind_mw=0.0, trials=1000, seed=1):
    """Monte Carlo adequacy screen with independent hourly two-state generating units.

    This improves capacity-outage granularity versus a single fleet block but intentionally
    omits outage-duration chronology and maintenance. LOLE is expected days/year with at
    least one shortfall hour; EUE is expected unserved MWh/year.
    """
    load=np.asarray(load,float); caps=np.asarray(unit_capacities_mw,float); fors=np.asarray(forced_outage_rates,float)
    if caps.ndim!=1 or len(caps)==0 or len(caps)!=len(fors): raise ValueError('unit arrays must be nonempty and equal length')
    if np.any(caps<0) or np.any((fors<0)|(fors>=1)) or trials<1: raise ValueError('invalid fleet/trials')
    n=len(load); vg=_vg(n,solar_cf,solar_mw,wind_cf,wind_mw); rng=np.random.default_rng(seed)
    lole=np.empty(trials); eue=np.empty(trials)
    for k in range(trials):
        available=np.zeros(n)
        for cap,fo in zip(caps,fors): available += cap*(rng.random(n)>=fo)
        deficit=np.maximum(load-(available+vg),0)
        lole[k]=np.unique(np.flatnonzero(deficit>0)//24).size; eue[k]=deficit.sum()
    return {'lole_days_per_year':float(lole.mean()),'eue_mwh_per_year':float(eue.mean()),
            'lole_se':float(lole.std(ddof=1)/np.sqrt(trials)) if trials>1 else 0.0,
            'eue_se':float(eue.std(ddof=1)/np.sqrt(trials)) if trials>1 else 0.0}


def elcc_bisection_fleet(load, base_kwargs, resource_kwargs, trials=1000, seed=7, tol_mw=1.0, max_iter=30):
    """Simplified EUE-matched ELCC using common random numbers."""
    base=simulate_fleet(load,trials=trials,seed=seed,**base_kwargs); augmented={**base_kwargs,**resource_kwargs}
    hi=max(resource_kwargs.get('solar_mw',0),resource_kwargs.get('wind_mw',0),1.0); lo=0.0
    for _ in range(max_iter):
        mid=(lo+hi)/2; r=simulate_fleet(load+mid,trials=trials,seed=seed,**augmented)
        if r['eue_mwh_per_year']<=base['eue_mwh_per_year']: lo=mid
        else: hi=mid
        if hi-lo<=tol_mw: break
    return {'elcc_mw':(lo+hi)/2,'base_eue_mwh_per_year':base['eue_mwh_per_year'],'tolerance_mw':tol_mw}

# Backward-compatible aggregate wrapper retained only for diagnostic comparison.
def simulate(load, firm_capacity_mw, forced_outage_rate, solar_cf=None, solar_mw=0.0, wind_cf=None, wind_mw=0.0, trials=1000, seed=1):
    return simulate_fleet(load,[firm_capacity_mw],[forced_outage_rate],solar_cf,solar_mw,wind_cf,wind_mw,trials,seed)

def elcc_bisection(load, base_kwargs, resource_kwargs, trials=2000, seed=7, tol_mw=1.0, max_iter=30):
    base={'unit_capacities_mw':[base_kwargs['firm_capacity_mw']], 'forced_outage_rates':[base_kwargs['forced_outage_rate']]}
    return elcc_bisection_fleet(load,base,resource_kwargs,trials,seed,tol_mw,max_iter)
