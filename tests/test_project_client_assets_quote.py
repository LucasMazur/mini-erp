import pytest

import app.database.connection as database_connection
from app.database.initialize import initialize_database
from app.services.client_service import create_client
from app.services.project_service import create_project, get_project
from app.services.project_cost_service import (
    add_project_cost_item, list_project_cost_items, seed_project_cost_template,
    update_project_cost_item,
)
from app.services.project_quote_service import (
    add_project_quote_line, get_project_quote_preview,
)
from app.services import project_quote_service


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

def test_standard_cost_template_is_idempotent_and_items_are_editable(isolated_database):
    project_id = _create_project()

    assert seed_project_cost_template(project_id) == 17
    assert seed_project_cost_template(project_id) == 0

    item = list_project_cost_items(project_id)[0]
    update_project_cost_item(
        item["id"],
        category=item["category"],
        description=item["description"],
        quantity_milli=2000,
        unit_label=item["unit_label"],
        unit_cost_cents=1250,
    )
    updated = next(
        row for row in list_project_cost_items(project_id)
        if row["id"] == item["id"]
    )
    assert updated["total_cost_cents"] == 2500

    variable_item = next(
        row for row in list_project_cost_items(project_id)
        if row["category"] == "variable"
    )
    assert "Consumíveis" in variable_item["description"]


def test_adding_commercial_lines_keeps_auto_base_line(isolated_database):
    project_id = _create_project()
    add_project_cost_item(
        project_id, category="material", description="Material",
        quantity_milli=1000, unit_label="lote", unit_cost_cents=10000,
    )

    add_project_quote_line(project_id, "Pintura", 1000, "un", 2500)
    add_project_quote_line(project_id, "Montagem", 1000, "un", 1500)
    preview = get_project_quote_preview(project_id)

    assert len(preview["lines"]) == 3
    assert sum(bool(line.get("is_auto")) for line in preview["lines"]) == 1
    assert preview["total_cents"] == 15385 + 2500 + 1500

def test_quote_price_accounts_for_global_commercial_fees(isolated_database, monkeypatch):
    project_id = _create_project()
    add_project_cost_item(
        project_id, category="material", description="Material",
        quantity_milli=1000, unit_label="lote", unit_cost_cents=10000,
    )
    monkeypatch.setattr(
        project_quote_service,
        "get_cost_settings",
        lambda: {
            "payment_fee_basis_points": 500,
            "marketplace_fee_basis_points": 0,
            "sales_tax_basis_points": 0,
        },
    )

    preview = get_project_quote_preview(project_id)

    # 35% target margin + 5% payment fee: 100 / (1 - .35 - .05) = 166.67
    assert preview["suggested_unit_price_cents"] == 16667
    assert preview["commercial_fee_basis_points"] == 500
    assert preview["commercial_fees_per_unit_cents"] == 833
    assert preview["itemized_margin_basis_points"] == 3500

