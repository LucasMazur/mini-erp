from pathlib import Path

import pytest

import app.database.connection as database_connection
from app.database.initialize import initialize_database
from app.services.client_service import create_client
from app.services.project_service import create_project, get_project
from app.services.project_cost_service import add_project_cost_item
from app.services.project_quote_service import get_project_quote_preview


@pytest.fixture
def isolated_database(tmp_path, monkeypatch):
    database_path = tmp_path / "mini_erp_test.db"
    monkeypatch.setattr(
        database_connection, "get_database_path", lambda: database_path
    )
    initialize_database()
    return database_path


def _create_project(**extra):
    values = {
        "name": "Suporte personalizado",
        "entry_date": "2026-12-08",
        "project_type": "cliente",
        "priority": "normal",
        "status": "entrada",
    }
    values.update(extra)
    return create_project(**values)


def test_project_can_link_to_registered_client(isolated_database):
    client_id = create_client(
        name="Cliente de teste", document="00.000.000/0000-00"
    )
    project_id = _create_project(client_id=client_id)

    project = get_project(project_id)

    assert project["client_id"] == client_id
    assert project["client_display_name"] == "Cliente de teste"
    assert project["client_name"] == "Cliente de teste"


def test_itemized_costs_suggest_quote_using_target_margin(isolated_database):
    project_id = _create_project()
    add_project_cost_item(
        project_id,
        category="material",
        description="PLA e ferragens",
        quantity_milli=1000,
        unit_label="lote",
        unit_cost_cents=10000,
    )

    preview = get_project_quote_preview(project_id)

    # R$100 cost / (1 - 35% gross margin) = R$153.85 suggested price.
    assert preview["itemized_cost_cents"] == 10000
    assert preview["suggested_unit_price_cents"] == 15385
    assert preview["selected_unit_price_cents"] == 15385
    assert preview["total_cents"] == 15385
    assert preview["itemized_margin_basis_points"] == 3500


def test_quote_line_total_uses_thousandths_and_rounds(isolated_database):
    project_id = _create_project()
    add_project_cost_item(
        project_id,
        category="other",
        description="Serviço",
        quantity_milli=1500,
        unit_label="h",
        unit_cost_cents=1000,
    )

    preview = get_project_quote_preview(project_id)

    assert preview["itemized_cost_cents"] == 1500
    assert preview["suggested_unit_price_cents"] == 2308
