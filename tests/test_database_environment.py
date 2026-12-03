from app.database.connection import (
    PRODUCTION_DATABASE_NAME,
    TEST_DATABASE_NAME,
    get_database_path,
    is_test_mode,
)


def test_production_database_is_default(monkeypatch):
    monkeypatch.delenv("MINI_ERP_ENV", raising=False)

    assert not is_test_mode()
    assert get_database_path().name == PRODUCTION_DATABASE_NAME


def test_test_environment_uses_separate_database(monkeypatch):
    monkeypatch.setenv("MINI_ERP_ENV", "test")

    test_path = get_database_path()
    assert is_test_mode()
    assert test_path.name == TEST_DATABASE_NAME

    monkeypatch.delenv("MINI_ERP_ENV", raising=False)
    assert get_database_path().name == PRODUCTION_DATABASE_NAME
    assert test_path != get_database_path()


def test_environment_value_is_case_insensitive(monkeypatch):
    monkeypatch.setenv("MINI_ERP_ENV", "TEST")

    assert is_test_mode()
