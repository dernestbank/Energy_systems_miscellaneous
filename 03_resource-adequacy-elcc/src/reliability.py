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
