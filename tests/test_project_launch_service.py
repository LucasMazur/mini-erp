import pytest

import app.database.connection as database_connection
from app.database.initialize import initialize_database
from app.services.project_service import create_project, get_project
from app.services.project_feasibility_service import save_project_feasibility
from app.services.project_composition_service import save_project_components
from app.services import project_launch_service
from app.services.project_launch_service import (
    APPROVAL_APPROVED, APPROVAL_NOT_APPROVED,
    launch_approved_project, set_project_approval,
)
from app.services.stock_service import register_stock_movement


@pytest.fixture
def project_launch_db(tmp_path, monkeypatch):
    path = tmp_path / "project_launch.db"
    monkeypatch.setattr(
        database_connection, "get_database_path", lambda: path
    )
    initialize_database()
    with database_connection.get_connection() as connection:
        connection.executemany(
            """INSERT INTO units
               (id, name, symbol, dimension, factor_num, factor_den, is_base)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            [
                (1, "Grama", "g", "mass", 1000, 1, 1),
                (2, "Unidade", "un", "count", 1000, 1, 1),
            ],
        )
        connection.executemany(
            "INSERT INTO materials (id, code, name, stock_unit_id) VALUES (?, ?, ?, ?)",
            [
                (1, "MAT-000001", "PLA Preto", 1),
                (2, "MAT-000002", "Argola", 2),
            ],
        )
    register_stock_movement(
        item_type="material", item_id=1, movement_type="purchase",
        quantity_milli=1000000, value_cents=10000,
    )
    register_stock_movement(
        item_type="material", item_id=2, movement_type="purchase",
        quantity_milli=10000, value_cents=5000,
    )
    project_id = create_project(
        name="Chaveiro Bat",
        entry_date="2026-12-08",
        project_type="cliente",
        priority="normal",
        status="viabilidade",
    )
    save_project_feasibility(
        project_id,
        filament_material_id=1,
        piece_weight_grams_milli=20000,
        planned_quantity_milli=5000,
        labor_hours_milli=0,
        hourly_rate_cents=4000,
        labor_minutes_milli_per_unit=2000,
        machine_minutes_milli_per_unit=0,
        expected_sale_price_cents=0,
        contingency_basis_points=0,
        notes="",
    )
    save_project_components(
        project_id,
        [{"material_id": 2, "quantity_milli": 2000}],
    )
    return project_id


def test_project_not_approved_cannot_launch(project_launch_db):
    project_id = project_launch_db
    set_project_approval(project_id, APPROVAL_NOT_APPROVED)

    with pytest.raises(ValueError, match="Aprove o projeto"):
        launch_approved_project(project_id)

    assert get_project(project_id)["product_id"] is None


def test_approved_project_creates_product_and_finalized_recipe(project_launch_db):
    project_id = project_launch_db
    set_project_approval(project_id, APPROVAL_APPROVED)

    result = launch_approved_project(project_id)

    project = get_project(project_id)
    assert project["product_id"] == result["product_id"]
    assert project["recipe_id"] == result["recipe_id"]
    assert result["product_code"] == "0001"
    assert result["sale_price_cents"] > 0

    with database_connection.get_connection() as connection:
        product = connection.execute(
            "SELECT * FROM products WHERE id=?", (result["product_id"],)
        ).fetchone()
        recipe = connection.execute(
            "SELECT * FROM product_recipes WHERE id=?", (result["recipe_id"],)
        ).fetchone()
        version = connection.execute(
            "SELECT * FROM recipe_versions WHERE recipe_id=?", (result["recipe_id"],)
        ).fetchone()
        items = connection.execute(
            "SELECT * FROM recipe_items WHERE recipe_version_id=? ORDER BY material_id",
            (version["id"],),
        ).fetchall()

    assert product["name"] == "Chaveiro Bat"
    assert recipe["is_default"] == 1
    assert version["finalized_at"] is not None
    assert len(items) == 2
    assert items[0]["quantity_milli"] == 20000000  # 20 g, stored as millionths
    assert items[1]["quantity_milli"] == 2000000   # 2 units, stored as millionths


def test_changed_stock_cost_requires_reapproval(project_launch_db):
    project_id = project_launch_db
    set_project_approval(project_id, APPROVAL_APPROVED)
    register_stock_movement(
        item_type="material", item_id=2, movement_type="purchase",
        quantity_milli=10000, value_cents=7000,
    )

    with pytest.raises(ValueError, match="mudaram após a aprovação"):
        launch_approved_project(project_id)

def test_approval_can_be_recorded_when_material_stock_is_empty(
    project_launch_db, monkeypatch
):
    monkeypatch.setattr(
        project_launch_service,
        "get_stock_valuation",
        lambda item_type, material_id: {
            "quantity_milli": 0,
            "value_cents": 0,
            "average_cost_cents_per_milli": 0,
        },
    )

    set_project_approval(project_launch_db, APPROVAL_NOT_APPROVED)

def test_projects_page_module_has_valid_python_syntax():
    import ast
    from pathlib import Path

    source = Path("app/ui/pages/projects_page.py").read_text(encoding="utf-8")
    ast.parse(source)
