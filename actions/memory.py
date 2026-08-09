# -*- coding: utf-8 -*-
"""
memory.py -- JANU AI Personal Memory
Stores and recalls user-specific facts (name, friends, preferences, etc.)
in SQLite under a key-value structure.

Examples stored:
  key="friend name",     value="bharathi"
  key="favourite color", value="violet"
  key="date of birth",   value="03/06/2004"

Store  :  "bharathi ithu yen friend name"
Update :  "yen date of birth maathu 03/06/2004"
          "correct my date of birth to 03/06/2004"
Recall :  "yen friend name yenna"
"""

import os
import sys
import re
import pandas as pd

if getattr(sys, 'frozen', False):
    # Running as compiled EXE
    _DB_PATH = os.path.join(os.path.dirname(sys.executable), "database", "data.xlsx")
else:
    # Running as Python Script
    _DB_PATH = os.path.join(os.path.dirname(__file__), "..", "database", "data.xlsx")


def _load_df():
    """Load Excel or create new DataFrame."""
    try:
        if os.path.exists(_DB_PATH):
            return pd.read_excel(_DB_PATH, engine="openpyxl")
    except Exception:
        pass
    return pd.DataFrame(columns=["question", "answer"])


def _save_df(df) -> bool:
    """Save DataFrame to database/data.xlsx cleanly."""
    try:
        # Ensure question and answer columns
        df.columns = [c.strip().lower() for c in df.columns]
        if "question" not in df.columns or "answer" not in df.columns:
            df["question"] = df.iloc[:, 0] if len(df.columns) > 0 else ""
            df["answer"] = df.iloc[:, 1] if len(df.columns) > 1 else ""

        path = os.path.abspath(_DB_PATH)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        df.to_excel(path, index=False, engine="openpyxl")
        print(f"[Memory] ✅ Saved {len(df)} Q&A pairs to data.xlsx.")
        return True
    except PermissionError:
        print(f"[Memory] ⚠️ Cannot save: data.xlsx is currently open in Excel! Close it and try again.")
        return False
    except Exception as e:
        print(f"[Memory] Save error: {e}")
        return False


from actions.db_search import DBSearch

_db_search = DBSearch()


# ------------------------------------------------------------------ #
#  Public API                                                          #
# ------------------------------------------------------------------ #

def store_memory(key: str, value: str) -> str:
    """
    Save a fact directly to SQLite database (janu_qa.db).
    Returns a confirmation message.
    """
    key   = key.strip().lower()
    value = value.strip()
    if not key or not value:
        return "Enna store pannanum nu solunga!"

    success = _db_search.add_or_update_qa(key, value, category="memory")

    # Dual sync to Excel if needed
    try:
        df = _load_df()
        df.columns = [c.strip().lower() for c in df.columns]
        mask = df["question"].astype(str).str.lower().str.strip() == key.lower()
        if mask.any():
            df.loc[mask, "answer"] = value
        else:
            new_row = pd.DataFrame({"question": [key], "answer": [value]})
            df = pd.concat([df, new_row], ignore_index=True)
        _save_df(df)
    except Exception:
        pass

    if success:
        return f'Saved to SQLite Database! "{key}" = "{value}"'
    return f'Memory updated: "{key}" = "{value}"'


def recall_memory(key: str):
    """
    Retrieve a stored fact by key from SQLite database.
    Returns the value string, or None if not found.
    """
    key = key.strip().lower()
    if not key:
        return None

    # Search in SQLite Database first
    ans = _db_search.search(key)
    if ans:
        return ans

    df = _load_df()
    df.columns = [c.strip().lower() for c in df.columns]

    matches = []
    # Search for key in 'question' column
    for _, row in df.iterrows():
        q = str(row["question"]).lower()
        # Exact match takes priority
        if key == q:
            return str(row["answer"])
        if key in q:
            matches.append(row)

    if not matches:
        return None

    if len(matches) == 1:
        return str(matches[0]["answer"])

    # Multiple matches found
    options = [str(r["question"]) for r in matches]
    return "MULTIPLE:" + ", ".join(options[:5])


def update_memory(key: str, new_value: str) -> str:
    """
    Update an existing memory value. Same as store_memory (overwrites).
    Returns a confirmation message indicating what changed.
    """
    key       = key.strip().lower()
    new_value = new_value.strip()

    # In Excel logic, store handles updates automatically
    return store_memory(key, new_value)


def list_memories() -> str:
    """Return all stored memories as a formatted string."""
    df = _load_df()
    if df.empty:
        return ""
    
    lines = []
    # Show last 10 entries
    for _, row in df.tail(10).iterrows():
        lines.append(f"  - {row['question']}: {row['answer']}")
    return "\n".join(lines)


# ------------------------------------------------------------------ #
#  Text Parsers                                                        #
# ------------------------------------------------------------------ #

# STORE: "<value> ithu yen <key>"
# e.g. "bharathi ithu yen friend name"
_STORE_RE = re.compile(
    r"^(.+?)\s+(?:ithu|idu|ith)\s+(?:yen|en|my)\s+(.+)$",
    re.IGNORECASE,
)

# RECALL: "yen <key> yenna" or "my <key>" etc.
_RECALL_RE = re.compile(
    r"(?:yen|en|my)\s+(.+?)\s*(?:yenna|enna|what|solu|solunga)?$",
    re.IGNORECASE,
)

# UPDATE: "yen date of birth maathu 03/06/2004"
#         "correct my date of birth to 03/06/2004"
#         "update yen friend name to suresh"
#         "change my colour to green"
_UPDATE_RE = re.compile(
    r"(?:correct\s+|update\s+|change\s+)?(?:yen|en|my)\s+(.+?)"
    r"\s+(?:maathu|to|as|into|ita)\s+(.+)$",
    re.IGNORECASE,
)


def parse_store(text: str):
    """
    Extract (key, value) from a store command like 'bharathi ithu yen friend name'.
    Returns (key, value) tuple or None.
    """
    m = _STORE_RE.search(text.strip())
    if m:
        value = m.group(1).strip()
        key   = m.group(2).strip()
        return key, value
    return None


def parse_update(text: str):
    """
    Extract (key, new_value) from an update command.
    Returns (key, new_value) or None.

    Handles:
      "yen date of birth maathu 03/06/2004"
      "correct my date of birth to 03/06/2004"
      "update yen friend name to suresh"
    """
    m = _UPDATE_RE.search(text.strip())
    if m:
        key       = m.group(1).strip()
        new_value = m.group(2).strip()
        return key, new_value
    return None


def parse_recall(text: str):
    """
    Extract the key from a recall command like 'yen friend name yenna'.
    Returns key string or None.
    """
    m = _RECALL_RE.search(text.strip())
    if m:
        return m.group(1).strip()
    
    # Fallback: If no "yen/my" prefix, use the whole text as key
    # e.g. "chithappa son name" -> "chithappa son name"
    # Strip common question suffixes
    t = text.strip()
    suffixes = [" yenna", " enna", " what", " solu", " solunga", " nu sollu"]
    lower = t.lower()
    for s in suffixes:
        if lower.endswith(s):
            t = t[: -len(s)].strip()
            break
            
    return t
