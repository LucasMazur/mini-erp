from app.services import cost_settings_service


def test_global_rates_calculate_labor_energy_machine_waste_and_other(monkeypatch):
    monkeypatch.setattr(
        cost_settings_service,
        "get_cost_settings",
        lambda: {
            "labor_rate_per_hour_cents": 4000,
            "electricity_rate_per_kwh_cents": 100,
            "machine_power_watts": 100,
            "machine_purchase_cost_cents": 450000,
            "machine_lifetime_hours": 10000,
            "maintenance_cost_per_machine_hour_cents": 50,
            "material_waste_basis_points": 500,
            "payment_fee_basis_points": 0,
            "marketplace_fee_basis_points": 0,
            "sales_tax_basis_points": 0,
        },
    )
    product = {
        "labor_minutes_milli_per_unit": 30000,
        "machine_minutes_milli_per_unit": 60000,
        "other_variable_cost_per_unit_cents": 25,
        "labor_cost_per_unit_cents": 0,
        "variable_cost_per_unit_cents": 0,
    }

    costs = cost_settings_service.calculate_production_cost_components(
        product, material_cost_cents=1000, quantity=2
    )

    assert costs["labor_cost_cents"] == 4000
    assert costs["energy_cost_cents"] == 20
    assert costs["depreciation_cost_cents"] == 90
    assert costs["maintenance_cost_cents"] == 100
    assert costs["waste_cost_cents"] == 50
    assert costs["other_variable_cost_cents"] == 50
    assert costs["variable_cost_cents"] == 310


def test_legacy_product_costs_remain_compatible(monkeypatch):
    monkeypatch.setattr(
        cost_settings_service,
        "get_cost_settings",
        lambda: {},
    )
    product = {
        "labor_cost_per_unit_cents": 500,
        "variable_cost_per_unit_cents": 250,
    }

    costs = cost_settings_service.calculate_production_cost_components(
        product, material_cost_cents=1000, quantity=2
    )

    assert costs["labor_cost_cents"] == 1000
    assert costs["variable_cost_cents"] == 500
