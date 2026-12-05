from dataclasses import dataclass


@dataclass
class CostBreakdown:
    filament_cost: float
    energy_cost: float
    consumables_cost: float
    total_production_cost: float


@dataclass
class BreakEvenSummary:
    total_machine_investment: float
    total_production_costs: float
    total_revenue: float
    total_fees: float
    total_net_profit: float
    remaining_to_break_even: float
    progress_percent: float


def calculate_energy_cost(
    duration_minutes: float,
    avg_power_watts: float,
    kwh_price: float,
) -> float:
    hours = max(duration_minutes, 0.0) / 60.0
    kw = max(avg_power_watts, 0.0) / 1000.0
    return round(hours * kw * max(kwh_price, 0.0), 4)


def calculate_production_cost(
    grams_used: float,
    cost_per_gram: float,
    duration_minutes: float,
    avg_power_watts: float,
    kwh_price: float,
    consumable_qty: int = 0,
    consumable_unit_cost: float = 0.0,
) -> CostBreakdown:
    filament_cost = round(max(grams_used, 0.0) * max(cost_per_gram, 0.0), 4)
    energy_cost = calculate_energy_cost(duration_minutes, avg_power_watts, kwh_price)
    consumables_cost = round(max(consumable_qty, 0) * max(consumable_unit_cost, 0.0), 4)
    total = round(filament_cost + energy_cost + consumables_cost, 4)

    return CostBreakdown(
        filament_cost=filament_cost,
        energy_cost=energy_cost,
        consumables_cost=consumables_cost,
        total_production_cost=total,
    )


def calculate_net_profit(
    sale_price: float,
    production_cost: float,
    fees_and_shipping: float = 0.0,
) -> float:
    return round(sale_price - production_cost - fees_and_shipping, 4)


def calculate_break_even(
    total_machine_investment: float,
    total_production_costs: float,
    total_revenue: float,
    total_fees: float,
) -> BreakEvenSummary:
    net_profit = round(total_revenue - total_production_costs - total_fees, 4)
    remaining = round(max(0.0, total_machine_investment - net_profit), 2)

    if total_machine_investment <= 0:
        progress = 100.0
    else:
        clamped_profit = max(0.0, net_profit)
        progress = round(min(100.0, (clamped_profit / total_machine_investment) * 100.0), 2)

    return BreakEvenSummary(
        total_machine_investment=round(total_machine_investment, 2),
        total_production_costs=round(total_production_costs, 2),
        total_revenue=round(total_revenue, 2),
        total_fees=round(total_fees, 2),
        total_net_profit=round(net_profit, 2),
        remaining_to_break_even=remaining,
        progress_percent=progress,
    )