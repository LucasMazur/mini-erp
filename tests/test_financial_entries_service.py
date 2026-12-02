import sqlite3

import pytest

from app.services import financial_entries_service as service


@pytest.fixture
def financial_db(tmp_path, monkeypatch):
    path = tmp_path / "financial.db"

    def connection():
        db = sqlite3.connect(path, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    with connection() as db:
        db.executescript("""
            CREATE TABLE financial_transactions (
                id INTEGER PRIMARY KEY,
                transaction_date TEXT NOT NULL,
                direction TEXT NOT NULL,
                description TEXT NOT NULL,
                amount_cents INTEGER NOT NULL,
                payment_method TEXT,
                category TEXT,
                origin TEXT NOT NULL,
                reference_id INTEGER
            );
            CREATE TABLE financial_entries (
                id INTEGER PRIMARY KEY,
                entry_type TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT,
                amount_cents INTEGER NOT NULL,
                due_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                settled_date TEXT,
                payment_method TEXT,
                transaction_id INTEGER UNIQUE,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
        """)

    monkeypatch.setattr(service, "get_connection", connection)
    return connection


def test_create_entry_as_pending(financial_db):
    entry_id = service.create_entry(
        "payable", "Compra de embalagem", "Embalagem", 12500, "2026-12-15"
    )
    entry = service.list_entries()[0]
    assert entry["id"] == entry_id
    assert entry["status"] == "pending"
    assert entry["amount_cents"] == 12500


def test_settle_receivable_creates_cash_transaction(financial_db):
    entry_id = service.create_entry(
        "receivable", "Pedido personalizado", "Encomenda", 8000, "2026-12-15"
    )
    transaction_id = service.settle_entry(
        entry_id, "2026-12-02", "Pix"
    )
    with financial_db() as db:
        transaction = db.execute(
            "SELECT * FROM financial_transactions WHERE id = ?",
            (transaction_id,),
        ).fetchone()
        entry = db.execute(
            "SELECT * FROM financial_entries WHERE id = ?", (entry_id,)
        ).fetchone()

    assert transaction["direction"] == "income"
    assert transaction["amount_cents"] == 8000
    assert entry["status"] == "settled"
    assert entry["transaction_id"] == transaction_id
    assert entry["settled_date"] == "2026-12-02"


def test_cannot_settle_entry_twice(financial_db):
    entry_id = service.create_entry(
        "payable", "Conta de energia", "Energia", 5000, "2026-12-15"
    )
    service.settle_entry(entry_id, "2026-12-02", "Pix")
    with pytest.raises(ValueError, match="pendentes"):
        service.settle_entry(entry_id, "2026-12-02", "Pix")


def test_cancel_pending_entry(financial_db):
    entry_id = service.create_entry(
        "payable", "Compra futura", "Material", 3000, "2026-12-20"
    )
    service.cancel_entry(entry_id)
    assert service.list_entries(status="canceled")[0]["id"] == entry_id


@pytest.mark.parametrize("amount", [0, -1, True, 1.5])
def test_rejects_invalid_amount(financial_db, amount):
    with pytest.raises(ValueError, match="inteiro positivo"):
        service.create_entry(
            "receivable", "Teste", "Venda", amount, "2026-12-20"
        )
