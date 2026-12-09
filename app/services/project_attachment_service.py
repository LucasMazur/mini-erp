import shutil
import uuid
from pathlib import Path

from app.database.connection import get_database_path, get_connection


ATTACHMENT_CATEGORIES = {
    "prototype": "Protótipo",
    "reference": "Referência",
    "deliverable": "Entregável",
    "other": "Outro",
}


def _project_folder(project_code: str) -> Path:
    data_dir = get_database_path().parent
    return data_dir / "projects" / project_code


def add_project_attachment(
    project_id: int,
    source_path: str,
    category: str,
    description: str = "",
    version_label: str = "",
) -> int:
    if category not in ATTACHMENT_CATEGORIES:
        raise ValueError("Categoria de arquivo inválida.")
    source = Path(source_path).expanduser().resolve()
    if not source.is_file():
        raise ValueError("O arquivo selecionado não existe.")
    with get_connection() as connection:
        project = connection.execute(
            "SELECT code FROM projects WHERE id=?", (project_id,)
        ).fetchone()
    if project is None:
        raise ValueError("Projeto não encontrado.")

    folder = _project_folder(project["code"]) / category
    folder.mkdir(parents=True, exist_ok=True)
    safe_name = source.name.replace("/", "_").replace("\\", "_")
    stored_name = f"{uuid.uuid4().hex[:10]}_{safe_name}"
    destination = folder / stored_name
    shutil.copy2(source, destination)
    relative_path = destination.relative_to(get_database_path().parent).as_posix()
    try:
        with get_connection() as connection:
            cursor = connection.execute(
                """INSERT INTO project_attachments
                (project_id, category, original_name, stored_path, description, version_label)
                VALUES (?, ?, ?, ?, ?, ?)""",
                (project_id, category, source.name, relative_path,
                 description.strip() or None, version_label.strip() or None),
            )
            return cursor.lastrowid
    except Exception:
        destination.unlink(missing_ok=True)
        raise


def list_project_attachments(project_id: int, category: str = "") -> list[dict]:
    query = "SELECT * FROM project_attachments WHERE project_id=?"
    params = [project_id]
    if category:
        query += " AND category=?"
        params.append(category)
    query += " ORDER BY category, created_at DESC, id DESC"
    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()
    data_dir = get_database_path().parent
    result = []
    for row in rows:
        item = dict(row)
        item["absolute_path"] = (data_dir / item["stored_path"]).resolve()
        result.append(item)
    return result


def delete_project_attachment(attachment_id: int) -> None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT stored_path FROM project_attachments WHERE id=?",
            (attachment_id,),
        ).fetchone()
        if row is None:
            raise ValueError("Arquivo do projeto não encontrado.")
        connection.execute(
            "DELETE FROM project_attachments WHERE id=?", (attachment_id,)
        )
    file_path = (get_database_path().parent / row["stored_path"]).resolve()
    project_root = (get_database_path().parent / "projects").resolve()
    if project_root in file_path.parents:
        file_path.unlink(missing_ok=True)
