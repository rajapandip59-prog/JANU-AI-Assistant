"""
excel_search.py — JANU AI Excel Q&A Search
Loads the knowledge base from data.xlsx and fuzzy-matches user questions.
Priority: in-memory LRU cache → fuzzy match → None
"""

import os
import pandas as pd
import sys
from rapidfuzz import fuzz, process
from functools import lru_cache

# Path relative to this file
if getattr(sys, 'frozen', False):
    # Running as compiled EXE
    _DB_PATH = os.path.join(os.path.dirname(sys.executable), "database", "data.xlsx")
else:
    # Running as Python Script
    _DB_PATH = os.path.join(os.path.dirname(__file__), "..", "database", "data.xlsx")

MATCH_THRESHOLD = 65    # Minimum fuzzy score (0–100) to accept an answer


class ExcelSearch:
    """
    Loads Q&A pairs from Excel on startup, caches in RAM.
    All searches run in-process — zero I/O on repeated questions.
    """

    def __init__(self):
        self._df: pd.DataFrame | None = None
        self._questions: list[str] = []
        self._load()

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def search(self, query: str) -> str | None:
        """
        Find the best matching answer for a query.

        Returns:
            Answer string if score >= MATCH_THRESHOLD, else None.
        """
        if self._df is None or not self._questions:
            return None

        # Exact match first (fastest)
        exact = self._exact_match(query.lower().strip())
        if exact:
            return exact

        # Fuzzy match
        result = process.extractOne(
            query,
            self._questions,
            scorer=fuzz.WRatio,
            score_cutoff=MATCH_THRESHOLD,
        )
        if result:
            matched_question, score, idx = result
            print(f"[Excel] Match: '{matched_question}' (score={score:.1f})")
            return str(self._df.iloc[idx]["answer"])

        return None

    def reload(self):
        """Reload Excel file from disk (hot-reload support)."""
        self._exact_match.cache_clear()
        self._load()

    # ------------------------------------------------------------------ #
    #  Internal                                                            #
    # ------------------------------------------------------------------ #

    def _load(self):
        """Load Excel into DataFrame and build question list."""
        try:
            path = os.path.abspath(_DB_PATH)
            self._df = pd.read_excel(path, engine="openpyxl")
            # Normalise column names
            self._df.columns = [c.strip().lower() for c in self._df.columns]
            if "question" not in self._df.columns or "answer" not in self._df.columns:
                print("[Excel] ⚠️ data.xlsx missing 'question' or 'answer' column!")
                self._df = None
                self._questions = []
                return
            # Drop empty rows
            self._df = self._df.dropna(subset=["question", "answer"])
            self._questions = self._df["question"].astype(str).str.lower().tolist()
            print(f"[Excel] ✅ Loaded {len(self._questions)} Q&A pairs.")
        except FileNotFoundError:
            print(f"[Excel] data.xlsx not found at {_DB_PATH}")
            self._df = None
            self._questions = []
        except Exception as e:
            print(f"[Excel] Load error: {e}")
            self._df = None
            self._questions = []

    @lru_cache(maxsize=256)
    def _exact_match(self, query: str) -> str | None:
        """Cache-backed exact (normalised) match."""
        if self._df is None:
            return None
        mask = self._df["question"].str.lower().str.strip() == query
        rows = self._df[mask]
        if not rows.empty:
            return str(rows.iloc[0]["answer"])
        return None
