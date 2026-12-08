import sqlite3

import pytest

import app.database.connection as database_connection
from app.database.initialize import initialize_database
from app.services.product_service import create_product
from app.services.production_service import list_productions, register_production
from app.services.recipe_service import (
    add_recipe_item, create_recipe, finalize_recipe_version,
)
from app.services.stock_service import get_stock_valuation, register_stock_movement


@pytest.fixture
def production_cost_db(tmp_path, monkeypatch):
    path = tmp_path / "production_cost_test.db"
    monkeypatch.setattr(database_connection, "get_database_path", lambda: path)
    initialize_database()

    with database_connection.get_connection() as connection:
        connection.execute(
            """INSERT INTO units
            (id, name, symbol, dimension, factor_num, factor_den, is_base, active)
            VALUES (1, 'Grama', 'g', 'mass', 1000, 1, 1, 1)"""
        )
        connection.execute(
            """INSERT INTO units
            (id, name, symbol, dimension, factor_num, factor_den, is_base, active)
            VALUES (2, 'Unidade', 'un', 'count', 1, 1, 1, 1)"""
        )
        connection.execute(
            """INSERT INTO materials (id, code, name, stock_unit_id, active)
            VALUES (1, 'M001', 'PLA', 1, 1)"""
        )

    product_id = create_product(
        name="Brinco teste",
        stock_unit_id=2,
        code="T001",
        labor_cost_per_unit_cents=500,
        variable_cost_per_unit_cents=250,
    )
    recipe_id = create_recipe(product_id, "Receita de teste")
    add_recipe_item(recipe_id, 1, "10", "g")
    finalize_recipe_version(recipe_id)
    register_stock_movement(
        "material", 1, "purchase", 100_000_000, value_cents=1000
    )

    return {"product_id": product_id, "recipe_id": recipe_id}


def test_production_total_includes_material_labor_and_variable_costs(production_cost_db):
    production_id = register_production(
        product_id=production_cost_db["product_id"],
        recipe_id=production_cost_db["recipe_id"],
        quantity=2,
        version_number=1,
    )

    production = next(
        row for row in list_productions() if row["id"] == production_id
    )

    # 10 g/unit at R$10/kg = R$0.10/unit; for 2 units = R$0.20.
    # Labor R$5/unit = R$10; variable cost R$2.50/unit = R$5.
    assert production["labor_cost_cents"] == 1000
    assert production["variable_cost_cents"] == 500
    assert production["total_cost_cents"] == 1700

    product_valuation = get_stock_valuation("product", production_cost_db["product_id"])
    assert product_valuation["value_cents"] == 1700
