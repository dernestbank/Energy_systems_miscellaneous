"""Calendar-year 2025 public-data hybrid solar+BESS research study.

NYISO DAM Capital Zone prices are aligned in UTC to NASA POWER hourly irradiance.
The two DST transition days are excluded from fixed-24h daily MILP analysis and reported.
"""
from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from dataclasses import replace
import csv, re, json
import numpy as np

from public_month_study import Plant, irradiance_to_pv, solar_only, optimize_day, forecast_schedule_realization

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data'/'raw'
NY=ZoneInfo('America/New_York')
UTC=timezone.utc


def parse_nasa_utc(path=RAW/'nasa_power_albany_2025_plus_boundary_utc.csv'):
    lines=Path(path).read_text(encoding='utf-8').splitlines()
    start=next(i for i,l in enumerate(lines) if l.startswith('YEAR,'))
    rows=csv.DictReader(lines[start:])
    out={}
    for r in rows:
        v=float(r['ALLSKY_SFC_SW_DWN'])
        if v <= -900:
            raise ValueError('NASA POWER missing value in 2025 resource file')
        dt=datetime(int(r['YEAR']),int(r['MO']),int(r['DY']),int(r['HR']),tzinfo=UTC)
        out[dt]=v
    if len(out)!=8784:
        raise ValueError(f'Expected 8784 NASA hourly values including Jan-1 UTC boundary, got {len(out)}')
    return out


def parse_nyiso_local_days(raw_dir=RAW/'nyiso_2025_daily',zone='CAPITL'):
    out={}; excluded={}
    for p in sorted(Path(raw_dir).glob('2025*damlbmp_zone.csv')):
        rows=list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
        zr=[r for r in rows if r['Name'].strip()==zone]
        if not zr:
            raise ValueError(f'No {zone} rows in {p.name}')
        date=datetime.strptime(zr[0]['Time Stamp'].split()[0],'%m/%d/%Y').date().isoformat()
        if len(zr)!=24:
            excluded[date]=len(zr)
            continue
        vals=[]
        for r in zr:
            naive=datetime.strptime(r['Time Stamp'],'%m/%d/%Y %H:%M')
            local=naive.replace(tzinfo=NY)
            vals.append((local.astimezone(UTC),float(r['LBMP ($/MWHr)'])))
        out[date]=vals
    if len(out)+len(excluded)!=365:
        raise ValueError('NYISO daily coverage does not reconcile to 365 days')
    return out,excluded


def aligned_days(plant=Plant()):
    nasa=parse_nasa_utc(); nyiso,excluded=parse_nyiso_local_days()
    out={}
    for date,pairs in nyiso.items():
        prices=np.array([p for _,p in pairs],float)
        irr=np.array([nasa[dt] for dt,_ in pairs],float)
        pv=irradiance_to_pv(irr,plant)
        out[date]={'prices':prices,'irradiance':irr,'pv':pv}
    return out,excluded


def analyze_year(plant=Plant()):
    data,excluded=aligned_days(plant)
    rows=[]
    for date,d in sorted(data.items()):
        base=solar_only(d['prices'],d['pv'],plant)
        ren=optimize_day(d['prices'],d['pv'],plant,False)
        grid=optimize_day(d['prices'],d['pv'],plant,True)
        rows.append({
          'date':date,'month':int(date[5:7]),'pv_proxy_mwh':float(d['pv'].sum()),
          'solar_only_revenue_usd':base['revenue_usd'],'solar_only_curtailment_mwh':base['curtailment_mwh'],
          'renewable_only_revenue_usd':ren['revenue_usd'],'renewable_only_uplift_usd':ren['revenue_usd']-base['revenue_usd'],
          'renewable_only_curtailment_mwh':ren['curtailment_mwh'],'renewable_only_discharge_mwh':ren['discharge_mwh'],
          'grid_charge_revenue_usd':grid['revenue_usd'],'grid_charge_uplift_usd':grid['revenue_usd']-base['revenue_usd'],
          'grid_import_mwh':grid['import_mwh'],'price_mean':float(np.mean(d['prices'])),'price_min':float(np.min(d['prices'])),
          'price_max':float(np.max(d['prices'])),'negative_price_hours':int(np.sum(d['prices']<0)),
        })
    return rows,excluded


def monthly_summary(rows):
    out=[]
    for m in range(1,13):
        r=[x for x in rows if x['month']==m]
        out.append({
          'month':m,'days':len(r),'pv_proxy_mwh':sum(x['pv_proxy_mwh'] for x in r),
          'solar_only_revenue_usd':sum(x['solar_only_revenue_usd'] for x in r),
          'renewable_only_revenue_usd':sum(x['renewable_only_revenue_usd'] for x in r),
          'renewable_only_uplift_usd':sum(x['renewable_only_uplift_usd'] for x in r),
          'grid_charge_uplift_usd':sum(x['grid_charge_uplift_usd'] for x in r),
          'solar_only_curtailment_mwh':sum(x['solar_only_curtailment_mwh'] for x in r),
          'renewable_only_curtailment_mwh':sum(x['renewable_only_curtailment_mwh'] for x in r),
          'negative_price_hours':sum(x['negative_price_hours'] for x in r),
        })
    return out


def representative_days(rows):
    # Select each month's day nearest that month's median PV energy.
    reps=[]
    for m in range(1,13):
        r=[x for x in rows if x['month']==m]
        med=float(np.median([x['pv_proxy_mwh'] for x in r]))
        reps.append(min(r,key=lambda x:abs(x['pv_proxy_mwh']-med))['date'])
    return reps


def sensitivity_panel(base_plant=Plant()):
    data,_=aligned_days(base_plant); base_rows,_=analyze_year(base_plant); reps=representative_days(base_rows)
    degradation=[]
    for cost in (0,5,15,30,60):
        p=replace(base_plant,degradation_cost_per_mwh=cost)
        uplift=0; grid_uplift=0
        for date in reps:
            d=data[date]; pv=irradiance_to_pv(d['irradiance'],p); b=solar_only(d['prices'],pv,p)
            uplift += optimize_day(d['prices'],pv,p,False)['revenue_usd']-b['revenue_usd']
            grid_uplift += optimize_day(d['prices'],pv,p,True)['revenue_usd']-b['revenue_usd']
        degradation.append({'degradation_cost_usd_per_mwh':cost,'representative_12day_renewable_uplift_usd':uplift,
                            'representative_12day_grid_uplift_usd':grid_uplift})
    sizing=[]
    for power in (1,2,3):
        for energy in (2,4,6,8):
            if energy < power: continue
            p=replace(base_plant,battery_power_mw=float(power),battery_energy_mwh=float(energy),initial_soc_mwh=energy/2,terminal_soc_mwh=energy/2)
            uplift=0; curta=0
            for date in reps:
                d=data[date]; pv=irradiance_to_pv(d['irradiance'],p); b=solar_only(d['prices'],pv,p); r=optimize_day(d['prices'],pv,p,False)
                uplift += r['revenue_usd']-b['revenue_usd']; curta += r['curtailment_mwh']
            sizing.append({'power_mw':power,'energy_mwh':energy,'duration_h':energy/power,
                           'representative_12day_uplift_usd':uplift,'representative_12day_curtailment_mwh':curta})
    forecast=[]
    for bias in (-.20,-.10,.10,.20):
        rev=0; imports=0; curtail=0
        for date in reps:
            d=data[date]; actual=d['pv']; forecast_pv=np.maximum(actual*(1+bias),0)
            r=forecast_schedule_realization(d['prices'],actual,forecast_pv,base_plant)
            rev += r['same_price_revenue_proxy_usd']; imports += r['unintended_import_mwh']; curtail += r['curtailment_mwh']
        forecast.append({'solar_forecast_bias':bias,'representative_12day_same_price_revenue_proxy_usd':rev,
                         'unintended_import_mwh':imports,'curtailment_mwh':curtail})
    return reps,degradation,sizing,forecast


def build_summary(rows,excluded):
    vals=lambda k: sum(r[k] for r in rows)
    total_hours=len(rows)*24
    return {
      'analyzed_days':len(rows),'analyzed_hours':total_hours,'excluded_dst_days':excluded,
      'pv_proxy_mwh':vals('pv_proxy_mwh'),
      'solar_only_revenue_usd':vals('solar_only_revenue_usd'),
      'renewable_only_revenue_usd':vals('renewable_only_revenue_usd'),
      'renewable_only_uplift_usd':vals('renewable_only_uplift_usd'),
      'grid_charge_revenue_usd':vals('grid_charge_revenue_usd'),
      'grid_charge_uplift_usd':vals('grid_charge_uplift_usd'),
      'solar_only_curtailment_mwh':vals('solar_only_curtailment_mwh'),
      'renewable_only_curtailment_mwh':vals('renewable_only_curtailment_mwh'),
      'curtailment_reduction_pct':100*(vals('solar_only_curtailment_mwh')-vals('renewable_only_curtailment_mwh'))/vals('solar_only_curtailment_mwh'),
      'renewable_only_discharge_mwh':vals('renewable_only_discharge_mwh'),
      'equivalent_full_discharge_cycles':vals('renewable_only_discharge_mwh')/Plant().battery_energy_mwh,
      'negative_price_hours':vals('negative_price_hours'),
      'price_min_usd_mwh':min(r['price_min'] for r in rows),'price_max_usd_mwh':max(r['price_max'] for r in rows),
      'mean_daily_uplift_usd':float(np.mean([r['renewable_only_uplift_usd'] for r in rows])),
      'median_daily_uplift_usd':float(np.median([r['renewable_only_uplift_usd'] for r in rows])),
      'days_positive_renewable_uplift':sum(r['renewable_only_uplift_usd']>1e-6 for r in rows),
    }

if __name__=='__main__':
    rows,excluded=analyze_year(); reps,degradation,sizing,forecast=sensitivity_panel(); summary=build_summary(rows,excluded)
    print(json.dumps({'summary':summary,'representative_days':reps,'degradation':degradation,'sizing':sizing,'forecast':forecast},indent=2))
