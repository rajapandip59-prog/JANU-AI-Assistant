"""
convert_excel_to_sqlite.py — JANU AI Excel to SQLite Database Migration Script
Reads database/data.xlsx and converts all Q&A pairs into database/janu_qa.db (SQLite).
"""

import os
import sys
import sqlite3
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXCEL_PATH = os.path.join(BASE_DIR, "database", "data.xlsx")
SQLITE_PATH = os.path.join(BASE_DIR, "database", "janu_qa.db")

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass


def migrate():
    """Migrates Excel data.xlsx to SQLite database/janu_qa.db."""
    print("🚀 Starting Excel to SQLite Migration for JANU AI...")

    if not os.path.exists(EXCEL_PATH):
        print(f"❌ Excel file not found at: {EXCEL_PATH}")
        return

    # Load Excel data
    try:
        df = pd.read_excel(EXCEL_PATH, engine="openpyxl")
        df.columns = [c.strip().lower() for c in df.columns]
        if "question" not in df.columns or "answer" not in df.columns:
            print("❌ Invalid Excel format. Must contain 'question' and 'answer' columns.")
            return
        
        df = df.dropna(subset=["question", "answer"])
        print(f"📊 Loaded {len(df)} Q&A pairs from {os.path.basename(EXCEL_PATH)}.")
    except Exception as e:
        print(f"❌ Error reading Excel file: {e}")
        return

    # Connect to SQLite Database
    try:
        conn = sqlite3.connect(SQLITE_PATH)
        cursor = conn.cursor()

        # Create qa_pairs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS qa_pairs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT UNIQUE NOT NULL,
                answer TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Create Index on question for lightning-fast queries
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_question ON qa_pairs(LOWER(question));")

        inserted_count = 0
        updated_count = 0

        for _, row in df.iterrows():
            q = str(row["question"]).strip()
            a = str(row["answer"]).strip()
            if not q or not a:
                continue

            # Insert or Replace into SQLite
            cursor.execute("""
                INSERT INTO qa_pairs (question, answer)
                VALUES (?, ?)
                ON CONFLICT(question) DO UPDATE SET answer=excluded.answer;
            """, (q, a))

            if cursor.rowcount > 0:
                inserted_count += 1

        conn.commit()

        # Verify count
        cursor.execute("SELECT COUNT(*) FROM qa_pairs;")
        total_in_db = cursor.fetchone()[0]

        conn.close()

        print(f"✅ Migration Successful!")
        print(f"📁 Database created at: {SQLITE_PATH}")
        print(f"🎉 Total Q&A pairs stored in SQLite: {total_in_db}")

    except Exception as e:
        print(f"❌ SQLite Database error: {e}")


if __name__ == "__main__":
    migrate()
