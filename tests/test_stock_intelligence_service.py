import sqlite3
from datetime import date

import pytest

from app.services import stock_intelligence_service


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    database_path = tmp_path / "test_stock_intelligence.db"

    def get_test_connection():
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    monkeypatch.setattr(
        stock_intelligence_service,
        "get_connection",
        get_test_connection,
    )

    with get_test_connection() as connection:
        connection.executescript("""
            CREATE TABLE units (
                id INTEGER PRIMARY KEY,
                symbol TEXT NOT NULL
            );

            CREATE TABLE materials (
                id INTEGER PRIMARY KEY,
                code TEXT,
                name TEXT NOT NULL,
                stock_unit_id INTEGER NOT NULL,
                minimum_stock_quantity_milli INTEGER NOT NULL DEFAULT 0,
                target_stock_quantity_milli INTEGER NOT NULL DEFAULT 0,
                active INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (stock_unit_id) REFERENCES units(id)
            );

            CREATE TABLE stock_movements (
                id INTEGER PRIMARY KEY,
                material_id INTEGER NOT NULL,
                movement_type TEXT NOT NULL,
                quantity_milli INTEGER NOT NULL,
                value_cents INTEGER NOT NULL DEFAULT 0,
                occurred_at TEXT NOT NULL,
                reversal_of_id INTEGER,
                FOREIGN KEY (material_id) REFERENCES materials(id)
            );

            INSERT INTO units (id, symbol) VALUES (1, 'g');
            INSERT INTO materials (
                id, code, name, stock_unit_id,
                minimum_stock_quantity_milli,
                target_stock_quantity_milli
            ) VALUES (1, 'PLA001', 'PLA', 1, 500000, 2000000);
        """)

    return get_test_connection


def test_calculates_replenishment_and_estimated_cost(test_db):
    with test_db() as connection:
        connection.execute("""
            INSERT INTO stock_movements (
                material_id, movement_type, quantity_milli,
                value_cents, occurred_at
            ) VALUES (1, 'purchase', 300000, 3000, '2026-11-25')
        """)

    result = stock_intelligence_service.get_stock_intelligence(
        date(2026, 12, 1)
    )[0]

    assert result["current_quantity_milli"] == 300000
    assert result["replenishment_quantity_milli"] == 1700000
    assert result["estimated_replenishment_cost_cents"] == 17000
    assert result["status"] == "Abaixo do mínimo"


def test_does_not_suggest_replenishment_without_target(test_db):
    with test_db() as connection:
        connection.execute("""
            UPDATE materials
            SET target_stock_quantity_milli = 0
            WHERE id = 1
        """)

    result = stock_intelligence_service.get_stock_intelligence(
        date(2026, 12, 1)
    )[0]

    assert result["replenishment_quantity_milli"] is None
    assert result["estimated_replenishment_cost_cents"] is None


def test_consumption_excludes_reversed_production_movements(test_db):
    with test_db() as connection:
        connection.execute("""
            INSERT INTO stock_movements (
                id, material_id, movement_type, quantity_milli,
                value_cents, occurred_at
            ) VALUES
                (10, 1, 'production_consumption', -40000, -400, '2026-11-20'),
                (11, 1, 'production_consumption', -25000, -250, '2026-11-22')
        """)
        connection.execute("""
            INSERT INTO stock_movements (
                material_id, movement_type, quantity_milli,
                value_cents, occurred_at, reversal_of_id
            ) VALUES (
                1, 'reversal', 40000, 400, '2026-11-23', 10
            )
        """)

    result = stock_intelligence_service.get_stock_intelligence(
        date(2026, 12, 1)
    )[0]

    assert result["consumption_30d_milli"] == 25000
    assert result["consumption_60d_milli"] == 25000
    assert result["consumption_90d_milli"] == 25000


def test_prioritizes_materials_below_minimum(test_db):
    with test_db() as connection:
        connection.execute("""
            INSERT INTO materials (
                id, code, name, stock_unit_id,
                minimum_stock_quantity_milli,
                target_stock_quantity_milli
            ) VALUES (2, 'PLA002', 'Material normal', 1, 500000, 2000000)
        """)
        connection.execute("""
            INSERT INTO stock_movements (
                material_id, movement_type, quantity_milli,
                value_cents, occurred_at
            ) VALUES (1, 'purchase', 300000, 3000, '2026-11-25'),
                     (2, 'purchase', 1000000, 10000, '2026-11-25')
        """)

    result = stock_intelligence_service.get_stock_intelligence(
        date(2026, 12, 1)
    )

    assert [material["name"] for material in result] == [
        "PLA",
        "Material normal",
    ]
