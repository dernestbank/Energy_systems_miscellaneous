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
        row[ix(h,0)]=-1; row[ix(h,1)]=1; row[ix(h,3)]=-1; row[ix(h,4)]=1; row[ix(h,5)]=-1
        Aeq.append(row); beq.append(-pv)
        # SOC end = SOC previous + eta_c*charge - discharge/eta_d.
        row=np.zeros(nv)
        row[ix(h,0)]=-battery.eta_charge; row[ix(h,1)]=1/battery.eta_discharge; row[ix(h,2)]=1
        if h:
            row[ix(h-1,2)] = -1
            rhs=0
        else:
            rhs=battery.initial_soc_mwh
        Aeq.append(row); beq.append(rhs)
    row=np.zeros(nv); row[ix(n-1,2)]=1
    Aeq.append(row); beq.append(case.terminal_soc_mwh)
    bounds=[]
    for _ in range(n):
        bounds.extend([
            (0,battery.power_mw), (0,battery.power_mw), (0,battery.energy_mwh),
            (0,EXPORT_LIMIT_MW), (0,battery.power_mw if case.allow_grid_charge else 0), (0,None)
        ])
    res=linprog(c,A_eq=np.array(Aeq),b_eq=np.array(beq),bounds=bounds,method="highs")
    if not res.success:
        raise RuntimeError(f"optimization failed: {res.message}")
    rows=[]
    for h,(p,pv) in enumerate(zip(prices,solar)):
        vals=res.x[6*h:6*h+6]
        rows.append((h,p,pv,*vals))
    revenue=sum(r[6]*r[1]-r[7]*r[1]-(r[3]+r[4])*battery.degradation_cost_per_mwh for r in rows)
    curtail=sum(r[8] for r in rows)
    return {"solver_status":res.message,"objective_cost":res.fun,"revenue_usd":revenue,
            "curtailment_mwh":curtail,"final_soc_mwh":rows[-1][5],"rows":rows}


def forecast_sensitivity(errors=(-0.20,-0.10,0.0,0.10,0.20)):
    out=[]
    for e in errors:
        forecast=[max(0.0,s*(1+e)) for s in SOLAR]
        r=optimize(solar=forecast)
        out.append((e,r["revenue_usd"],r["curtailment_mwh"]))
    return out

if __name__ == "__main__":
    base=solar_only(); r=optimize()
    print(f"solver_status={r['solver_status']}")
    print(f"solar_only_revenue_usd={base[0]:.2f}")
    print(f"optimized_revenue_usd={r['revenue_usd']:.2f}")
    print(f"revenue_uplift_usd={r['revenue_usd']-base[0]:.2f}")
    print(f"optimized_curtailment_mwh={r['curtailment_mwh']:.3f}")
    print(f"terminal_soc_mwh={r['final_soc_mwh']:.3f}")
    print("forecast_sensitivity="+repr(forecast_sensitivity()))
