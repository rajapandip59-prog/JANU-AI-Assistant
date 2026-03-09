"""
reminder.py — JANU AI Reminder System
Stores reminders in SQLite and fires TTS + UI callback at the scheduled time.
"""

import os
import sqlite3
import threading
import sys
import time
from datetime import datetime, timedelta

if getattr(sys, 'frozen', False):
    # Running as compiled EXE
    _DB_PATH = os.path.join(os.path.dirname(sys.executable), "database", "janu.db")
else:
    # Running as Python Script
    _DB_PATH = os.path.join(os.path.dirname(__file__), "..", "database", "janu.db")


def _get_conn() -> sqlite3.Connection:
    path = os.path.abspath(_DB_PATH)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    _create_table(conn)
    return conn


def _create_table(conn: sqlite3.Connection):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            message     TEXT    NOT NULL,
            fire_at     TEXT    NOT NULL,
            fired       INTEGER DEFAULT 0
        )
    """)
    conn.commit()


# ------------------------------------------------------------------ #
#  Public API                                                          #
# ------------------------------------------------------------------ #

def add_reminder(message: str, delay_seconds: int) -> str:
    """
    Schedule a reminder.

    Args:
        message       — what to say when the reminder fires
        delay_seconds — seconds from now to fire
    Returns:
        Confirmation string
    """
    fire_at = datetime.now() + timedelta(seconds=delay_seconds)
    fire_str = fire_at.strftime("%Y-%m-%d %H:%M:%S")
    with _get_conn() as conn:
        conn.execute(
            "INSERT INTO reminders (message, fire_at) VALUES (?, ?)",
            (message, fire_str),
        )
        conn.commit()
    mins = delay_seconds // 60
    label = f"{mins} நிமிடம்" if mins > 0 else f"{delay_seconds} வினாடி"
    return f"Reminder set! {label} கழித்து நினைவூட்டுவேன் ⏰"


def list_reminders() -> str:
    """Return formatted list of pending reminders."""
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT id, message, fire_at FROM reminders WHERE fired=0 ORDER BY fire_at"
        ).fetchall()
    if not rows:
        return "இப்போது எந்த reminder-உம் இல்லை."
    lines = [f"  {r['id']}. {r['message']} → {r['fire_at']}" for r in rows]
    return "\n".join(lines)


# ------------------------------------------------------------------ #
#  Background Checker                                                  #
# ------------------------------------------------------------------ #

class ReminderDaemon:
    """
    Background thread that checks every 15 seconds for due reminders
    and calls `on_remind(message)` when one fires.
    """

    def __init__(self, on_remind: callable):
        self.on_remind = on_remind
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _loop(self):
        conn = _get_conn()
        while not self._stop.wait(15):
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            rows = conn.execute(
                "SELECT id, message FROM reminders WHERE fired=0 AND fire_at <= ?",
                (now_str,),
            ).fetchall()
            for row in rows:
                print(f"[Reminder] 🔔 Firing: {row['message']}")
                conn.execute(
                    "UPDATE reminders SET fired=1 WHERE id=?", (row["id"],)
                )
                conn.commit()
                # Fire callback — called from daemon thread
                try:
                    self.on_remind(row["message"])
                except Exception as e:
                    print(f"[Reminder] Callback error: {e}")
        conn.close()
