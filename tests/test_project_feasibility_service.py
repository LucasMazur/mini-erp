import sqlite3

import pytest

from app.services import project_feasibility_service as service


@pytest.fixture
def feasibility_db(tmp_path, monkeypatch):
    path = tmp_path / "feasibility.db"

    def connection():
        db = sqlite3.connect(path, timeout=30)
        db.row_factory = sqlite3.Row
        return db

    with connection() as db:
        db.executescript("""
            CREATE TABLE projects (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
            INSERT INTO projects (id, name) VALUES (1, 'Projeto teste');
            CREATE TABLE project_feasibility (
                id INTEGER PRIMARY KEY,
                project_id INTEGER NOT NULL UNIQUE,
                labor_hours_milli INTEGER NOT NULL DEFAULT 0,
                hourly_rate_cents INTEGER NOT NULL DEFAULT 0,
                project_materials_cents INTEGER NOT NULL DEFAULT 0,
                prototype_cost_cents INTEGER NOT NULL DEFAULT 0,
                outsourced_cost_cents INTEGER NOT NULL DEFAULT 0,
                other_project_cost_cents INTEGER NOT NULL DEFAULT 0,
                contingency_basis_points INTEGER NOT NULL DEFAULT 0,
                manufacturing_unit_cost_cents INTEGER NOT NULL DEFAULT 0,
                planned_quantity_milli INTEGER NOT NULL DEFAULT 1000,
                expected_sale_price_cents INTEGER NOT NULL DEFAULT 0,
                estimated_project_cost_cents INTEGER NOT NULL DEFAULT 0,
                fully_loaded_unit_cost_cents INTEGER NOT NULL DEFAULT 0,
                estimated_unit_profit_cents INTEGER NOT NULL DEFAULT 0,
                gross_margin_basis_points INTEGER,
                notes TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
        """)
    monkeypatch.setattr(service, "get_connection", connection)
    return connection


def test_calculate_project_cost_and_unit_cost():
    result = service.calculate_feasibility({
        "labor_hours_milli": 3500,
        "hourly_rate_cents": 5000,
        "project_materials_cents": 10000,
        "prototype_cost_cents": 2000,
        "outsourced_cost_cents": 1500,
        "other_project_cost_cents": 1000,
        "contingency_basis_points": 1000,
        "manufacturing_unit_cost_cents": 425,
        "planned_quantity_milli": 10000,
        "expected_sale_price_cents": 6000,
    })
    assert result["labor_cost_cents"] == 17500
    assert result["base_project_cost_cents"] == 32000
    assert result["estimated_project_cost_cents"] == 35200
    assert result["fully_loaded_unit_cost_cents"] == 3945
    assert result["estimated_unit_profit_cents"] == 2055
    assert result["gross_margin_basis_points"] == 3425


def test_save_and_load_feasibility_estimate(feasibility_db):
    saved = service.save_project_feasibility(
        1,
        labor_hours_milli=2000,
        hourly_rate_cents=6000,
        project_materials_cents=5000,
        planned_quantity_milli=5000,
        manufacturing_unit_cost_cents=800,
        expected_sale_price_cents=5000,
        contingency_basis_points=500,
        notes="Estimativa inicial",
    )
    loaded = service.get_project_feasibility(1)
    assert saved["estimated_project_cost_cents"] == 17600
    assert loaded["notes"] == "Estimativa inicial"
    assert loaded["fully_loaded_unit_cost_cents"] == 4320


def test_quantity_must_be_positive():
    with pytest.raises(ValueError, match="quantidade planejada"):
        service.calculate_feasibility({"planned_quantity_milli": 0})
