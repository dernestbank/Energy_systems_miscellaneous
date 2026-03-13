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

