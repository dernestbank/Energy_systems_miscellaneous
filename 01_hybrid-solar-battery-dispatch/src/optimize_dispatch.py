"""Linear-program dispatch for the synthetic solar+BESS screening case.
Inputs are synthetic; this module is for reproducible mechanics, not a market-profit claim.
"""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import linprog
from dispatch import Battery, PRICES, SOLAR, EXPORT_LIMIT_MW, solar_only

@dataclass(frozen=True)
class OptimizationCase:
    curtailment_penalty_per_mwh: float = 20.0
    terminal_soc_mwh: float = 2.0
    allow_grid_charge: bool = True


def optimize(prices=PRICES, solar=SOLAR, battery=Battery(), case=OptimizationCase()):
    if len(prices) != len(solar):
        raise ValueError("price/solar length mismatch")
    n = len(prices)
    # Per hour variables: charge, discharge, soc_end, export, import, curtailment.
    nv = 6 * n
    def ix(h, k): return 6*h+k
    c = np.zeros(nv)
    for h, p in enumerate(prices):
        c[ix(h,0)] = battery.degradation_cost_per_mwh
        c[ix(h,1)] = battery.degradation_cost_per_mwh
        c[ix(h,3)] = -p
        c[ix(h,4)] = p
        c[ix(h,5)] = case.curtailment_penalty_per_mwh
    Aeq=[]; beq=[]
    for h, pv in enumerate(solar):
        # Site energy balance: PV + discharge + grid import = export + charge + curtailment.
        row=np.zeros(nv)
