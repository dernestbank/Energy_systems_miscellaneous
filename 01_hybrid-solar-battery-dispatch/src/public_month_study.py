"""Research-grade August 2025 NYISO Capital Zone + NASA POWER hybrid solar/BESS study.

Public inputs:
- NYISO Day-Ahead Market zonal LBMP archive, Capital zone (CAPITL), August 2025.
- NASA POWER hourly ALLSKY_SFC_SW_DWN at 42.65 N, -73.75 E, August 2025.

The irradiance-to-PV conversion is an explicit engineering proxy, not a bankable PV model.
"""
from dataclasses import dataclass, replace
from pathlib import Path
import csv, re, json
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

@dataclass(frozen=True)
class Plant:
    pv_dc_mw: float = 7.5
    pv_ac_limit_mw: float = 5.0
    system_loss_fraction: float = 0.14
    inverter_efficiency: float = 0.96
    export_limit_mw: float = 3.0
    battery_power_mw: float = 2.0
    battery_energy_mwh: float = 4.0
    eta_charge: float = 0.95
    eta_discharge: float = 0.95
    initial_soc_mwh: float = 2.0
    terminal_soc_mwh: float = 2.0
    degradation_cost_per_mwh: float = 5.0
    curtailment_penalty_per_mwh: float = 0.0


def parse_nasa_month(path=RAW / "nasa_power_albany_202508.csv"):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.startswith("YEAR,"))
    except StopIteration as exc:
        raise ValueError("NASA CSV data header not found") from exc
    rows = list(csv.DictReader(lines[start:]))
    out = {}
    for r in rows:
        key = f"{int(r['YEAR']):04d}-{int(r['MO']):02d}-{int(r['DY']):02d}"
        val = float(r["ALLSKY_SFC_SW_DWN"])
        if val <= -900:
            raise ValueError(f"missing NASA irradiance at {key} hour {r['HR']}")
        out.setdefault(key, []).append(val)
    if len(out) != 31 or any(len(v) != 24 for v in out.values()):
        raise ValueError("NASA month must contain 31 complete 24-hour days")
    return out


def parse_nyiso_prices(raw_dir=RAW / "nyiso_202508_daily", zone="CAPITL"):
    out = {}
    for p in sorted(Path(raw_dir).glob("202508*damlbmp_zone.csv")):
        m = re.search(r"(202508\d{2})", p.name)
        if not m:
            continue
        d = m.group(1)
        key = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
        rows = list(csv.DictReader(p.open(encoding="utf-8-sig", newline="")))
        vals = [float(r["LBMP ($/MWHr)"]) for r in rows if r["Name"].strip() == zone]
        if len(vals) != 24:
            raise ValueError(f"NYISO {key} {zone}: expected 24 prices, got {len(vals)}")
        out[key] = vals
    if len(out) != 31:
        raise ValueError(f"NYISO month expected 31 days, got {len(out)}")
    return out


def irradiance_to_pv(wh_m2, plant=Plant()):
    arr = np.asarray(wh_m2, dtype=float)
    if np.any(arr < 0):
        raise ValueError("irradiance must be nonnegative")
    # Hourly Wh/m2 averaged over one hour is numerically W/m2.
    if not 0 <= plant.system_loss_fraction < 1 or not 0 < plant.inverter_efficiency <= 1:
        raise ValueError('invalid PV loss/efficiency assumptions')
    raw = plant.pv_dc_mw * (arr / 1000.0) * (1-plant.system_loss_fraction) * plant.inverter_efficiency
    return np.minimum(raw, plant.pv_ac_limit_mw)


def solar_only(prices, pv, plant=Plant()):
    p = np.asarray(prices, float); s = np.asarray(pv, float)
    export = np.minimum(s, plant.export_limit_mw)
    curtail = np.maximum(s - plant.export_limit_mw, 0)
    return {
        "revenue_usd": float(np.dot(p, export)),
        "curtailment_mwh": float(curtail.sum()),
        "export_mwh": float(export.sum()),
    }


def optimize_day(prices, pv, plant=Plant(), allow_grid_charge=False):
    prices = np.asarray(prices, float); pv = np.asarray(pv, float)
    if prices.shape != (24,) or pv.shape != (24,):
        raise ValueError("prices and pv must each have 24 hourly values")
    if np.any(pv < 0):
        raise ValueError("PV must be nonnegative")
    # Variables/hour: charge, discharge, soc, export, import, curtail, b_charge, b_discharge, b_export, b_import.
    n=24; k=10; nv=n*k
    def ix(h,j): return h*k+j
    c=np.zeros(nv)
    integ=np.zeros(nv, dtype=int)
    lb=np.zeros(nv); ub=np.full(nv, np.inf)
    for h,price in enumerate(prices):
        c[ix(h,0)] = plant.degradation_cost_per_mwh
        c[ix(h,1)] = plant.degradation_cost_per_mwh
        c[ix(h,3)] = -price
        c[ix(h,4)] = price
        c[ix(h,5)] = plant.curtailment_penalty_per_mwh
        ub[ix(h,0)] = plant.battery_power_mw
        ub[ix(h,1)] = plant.battery_power_mw
        ub[ix(h,2)] = plant.battery_energy_mwh
        ub[ix(h,3)] = plant.export_limit_mw
        ub[ix(h,4)] = plant.battery_power_mw if allow_grid_charge else 0.0
        ub[ix(h,5)] = max(float(pv[h]), plant.pv_ac_limit_mw)
        for j in (6,7,8,9):
            ub[ix(h,j)] = 1.0; integ[ix(h,j)] = 1
    rows=[]; lo=[]; hi=[]
    for h in range(n):
        # energy balance: PV + discharge + import = export + charge + curtail
        r=np.zeros(nv); r[ix(h,0)]=-1; r[ix(h,1)]=1; r[ix(h,3)]=-1; r[ix(h,4)]=1; r[ix(h,5)]=-1
        rows.append(r); lo.append(-pv[h]); hi.append(-pv[h])
        # SOC balance
        r=np.zeros(nv); r[ix(h,0)]=-plant.eta_charge; r[ix(h,1)]=1/plant.eta_discharge; r[ix(h,2)]=1
        if h:
            r[ix(h-1,2)] = -1; rhs=0.0
        else:
            rhs=plant.initial_soc_mwh
        rows.append(r); lo.append(rhs); hi.append(rhs)
        # charge <= P*b_charge; discharge <= P*b_discharge
        r=np.zeros(nv); r[ix(h,0)]=1; r[ix(h,6)]=-plant.battery_power_mw
        rows.append(r); lo.append(-np.inf); hi.append(0)
        r=np.zeros(nv); r[ix(h,1)]=1; r[ix(h,7)]=-plant.battery_power_mw
        rows.append(r); lo.append(-np.inf); hi.append(0)
        # mutually exclusive battery mode
        r=np.zeros(nv); r[ix(h,6)]=1; r[ix(h,7)]=1
        rows.append(r); lo.append(-np.inf); hi.append(1)
        # export/import mode exclusivity
        r=np.zeros(nv); r[ix(h,3)]=1; r[ix(h,8)]=-plant.export_limit_mw
        rows.append(r); lo.append(-np.inf); hi.append(0)
        r=np.zeros(nv); r[ix(h,4)]=1; r[ix(h,9)]=-plant.battery_power_mw
        rows.append(r); lo.append(-np.inf); hi.append(0)
        r=np.zeros(nv); r[ix(h,8)]=1; r[ix(h,9)]=1
        rows.append(r); lo.append(-np.inf); hi.append(1)
    # terminal SOC equality
    r=np.zeros(nv); r[ix(23,2)]=1
    rows.append(r); lo.append(plant.terminal_soc_mwh); hi.append(plant.terminal_soc_mwh)
    cons=LinearConstraint(np.vstack(rows), np.array(lo), np.array(hi))
    res=milp(c,integrality=integ,bounds=Bounds(lb,ub),constraints=cons,options={"time_limit":30})
    if not res.success:
        raise RuntimeError(f"MILP failed: {res.message}")
    x=res.x.reshape(n,k)
    charge=x[:,0]; discharge=x[:,1]; soc=x[:,2]; export=x[:,3]; imp=x[:,4]; curtail=x[:,5]
    revenue=float(np.dot(prices, export-imp) - plant.degradation_cost_per_mwh*np.sum(charge+discharge))
    return {
      "revenue_usd":revenue,"curtailment_mwh":float(curtail.sum()),"export_mwh":float(export.sum()),
      "import_mwh":float(imp.sum()),"charge_mwh":float(charge.sum()),"discharge_mwh":float(discharge.sum()),
      "final_soc_mwh":float(soc[-1]),"solver_message":res.message,
      "charge":charge,"discharge":discharge,"soc":soc,"export":export,"import":imp,"curtail":curtail,
    }


def forecast_schedule_realization(prices, actual_pv, forecast_pv, plant=Plant()):
    sched=optimize_day(prices, forecast_pv, plant, allow_grid_charge=False)
    charge=sched["charge"]; discharge=sched["discharge"]
    net=np.asarray(actual_pv)+discharge-charge
    export=np.minimum(np.maximum(net,0),plant.export_limit_mw)
    imp=np.maximum(-net,0)
    curtail=np.maximum(net-plant.export_limit_mw,0)
    same_price_proxy=float(np.dot(prices,export-imp)-plant.degradation_cost_per_mwh*np.sum(charge+discharge))
    return {"same_price_revenue_proxy_usd":same_price_proxy,"unintended_import_mwh":float(imp.sum()),
            "curtailment_mwh":float(curtail.sum()),"realized_export_mwh":float(export.sum())}


def run_month(plant=Plant()):
    irr=parse_nasa_month(); prices=parse_nyiso_prices()
    days=[]
    for date in sorted(prices):
        pv=irradiance_to_pv(irr[date],plant)
        base=solar_only(prices[date],pv,plant)
        ren=optimize_day(prices[date],pv,plant,False)
        grid=optimize_day(prices[date],pv,plant,True)
        row={"date":date,"solar_only_revenue_usd":base["revenue_usd"],"solar_only_curtailment_mwh":base["curtailment_mwh"],
             "renewable_only_revenue_usd":ren["revenue_usd"],"renewable_only_curtailment_mwh":ren["curtailment_mwh"],
             "renewable_only_uplift_usd":ren["revenue_usd"]-base["revenue_usd"],"grid_charge_revenue_usd":grid["revenue_usd"],
             "grid_charge_uplift_usd":grid["revenue_usd"]-base["revenue_usd"],"pv_mwh":float(pv.sum()),
             "price_min":float(min(prices[date])),"price_max":float(max(prices[date]))}
        days.append(row)
    return days


def study_outputs():
    days=run_month()
    # degradation sensitivity
    degradation=[]
    for cost in (0,5,15,30,60):
        p=replace(Plant(),degradation_cost_per_mwh=cost)
        d=run_month(p)
        degradation.append({"degradation_cost_usd_per_mwh":cost,
            "monthly_renewable_only_uplift_usd":float(sum(r["renewable_only_uplift_usd"] for r in d)),
            "monthly_grid_charge_uplift_usd":float(sum(r["grid_charge_uplift_usd"] for r in d))})
    # controlled forecast-bias study on each day; evaluate the fixed renewable-only schedule on actual solar.
    irr=parse_nasa_month(); prices=parse_nyiso_prices(); frows=[]
    for bias in (-.20,-.10,.10,.20):
        vals=[]; imports=[]
        for date in sorted(prices):
            actual=irradiance_to_pv(irr[date]); forecast=np.maximum(actual*(1+bias),0)
            r=forecast_schedule_realization(prices[date],actual,forecast)
            vals.append(r["same_price_revenue_proxy_usd"]); imports.append(r["unintended_import_mwh"])
        frows.append({"solar_forecast_bias":bias,"monthly_same_price_revenue_proxy_usd":float(sum(vals)),
                      "monthly_unintended_import_mwh":float(sum(imports))})
    return days,degradation,frows

if __name__ == "__main__":
    days,degradation,forecast=study_outputs()
    summary={
      "days":len(days),
      "monthly_solar_only_revenue_usd":sum(r["solar_only_revenue_usd"] for r in days),
      "monthly_renewable_only_revenue_usd":sum(r["renewable_only_revenue_usd"] for r in days),
      "monthly_renewable_only_uplift_usd":sum(r["renewable_only_uplift_usd"] for r in days),
      "monthly_grid_charge_revenue_usd":sum(r["grid_charge_revenue_usd"] for r in days),
      "monthly_grid_charge_uplift_usd":sum(r["grid_charge_uplift_usd"] for r in days),
      "solar_only_curtailment_mwh":sum(r["solar_only_curtailment_mwh"] for r in days),
      "renewable_only_curtailment_mwh":sum(r["renewable_only_curtailment_mwh"] for r in days),
      "total_pv_proxy_mwh":sum(r["pv_mwh"] for r in days),
      "degradation_sensitivity":degradation,
      "forecast_bias":forecast,
    }
    print(json.dumps(summary,indent=2))
