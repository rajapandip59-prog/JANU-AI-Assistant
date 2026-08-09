"""
admin_ops.py — JANU AI Secret Admin Operations
Handles secret code verification and SQLite database file opening.
"""

import os
import sys
import json
import subprocess

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

SECRET_FILE_PATH = os.path.join(BASE_DIR, "database", "admin_secret.json")
DEFAULT_SQLITE_PATH = os.path.join(BASE_DIR, "database", "janu_qa.db")


def load_admin_config() -> dict:
    """Load secret admin configuration from database/admin_secret.json."""
    if os.path.exists(SECRET_FILE_PATH):
        try:
            with open(SECRET_FILE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[AdminOps] Error reading secret config: {e}")
    return {
        "secret_code": "RP369",
        "db_file": "database/janu_qa.db",
        "confirmation_prompt": "Boss confirmation code"
    }


def verify_admin_code(user_input: str) -> bool:
    """Check if the user input matches the stored secret code."""
    config = load_admin_config()
    secret = str(config.get("secret_code", "RP369")).strip()
    return user_input.strip().upper() == secret.upper()


def open_database_sqlite() -> str:
    """Open the SQLite database janu_qa.db file or folder."""
    config = load_admin_config()
    rel_db = config.get("db_file", "database/janu_qa.db")
    db_path = os.path.abspath(os.path.join(BASE_DIR, rel_db))

    if not os.path.exists(db_path):
        db_path = os.path.abspath(DEFAULT_SQLITE_PATH)

    if not os.path.exists(db_path):
        return f"Database file not found: {db_path}"

    try:
        if sys.platform == "win32":
            try:
                os.startfile(db_path)
            except Exception:
                # Open directory highlighting file in explorer
                subprocess.Popen(f'explorer /select,"{db_path}"')
        elif sys.platform == "darwin":
            subprocess.Popen(["open", db_path])
        else:
            subprocess.Popen(["xdg-open", db_path])
        return "SQLite Database file opened successfully!"
    except Exception as e:
        print(f"[AdminOps] Error opening SQLite database: {e}")
        return f"Could not open database file: {e}"


# Backward compatibility alias
open_database_excel = open_database_sqlite
