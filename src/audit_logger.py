import sqlite3
import json
from datetime import datetime
from pathlib import Path


DB_PATH = Path("data/compliance_audit.db")


def init_db():
    """Create the audit log table if it doesn't exist."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS llm_audit_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp   TEXT NOT NULL,
            doc_type    TEXT NOT NULL,
            file_name   TEXT NOT NULL,
            prompt      TEXT NOT NULL,
            raw_response TEXT NOT NULL,
            parsed_ok   INTEGER NOT NULL,  -- 1=success, 0=failed
            error_msg   TEXT
        )
    """)
    conn.commit()
    conn.close()


def log_llm_call(
    doc_type: str,
    file_name: str,
    prompt: str,
    raw_response: str,
    parsed_ok: bool,
    error_msg: str = None
):
    """Insert one audit record."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """INSERT INTO llm_audit_log
           (timestamp, doc_type, file_name, prompt, raw_response, parsed_ok, error_msg)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            datetime.utcnow().isoformat(),
            doc_type,
            file_name,
            prompt,
            raw_response,
            1 if parsed_ok else 0,
            error_msg
        )
    )
    conn.commit()
    conn.close()


def get_recent_logs(limit: int = 20) -> list[dict]:
    """Retrieve recent audit records for debugging."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM llm_audit_log ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]