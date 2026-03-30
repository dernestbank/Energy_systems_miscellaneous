from pathlib import Path
import sys,csv,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from public_year_study import analyze_year,monthly_summary,representative_days,sensitivity_panel,build_summary

ART=ROOT/'artifacts'; ART.mkdir(exist_ok=True)
rows,excluded=analyze_year()
monthly=monthly_summary(rows)
reps,degradation,sizing,forecast=sensitivity_panel()
summary=build_summary(rows,excluded)
summary['representative_days']=reps

def write_csv(name,rows):
    p=ART/name
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    return p

write_csv('daily_2025_results.csv',rows)
write_csv('monthly_2025_summary.csv',monthly)
write_csv('degradation_sensitivity.csv',degradation)
write_csv('battery_sizing_sensitivity.csv',sizing)
write_csv('forecast_bias_sensitivity.csv',forecast)
(ART/'annual_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')

import matplotlib.pyplot as plt
months=[r['month'] for r in monthly]
base=[r['solar_only_revenue_usd']/1000 for r in monthly]
ren=[r['renewable_only_revenue_usd']/1000 for r in monthly]
fig,ax=plt.subplots(figsize=(10,5.5))
w=.38
ax.bar([m-w/2 for m in months],base,width=w,label='Solar only')
ax.bar([m+w/2 for m in months],ren,width=w,label='Solar + BESS, renewable-only charge')
ax.set_xlabel('Month'); ax.set_ylabel('Modeled DAM energy-value proxy (thousand USD)')
ax.set_title('2025 NYISO Capital Zone + NASA POWER hybrid dispatch study')
ax.set_xticks(months); ax.legend(); ax.grid(axis='y',alpha=.25)
fig.tight_layout(); fig.savefig(ART/'monthly_revenue_comparison.svg'); fig.savefig(ART/'monthly_revenue_comparison.png',dpi=180); plt.close(fig)

fig,ax=plt.subplots(figsize=(10,5.5))
basec=[r['solar_only_curtailment_mwh'] for r in monthly]
renc=[r['renewable_only_curtailment_mwh'] for r in monthly]
ax.plot(months,basec,marker='o',label='Solar only')
ax.plot(months,renc,marker='o',label='Solar + BESS')
ax.set_xlabel('Month'); ax.set_ylabel('Export-limit curtailment proxy (MWh)')
ax.set_title('Battery reduces modeled export-limit curtailment across seasons')
ax.set_xticks(months); ax.legend(); ax.grid(alpha=.25)
fig.tight_layout(); fig.savefig(ART/'monthly_curtailment.svg'); fig.savefig(ART/'monthly_curtailment.png',dpi=180); plt.close(fig)

print(json.dumps(summary,indent=2))
