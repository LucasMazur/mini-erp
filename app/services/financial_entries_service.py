from app.database.connection import get_connection


def create_entry(entry_type, description, category, amount_cents, due_date):
    if entry_type not in {"receivable", "payable"}:
        raise ValueError("Tipo financeiro inválido.")
    if not description or not description.strip():
        raise ValueError("Informe a descrição.")
    if not isinstance(amount_cents, int) or isinstance(amount_cents, bool) or amount_cents <= 0:
        raise ValueError("O valor deve ser um inteiro positivo em centavos.")
    if not due_date:
        raise ValueError("Informe a data de vencimento.")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO financial_entries (
                entry_type, description, category, amount_cents, due_date
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                entry_type, description.strip(),
                category.strip() if category and category.strip() else None,
                amount_cents, due_date,
            ),
        )
        return cursor.lastrowid


def list_entries(status=None, entry_type=None):
    query = "SELECT * FROM financial_entries WHERE 1 = 1"
    params = []
    if status in {"pending", "settled", "canceled"}:
        query += " AND status = ?"
        params.append(status)
    if entry_type in {"receivable", "payable"}:
        query += " AND entry_type = ?"
        params.append(entry_type)
    query += """
        ORDER BY CASE status WHEN 'pending' THEN 0 ELSE 1 END,
                 due_date, id DESC
    """
    with get_connection() as connection:
        return [dict(row) for row in connection.execute(query, params)]


def get_entry_summary():
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN entry_type = 'receivable'
                    AND status = 'pending' THEN amount_cents ELSE 0 END), 0)
                    AS pending_receivable,
                COALESCE(SUM(CASE WHEN entry_type = 'payable'
                    AND status = 'pending' THEN amount_cents ELSE 0 END), 0)
                    AS pending_payable,
                COALESCE(SUM(CASE WHEN entry_type = 'receivable'
                    AND status = 'pending' AND due_date < date('now','localtime')
                    THEN amount_cents ELSE 0 END), 0) AS overdue_receivable,
                COALESCE(SUM(CASE WHEN entry_type = 'payable'
                    AND status = 'pending' AND due_date < date('now','localtime')
                    THEN amount_cents ELSE 0 END), 0) AS overdue_payable
            FROM financial_entries
            """
        ).fetchone()
    return dict(row)


def settle_entry(entry_id, settlement_date, payment_method=None):
    if not settlement_date:
        raise ValueError("Informe a data do recebimento ou pagamento.")
    with get_connection() as connection:
        entry = connection.execute(
            "SELECT * FROM financial_entries WHERE id = ?", (entry_id,)
        ).fetchone()
        if entry is None:
            raise ValueError("Lançamento não encontrado.")
        if entry["status"] != "pending":
            raise ValueError("Somente lançamentos pendentes podem ser baixados.")

        direction = "income" if entry["entry_type"] == "receivable" else "expense"
        cursor = connection.execute(
            """
            INSERT INTO financial_transactions (
                transaction_date, direction, description, amount_cents,
                payment_method, category, origin
            ) VALUES (?, ?, ?, ?, ?, ?, 'manual')
            """,
            (
                settlement_date, direction, entry["description"],
                entry["amount_cents"], payment_method, entry["category"],
            ),
        )
        connection.execute(
            """
            UPDATE financial_entries
            SET status = 'settled', settled_date = ?,
                payment_method = ?, transaction_id = ?
            WHERE id = ? AND status = 'pending'
            """,
            (settlement_date, payment_method, cursor.lastrowid, entry_id),
        )
        return cursor.lastrowid


def cancel_entry(entry_id):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE financial_entries
            SET status = 'canceled'
            WHERE id = ? AND status = 'pending'
            """,
            (entry_id,),
        )
        if cursor.rowcount == 0:
            raise ValueError("O lançamento não existe ou não está pendente.")
