import os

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

    assert is_test_mode()
    assert get_database_path().name == TEST_DATABASE_NAME
    assert get_database_path() != get_database_path_for_production(monkeypatch)


def test_environment_value_is_case_insensitive(monkeypatch):
    monkeypatch.setenv("MINI_ERP_ENV", "TEST")

    assert is_test_mode()


def get_database_path_for_production(monkeypatch):
    monkeypatch.delenv("MINI_ERP_ENV", raising=False)
    return get_database_path()
