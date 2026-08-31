"""Synthetic industrial decarbonization MACC and pathway screening model.

Only the natural-gas combustion CO2 factor is externally sourced (EPA).
All facility loads, grid/waste factors, measure costs and performance assumptions
are explicit screening assumptions.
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
    emissions_change = (
        elec_delta * f.grid_factor_tco2e_mwh
        + gas_delta * f.natural_gas_factor_tco2_mmbtu
        + waste_delta * f.waste_factor_tco2e_t
        + extra_emissions
    )
    abatement = -emissions_change
    annual_net = annualized + operating
    macc = annual_net / abatement if abatement > 0 else None
    return MeasureResult(
        key=key,
        name=name,
        category=category,
        capex_usd=capex,
        lifetime_y=life,
        electricity_change_mwh_y=elec_delta,
        gas_change_mmbtu_y=gas_delta,
        waste_change_t_y=waste_delta,
        operating_cost_change_usd_y=operating,
        annualized_capex_usd_y=annualized,
        annual_net_cost_usd_y=annual_net,
        abatement_tco2e_y=abatement,
        macc_usd_tco2e=macc,
        note=note,
    )


def evaluate_measures(f: Facility = Facility()) -> list[MeasureResult]:
    validate_facility(f)
    results = []

    # 1. Electricity efficiency: synthetic 8% electricity reduction.
    results.append(_result(
        f, key="electricity_efficiency", name="Electricity efficiency",
        category="Energy efficiency", capex=600_000, life=10,
        elec_delta=-0.08 * f.electricity_mwh_y, fixed_om_delta=10_000,
        note="Synthetic 8% electricity reduction."
    ))

    # 2. Heat recovery: synthetic 12% natural-gas reduction.
    results.append(_result(
        f, key="heat_recovery", name="Passive heat recovery",
        category="Heat recovery", capex=900_000, life=15,
        gas_delta=-0.12 * f.natural_gas_mmbtu_y, fixed_om_delta=15_000,
        note="Synthetic 12% natural-gas reduction."
    ))

    # 3. Direct electrification: replace 20% of gas with 0.25 MWh electricity per MMBtu gas avoided.
    gas_replaced = 0.20 * f.natural_gas_mmbtu_y
    results.append(_result(
        f, key="process_electrification", name="Direct process electrification",
        category="Electrification", capex=800_000, life=15,
        gas_delta=-gas_replaced, elec_delta=0.25 * gas_replaced,
        fixed_om_delta=15_000,
        note="Synthetic 20% gas replacement; 0.25 MWh electricity per MMBtu gas avoided."
    ))

    # 4. Heat pump: replace 15% gas; useful heat assumes 80% gas efficiency and COP 3.
    hp_gas = 0.15 * f.natural_gas_mmbtu_y
    hp_electricity = hp_gas * 0.293071 * 0.80 / 3.0
    results.append(_result(
        f, key="industrial_heat_pump", name="Industrial heat pump",
        category="Electrification", capex=1_200_000, life=15,
        gas_delta=-hp_gas, elec_delta=hp_electricity, fixed_om_delta=20_000,
        note="Synthetic COP=3; displaced gas useful-heat efficiency=80%."
    ))

    # 5. Renewable electricity: 50% baseline electricity covered; USD 10/MWh synthetic premium.
    renewable_mwh = 0.50 * f.electricity_mwh_y
    results.append(_result(
        f, key="renewable_electricity", name="Renewable electricity procurement",
        category="Renewable electricity", capex=0, life=10,
        extra_operating_cost=renewable_mwh * 10.0,
        extra_emissions=-renewable_mwh * f.grid_factor_tco2e_mwh,
        note="Synthetic 50% baseline-load coverage at USD 10/MWh premium; operational emissions only."
    ))

    # 6. Lower-carbon fuel: replace 15% gas at USD 12/MMBtu, 30% of natural-gas operational CO2.
    fuel_mmbtu = 0.15 * f.natural_gas_mmbtu_y
    results.append(_result(
        f, key="low_carbon_fuel", name="Lower-carbon fuel switching",
        category="Low-carbon fuel", capex=300_000, life=10,
        gas_delta=-fuel_mmbtu, fixed_om_delta=5_000,
        extra_operating_cost=fuel_mmbtu * 12.0,
        extra_emissions=fuel_mmbtu * f.natural_gas_factor_tco2_mmbtu * 0.30,
        note="Synthetic replacement fuel at USD 12/MMBtu and 30% of natural-gas operational CO2."
    ))

    # 7. Green hydrogen: replace 15% gas. LHV conversion basis = 0.1137 MMBtu/kg H2.
    h2_mmbtu = 0.15 * f.natural_gas_mmbtu_y
    h2_kg = h2_mmbtu / 0.1137
    results.append(_result(
        f, key="green_hydrogen", name="Green hydrogen fuel substitution",
        category="Hydrogen", capex=500_000, life=10,
        gas_delta=-h2_mmbtu, fixed_om_delta=15_000,
        extra_operating_cost=h2_kg * 5.0,
        extra_emissions=0.0,
        note="Synthetic H2 price USD 5/kg; 0.1137 MMBtu/kg LHV conversion; upstream lifecycle emissions excluded."
    ))

    # 8. Waste reduction: reduce landfill disposal by 40%.
    results.append(_result(
        f, key="waste_reduction", name="Waste reduction / diversion",
        category="Waste", capex=250_000, life=8,
        waste_delta=-0.40 * f.waste_landfill_t_y, fixed_om_delta=20_000,
        note="Synthetic 40% reduction in landfilled waste."
    ))
    return results


def ranked_macc(f: Facility = Facility()) -> list[MeasureResult]:
    results = evaluate_measures(f)
    return sorted(results, key=lambda r: math.inf if r.macc_usd_tco2e is None else r.macc_usd_tco2e)


def enumerate_pathways(results: list[MeasureResult]) -> list[dict]:
    positive = [r for r in results if r.abatement_tco2e_y > 0]
    paths = []
    for n in range(len(positive) + 1):
        for combo in combinations(positive, n):
            paths.append({
                "measures": [r.key for r in combo],
                "capex_usd": sum(r.capex_usd for r in combo),
                "annual_net_cost_usd_y": sum(r.annual_net_cost_usd_y for r in combo),
                "abatement_tco2e_y": sum(r.abatement_tco2e_y for r in combo),
            })
    return paths


def optimize_max_abatement(
    results: list[MeasureResult],
    *,
    capex_limit_usd: float | None = None,
    annual_net_cost_limit_usd_y: float | None = None,
) -> dict:
    feasible = []
    for p in enumerate_pathways(results):
        if capex_limit_usd is not None and p["capex_usd"] > capex_limit_usd + 1e-9:
            continue
        if annual_net_cost_limit_usd_y is not None and p["annual_net_cost_usd_y"] > annual_net_cost_limit_usd_y + 1e-9:
            continue
        feasible.append(p)
    if not feasible:
        raise ValueError("no feasible pathway")
    return max(feasible, key=lambda p: (p["abatement_tco2e_y"], -p["annual_net_cost_usd_y"]))


def optimize_min_cost_for_target(
    results: list[MeasureResult],
    target_abatement_tco2e_y: float,
) -> dict:
    if target_abatement_tco2e_y < 0:
        raise ValueError("target must be nonnegative")
    feasible = [p for p in enumerate_pathways(results) if p["abatement_tco2e_y"] + 1e-9 >= target_abatement_tco2e_y]
    if not feasible:
        raise ValueError("target exceeds available positive-abatement portfolio")
    return min(feasible, key=lambda p: (p["annual_net_cost_usd_y"], p["capex_usd"]))


def grid_sensitivity(grid_factors=(0.45, 0.38, 0.20, 0.05)) -> list[dict]:
    rows = []
    for gf in grid_factors:
        f = Facility(grid_factor_tco2e_mwh=float(gf))
        by_key = {r.key: r for r in evaluate_measures(f)}
        rows.append({
            "grid_factor_tco2e_mwh": float(gf),
            "process_electrification_abatement_tco2e_y": by_key["process_electrification"].abatement_tco2e_y,
            "heat_pump_abatement_tco2e_y": by_key["industrial_heat_pump"].abatement_tco2e_y,
            "renewable_electricity_abatement_tco2e_y": by_key["renewable_electricity"].abatement_tco2e_y,
        })
    return rows


def to_dicts(results: list[MeasureResult]) -> list[dict]:
    return [asdict(r) for r in results]
