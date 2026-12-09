import json
from fractions import Fraction

from app.database.connection import get_connection
from app.services.cost_settings_service import get_cost_settings
from app.services.project_composition_service import list_project_components
from app.services.project_feasibility_service import get_project_feasibility
from app.services.project_quote_service import get_project_quote_preview
from app.services.stock_service import _get_balances, get_stock_valuation


APPROVAL_PENDING = "pending"
APPROVAL_APPROVED = "approved"
APPROVAL_NOT_APPROVED = "not_approved"


def _project_snapshot_data(project_id):
    project = None
    with get_connection() as connection:
        row = connection.execute(
            """SELECT id, code, name, objective, scope, constraints, deliverables, client_id
               FROM projects WHERE id=?""", (project_id,)
        ).fetchone()
        if row:
            project = dict(row)
    if not project:
        raise ValueError("Projeto não encontrado.")

    feasibility = get_project_feasibility(project_id)
    if not feasibility:
        raise ValueError("Salve a viabilidade antes de aprovar o projeto.")

    components = list_project_components(project_id)
    settings = get_cost_settings()
    material_ids = {
        int(item["material_id"]) for item in components
    }
    if feasibility.get("filament_material_id"):
        material_ids.add(int(feasibility["filament_material_id"]))
    stock_snapshot = {}
    for material_id in sorted(material_ids):
        valuation = get_stock_valuation("material", material_id)
        average = valuation["average_cost_cents_per_milli"]
        if not isinstance(average, Fraction):
            average = Fraction(average, 1)
        stock_snapshot[str(material_id)] = [
            int(average.numerator), int(average.denominator)
        ]
    with get_connection() as connection:
        project_cost_items = [
            list(row) for row in connection.execute(
                """SELECT category, description, quantity_milli, unit_label,
                          unit_cost_cents, total_cost_cents
                   FROM project_cost_items WHERE project_id=? ORDER BY id""",
                (project_id,),
            ).fetchall()
        ]
        manual_quote_lines = [
            list(row) for row in connection.execute(
                """SELECT description, quantity_milli, unit_label, unit_price_cents,
                          line_total_cents FROM project_quote_lines
                   WHERE project_id=? AND is_auto=0 ORDER BY id""",
                (project_id,),
            ).fetchall()
        ]
        quote_settings = connection.execute(
            "SELECT target_margin_basis_points FROM project_quote_settings WHERE project_id=?",
            (project_id,),
        ).fetchone()
    snapshot = {
        "project_cost_items": project_cost_items,
        "manual_quote_lines": manual_quote_lines,
        "target_margin_basis_points": (
            quote_settings["target_margin_basis_points"] if quote_settings else 3500
        ),
        "name": project["name"],
        "objective": project.get("objective"),
        "scope": project.get("scope"),
        "constraints": project.get("constraints"),
        "deliverables": project.get("deliverables"),
        "client_id": project.get("client_id"),
        "filament_material_id": feasibility.get("filament_material_id"),
        "piece_weight_grams_milli": int(feasibility.get("piece_weight_grams_milli") or 0),
        "components": [
            [int(item["material_id"]), int(item["quantity_milli"])]
            for item in components
        ],
        "labor_hours_milli": int(feasibility.get("labor_hours_milli") or 0),
        "labor_minutes_milli_per_unit": int(feasibility.get("labor_minutes_milli_per_unit") or 0),
        "machine_minutes_milli_per_unit": int(feasibility.get("machine_minutes_milli_per_unit") or 0),
        "planned_quantity_milli": int(feasibility.get("planned_quantity_milli") or 0),
        "stock_valuation": stock_snapshot,
        "cost_settings": settings,
    }
    return project, feasibility, components, json.dumps(
        snapshot, ensure_ascii=False, sort_keys=True
    )


def set_project_approval(project_id, status):
    if status not in (APPROVAL_APPROVED, APPROVAL_NOT_APPROVED):
        raise ValueError("Status de aprovação inválido.")
    _, _, _, snapshot = _project_snapshot_data(project_id)
    with get_connection() as connection:
        row = connection.execute(
            "SELECT product_id FROM projects WHERE id=?", (project_id,)
        ).fetchone()
        if not row:
            raise ValueError("Projeto não encontrado.")
        if row["product_id"]:
            raise ValueError("O produto já foi lançado; a aprovação não pode ser alterada.")
        connection.execute(
            """UPDATE projects SET approval_status=?, approval_snapshot=?,
               updated_at=CURRENT_TIMESTAMP WHERE id=?""",
            (
                status,
                snapshot if status == APPROVAL_APPROVED else None,
                project_id,
            ),
        )
    return status


def get_project_launch_status(project_id):
    with get_connection() as connection:
        row = connection.execute(
            """SELECT approval_status, product_id, recipe_id, approval_snapshot
               FROM projects WHERE id=?""",
            (project_id,),
        ).fetchone()
    return dict(row) if row else None


def is_project_approval_current(project_id):
    status = get_project_launch_status(project_id)
    if not status or status["approval_status"] != APPROVAL_APPROVED:
        return False
    if not status.get("approval_snapshot"):
        return False
    try:
        _, _, _, current_snapshot = _project_snapshot_data(project_id)
    except (ValueError, KeyError):
        return False
    return status["approval_snapshot"] == current_snapshot


def _unit_cost_for_material(connection, material_id):
    row = connection.execute(
        """SELECT m.id, m.name, m.active, u.id AS unit_id, u.name AS unit_name,
                  u.symbol AS unit_symbol, u.dimension
           FROM materials m JOIN units u ON u.id=m.stock_unit_id
           WHERE m.id=?""",
        (material_id,),
    ).fetchone()
    if not row or not row["active"] or not row["unit_id"]:
        raise ValueError("Um material da composição está inativo ou não existe.")
    balances = _get_balances(connection, "material_id", material_id)
    if balances["quantity_milli"] <= 0 or balances["value_cents"] <= 0:
        raise ValueError(
            f"'{row['name']}' está sem custo médio válido. Registre uma compra "
            "com quantidade e valor antes de lançar o produto."
        )
    unit_cost_cents = Fraction(
        balances["value_cents"] * 1000, balances["quantity_milli"]
    )
    return dict(row), unit_cost_cents


def launch_approved_project(project_id):
    project, feasibility, components, current_snapshot = _project_snapshot_data(project_id)
    status = get_project_launch_status(project_id)
    if not status:
        raise ValueError("Projeto não encontrado.")
    if status["approval_status"] != APPROVAL_APPROVED:
        raise ValueError("Aprove o projeto antes de lançar o produto e a receita.")
    if status["product_id"] or status["recipe_id"]:
        raise ValueError("Este projeto já possui produto e receita lançados.")

    with get_connection() as connection:
        saved_snapshot = connection.execute(
            "SELECT approval_snapshot FROM projects WHERE id=?", (project_id,)
        ).fetchone()["approval_snapshot"]
    if not saved_snapshot or saved_snapshot != current_snapshot:
        raise ValueError(
            "A composição ou os custos globais mudaram após a aprovação. "
            "Aprove o projeto novamente antes de lançar."
        )
    approved_data = json.loads(saved_snapshot)

    filament_id = feasibility.get("filament_material_id")
    weight_milli = int(feasibility.get("piece_weight_grams_milli") or 0)
    quantity_milli = int(feasibility.get("planned_quantity_milli") or 0)
    if not filament_id or weight_milli <= 0:
        raise ValueError("Informe a matéria-prima principal e o peso da peça.")
    if quantity_milli <= 0:
        raise ValueError("Informe a quantidade prevista do projeto.")

    recipe_materials = {int(filament_id): weight_milli}
    for item in components:
        material_id = int(item["material_id"])
        recipe_materials[material_id] = (
            recipe_materials.get(material_id, 0) + int(item["quantity_milli"])
        )

    quote_preview = get_project_quote_preview(project_id)
    if quote_preview.get("pricing_warning"):
        raise ValueError(quote_preview["pricing_warning"])
    sale_price_cents = int(quote_preview["suggested_unit_price_cents"] or 0)
    if sale_price_cents <= 0:
        raise ValueError("O preço sugerido não é válido. Confira os custos da viabilidade.")

    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        project_row = connection.execute(
            """SELECT name, approval_status, approval_snapshot, product_id, recipe_id
               FROM projects WHERE id=?""",
            (project_id,),
        ).fetchone()
        if not project_row or project_row["approval_status"] != APPROVAL_APPROVED:
            raise ValueError("O projeto não está aprovado.")
        if project_row["product_id"] or project_row["recipe_id"]:
            raise ValueError("Este projeto já foi lançado.")
        if project_row["approval_snapshot"] != current_snapshot:
            raise ValueError(
                "A aprovação mudou durante o lançamento. Aprove novamente."
            )

        material_rows = {}
        for material_id in recipe_materials:
            material, _unit_cost = _unit_cost_for_material(connection, material_id)
            current_balances = _get_balances(connection, "material_id", material_id)
            approved_stock = approved_data.get("stock_valuation", {}).get(str(material_id))
            current_average = (
                Fraction(current_balances["value_cents"], current_balances["quantity_milli"])
                if current_balances["quantity_milli"] > 0 else Fraction(0, 1)
            )
            current_stock = [
                int(current_average.numerator), int(current_average.denominator)
            ]
            if approved_stock != current_stock:
                raise ValueError(
                    "O estoque ou custo médio mudou após a aprovação. "
                    "Aprove o projeto novamente."
                )
            material_rows[material_id] = material

        filament = material_rows[int(filament_id)]
        if filament["unit_symbol"].lower() not in ("g", "gr", "gram", "grama", "gramas"):
            raise ValueError(
                "A matéria-prima principal precisa ter unidade de estoque em gramas (g)."
            )

        unit = connection.execute(
            "SELECT id FROM units WHERE symbol='un' AND active=1"
        ).fetchone()
        if not unit:
            raise ValueError("A unidade 'un' não está cadastrada no sistema.")

        last_code = connection.execute(
            """SELECT MAX(CAST(code AS INTEGER)) AS last_code FROM products
               WHERE code GLOB '[0-9][0-9][0-9][0-9]'"""
        ).fetchone()["last_code"] or 0
        if last_code >= 9999:
            raise ValueError("A sequência de códigos de produtos foi esgotada.")
        product_code = f"{last_code + 1:04d}"

        product_cursor = connection.execute(
            """INSERT INTO products (
                code, name, stock_unit_id, sale_price_cents, notes,
                labor_minutes_milli_per_unit, machine_minutes_milli_per_unit
            ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                product_code,
                project_row["name"].strip(),
                unit["id"],
                sale_price_cents,
                f"Produto lançado automaticamente do projeto {project.get('code') or project_id}.",
                int(feasibility.get("labor_minutes_milli_per_unit") or 0),
                int(feasibility.get("machine_minutes_milli_per_unit") or 0),
            ),
        )
        product_id = product_cursor.lastrowid

        recipe_name = f"{project_row['name'].strip()} - Receita"
        recipe_cursor = connection.execute(
            """INSERT INTO product_recipes (product_id, name, is_default, notes)
               VALUES (?, ?, 1, ?)""",
            (product_id, recipe_name, f"Gerada automaticamente pelo projeto {project.get('code') or project_id}."),
        )
        recipe_id = recipe_cursor.lastrowid
        version_cursor = connection.execute(
            "INSERT INTO recipe_versions (recipe_id, version_number, notes) VALUES (?, 1, ?)",
            (recipe_id, "Composição aprovada do projeto."),
        )
        version_id = version_cursor.lastrowid

        for material_id, material_quantity_milli in sorted(recipe_materials.items()):
            material = material_rows[material_id]
            recipe_quantity_milli = int(material_quantity_milli) * 1000
            connection.execute(
                """INSERT INTO recipe_items (
                    recipe_version_id, material_id, quantity_milli,
                    material_name_snapshot, unit_symbol_snapshot
                ) VALUES (?, ?, ?, ?, ?)""",
                (
                    version_id,
                    material_id,
                    recipe_quantity_milli,
                    material["name"],
                    material["unit_symbol"],
                ),
            )
        connection.execute(
            "UPDATE recipe_versions SET finalized_at=CURRENT_TIMESTAMP WHERE id=?",
            (version_id,),
        )
        connection.execute(
            """UPDATE projects SET product_id=?, recipe_id=?,
               updated_at=CURRENT_TIMESTAMP WHERE id=?""",
            (product_id, recipe_id, project_id),
        )
        return {
            "product_id": product_id,
            "product_code": product_code,
            "product_name": project_row["name"],
            "recipe_id": recipe_id,
            "recipe_name": recipe_name,
            "sale_price_cents": sale_price_cents,
        }
