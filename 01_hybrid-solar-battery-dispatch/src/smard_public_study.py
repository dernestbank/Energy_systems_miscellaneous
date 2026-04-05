from __future__ import annotations
from pathlib import Path
from dataclasses import replace
import json
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"/"smard_2025_hourly_merged.csv"
ART=ROOT/"artifacts"
DER=ROOT/"data"/"derived"
ART.mkdir(exist_ok=True); DER.mkdir(exist_ok=True)

import sys
sys.path.insert(0,str(ROOT/"src"))
from public_data_study import BatteryCase, solar_only_day, optimize_day, realize_with_recourse

SOURCE_PV_PEAK_MWH_PER_H = 52132.25
PROXY_PV_NAMEPLATE_MW = 4.5
PV_SCALE_MW_PER_SOURCE_MWH = PROXY_PV_NAMEPLATE_MW / SOURCE_PV_PEAK_MWH_PER_H

CASE=BatteryCase(
    power_mw=2.0,
    energy_mwh=4.0,
    eta_charge=0.95,
    eta_discharge=0.95,
    initial_soc_mwh=2.0,
    degradation_eur_per_mwh_throughput=5.0,
    export_limit_mw=3.0,
    pv_nameplate_mw=PROXY_PV_NAMEPLATE_MW,
    import_limit_mw=2.0,
)

def load_smard(path=DATA):
    d=pd.read_csv(path,parse_dates=["timestamp_utc"])
    required={"timestamp_utc","pv_actual","pv_forecast","day_ahead_price"}
    miss=required-set(d.columns)
    if miss:
        raise ValueError(f"missing columns {sorted(miss)}")
    if len(d)!=8760 or d[list(required)].isna().any().any():
        raise ValueError("SMARD year must contain 8760 complete hourly rows")
    if d["timestamp_utc"].duplicated().any():
        raise ValueError("duplicate timestamps")
    d=d.sort_values("timestamp_utc").copy()
    d["date"]=d["timestamp_utc"].dt.date.astype(str)
    d["pv_actual_proxy_mw"]=np.clip(d["pv_actual"]*PV_SCALE_MW_PER_SOURCE_MWH,0,PROXY_PV_NAMEPLATE_MW)
    d["pv_forecast_proxy_mw"]=np.clip(d["pv_forecast"]*PV_SCALE_MW_PER_SOURCE_MWH,0,PROXY_PV_NAMEPLATE_MW)
    return d

def source_reconciliation(d):
    pv_sum_twh=float(d["pv_actual"].sum()/1e6)
    price_mean=float(d["day_ahead_price"].mean())
    neg=int((d["day_ahead_price"]<0).sum())
    err=d["pv_forecast"]-d["pv_actual"]
    daylight=d["pv_actual"]>100.0
    return {
        "rows":len(d),
        "pv_actual_sum_TWh":pv_sum_twh,
        "published_2025_solar_TWh_rounded":74.1,
        "solar_relative_diff_pct_vs_74p1":100*(pv_sum_twh-74.1)/74.1,
        "mean_day_ahead_price_eur_mwh":price_mean,
        "published_mean_day_ahead_price_eur_mwh":89.32,
        "price_mean_abs_diff":abs(price_mean-89.32),
        "negative_price_hours":neg,
        "published_negative_price_hours":573,
        "forecast_MAE_GW_all_hours":float(err.abs().mean()/1000),
        "forecast_RMSE_GW_all_hours":float(np.sqrt(np.mean(err**2))/1000),
        "forecast_wMAPE_pct_all_hours":float(100*err.abs().sum()/d["pv_actual"].sum()),
        "forecast_wMAPE_pct_daylight_proxy":float(100*err[daylight].abs().sum()/d.loc[daylight,"pv_actual"].sum()),
        "actual_peak_source_MWh_per_h":float(d["pv_actual"].max()),
        "proxy_scale_MW_per_source_MWh":PV_SCALE_MW_PER_SOURCE_MWH,
    }

def daily_groups(d):
    for date,g in d.groupby("date",sort=True):
        g=g.sort_values("timestamp_utc")
        if len(g)!=24:
            raise ValueError(f"{date} has {len(g)} rows")
        yield date,g

def analyze_year(case=CASE, deviation_penalty_eur_per_mwh=100.0):
    d=load_smard()
    rows=[]
    forecast_rows=[]
    for date,g in daily_groups(d):
        p=g["day_ahead_price"].to_numpy(float)
        actual=g["pv_actual_proxy_mw"].to_numpy(float)
        fcast=g["pv_forecast_proxy_mw"].to_numpy(float)

        solar=solar_only_day(p,actual,case.export_limit_mw)
        perfect=optimize_day(p,actual,case,False)

        # Official day-ahead forecast schedules the BESS; actual PV is then realized
        # with recourse and a hypothetical deviation penalty. This is a scenario,
        # not the German imbalance-settlement mechanism.
        fsched=optimize_day(p,fcast,case,False)
        freal=realize_with_recourse(
            p,actual,fsched,case,
            imbalance_penalty_eur_per_mwh=deviation_penalty_eur_per_mwh
        )

        # Same recourse formulation when scheduled on actual PV gives a numerical
        # perfect-forecast benchmark and should have near-zero imbalance.
        psched=optimize_day(p,actual,case,False)
        preal=realize_with_recourse(
            p,actual,psched,case,
            imbalance_penalty_eur_per_mwh=deviation_penalty_eur_per_mwh
        )

        rows.append({
            "date":date,
            "pv_proxy_mwh":float(actual.sum()),
            "solar_only_net_eur":solar["net_revenue_eur"],
            "solar_only_curtailment_mwh":solar["curtailment_mwh"],
            "perfect_dispatch_net_eur":perfect["net_revenue_eur"],
            "perfect_dispatch_uplift_eur":perfect["net_revenue_eur"]-solar["net_revenue_eur"],
            "perfect_dispatch_curtailment_mwh":perfect["curtailment_mwh"],
            "perfect_dispatch_throughput_mwh":perfect["throughput_mwh"],
            "perfect_dispatch_cycles":perfect["equivalent_full_cycles"],
            "price_mean_eur_mwh":float(p.mean()),
            "price_min_eur_mwh":float(p.min()),
            "price_max_eur_mwh":float(p.max()),
            "negative_price_hours":int((p<0).sum()),
        })
        forecast_rows.append({
            "date":date,
            "perfect_recourse_net_eur":preal["realized_net_value_eur"],
            "perfect_recourse_imbalance_mwh":preal["imbalance_mwh"],
            "forecast_recourse_net_eur":freal["realized_net_value_eur"],
            "forecast_recourse_imbalance_mwh":freal["imbalance_mwh"],
            "forecast_recourse_curtailment_mwh":freal["curtailment_mwh"],
            "forecast_value_loss_eur":preal["realized_net_value_eur"]-freal["realized_net_value_eur"],
            "forecast_actual_mae_mw":float(np.mean(np.abs(fcast-actual))),
        })

    daily=pd.DataFrame(rows)
    fc=pd.DataFrame(forecast_rows)
    daily.to_csv(ART/"smard_2025_daily_dispatch.csv",index=False)
    fc.to_csv(ART/"smard_2025_forecast_recourse.csv",index=False)

    summary={
        "source_reconciliation":source_reconciliation(d),
        "case":{
            "pv_proxy_nameplate_mw":PROXY_PV_NAMEPLATE_MW,
            "battery_power_mw":case.power_mw,
            "battery_energy_mwh":case.energy_mwh,
            "eta_charge":case.eta_charge,
            "eta_discharge":case.eta_discharge,
            "initial_terminal_soc_mwh":case.initial_soc_mwh,
            "export_limit_mw":case.export_limit_mw,
            "degradation_eur_per_mwh_throughput":case.degradation_eur_per_mwh_throughput,
            "forecast_deviation_penalty_eur_per_mwh":deviation_penalty_eur_per_mwh,
        },
        "dispatch":{
            "days":len(daily),
            "hours":len(d),
            "pv_proxy_mwh":float(daily.pv_proxy_mwh.sum()),
            "solar_only_net_eur":float(daily.solar_only_net_eur.sum()),
            "perfect_dispatch_net_eur":float(daily.perfect_dispatch_net_eur.sum()),
            "perfect_dispatch_uplift_eur":float(daily.perfect_dispatch_uplift_eur.sum()),
            "solar_only_curtailment_mwh":float(daily.solar_only_curtailment_mwh.sum()),
            "perfect_dispatch_curtailment_mwh":float(daily.perfect_dispatch_curtailment_mwh.sum()),
            "curtailment_reduction_mwh":float((daily.solar_only_curtailment_mwh-daily.perfect_dispatch_curtailment_mwh).sum()),
            "curtailment_reduction_pct":float(100*(daily.solar_only_curtailment_mwh.sum()-daily.perfect_dispatch_curtailment_mwh.sum())/daily.solar_only_curtailment_mwh.sum()),
            "battery_throughput_mwh":float(daily.perfect_dispatch_throughput_mwh.sum()),
            "equivalent_full_cycles":float(daily.perfect_dispatch_cycles.sum()),
            "days_positive_uplift":int((daily.perfect_dispatch_uplift_eur>1e-7).sum()),
            "median_daily_uplift_eur":float(daily.perfect_dispatch_uplift_eur.median()),
        },
        "forecast_scenario":{
            "perfect_recourse_net_eur":float(fc.perfect_recourse_net_eur.sum()),
            "official_forecast_recourse_net_eur":float(fc.forecast_recourse_net_eur.sum()),
            "forecast_value_loss_eur":float(fc.forecast_value_loss_eur.sum()),
            "official_forecast_imbalance_mwh":float(fc.forecast_recourse_imbalance_mwh.sum()),
            "perfect_forecast_imbalance_mwh":float(fc.perfect_recourse_imbalance_mwh.sum()),
            "median_daily_forecast_value_loss_eur":float(fc.forecast_value_loss_eur.median()),
        }
    }
    (ART/"smard_2025_summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    return d,daily,fc,summary

def representative_days(daily):
    x=daily.copy()
    x["month"]=pd.to_datetime(x["date"]).dt.month
    out=[]
    for m,g in x.groupby("month"):
        med=g["pv_proxy_mwh"].median()
        out.append(g.iloc[(g["pv_proxy_mwh"]-med).abs().argmin()]["date"])
    return out

def sensitivity(case=CASE):
    d=load_smard()
    daily_path=ART/"smard_2025_daily_dispatch.csv"
    if daily_path.exists():
        daily=pd.read_csv(daily_path)
    else:
        _,daily,_,_=analyze_year(case)
    reps=representative_days(daily)
    groups={date:g for date,g in daily_groups(d) if date in reps}
    deg=[]
    for cost in [0,5,15,30,60]:
        c=replace(case,degradation_eur_per_mwh_throughput=float(cost))
        uplift=curt=0.0
        for date in reps:
            g=groups[date]; p=g.day_ahead_price.to_numpy(float); pv=g.pv_actual_proxy_mw.to_numpy(float)
            b=solar_only_day(p,pv,c.export_limit_mw); o=optimize_day(p,pv,c,False)
            uplift += o["net_revenue_eur"]-b["net_revenue_eur"]; curt += o["curtailment_mwh"]
        deg.append({"degradation_eur_per_mwh":cost,"representative_12day_uplift_eur":uplift,"curtailment_mwh":curt})
    pd.DataFrame(deg).to_csv(ART/"smard_degradation_sensitivity.csv",index=False)

    sizes=[]
    for power in [1,2,3]:
        for energy in [2,4,6,8]:
            if energy < power: continue
            c=replace(case,power_mw=float(power),energy_mwh=float(energy),
                      initial_soc_mwh=energy/2)
            uplift=curt=0.0
            for date in reps:
                g=groups[date]; p=g.day_ahead_price.to_numpy(float); pv=g.pv_actual_proxy_mw.to_numpy(float)
                b=solar_only_day(p,pv,c.export_limit_mw); o=optimize_day(p,pv,c,False)
                uplift += o["net_revenue_eur"]-b["net_revenue_eur"]; curt += o["curtailment_mwh"]
            sizes.append({"power_mw":power,"energy_mwh":energy,"duration_h":energy/power,
                          "representative_12day_uplift_eur":uplift,"curtailment_mwh":curt})
    pd.DataFrame(sizes).to_csv(ART/"smard_storage_sensitivity.csv",index=False)
    return reps,deg,sizes

if __name__=="__main__":
    _,_,_,s=analyze_year()
    reps,deg,sizes=sensitivity()
    print(json.dumps(s,indent=2))
    print("representative_days",reps)
