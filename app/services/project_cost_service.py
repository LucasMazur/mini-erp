from app.database.connection import get_connection


COST_CATEGORIES = {
    "material": "Materiais",
    "labor": "Mão de obra / desenvolvimento",
    "printing": "Impressão / fabricação",
    "equipment": "Uso de equipamento / depreciação",
    "energy": "Energia elétrica",
    "variable": "Custos variáveis de fabricação",
    "finishing": "Acabamento / pintura",
    "prototype": "Protótipos e testes",
    "outsourced": "Serviços terceirizados",
    "other": "Outros custos",
}


def _line_total(quantity_milli: int, unit_cost_cents: int) -> int:
    if quantity_milli <= 0 or unit_cost_cents < 0:
        raise ValueError("Quantidade e custo unitário inválidos.")
    return (quantity_milli * unit_cost_cents + 500) // 1000


def add_project_cost_item(project_id: int, **values) -> int:
    category = values.get("category", "other")
    description = (values.get("description") or "").strip()
    quantity = int(values.get("quantity_milli", 1000))
    unit_cost = int(values.get("unit_cost_cents", 0))
    if category not in COST_CATEGORIES:
        raise ValueError("Categoria de custo inválida.")
    if not description:
        raise ValueError("Informe a descrição do custo.")
    total = _line_total(quantity, unit_cost)
    with get_connection() as connection:
        exists = connection.execute(
            "SELECT id FROM projects WHERE id=?", (project_id,)
        ).fetchone()
        if not exists:
            raise ValueError("Projeto não encontrado.")
        cursor = connection.execute(
            """INSERT INTO project_cost_items
            (project_id, category, description, quantity_milli, unit_label,
             unit_cost_cents, total_cost_cents, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (project_id, category, description, quantity,
             values.get("unit_label") or "un", unit_cost, total,
             values.get("notes") or None),
        )
        return cursor.lastrowid


def list_project_cost_items(project_id: int) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT * FROM project_cost_items WHERE project_id=?
            ORDER BY category, id""", (project_id,)
        ).fetchall()
        return [dict(row) for row in rows]


def delete_project_cost_item(item_id: int) -> None:
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM project_cost_items WHERE id=?", (item_id,)
        )
        if not cursor.rowcount:
            raise ValueError("Item de custo não encontrado.")


def project_cost_totals(project_id: int) -> dict:
    items = list_project_cost_items(project_id)
    totals = {category: 0 for category in COST_CATEGORIES}
    for item in items:
        totals[item["category"]] += item["total_cost_cents"]
    totals["grand_total_cents"] = sum(totals.values())
    return totals

PROJECT_COST_TEMPLATE = (
    ("labor", "Modelagem / desenvolvimento técnico", "h"),
    ("labor", "Preparação de arquivos e testes", "h"),
    ("labor", "Mão de obra direta de fabricação", "h"),
    ("material", "Material principal (PLA, PETG ou outro)", "g"),
    ("material", "Material de suporte / perdas", "g"),
    ("printing", "Tempo de impressão / máquina", "h"),
    ("equipment", "Uso / depreciação do equipamento", "h"),
    ("energy", "Energia elétrica / consumo da máquina", "kWh"),
    ("variable", "Consumíveis, perdas e custos variáveis por unidade", "un"),
    ("prototype", "Protótipos e iterações", "un"),
    ("finishing", "Acabamento / lixamento", "h"),
    ("finishing", "Pintura, primer e verniz", "h"),
    ("labor", "Montagem e ajustes", "h"),
    ("material", "Componentes, ferragens e acessórios", "un"),
    ("other", "Embalagem e proteção", "un"),
    ("outsourced", "Serviços terceirizados", "un"),
    ("other", "Frete / entrega", "un"),
)


def seed_project_cost_template(project_id: int) -> int:
    """Inclui os itens padrão que ainda não existem; valores começam em zero."""
    with get_connection() as connection:
        exists = connection.execute(
            "SELECT id FROM projects WHERE id=?", (project_id,)
        ).fetchone()
        if not exists:
            raise ValueError("Projeto não encontrado.")
        inserted = 0
        for category, description, unit_label in PROJECT_COST_TEMPLATE:
            row = connection.execute(
                """SELECT id FROM project_cost_items
                WHERE project_id=? AND description=? LIMIT 1""",
                (project_id, description),
            ).fetchone()
            if row:
                continue
            connection.execute(
                """INSERT INTO project_cost_items
                (project_id, category, description, quantity_milli,
                 unit_label, unit_cost_cents, total_cost_cents)
                VALUES (?, ?, ?, 1000, ?, 0, 0)""",
                (project_id, category, description, unit_label),
            )
            inserted += 1
        return inserted


def update_project_cost_item(item_id: int, **values) -> None:
    category = values.get("category", "other")
    description = (values.get("description") or "").strip()
    quantity = int(values.get("quantity_milli", 1000))
    unit_cost = int(values.get("unit_cost_cents", 0))
    if category not in COST_CATEGORIES:
        raise ValueError("Categoria de custo inválida.")
    if not description:
        raise ValueError("Informe a descrição do custo.")
    total = _line_total(quantity, unit_cost)
    with get_connection() as connection:
        cursor = connection.execute(
            """UPDATE project_cost_items SET category=?, description=?,
            quantity_milli=?, unit_label=?, unit_cost_cents=?,
            total_cost_cents=? WHERE id=?""",
            (category, description, quantity, values.get("unit_label") or "un",
             unit_cost, total, item_id),
        )
        if not cursor.rowcount:
            raise ValueError("Item de custo não encontrado.")
