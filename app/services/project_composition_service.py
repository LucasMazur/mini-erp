from fractions import Fraction

from app.database.connection import get_connection
from app.services.material_service import get_material
from app.services.stock_service import get_stock_valuation
from app.services.cost_settings_service import calculate_production_cost_components


def _round_fraction(value):
    if not isinstance(value, Fraction):
        value = Fraction(value)
    if value < 0:
        return -_round_fraction(-value)
    return (2 * value.numerator + value.denominator) // (2 * value.denominator)


def list_project_components(project_id):
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT c.*, m.name AS material_name, m.code AS material_code,
                      u.name AS unit_name, u.symbol AS unit_symbol
               FROM project_material_components c
               JOIN materials m ON m.id=c.material_id
               JOIN units u ON u.id=m.stock_unit_id
               WHERE c.project_id=? ORDER BY c.id""",
            (project_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def save_project_components(project_id, components):
    normalized = []
    for item in components:
        material_id = int(item["material_id"])
        quantity_milli = int(item["quantity_milli"])
        override = item.get("unit_cost_override_cents")
        if quantity_milli <= 0:
            raise ValueError("A quantidade dos componentes deve ser maior que zero.")
        if override is not None:
            override = int(override)
            if override < 0:
                raise ValueError("O custo manual do componente não pode ser negativo.")
        material = get_material(material_id)
        if not material or not material.get("active"):
            raise ValueError("Selecione um material ativo para o componente.")
        normalized.append((material_id, quantity_milli, override))

    with get_connection() as connection:
        if not connection.execute(
            "SELECT id FROM projects WHERE id=?", (project_id,)
        ).fetchone():
            raise ValueError("Projeto não encontrado.")
        connection.execute(
            "DELETE FROM project_material_components WHERE project_id=?",
            (project_id,),
        )
        connection.executemany(
            """INSERT INTO project_material_components
               (project_id, material_id, quantity_milli, unit_cost_override_cents)
               VALUES (?, ?, ?, ?)""",
            [(project_id, material_id, qty, override)
             for material_id, qty, override in normalized],
        )


def _material_cost(material_id, quantity_milli, override_cents=None):
    material = get_material(int(material_id))
    if not material:
        raise ValueError("Material da composição não encontrado.")
    if override_cents is not None:
        cost = (int(quantity_milli) * int(override_cents) + 500) // 1000
        return cost, material
    valuation = get_stock_valuation("material", int(material_id))
    average = valuation["average_cost_cents_per_milli"]
    return _round_fraction(average * int(quantity_milli)), material


def calculate_project_composition_costs(
    filament_material_id=None, piece_weight_grams_milli=0, components=None,
):
    components = components or []
    filament_cost = 0
    filament_name = ""
    if filament_material_id and int(piece_weight_grams_milli or 0) > 0:
        filament_cost, filament = _material_cost(
            int(filament_material_id), int(piece_weight_grams_milli)
        )
        unit_symbol = (filament.get("unit_symbol") or "").strip().lower()
        unit_name = (filament.get("unit_name") or "").strip().lower()
        if unit_symbol not in ("g", "gr", "gram", "grama", "gramas") and unit_name not in ("grama", "gramas", "gram"):
            raise ValueError(
                "A matéria-prima principal precisa estar cadastrada em gramas (g) "
                "para calcular o peso da peça corretamente."
            )
        filament_name = filament["name"]

    component_total = 0
    component_details = []
    for item in components:
        cost, material = _material_cost(
            item["material_id"], item["quantity_milli"],
            item.get("unit_cost_override_cents"),
        )
        component_total += cost
        component_details.append({
            "material_id": int(item["material_id"]),
            "name": material["name"],
            "quantity_milli": int(item["quantity_milli"]),
            "unit_symbol": material.get("unit_symbol") or "un",
            "cost_cents": cost,
        })

    return {
        "filament_material_id": int(filament_material_id) if filament_material_id else None,
        "filament_name": filament_name,
        "piece_weight_grams_milli": int(piece_weight_grams_milli or 0),
        "filament_cost_cents": filament_cost,
        "components": component_details,
        "components_cost_cents": component_total,
        "material_cost_per_unit_cents": filament_cost + component_total,
    }


def calculate_project_manufacturing_cost(
    feasibility, components=None, filament_material_id=None,
    piece_weight_grams_milli=None,
):
    feasibility = feasibility or {}
    filament_id = (
        filament_material_id if filament_material_id is not None
        else feasibility.get("filament_material_id")
    )
    weight = (
        piece_weight_grams_milli if piece_weight_grams_milli is not None
        else feasibility.get("piece_weight_grams_milli", 0)
    )
    if components is None:
        project_id = feasibility.get("project_id")
        components = list_project_components(project_id) if project_id else []

    composition = calculate_project_composition_costs(filament_id, weight, components)
    labor_minutes = int(feasibility.get("labor_minutes_milli_per_unit") or 0)
    machine_minutes = int(feasibility.get("machine_minutes_milli_per_unit") or 0)
    cost_components = calculate_production_cost_components(
        {
            "labor_minutes_milli_per_unit": labor_minutes,
            "machine_minutes_milli_per_unit": machine_minutes,
            "other_variable_cost_per_unit_cents": 0,
            "labor_cost_per_unit_cents": 0,
            "variable_cost_per_unit_cents": 0,
        },
        composition["material_cost_per_unit_cents"],
        1,
        force_usage_model=True,
    )
    unit_total = (
        composition["material_cost_per_unit_cents"]
        + cost_components["labor_cost_cents"]
        + cost_components["variable_cost_cents"]
    )
    return {
        **composition,
        **cost_components,
        "labor_minutes_milli_per_unit": labor_minutes,
        "machine_minutes_milli_per_unit": machine_minutes,
        "total_unit_cost_cents": unit_total,
    }
