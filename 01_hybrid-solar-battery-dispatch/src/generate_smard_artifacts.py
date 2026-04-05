from pathlib import Path
import json, sys
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, pearsonr
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from smard_public_study import load_smard, CASE
from public_data_study import optimize_day, realize_with_recourse

ART=ROOT/"artifacts"; FIG=ROOT/"figures"
FIG.mkdir(exist_ok=True)

daily=pd.read_csv(ART/"smard_2025_daily_dispatch.csv")
fc=pd.read_csv(ART/"smard_2025_forecast_recourse.csv")
daily["month"]=pd.to_datetime(daily["date"]).dt.month
monthly=daily.groupby("month",as_index=False).agg(
    solar_only_net_eur=("solar_only_net_eur","sum"),
    perfect_dispatch_net_eur=("perfect_dispatch_net_eur","sum"),
    uplift_eur=("perfect_dispatch_uplift_eur","sum"),
    solar_only_curtailment_mwh=("solar_only_curtailment_mwh","sum"),
    bess_curtailment_mwh=("perfect_dispatch_curtailment_mwh","sum"),
)
monthly.to_csv(ART/"smard_2025_monthly_summary.csv",index=False)

x=fc["forecast_actual_mae_mw"].to_numpy()
y=fc["forecast_value_loss_eur"].to_numpy()
sr=spearmanr(x,y)
pr=pearsonr(x,y)
risk={
    "days":len(fc),
    "spearman_forecast_MAE_vs_value_loss":float(sr.statistic),
    "spearman_p_value":float(sr.pvalue),
    "pearson_forecast_MAE_vs_value_loss":float(pr.statistic),
    "pearson_p_value":float(pr.pvalue),
    "max_daily_value_loss_eur":float(fc["forecast_value_loss_eur"].max()),
    "max_loss_date":str(fc.loc[fc["forecast_value_loss_eur"].idxmax(),"date"]),
    "median_daily_value_loss_eur":float(fc["forecast_value_loss_eur"].median()),
    "p95_daily_value_loss_eur":float(fc["forecast_value_loss_eur"].quantile(.95)),
}
(ART/"smard_forecast_risk_metrics.json").write_text(json.dumps(risk,indent=2),encoding="utf-8")

# Figure 1: monthly modeled energy value
fig,ax=plt.subplots(figsize=(8.0,4.8))
ax.plot(monthly["month"],monthly["solar_only_net_eur"]/1000,marker="o",label="Solar only")
ax.plot(monthly["month"],monthly["perfect_dispatch_net_eur"]/1000,marker="s",label="Solar + BESS")
ax.set_xlabel("Month")
ax.set_ylabel("Modeled net energy value [€ thousands]")
ax.set_title("2025 SMARD-based 4.5 MW PV proxy: monthly modeled energy value")
ax.set_xticks(range(1,13))
ax.grid(alpha=.25)
ax.legend()
fig.tight_layout()
fig.savefig(FIG/"smard_2025_monthly_value.svg")
fig.savefig(FIG/"smard_2025_monthly_value.png",dpi=180)
plt.close(fig)

# Figure 2: forecast error risk
fig,ax=plt.subplots(figsize=(7.2,4.8))
ax.scatter(fc["forecast_actual_mae_mw"],fc["forecast_value_loss_eur"],s=18,alpha=.65)
ax.set_xlabel("Daily PV forecast MAE on 4.5 MW proxy [MW]")
ax.set_ylabel("Modeled value loss under deviation-penalty scenario [€ / day]")
ax.set_title(f"Forecast error vs modeled dispatch value loss (Spearman ρ={sr.statistic:.2f})")
ax.grid(alpha=.25)
fig.tight_layout()
fig.savefig(FIG/"smard_forecast_error_value_loss.svg")
fig.savefig(FIG/"smard_forecast_error_value_loss.png",dpi=180)
plt.close(fig)

# Representative day: August median-PV day selected by study
date="2025-08-31"
d=load_smard()
g=d[d["date"].eq(date)].sort_values("timestamp_utc").copy()
p=g["day_ahead_price"].to_numpy(float)
actual=g["pv_actual_proxy_mw"].to_numpy(float)
forecast=g["pv_forecast_proxy_mw"].to_numpy(float)
perfect=optimize_day(p,actual,CASE,False)
fsched=optimize_day(p,forecast,CASE,False)
freal=realize_with_recourse(p,actual,fsched,CASE,100.0)
pr=pd.DataFrame(perfect["rows"])
fr=pd.DataFrame(freal["rows"])
rep=pd.DataFrame({
    "hour_utc":range(24),
    "price_eur_mwh":p,
    "pv_actual_proxy_mw":actual,
    "pv_forecast_proxy_mw":forecast,
    "perfect_charge_mw":pr["charge_mw"],
    "perfect_discharge_mw":pr["discharge_mw"],
    "perfect_soc_mwh":pr["soc_mwh"],
    "perfect_grid_mw":pr["grid_mw"],
    "forecast_realized_grid_mw":fr["grid_mw"],
    "forecast_realized_imbalance_mw":fr["imbalance_mw"],
})
rep.to_csv(ART/"smard_representative_day_2025-08-31.csv",index=False)

fig,ax=plt.subplots(figsize=(8.0,4.8))
ax.plot(rep["hour_utc"],rep["pv_actual_proxy_mw"],marker="o",label="Actual PV proxy")
ax.plot(rep["hour_utc"],rep["pv_forecast_proxy_mw"],linestyle="--",label="Day-ahead PV forecast proxy")
ax.plot(rep["hour_utc"],rep["perfect_grid_mw"],label="Perfect-foresight grid export")
ax.plot(rep["hour_utc"],rep["perfect_soc_mwh"],label="Battery SOC [MWh]")
ax.set_xlabel("Hour UTC")
ax.set_ylabel("MW or MWh")
ax.set_title("Representative day: actual/forecast PV and optimized BESS dispatch")
ax.set_xticks(range(0,24,2))
ax.grid(alpha=.25)
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(FIG/"smard_representative_dispatch.svg")
fig.savefig(FIG/"smard_representative_dispatch.png",dpi=180)
plt.close(fig)

print(json.dumps(risk,indent=2))
print(monthly.to_string(index=False))
