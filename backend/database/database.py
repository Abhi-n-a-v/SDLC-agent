import sqlite3
import logging
from contextlib import contextmanager
from pathlib import Path
from backend.core.config import DATABASE_PATH

logger = logging.getLogger("sdlc_agent.db")


def init_db():
    """Initializes SQLite database and tables if they do not exist."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DATABASE_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        cursor = conn.cursor()

        # Projects table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            idea TEXT NOT NULL,
            description TEXT,
            preferred_stack TEXT,
            budget TEXT,
            timeline TEXT,
            team_size TEXT,
            constraints_json TEXT,
            status TEXT NOT NULL DEFAULT 'created',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # Prompt clarifications table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS clarifications (
            project_id TEXT PRIMARY KEY,
            analysis_json TEXT NOT NULL,
            user_answers_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        );
        """)

        # Generated documents table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id TEXT NOT NULL,
            doc_type TEXT NOT NULL,  -- 'srs', 'plan', 'design', 'manager_report'
            content_json TEXT NOT NULL,
            markdown_text TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(project_id, doc_type),
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        );
        """)

        # Agent execution history table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS agent_executions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id TEXT NOT NULL,
            agent_name TEXT NOT NULL,
            status TEXT NOT NULL,  -- 'pending', 'running', 'completed', 'failed'
            progress_percent INTEGER DEFAULT 0,
            current_step TEXT,
            error_message TEXT,
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            finished_at TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        conn.commit()
        logger.info(f"Database initialized at {DATABASE_PATH}")


@contextmanager
def get_db():
    """Context manager for SQLite connections."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
