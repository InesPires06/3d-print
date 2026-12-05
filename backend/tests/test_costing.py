from app.services.costing import (
    calculate_break_even,
    calculate_net_profit,
    calculate_production_cost,
)


def test_production_cost_and_profit():
    breakdown = calculate_production_cost(
        grams_used=30.0,
        cost_per_gram=0.015,
        duration_minutes=60.0,
        avg_power_watts=120.0,
        kwh_price=0.18,
        consumable_qty=2,
        consumable_unit_cost=0.25,
    )
    assert breakdown.filament_cost == 0.45
    assert breakdown.energy_cost == 0.0216
    assert breakdown.consumables_cost == 0.5
    assert breakdown.total_production_cost == 0.9716

    profit = calculate_net_profit(
        sale_price=6.0,
        production_cost=breakdown.total_production_cost,
        fees_and_shipping=0.0,
    )
    assert profit == 5.0284


def test_break_even_progress():
    summary = calculate_break_even(
        total_machine_investment=600.0,
        total_production_costs=20.0,
        total_revenue=170.0,
        total_fees=0.0,
    )
    assert summary.total_net_profit == 150.0
    assert summary.remaining_to_break_even == 450.0
    assert summary.progress_percent == 25.0