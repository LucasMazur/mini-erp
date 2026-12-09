from app.database.connection import get_connection
from app.services.project_composition_service import (
    calculate_project_manufacturing_cost, list_project_components,
)


def calculate_feasibility(values: dict) -> dict:
    """Calcula custos fixos do projeto, rateio e margem por unidade."""
    hours_milli = max(0, int(values.get("labor_hours_milli", 0)))
    hourly_rate_cents = max(0, int(values.get("hourly_rate_cents", 0)))
    labor_cost = (hours_milli * hourly_rate_cents + 500) // 1000

    base_project_cost = (
        labor_cost
        + max(0, int(values.get("project_materials_cents", 0)))
        + max(0, int(values.get("prototype_cost_cents", 0)))
        + max(0, int(values.get("outsourced_cost_cents", 0)))
        + max(0, int(values.get("other_project_cost_cents", 0)))
    )
    contingency_bps = max(0, int(values.get("contingency_basis_points", 0)))
    contingency_cost = (base_project_cost * contingency_bps + 5000) // 10000
    project_total = base_project_cost + contingency_cost

    quantity_milli = int(values.get("planned_quantity_milli", 1000))
    if quantity_milli <= 0:
        raise ValueError("A quantidade planejada deve ser maior que zero.")

    project_cost_per_unit = (
        project_total * 1000 + quantity_milli // 2
    ) // quantity_milli
    manufacturing_unit_cost = max(
        0, int(values.get("manufacturing_unit_cost_cents", 0))
    )
    fully_loaded_unit_cost = manufacturing_unit_cost + project_cost_per_unit
    sale_price = max(0, int(values.get("expected_sale_price_cents", 0)))
    unit_profit = sale_price - fully_loaded_unit_cost
    margin_bps = (
        (
            (abs(unit_profit) * 10000 + sale_price // 2) // sale_price
        ) * (1 if unit_profit >= 0 else -1)
        if sale_price > 0
        else None
    )

    result = dict(values)
    result.update({
        "labor_cost_cents": labor_cost,
        "base_project_cost_cents": base_project_cost,
        "contingency_cost_cents": contingency_cost,
        "estimated_project_cost_cents": project_total,
        "project_cost_per_unit_cents": project_cost_per_unit,
        "fully_loaded_unit_cost_cents": fully_loaded_unit_cost,
        "estimated_unit_profit_cents": unit_profit,
        "gross_margin_basis_points": margin_bps,
    })
    return result


def get_project_feasibility(project_id: int) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM project_feasibility WHERE project_id = ?",
            (project_id,),
        ).fetchone()
        return dict(row) if row else None


def save_project_feasibility(project_id: int, **values) -> dict:
    with get_connection() as connection:
        exists = connection.execute(
            "SELECT id FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if exists is None:
            raise ValueError("Projeto não encontrado.")

    components = list_project_components(project_id)
    calculation_values = dict(values)
    calculation_values["project_id"] = project_id
    has_composition = bool(
        values.get("filament_material_id")
        or int(values.get("piece_weight_grams_milli", 0))
        or components
        or int(values.get("labor_minutes_milli_per_unit", 0))
        or int(values.get("machine_minutes_milli_per_unit", 0))
    )
    if has_composition:
        manufacturing = calculate_project_manufacturing_cost(
            calculation_values, components=components
        )
        calculation_values["manufacturing_unit_cost_cents"] = (
            manufacturing["total_unit_cost_cents"]
        )

    calculated = calculate_feasibility(calculation_values)
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO project_feasibility (
                project_id, labor_hours_milli, hourly_rate_cents,
                project_materials_cents, prototype_cost_cents,
                outsourced_cost_cents, other_project_cost_cents,
                contingency_basis_points, manufacturing_unit_cost_cents,
                planned_quantity_milli, expected_sale_price_cents,
                estimated_project_cost_cents, fully_loaded_unit_cost_cents,
                estimated_unit_profit_cents, gross_margin_basis_points, notes,
                filament_material_id, piece_weight_grams_milli,
                labor_minutes_milli_per_unit, machine_minutes_milli_per_unit
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(project_id) DO UPDATE SET
                labor_hours_milli=excluded.labor_hours_milli,
                hourly_rate_cents=excluded.hourly_rate_cents,
                project_materials_cents=excluded.project_materials_cents,
                prototype_cost_cents=excluded.prototype_cost_cents,
                outsourced_cost_cents=excluded.outsourced_cost_cents,
                other_project_cost_cents=excluded.other_project_cost_cents,
                contingency_basis_points=excluded.contingency_basis_points,
                manufacturing_unit_cost_cents=excluded.manufacturing_unit_cost_cents,
                planned_quantity_milli=excluded.planned_quantity_milli,
                expected_sale_price_cents=excluded.expected_sale_price_cents,
                estimated_project_cost_cents=excluded.estimated_project_cost_cents,
                fully_loaded_unit_cost_cents=excluded.fully_loaded_unit_cost_cents,
                estimated_unit_profit_cents=excluded.estimated_unit_profit_cents,
                gross_margin_basis_points=excluded.gross_margin_basis_points,
                notes=excluded.notes,
                filament_material_id=excluded.filament_material_id,
                piece_weight_grams_milli=excluded.piece_weight_grams_milli,
                labor_minutes_milli_per_unit=excluded.labor_minutes_milli_per_unit,
                machine_minutes_milli_per_unit=excluded.machine_minutes_milli_per_unit,
                updated_at=CURRENT_TIMESTAMP""",
            (
                project_id,
                int(values.get("labor_hours_milli", 0)),
                int(values.get("hourly_rate_cents", 0)),
                int(values.get("project_materials_cents", 0)),
                int(values.get("prototype_cost_cents", 0)),
                int(values.get("outsourced_cost_cents", 0)),
                int(values.get("other_project_cost_cents", 0)),
                int(values.get("contingency_basis_points", 0)),
                int(calculation_values.get("manufacturing_unit_cost_cents", 0)),
                int(values.get("planned_quantity_milli", 1000)),
                int(values.get("expected_sale_price_cents", 0)),
                calculated["estimated_project_cost_cents"],
                calculated["fully_loaded_unit_cost_cents"],
                calculated["estimated_unit_profit_cents"],
                calculated["gross_margin_basis_points"],
                values.get("notes") or None,
                values.get("filament_material_id"),
                int(values.get("piece_weight_grams_milli", 0)),
                int(values.get("labor_minutes_milli_per_unit", 0)),
                int(values.get("machine_minutes_milli_per_unit", 0)),
            ),
        )
    return calculated
