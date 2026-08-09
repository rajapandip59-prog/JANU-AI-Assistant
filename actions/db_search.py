"""
db_search.py — JANU AI SQLite Database Q&A Search Engine
Replaces Excel file dependency with a high-performance SQLite database engine.
Supports instant SQL exact match, RapidFuzz fuzzy search, and CRUD DB management.
"""

import os
import sys
import sqlite3
import pandas as pd
from rapidfuzz import fuzz, process

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

DB_PATH = os.path.join(BASE_DIR, "database", "janu_qa.db")
MATCH_THRESHOLD = 65    # Minimum fuzzy score (0–100) to accept an answer


class DBSearch:
    """
    High-performance SQLite search engine for JANU AI.
    Combines SQL indexing for exact matches with RapidFuzz for fuzzy queries.
    """

    def __init__(self, db_path: str = None):
        self.db_path = db_path or DB_PATH
        self._ensure_db()
        self._questions: list[str] = []
        self._answers: list[str] = []
        self._load_cache()

    def _ensure_db(self):
        """Creates the database directory and table if not already existing."""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS qa_pairs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        question TEXT UNIQUE NOT NULL,
                        answer TEXT NOT NULL,
                        category TEXT DEFAULT 'general',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_question ON qa_pairs(LOWER(question));")
                conn.commit()
        except Exception as e:
            print(f"[DBSearch] Table init error: {e}")

    def _load_cache(self):
        """Loads questions and answers from SQLite into RAM for ultra-fast fuzzy matching."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT question, answer FROM qa_pairs;")
                rows = cursor.fetchall()
                self._questions = [r[0].lower().strip() for r in rows]
                self._answers = [r[1] for r in rows]
                print(f"[SQLite DB] ✅ Loaded {len(self._questions)} Q&A pairs from janu_qa.db.")
        except Exception as e:
            print(f"[DBSearch] Cache load error: {e}")
            self._questions = []
            self._answers = []

    def reload(self):
        """Reload cache from SQLite DB."""
        self._load_cache()

    def search(self, query: str) -> str | None:
        """
        Find the best matching answer for a query.
        1. Exact SQL match (microsecond speed).
        2. RapidFuzz in-memory fuzzy match.
        """
        if not query or not query.strip():
            return None

        clean_query = query.strip().lower()

        # 1. Direct SQLite Exact Match Query
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT answer FROM qa_pairs WHERE LOWER(question) = ?;", (clean_query,))
                row = cursor.fetchone()
                if row and row[0]:
                    return str(row[0])
        except Exception as e:
            print(f"[DBSearch] SQL exact search error: {e}")

        # 2. In-Memory RapidFuzz Fuzzy Match
        if not self._questions:
            return None

        result = process.extractOne(
            clean_query,
            self._questions,
            scorer=fuzz.WRatio,
            score_cutoff=MATCH_THRESHOLD,
        )

        if result:
            matched_question, score, idx = result
            print(f"[SQLite DB] Match: '{matched_question}' (score={score:.1f})")
            return self._answers[idx]

        return None

    def add_or_update_qa(self, question: str, answer: str, category: str = "general") -> bool:
        """Add a new Q&A pair or update existing entry in SQLite."""
        q = question.strip()
        a = answer.strip()
        if not q or not a:
            return False

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO qa_pairs (question, answer, category)
                    VALUES (?, ?, ?)
                    ON CONFLICT(question) DO UPDATE SET answer=excluded.answer, category=excluded.category;
                """, (q, a, category))
                conn.commit()

            self.reload()
            return True
        except Exception as e:
            print(f"[DBSearch] Insert error: {e}")
            return False

    def export_to_excel(self, excel_path: str = None) -> bool:
        """Export current SQLite Q&A pairs to an Excel file."""
        excel_path = excel_path or os.path.join(BASE_DIR, "database", "data.xlsx")
        try:
            with sqlite3.connect(self.db_path) as conn:
                df = pd.read_sql_query("SELECT question, answer, category FROM qa_pairs;", conn)
                df.to_excel(excel_path, index=False, engine="openpyxl")
                print(f"[DBSearch] Exported DB to {excel_path}")
                return True
        except Exception as e:
            print(f"[DBSearch] Excel export error: {e}")
            return False
