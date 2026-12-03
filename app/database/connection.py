import os
import sqlite3
from pathlib import Path


TEST_DATABASE_NAME = "mini_erp_test.db"
PRODUCTION_DATABASE_NAME = "mini_erp.db"


def is_test_mode() -> bool:
    """Retorna True quando o aplicativo foi iniciado no ambiente de testes."""
    return os.environ.get("MINI_ERP_ENV", "").strip().lower() == "test"


def get_database_path() -> Path:
    """Retorna o banco correspondente ao ambiente selecionado.

    O ambiente oficial é o padrão. Para usar um banco isolado de testes,
    defina MINI_ERP_ENV=test antes de iniciar o aplicativo.
    """
    project_root = Path(__file__).resolve().parents[2]
    data_directory = project_root / "data"
    data_directory.mkdir(parents=True, exist_ok=True)

    database_name = (
        TEST_DATABASE_NAME if is_test_mode() else PRODUCTION_DATABASE_NAME
    )
    return data_directory / database_name


def get_connection() -> sqlite3.Connection:
    """Abre uma conexão configurada com o banco do ambiente atual."""
    database_path = get_database_path()

    connection = sqlite3.connect(
        database_path,
        timeout=30,
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA busy_timeout = 30000")

    return connection
