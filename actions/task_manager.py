"""
task_manager.py — JANU AI Task Manager
CRUD operations on the tasks table in janu.db (SQLite).
"""

import os
import sqlite3
import sys
from datetime import datetime

if getattr(sys, 'frozen', False):
    # Running as compiled EXE
    _DB_PATH = os.path.join(os.path.dirname(sys.executable), "database", "janu.db")
else:
    # Running as Python Script
    _DB_PATH = os.path.join(os.path.dirname(__file__), "..", "database", "janu.db")


def _get_conn() -> sqlite3.Connection:
    """Return a connection to the SQLite database, creating tables if needed."""
    path = os.path.abspath(_DB_PATH)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    _create_tables(conn)
    return conn


def _create_tables(conn: sqlite3.Connection):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT    NOT NULL,
            created_at  TEXT    DEFAULT (datetime('now','localtime')),
            done        INTEGER DEFAULT 0
        )
    """)
    conn.commit()


# ------------------------------------------------------------------ #
#  Public Functions                                                    #
# ------------------------------------------------------------------ #

def add_task(title: str) -> str:
    """Add a new task. Returns confirmation message."""
    if not title or not title.strip():
        return "Task title காலியாக இருக்கு, சரியான title சொல்லுங்க!"
    with _get_conn() as conn:
        conn.execute("INSERT INTO tasks (title) VALUES (?)", (title.strip(),))
        conn.commit()
    return f"Task '{title.strip()}' சேர்க்கப்பட்டது ✅"


def list_tasks() -> str:
    """Return a formatted list of all pending tasks."""
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT id, title, created_at FROM tasks WHERE done=0 ORDER BY id"
        ).fetchall()

    if not rows:
        return ""

    lines = []
    for row in rows:
        lines.append(f"  {row['id']}. {row['title']}")
    return "\n".join(lines)


def delete_task(task_id: int) -> str:
    """Delete a task by ID. Returns confirmation or error message."""
    with _get_conn() as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        conn.commit()
        if cur.rowcount == 0:
            return f"Task #{task_id} கிடைக்கவில்லை!"
    return f"Task #{task_id} நீக்கப்பட்டது 🗑️"


def complete_task(task_id: int) -> str:
    """Mark a task as done."""
    with _get_conn() as conn:
        cur = conn.execute("UPDATE tasks SET done=1 WHERE id=?", (task_id,))
        conn.commit()
        if cur.rowcount == 0:
            return f"Task #{task_id} கிடைக்கவில்லை!"
    return f"Task #{task_id} முடிந்தது ✅"
