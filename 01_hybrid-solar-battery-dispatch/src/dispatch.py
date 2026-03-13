from dataclasses import dataclass
@dataclass(frozen=True)
class Battery:
    power_mw: float=2.0
    energy_mwh: float=4.0
    eta_charge: float=0.95
    eta_discharge: float=0.95
    initial_soc_mwh: float=2.0
    degradation_cost_per_mwh: float=5.0
PRICES=[25,22,20,18,17,20,28,35,42,38,32,28,24,22,25,35,55,85,110,95,70,50,38,30]
SOLAR=[0,0,0,0,0,0,0.2,0.8,1.8,2.8,3.6,4.2,4.5,4.2,3.5,2.5,1.2,0.3,0,0,0,0,0,0]
EXPORT_LIMIT_MW=3.0

def solar_only(prices=PRICES,solar=SOLAR):
    revenue=sum(min(pv,EXPORT_LIMIT_MW)*p for p,pv in zip(prices,solar))
    curtail=sum(max(0,pv-EXPORT_LIMIT_MW) for pv in solar)
    return revenue,curtail

def dispatch(b=Battery(),prices=PRICES,solar=SOLAR):
    if len(prices)!=len(solar): raise ValueError('price/solar length mismatch')
    soc=b.initial_soc_mwh; rows=[]; revenue=0.0; curtailed=0.0
    for h,(p,pv) in enumerate(zip(prices,solar)):
        direct=min(pv,EXPORT_LIMIT_MW); excess=max(0.0,pv-direct)
        charge=min(excess,b.power_mw,(b.energy_mwh-soc)/b.eta_charge)
        discharge=0.0
        if p<=25 and soc<b.energy_mwh:
            charge=max(charge,min(b.power_mw,(b.energy_mwh-soc)/b.eta_charge))
        elif p>=55 and soc>0:
            discharge=min(b.power_mw,soc*b.eta_discharge,EXPORT_LIMIT_MW-direct)
        soc+=charge*b.eta_charge-discharge/b.eta_discharge
        curtailed+=max(0.0,pv-direct-charge)
        net_export=direct+discharge-charge
        revenue+=net_export*p-(charge+discharge)*b.degradation_cost_per_mwh
        rows.append((h,p,pv,charge,discharge,soc,net_export))
        if soc < -1e-9 or soc > b.energy_mwh+1e-9: raise AssertionError('SOC violation')
    return {'revenue_usd':revenue,'curtailment_mwh':curtailed,'final_soc_mwh':soc,'rows':rows}

if __name__=='__main__':
    r=dispatch(); base=solar_only()
    print('solar_only_revenue_usd=%.2f'%base[0])
    print('bess_case_revenue_usd=%.2f'%r['revenue_usd'])
    print('revenue_uplift_usd=%.2f'%(r['revenue_usd']-base[0]))
    print('solar_only_curtailment_mwh=%.3f'%base[1])
    print('bess_case_curtailment_mwh=%.3f'%r['curtailment_mwh'])
    print('final_soc_mwh=%.3f'%r['final_soc_mwh'])