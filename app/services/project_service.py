from app.database.connection import get_connection
from app.services.code_service import generate_next_code

PROJECT_STATUSES = (
    "entrada", "briefing", "viabilidade", "planejamento", "em_execucao",
    "testes", "entrega", "concluido", "cancelado",
)
PROJECT_PRIORITIES = ("baixa", "normal", "alta", "urgente")


def _client_snapshot(connection, client_id):
    if not client_id:
        return None
    row = connection.execute(
        "SELECT name FROM clients WHERE id=? AND active=1", (client_id,)
    ).fetchone()
    if row is None:
        raise ValueError("Cliente não encontrado ou inativo.")
    return row["name"]


def create_project(**values) -> int:
    name = (values.get("name") or "").strip()
    if not name:
        raise ValueError("O nome do projeto é obrigatório.")
    if values.get("priority", "normal") not in PROJECT_PRIORITIES:
        raise ValueError("Prioridade inválida.")
    if values.get("status", "entrada") not in PROJECT_STATUSES:
        raise ValueError("Status inválido.")
    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        client_id = values.get("client_id") or None
        client_name = _client_snapshot(connection, client_id) or (
            values.get("client_name") or None
        )
        code = generate_next_code(connection, "projects", "PRJ")
        cursor = connection.execute(
            """INSERT INTO projects (
                code, name, client_name, client_id, project_type, responsible,
                priority, status, entry_date, target_date, objective, client_need,
                scope, deliverables, constraints, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                code, name, client_name, client_id,
                values.get("project_type", "cliente"),
                values.get("responsible") or None,
                values.get("priority", "normal"), values.get("status", "entrada"),
                values["entry_date"], values.get("target_date") or None,
                values.get("objective") or None, values.get("client_need") or None,
                values.get("scope") or None, values.get("deliverables") or None,
                values.get("constraints") or None, values.get("notes") or None,
            ),
        )
        return cursor.lastrowid


def update_project(project_id: int, **values) -> None:
    name = (values.get("name") or "").strip()
    if not name:
        raise ValueError("O nome do projeto é obrigatório.")
    if values.get("priority") not in PROJECT_PRIORITIES:
        raise ValueError("Prioridade inválida.")
    if values.get("status") not in PROJECT_STATUSES:
        raise ValueError("Status inválido.")
    with get_connection() as connection:
        client_id = values.get("client_id") or None
        client_name = _client_snapshot(connection, client_id) or (
            values.get("client_name") or None
        )
        cursor = connection.execute(
            """UPDATE projects SET name=?, client_name=?, client_id=?, project_type=?,
            responsible=?, priority=?, status=?, entry_date=?, target_date=?,
            objective=?, client_need=?, scope=?, deliverables=?, constraints=?,
            notes=?, updated_at=CURRENT_TIMESTAMP WHERE id=?""",
            (
                name, client_name, client_id, values.get("project_type", "cliente"),
                values.get("responsible") or None, values["priority"],
                values["status"], values["entry_date"],
                values.get("target_date") or None,
                values.get("objective") or None, values.get("client_need") or None,
                values.get("scope") or None, values.get("deliverables") or None,
                values.get("constraints") or None, values.get("notes") or None,
                project_id,
            ),
        )
        if not cursor.rowcount:
            raise ValueError("Projeto não encontrado.")


def list_projects(search: str = "", status: str = "", priority: str = "") -> list[dict]:
    term = f"%{search.strip()}%"
    query = """SELECT p.*, c.name AS linked_client_name,
        COALESCE(c.name, p.client_name) AS client_display_name
        FROM projects p LEFT JOIN clients c ON c.id=p.client_id
        WHERE (p.code LIKE ? OR p.name LIKE ?
        OR p.client_name LIKE ? OR c.name LIKE ?)"""
    params = [term, term, term, term]
    if status:
        query += " AND p.status = ?"
        params.append(status)
    if priority:
        query += " AND p.priority = ?"
        params.append(priority)
    query += """ ORDER BY CASE p.priority WHEN 'urgente' THEN 0 WHEN 'alta' THEN 1
        WHEN 'normal' THEN 2 ELSE 3 END, p.target_date IS NULL, p.target_date, p.id DESC"""
    with get_connection() as connection:
        return [dict(row) for row in connection.execute(query, params).fetchall()]


def get_project(project_id: int) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            """SELECT p.*, c.name AS linked_client_name,
            COALESCE(c.name, p.client_name) AS client_display_name
            FROM projects p LEFT JOIN clients c ON c.id=p.client_id
            WHERE p.id=?""", (project_id,)
        ).fetchone()
        return dict(row) if row else None
