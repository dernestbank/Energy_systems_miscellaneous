from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import math
import numpy as np
import pandas as pd
from scipy.optimize import milp, Bounds, LinearConstraint

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "opsd_time_series_60min_singleindex_2020-10-06.csv"
DERIVED = ROOT / "data" / "derived" / "de_lu_2019_complete_days.csv"

@dataclass(frozen=True)
class BatteryCase:
    power_mw: float = 2.0
    energy_mwh: float = 4.0
    eta_charge: float = 0.95
    eta_discharge: float = 0.95
    initial_soc_mwh: float = 2.0
    degradation_eur_per_mwh_throughput: float = 5.0
    export_limit_mw: float = 3.0
    pv_nameplate_mw: float = 4.5
    import_limit_mw: float = 2.0

    def validate(self):
        if self.power_mw <= 0 or self.energy_mwh <= 0:
            raise ValueError("battery power/energy must be positive")
        if not (0 < self.eta_charge <= 1 and 0 < self.eta_discharge <= 1):
            raise ValueError("efficiencies must be in (0,1]")
        if not (0 <= self.initial_soc_mwh <= self.energy_mwh):
            raise ValueError("initial SOC outside energy bounds")
        if self.export_limit_mw <= 0 or self.pv_nameplate_mw <= 0:
            raise ValueError("export/PV ratings must be positive")
        if self.import_limit_mw < 0 or self.degradation_eur_per_mwh_throughput < 0:
            raise ValueError("import limit/degradation cost must be nonnegative")


def prepare_public_subset(raw_path=RAW, out_path=DERIVED):
    cols=["utc_timestamp","DE_LU_price_day_ahead","DE_solar_profile"]
    df=pd.read_csv(raw_path,usecols=cols,parse_dates=["utc_timestamp"])
    x=df[(df.utc_timestamp >= "2019-01-01") & (df.utc_timestamp < "2020-01-01")].copy()
    x["date"]=x.utc_timestamp.dt.date.astype(str)
    qa=x.groupby("date").agg(
        rows=("utc_timestamp","size"),
        missing_price=("DE_LU_price_day_ahead",lambda s:int(s.isna().sum())),
        missing_solar=("DE_solar_profile",lambda s:int(s.isna().sum())),
    )
    good=qa[(qa.rows==24)&(qa.missing_price==0)&(qa.missing_solar==0)].index
    y=x[x.date.isin(good)].copy()
    if len(good) != 362 or len(y) != 362*24:
        raise AssertionError(f"unexpected complete-day count: {len(good)} days / {len(y)} rows")
    if y[["DE_LU_price_day_ahead","DE_solar_profile"]].isna().any().any():
        raise AssertionError("missing values remain")
    if not y["DE_solar_profile"].between(0,1).all():
        raise AssertionError("solar profile outside 0..1")
    out_path=Path(out_path)
    out_path.parent.mkdir(parents=True,exist_ok=True)
    y.to_csv(out_path,index=False)
    return y,qa


def solar_only_day(prices, solar_mw, export_limit_mw=3.0):
    prices=np.asarray(prices,float); solar=np.asarray(solar_mw,float)
    if len(prices)!=24 or len(solar)!=24:
        raise ValueError("daily vectors must have 24 hours")
    # Merchant-energy basis: discretionary curtailment is allowed at negative prices.
    export=np.where(prices>=0,np.minimum(solar,export_limit_mw),0.0)
    curtailed=solar-export
    return {
        "market_revenue_eur":float(np.dot(prices,export)),
        "net_revenue_eur":float(np.dot(prices,export)),
        "curtailment_mwh":float(curtailed.sum()),
        "export_mwh":float(export.sum()),
        "throughput_mwh":0.0,
    }


def optimize_day(prices, solar_mw, case=BatteryCase(), allow_grid_charge=False):
    case.validate()
    p=np.asarray(prices,float); pv=np.asarray(solar_mw,float)
    if len(p)!=24 or len(pv)!=24 or not np.isfinite(p).all() or not np.isfinite(pv).all():
        raise ValueError("prices and solar must be finite 24-hour vectors")
    if (pv<0).any():
        raise ValueError("solar cannot be negative")
    n=24; k=6; nv=n*k
    def ix(h,j): return h*k+j
    # variables: charge, discharge, soc_end, net_grid(+export/-import), curtailment, charge_mode_binary
    c=np.zeros(nv)
    integrality=np.zeros(nv,dtype=int)
    lb=np.zeros(nv); ub=np.full(nv,np.inf)
    for h in range(n):
        c[ix(h,0)]=case.degradation_eur_per_mwh_throughput
        c[ix(h,1)]=case.degradation_eur_per_mwh_throughput
        c[ix(h,3)]=-p[h]
        ub[ix(h,0)]=case.power_mw
        ub[ix(h,1)]=case.power_mw
        ub[ix(h,2)]=case.energy_mwh
        lb[ix(h,3)]=-case.import_limit_mw if allow_grid_charge else 0.0
        ub[ix(h,3)]=case.export_limit_mw
        ub[ix(h,4)]=pv[h] + case.power_mw
        ub[ix(h,5)]=1.0
        integrality[ix(h,5)]=1

    eq=[]; rhs=[]
    for h in range(n):
        row=np.zeros(nv)
        # PV + discharge = charge + grid_exchange + curtailment
        row[ix(h,0)]=1; row[ix(h,1)]=-1; row[ix(h,3)]=1; row[ix(h,4)]=1
        eq.append(row); rhs.append(pv[h])
        row=np.zeros(nv)
        row[ix(h,0)]=-case.eta_charge
        row[ix(h,1)]=1/case.eta_discharge
        row[ix(h,2)]=1
        if h:
            row[ix(h-1,2)]=-1; rhs_soc=0.0
        else:
            rhs_soc=case.initial_soc_mwh
        eq.append(row); rhs.append(rhs_soc)
    row=np.zeros(nv); row[ix(23,2)]=1
    eq.append(row); rhs.append(case.initial_soc_mwh)

    A=[]; lo=[]; hi=[]
    for h in range(n):
        # charge <= P*z
        row=np.zeros(nv); row[ix(h,0)]=1; row[ix(h,5)]=-case.power_mw
        A.append(row); lo.append(-np.inf); hi.append(0.0)
        # discharge <= P*(1-z) => discharge + P*z <= P
        row=np.zeros(nv); row[ix(h,1)]=1; row[ix(h,5)]=case.power_mw
        A.append(row); lo.append(-np.inf); hi.append(case.power_mw)

    constraints=[
        LinearConstraint(np.vstack(eq),np.asarray(rhs),np.asarray(rhs)),
        LinearConstraint(np.vstack(A),np.asarray(lo),np.asarray(hi)),
    ]
    res=milp(c,integrality=integrality,bounds=Bounds(lb,ub),constraints=constraints,
             options={"time_limit":30})
    if not res.success:
        raise RuntimeError(f"MILP failed: {res.message}")
    rows=[]
    for h in range(n):
        charge,discharge,soc,grid,curtail,z=res.x[h*k:(h+1)*k]
        rows.append({
            "hour":h,"price_eur_mwh":p[h],"solar_mw":pv[h],
            "charge_mw":charge,"discharge_mw":discharge,"soc_mwh":soc,
            "grid_mw":grid,"curtailment_mw":curtail,"charge_mode":z,
        })
    market=float(sum(r["price_eur_mwh"]*r["grid_mw"] for r in rows))
    throughput=float(sum(r["charge_mw"]+r["discharge_mw"] for r in rows))
    degradation=throughput*case.degradation_eur_per_mwh_throughput
    return {
        "solver_status":res.message,
        "market_revenue_eur":market,
        "degradation_cost_eur":degradation,
        "net_revenue_eur":market-degradation,
        "curtailment_mwh":float(sum(r["curtailment_mw"] for r in rows)),
        "export_mwh":float(sum(max(0,r["grid_mw"]) for r in rows)),
        "import_mwh":float(sum(max(0,-r["grid_mw"]) for r in rows)),
        "throughput_mwh":throughput,
        "equivalent_full_cycles":throughput/(2*case.energy_mwh),
        "terminal_soc_mwh":rows[-1]["soc_mwh"],
        "rows":rows,
    }


def _daily_inputs(df,case):
    for date,g in df.groupby("date",sort=True):
        g=g.sort_values("utc_timestamp")
        if len(g)!=24:
            continue
        p=g["DE_LU_price_day_ahead"].to_numpy(float)
        solar=g["DE_solar_profile"].to_numpy(float)*case.pv_nameplate_mw
        yield str(date),p,solar


def annual_study(df=None,case=BatteryCase()):
    if df is None:
        df=pd.read_csv(DERIVED,parse_dates=["utc_timestamp"])
    daily=[]
    for date,p,pv in _daily_inputs(df,case):
        s=solar_only_day(p,pv,case.export_limit_mw)
        co=optimize_day(p,pv,case,False)
        merchant=optimize_day(p,pv,case,True)
        daily.append({
            "date":date,
            "solar_only_net_eur":s["net_revenue_eur"],
            "solar_only_curtail_mwh":s["curtailment_mwh"],
            "colocated_net_eur":co["net_revenue_eur"],
            "colocated_curtail_mwh":co["curtailment_mwh"],
            "colocated_throughput_mwh":co["throughput_mwh"],
            "colocated_cycles":co["equivalent_full_cycles"],
            "merchant_net_eur":merchant["net_revenue_eur"],
            "merchant_import_mwh":merchant["import_mwh"],
            "merchant_throughput_mwh":merchant["throughput_mwh"],
        })
    d=pd.DataFrame(daily)
    if len(d)!=362:
        raise AssertionError(f"expected 362 complete days, got {len(d)}")
    summary={
        "days":int(len(d)),
        "solar_only_net_eur":float(d.solar_only_net_eur.sum()),
        "colocated_net_eur":float(d.colocated_net_eur.sum()),
        "merchant_net_eur":float(d.merchant_net_eur.sum()),
        "colocated_uplift_eur":float((d.colocated_net_eur-d.solar_only_net_eur).sum()),
        "merchant_increment_vs_colocated_eur":float((d.merchant_net_eur-d.colocated_net_eur).sum()),
        "solar_only_curtailment_mwh":float(d.solar_only_curtail_mwh.sum()),
        "colocated_curtailment_mwh":float(d.colocated_curtail_mwh.sum()),
        "curtailment_reduction_mwh":float((d.solar_only_curtail_mwh-d.colocated_curtail_mwh).sum()),
        "curtailment_reduction_pct":float(100*(d.solar_only_curtail_mwh.sum()-d.colocated_curtail_mwh.sum())/d.solar_only_curtail_mwh.sum()),
        "colocated_throughput_mwh":float(d.colocated_throughput_mwh.sum()),
        "colocated_equivalent_full_cycles":float(d.colocated_cycles.sum()),
        "median_daily_colocated_uplift_eur":float((d.colocated_net_eur-d.solar_only_net_eur).median()),
        "days_colocated_uplift_positive":int(((d.colocated_net_eur-d.solar_only_net_eur)>1e-6).sum()),
    }
    return d,summary


def realize_with_recourse(prices, actual_solar, scheduled, case=BatteryCase(),
                           imbalance_penalty_eur_per_mwh=100.0):
    """Re-optimize physical realization against actual PV while penalizing deviation
    from the day-ahead grid schedule. Terminal SOC remains energy-neutral.
    """
    case.validate()
    p=np.asarray(prices,float); pv=np.asarray(actual_solar,float)
    if len(p)!=24 or len(pv)!=24:
        raise ValueError("daily vectors must have 24 hours")
    scheduled_grid=np.asarray([r["grid_mw"] for r in scheduled["rows"]],float)
    n=24; k=8; nv=n*k
    def ix(h,j): return h*k+j
    # charge, discharge, soc, grid, curtailment, mode_binary, imbalance_pos, imbalance_neg
    c=np.zeros(nv); integ=np.zeros(nv,dtype=int)
    lb=np.zeros(nv); ub=np.full(nv,np.inf)
    for h in range(n):
        c[ix(h,0)]=case.degradation_eur_per_mwh_throughput
        c[ix(h,1)]=case.degradation_eur_per_mwh_throughput
        c[ix(h,3)]=-p[h]
        c[ix(h,6)]=imbalance_penalty_eur_per_mwh
        c[ix(h,7)]=imbalance_penalty_eur_per_mwh
        ub[ix(h,0)]=case.power_mw; ub[ix(h,1)]=case.power_mw
        ub[ix(h,2)]=case.energy_mwh
        lb[ix(h,3)]=0.0; ub[ix(h,3)]=case.export_limit_mw
        ub[ix(h,4)]=pv[h]+case.power_mw
        ub[ix(h,5)]=1.0; integ[ix(h,5)]=1

    eq=[]; rhs=[]
    for h in range(n):
        row=np.zeros(nv)
        row[ix(h,0)]=1; row[ix(h,1)]=-1; row[ix(h,3)]=1; row[ix(h,4)]=1
        eq.append(row); rhs.append(pv[h])

        row=np.zeros(nv)
        row[ix(h,0)]=-case.eta_charge; row[ix(h,1)]=1/case.eta_discharge; row[ix(h,2)]=1
        if h:
            row[ix(h-1,2)]=-1; rs=0.0
        else:
            rs=case.initial_soc_mwh
        eq.append(row); rhs.append(rs)

        # actual grid - scheduled grid = imbalance_pos - imbalance_neg
        row=np.zeros(nv)
        row[ix(h,3)]=1; row[ix(h,6)]=-1; row[ix(h,7)]=1
        eq.append(row); rhs.append(scheduled_grid[h])

    row=np.zeros(nv); row[ix(23,2)]=1
    eq.append(row); rhs.append(case.initial_soc_mwh)

    A=[]; lo=[]; hi=[]
    for h in range(n):
        row=np.zeros(nv); row[ix(h,0)]=1; row[ix(h,5)]=-case.power_mw
        A.append(row); lo.append(-np.inf); hi.append(0)
        row=np.zeros(nv); row[ix(h,1)]=1; row[ix(h,5)]=case.power_mw
        A.append(row); lo.append(-np.inf); hi.append(case.power_mw)

    res=milp(c,integrality=integ,bounds=Bounds(lb,ub),constraints=[
        LinearConstraint(np.vstack(eq),np.asarray(rhs),np.asarray(rhs)),
        LinearConstraint(np.vstack(A),np.asarray(lo),np.asarray(hi)),
    ],options={"time_limit":30})
    if not res.success:
        raise RuntimeError(f"recourse MILP failed: {res.message}")

    rows=[]; market=throughput=curt=imb=0.0
    for h in range(n):
        ch,dis,soc,grid,q,z,ip,ineg=res.x[h*k:(h+1)*k]
        market += p[h]*grid
        throughput += ch+dis
        curt += q
        imb += ip+ineg
        rows.append({"hour":h,"charge_mw":ch,"discharge_mw":dis,"soc_mwh":soc,
                     "grid_mw":grid,"curtailment_mw":q,"imbalance_mw":ip+ineg})
    deg=throughput*case.degradation_eur_per_mwh_throughput
    imb_cost=imb*imbalance_penalty_eur_per_mwh
    return {
        "market_revenue_eur":market,
        "degradation_cost_eur":deg,
        "imbalance_cost_eur":imb_cost,
        "realized_net_value_eur":market-deg-imb_cost,
        "imbalance_mwh":imb,
        "curtailment_mwh":curt,
        "throughput_mwh":throughput,
        "terminal_soc_mwh":rows[-1]["soc_mwh"],
        "rows":rows,
    }


def forecast_bias_study(df=None,case=BatteryCase(),biases=(-.20,-.10,0,.10,.20),
                        imbalance_penalty_eur_per_mwh=100.0):
    if df is None:
        df=pd.read_csv(DERIVED,parse_dates=["utc_timestamp"])
    out=[]
    for bias in biases:
        val=[]; imb=[]; curt=[]
        for _,p,pv in _daily_inputs(df,case):
            forecast=np.clip(pv*(1+bias),0,case.pv_nameplate_mw)
            sched=optimize_day(p,forecast,case,False)
            realized=realize_with_recourse(p,pv,sched,case,imbalance_penalty_eur_per_mwh)
            val.append(realized["realized_net_value_eur"])
            imb.append(realized["imbalance_mwh"])
            curt.append(realized["curtailment_mwh"])
            if abs(realized["terminal_soc_mwh"]-case.initial_soc_mwh)>1e-6:
                raise AssertionError("recourse terminal SOC drift")
        out.append({
            "solar_forecast_bias":bias,
            "realized_net_value_eur":float(sum(val)),
            "imbalance_mwh":float(sum(imb)),
            "imbalance_penalty_eur_per_mwh":imbalance_penalty_eur_per_mwh,
            "realized_curtailment_mwh":float(sum(curt)),
        })
    base=next(r for r in out if abs(r["solar_forecast_bias"])<1e-12)
    for r in out:
        r["value_loss_vs_perfect_eur"]=base["realized_net_value_eur"]-r["realized_net_value_eur"]
    return pd.DataFrame(out)


def breakeven_capex_eur(annual_uplift_eur,years=15,discount_rate=.07,fom_fraction_of_capex=.025):
    if annual_uplift_eur < 0 or years <= 0 or discount_rate < 0 or fom_fraction_of_capex < 0:
        raise ValueError("invalid breakeven inputs")
    annuity=sum(1/(1+discount_rate)**t for t in range(1,years+1))
    return annual_uplift_eur*annuity/(1+fom_fraction_of_capex*annuity)
