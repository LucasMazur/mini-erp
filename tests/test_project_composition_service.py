from fractions import Fraction

from app.services import project_composition_service as service


def test_composition_costs_weighted_filament_and_inventory_component_cost(monkeypatch):
    materials = {
        1: {"id": 1, "name": "PLA Preto", "unit_symbol": "g", "unit_name": "Grama"},
        2: {"id": 2, "name": "Argola para chaveiro", "unit_symbol": "un", "unit_name": "Unidade"},
    }
    monkeypatch.setattr(service, "get_material", lambda material_id: materials.get(material_id))
    monkeypatch.setattr(
        service,
        "get_stock_valuation",
        lambda item_type, material_id: {
            "average_cost_cents_per_milli": Fraction(3, 1000)
        },
    )

    result = service.calculate_project_composition_costs(
        filament_material_id=1,
        piece_weight_grams_milli=20000,
        components=[{
            "material_id": 2,
            "quantity_milli": 2000,
            "unit_cost_override_cents": 150,  # ignored: use inventory average
        }],
    )

    assert result["filament_cost_cents"] == 60
    assert result["components_cost_cents"] == 6
    assert result["material_cost_per_unit_cents"] == 66
    assert result["components"][0]["name"] == "Argola para chaveiro"


def test_unit_manufacturing_cost_includes_material_labor_and_global_variables(monkeypatch):
    monkeypatch.setattr(service, "get_material", lambda material_id: {
        "id": 1, "name": "PLA", "unit_symbol": "g", "unit_name": "Grama"
    })
    monkeypatch.setattr(
        service,
        "get_stock_valuation",
        lambda item_type, material_id: {
            "average_cost_cents_per_milli": Fraction(3, 1000)
        },
    )
    monkeypatch.setattr(
        service,
        "calculate_production_cost_components",
        lambda product, material_cost_cents, quantity, force_usage_model=False: {
            "labor_cost_cents": 120,
            "energy_cost_cents": 10,
            "depreciation_cost_cents": 20,
            "maintenance_cost_cents": 5,
            "waste_cost_cents": 5,
            "other_variable_cost_cents": 0,
            "variable_cost_cents": 40,
        },
    )

    result = service.calculate_project_manufacturing_cost(
        {
            "filament_material_id": 1,
            "piece_weight_grams_milli": 20000,
            "labor_minutes_milli_per_unit": 5000,
            "machine_minutes_milli_per_unit": 10000,
        },
        components=[],
    )

    assert result["material_cost_per_unit_cents"] == 60
    assert result["labor_cost_cents"] == 120
    assert result["variable_cost_cents"] == 40
    assert result["total_unit_cost_cents"] == 220
