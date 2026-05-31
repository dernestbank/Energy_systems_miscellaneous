"""Synthetic industrial decarbonization MACC and pathway screening model.

Only the natural-gas combustion CO2 factor is externally sourced (EPA).
All facility loads, grid/waste factors, measure costs and performance assumptions
are explicit portfolio assumptions.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from itertools import combinations
import math


@dataclass(frozen=True)
class Facility:
    electricity_mwh_y: float = 20_000.0
    natural_gas_mmbtu_y: float = 100_000.0
    waste_landfill_t_y: float = 2_000.0
    electricity_price_usd_mwh: float = 70.0
    natural_gas_price_usd_mmbtu: float = 6.0
    landfill_cost_usd_t: float = 75.0
    grid_factor_tco2e_mwh: float = 0.38
    natural_gas_factor_tco2_mmbtu: float = 0.05306
    waste_factor_tco2e_t: float = 0.45
    discount_rate: float = 0.08


@dataclass(frozen=True)
class MeasureResult:
    key: str
    name: str
    category: str
    capex_usd: float
    lifetime_y: int
    electricity_change_mwh_y: float
    gas_change_mmbtu_y: float
    waste_change_t_y: float
    operating_cost_change_usd_y: float
    annualized_capex_usd_y: float
    annual_net_cost_usd_y: float
    abatement_tco2e_y: float
    macc_usd_tco2e: float | None
    note: str


def crf(rate: float, years: int) -> float:
    if years <= 0:
        raise ValueError("years must be positive")
    if rate < 0:
        raise ValueError("discount rate must be nonnegative")
    if rate == 0:
        return 1.0 / years
    return rate * (1 + rate) ** years / ((1 + rate) ** years - 1)


def validate_facility(f: Facility) -> None:
    numeric = [
        f.electricity_mwh_y,
        f.natural_gas_mmbtu_y,
        f.waste_landfill_t_y,
        f.electricity_price_usd_mwh,
        f.natural_gas_price_usd_mmbtu,
        f.landfill_cost_usd_t,
        f.grid_factor_tco2e_mwh,
        f.natural_gas_factor_tco2_mmbtu,
        f.waste_factor_tco2e_t,
    ]
    if any(x < 0 for x in numeric):
        raise ValueError("facility quantities, prices, and factors must be nonnegative")
    if not 0 <= f.discount_rate < 1:
        raise ValueError("discount_rate must be in [0,1)")


def baseline(f: Facility = Facility()) -> dict:
    validate_facility(f)
    electricity_emissions = f.electricity_mwh_y * f.grid_factor_tco2e_mwh
    gas_emissions = f.natural_gas_mmbtu_y * f.natural_gas_factor_tco2_mmbtu
    waste_emissions = f.waste_landfill_t_y * f.waste_factor_tco2e_t
    electricity_cost = f.electricity_mwh_y * f.electricity_price_usd_mwh
    gas_cost = f.natural_gas_mmbtu_y * f.natural_gas_price_usd_mmbtu
    waste_cost = f.waste_landfill_t_y * f.landfill_cost_usd_t
    return {
        "electricity_emissions_tco2e_y": electricity_emissions,
        "natural_gas_emissions_tco2_y": gas_emissions,
        "waste_emissions_tco2e_y": waste_emissions,
        "total_emissions_tco2e_y": electricity_emissions + gas_emissions + waste_emissions,
        "electricity_cost_usd_y": electricity_cost,
        "natural_gas_cost_usd_y": gas_cost,
        "waste_cost_usd_y": waste_cost,
        "total_energy_waste_cost_usd_y": electricity_cost + gas_cost + waste_cost,
    }


def _result(
    f: Facility,
    *,
    key: str,
    name: str,
    category: str,
    capex: float,
    life: int,
    elec_delta: float = 0.0,
    gas_delta: float = 0.0,
    waste_delta: float = 0.0,
    fixed_om_delta: float = 0.0,
    extra_operating_cost: float = 0.0,
    extra_emissions: float = 0.0,
    note: str = "",
) -> MeasureResult:
    annualized = capex * crf(f.discount_rate, life) if capex else 0.0
    operating = (
        elec_delta * f.electricity_price_usd_mwh
        + gas_delta * f.natural_gas_price_usd_mmbtu
        + waste_delta * f.landfill_cost_usd_t
        + fixed_om_delta
        + extra_operating_cost
    )
