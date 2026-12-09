import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from backend.database.database import get_db


class AppSettingsRepository:
    @staticmethod
    def get(key: str) -> Optional[str]:
        with get_db() as conn:
            row = conn.execute(
                "SELECT value FROM app_settings WHERE key = ?",
                (key,),
            ).fetchone()
            return row["value"] if row else None

    @staticmethod
    def set(key: str, value: str) -> None:
        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO app_settings (key, value)
                VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (key, value),
            )

    @staticmethod
    def get_selected_model() -> Optional[str]:
        return AppSettingsRepository.get("selected_model")

    @staticmethod
    def set_selected_model(model: str) -> None:
        AppSettingsRepository.set("selected_model", model)

    @staticmethod
    def get_selected_provider() -> str:
        return AppSettingsRepository.get("selected_provider") or "local"

    @staticmethod
    def set_selected_provider(provider: str) -> None:
        AppSettingsRepository.set("selected_provider", provider)

    @staticmethod
    def clear_selected_model() -> None:
        with get_db() as conn:
            conn.execute(
                "DELETE FROM app_settings WHERE key IN ('selected_model', 'selected_provider')"
            )


class ProjectRepository:
    @staticmethod
    def create(
        name: str,
        idea: str,
        description: str = "",
        preferred_stack: str = "",
        budget: str = "",
        timeline: str = "",
        team_size: str = "",
        constraints: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        project_id = str(uuid.uuid4())
        constraints_str = json.dumps(constraints or {})

        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO projects (
                    id, name, idea, description, preferred_stack,
                    budget, timeline, team_size, constraints_json, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'created')
                """,
                (
                    project_id,
                    name,
                    idea,
                    description,
                    preferred_stack,
                    budget,
                    timeline,
                    team_size,
                    constraints_str,
                ),
            )

        return ProjectRepository.get_by_id(project_id)

    @staticmethod
    def get_by_id(project_id: str) -> Optional[Dict[str, Any]]:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
            row = cursor.fetchone()
            if not row:
                return None
            data = dict(row)
            data["constraints"] = json.loads(data.get("constraints_json") or "{}")
            return data

    @staticmethod
    def list_all() -> List[Dict[str, Any]]:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM projects ORDER BY updated_at DESC")
            rows = cursor.fetchall()
            results = []
            for r in rows:
                item = dict(r)
                item["constraints"] = json.loads(item.get("constraints_json") or "{}")
                results.append(item)
            return results

    @staticmethod
    def update_status(project_id: str, status: str):
        with get_db() as conn:
            conn.execute(
                "UPDATE projects SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, project_id),
            )

    @staticmethod
    def delete(project_id: str) -> bool:
        with get_db() as conn:
            cursor = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
            return cursor.rowcount > 0


class ClarificationRepository:
    @staticmethod
    def save(project_id: str, analysis: Dict[str, Any], user_answers: Optional[Dict[str, str]] = None):
        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO clarifications (project_id, analysis_json, user_answers_json)
                VALUES (?, ?, ?)
                ON CONFLICT(project_id) DO UPDATE SET
                    analysis_json = excluded.analysis_json,
                    user_answers_json = excluded.user_answers_json,
                    created_at = CURRENT_TIMESTAMP
                """,
                (project_id, json.dumps(analysis), json.dumps(user_answers or {})),
            )

    @staticmethod
    def get(project_id: str) -> Optional[Dict[str, Any]]:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM clarifications WHERE project_id = ?", (project_id,))
            row = cursor.fetchone()
            if not row:
                return None
            return {
                "project_id": row["project_id"],
                "analysis": json.loads(row["analysis_json"]),
                "user_answers": json.loads(row["user_answers_json"] or "{}"),
                "created_at": row["created_at"],
            }


class DocumentRepository:
    @staticmethod
    def save(project_id: str, doc_type: str, content: Dict[str, Any], markdown: str = ""):
        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO documents (project_id, doc_type, content_json, markdown_text)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(project_id, doc_type) DO UPDATE SET
                    content_json = excluded.content_json,
                    markdown_text = excluded.markdown_text,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (project_id, doc_type, json.dumps(content), markdown),
            )

    @staticmethod
    def get(project_id: str, doc_type: str) -> Optional[Dict[str, Any]]:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM documents WHERE project_id = ? AND doc_type = ?",
                (project_id, doc_type),
            )
            row = cursor.fetchone()
            if not row:
                return None
            return {
                "project_id": row["project_id"],
                "doc_type": row["doc_type"],
                "content": json.loads(row["content_json"]),
                "markdown": row["markdown_text"],
                "updated_at": row["updated_at"],
            }

    @staticmethod
    def get_all_for_project(project_id: str) -> Dict[str, Any]:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM documents WHERE project_id = ?", (project_id,))
            rows = cursor.fetchall()
            docs = {}
            for r in rows:
                docs[r["doc_type"]] = {
                    "content": json.loads(r["content_json"]),
                    "markdown": r["markdown_text"],
                    "updated_at": r["updated_at"],
                }
            return docs


class ExecutionRepository:
    @staticmethod
    def record(
        project_id: str,
        agent_name: str,
        status: str,
        progress_percent: int = 0,
        current_step: str = "",
        error_message: Optional[str] = None,
    ):
        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO agent_executions (
                    project_id, agent_name, status, progress_percent,
                    current_step, error_message, finished_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    agent_name,
                    status,
                    progress_percent,
                    current_step,
                    error_message,
                    datetime.now().isoformat() if status in ("completed", "failed") else None,
                ),
            )

    @staticmethod
    def get_latest(project_id: str) -> List[Dict[str, Any]]:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM agent_executions
                WHERE project_id = ?
                ORDER BY id DESC
                LIMIT 20
                """,
                (project_id,),
            )
            return [dict(r) for r in cursor.fetchall()]
