from app.database.connection import get_connection
from app.services.code_service import generate_next_code


def create_client(**values) -> int:
    name = (values.get("name") or "").strip()
    if not name:
        raise ValueError("O nome do cliente é obrigatório.")
    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        code = generate_next_code(connection, "clients", "CLI")
        cursor = connection.execute(
            """INSERT INTO clients (code, name, document, phone, email, address, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                code, name, values.get("document") or None,
                values.get("phone") or None, values.get("email") or None,
                values.get("address") or None, values.get("notes") or None,
            ),
        )
        return cursor.lastrowid


def update_client(client_id: int, **values) -> None:
    name = (values.get("name") or "").strip()
    if not name:
        raise ValueError("O nome do cliente é obrigatório.")
    with get_connection() as connection:
        cursor = connection.execute(
            """UPDATE clients SET name=?, document=?, phone=?, email=?,
            address=?, notes=?, updated_at=CURRENT_TIMESTAMP WHERE id=? AND active=1""",
            (name, values.get("document") or None, values.get("phone") or None,
             values.get("email") or None, values.get("address") or None,
             values.get("notes") or None, client_id),
        )
        if not cursor.rowcount:
            raise ValueError("Cliente não encontrado ou inativo.")


def list_clients(search: str = "", active_only: bool = True) -> list[dict]:
    term = f"%{search.strip()}%"
    query = """SELECT id, code, name, document, phone, email, address, notes, active
        FROM clients WHERE (name LIKE ? OR code LIKE ? OR document LIKE ?)"""
    params = [term, term, term]
    if active_only:
        query += " AND active=1"
    query += " ORDER BY name COLLATE NOCASE"
    with get_connection() as connection:
        return [dict(row) for row in connection.execute(query, params).fetchall()]


def get_client(client_id: int) -> dict | None:
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM clients WHERE id=?", (client_id,)).fetchone()
        return dict(row) if row else None


def deactivate_client(client_id: int) -> None:
    with get_connection() as connection:
        cursor = connection.execute(
            "UPDATE clients SET active=0, updated_at=CURRENT_TIMESTAMP WHERE id=? AND active=1",
            (client_id,),
        )
        if not cursor.rowcount:
            raise ValueError("Cliente não encontrado ou já inativo.")
