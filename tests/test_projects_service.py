import sqlite3

import pytest

from app.services import project_service as service


@pytest.fixture
def project_db(tmp_path, monkeypatch):
    path = tmp_path / "projects.db"

    def connection():
        db = sqlite3.connect(path, timeout=30)
        db.row_factory = sqlite3.Row
        return db

    with connection() as db:
        db.executescript("""
            CREATE TABLE code_sequences (
                entity TEXT PRIMARY KEY, prefix TEXT NOT NULL,
                last_value INTEGER NOT NULL
            );
            CREATE TABLE clients (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL
            );
            CREATE TABLE projects (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                client_name TEXT,
                client_id INTEGER,
                project_type TEXT NOT NULL,
                responsible TEXT,
                priority TEXT NOT NULL,
                status TEXT NOT NULL,
                entry_date TEXT NOT NULL,
                target_date TEXT,
                objective TEXT,
                client_need TEXT,
                scope TEXT,
                deliverables TEXT,
                constraints TEXT,
                notes TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
        """)
    monkeypatch.setattr(service, "get_connection", connection)
    return connection


def test_create_project_generates_code_and_stores_briefing(project_db):
    project_id = service.create_project(
        name="Suporte personalizado",
        client_name="Cliente teste",
        project_type="cliente",
        priority="alta",
        status="entrada",
        entry_date="2026-12-02",
        objective="Desenvolver um suporte",
        client_need="Fixar equipamento",
        scope="Projeto e protótipo",
    )
    project = service.get_project(project_id)
    assert project["code"] == "PRJ-000001"
    assert project["name"] == "Suporte personalizado"
    assert project["client_need"] == "Fixar equipamento"
    assert project["priority"] == "alta"


def test_list_projects_filters_by_status_and_priority(project_db):
    service.create_project(
        name="Projeto urgente", priority="urgente", status="viabilidade",
        entry_date="2026-12-02",
    )
    service.create_project(
        name="Projeto normal", priority="normal", status="entrada",
        entry_date="2026-12-02",
    )
    filtered = service.list_projects(status="viabilidade", priority="urgente")
    assert len(filtered) == 1
    assert filtered[0]["name"] == "Projeto urgente"


def test_update_project_changes_briefing_and_stage(project_db):
    project_id = service.create_project(
        name="Projeto A", priority="normal", status="entrada",
        entry_date="2026-12-02",
    )
    service.update_project(
        project_id, name="Projeto A atualizado", priority="alta",
        status="briefing", entry_date="2026-12-02",
        objective="Novo objetivo",
    )
    project = service.get_project(project_id)
    assert project["name"] == "Projeto A atualizado"
    assert project["status"] == "briefing"
    assert project["objective"] == "Novo objetivo"


def test_project_name_is_required(project_db):
    with pytest.raises(ValueError, match="nome do projeto"):
        service.create_project(
            name=" ", priority="normal", status="entrada",
            entry_date="2026-12-02",
        )
