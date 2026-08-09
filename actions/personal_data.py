"""
personal_data.py — JANU AI Personal Data Manager
Manages private personal data in database/personal_data.json with secret code confirmation.
"""

import os
import sys
import json
import re

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

PERSONAL_DATA_PATH = os.path.join(BASE_DIR, "database", "personal_data.json")


def load_personal_data() -> dict:
    """Load JSON personal data store."""
    if os.path.exists(PERSONAL_DATA_PATH):
        try:
            with open(PERSONAL_DATA_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[PersonalData] Load error: {e}")
    return {}


def save_personal_data(data: dict):
    """Save dictionary to personal_data.json."""
    try:
        os.makedirs(os.path.dirname(PERSONAL_DATA_PATH), exist_ok=True)
        with open(PERSONAL_DATA_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[PersonalData] Save error: {e}")


def store_personal(key: str, value: str) -> str:
    """Store a key-value pair into personal_data.json."""
    data = load_personal_data()
    key_norm = key.strip().lower()
    val_norm = value.strip()

    data[key_norm] = val_norm
    save_personal_data(data)
    return f"Boss itha unga {key_norm} : {val_norm} - personal file-ல சேமிக்கப்பட்டது! 🔐"


def get_personal(key: str) -> tuple[str | None, str | None]:
    """
    Retrieve stored value for a given key string.
    Returns (actual_key, value) or (None, None).
    """
    data = load_personal_data()
    if not data or not key:
        return None, None

    key_norm = key.strip().lower()

    # 1. Exact match
    if key_norm in data:
        return key_norm, data[key_norm]

    # 2. Substring match
    for k, v in data.items():
        if key_norm in k or k in key_norm:
            return k, v

    return None, None


# ------------------------------------------------------------------ #
#  Text Parsers                                                        #
# ------------------------------------------------------------------ #

def parse_personal_store(text: str) -> tuple[str, str] | None:
    """
    Parses commands like:
      "janu ithu en date of birth 03-06-2004"
      "janu ithu en gmail password 369rp7"
      "ithu en phone number 9876543210"
    Returns (key, value) or None.
    """
    lower = text.strip().lower()

    # Check for store triggers
    if "ithu en " in lower or "ithu yen " in lower or "ithu my " in lower or "note en " in lower or "save en " in lower:
        # Clean prefix e.g. "janu ithu en " -> remainder
        raw = text.strip()
        for prefix in ["janu ithu en ", "janu ithu yen ", "janu ithu my ", "ithu en ", "ithu yen ", "ithu my ", "janu save en ", "janu note en "]:
            if raw.lower().startswith(prefix):
                remainder = raw[len(prefix):].strip()
                # Split remainder into key and value (value is usually the last word/token or number/code)
                parts = remainder.rsplit(" ", 1)
                if len(parts) == 2:
                    key, val = parts[0].strip(), parts[1].strip()
                    if key and val:
                        return key, val

    return None


def parse_personal_recall(text: str) -> str | None:
    """
    Parses commands asking for personal data like:
      "janu en gmail password sollu"
      "janu en date of birth sollu"
      "en gmail password sollu"
    Returns key string or None.
    """
    lower = text.strip().lower()

    # Look for recall markers
    if " en " in lower or lower.startswith("en ") or " yen " in lower or lower.startswith("yen ") or " my " in lower or lower.startswith("my "):
        clean = text.strip()
        # Strip JANU prefix if any
        if clean.lower().startswith("janu "):
            clean = clean[5:].strip()

        # Remove "en ", "yen ", "my " prefix
        for prefix in ["en ", "yen ", "my "]:
            if clean.lower().startswith(prefix):
                clean = clean[len(prefix):].strip()
                break

        # Remove question suffixes
        for suffix in [" sollu", " solu", " solunga", " enna", " yenna", " tell me", " what"]:
            if clean.lower().endswith(suffix):
                clean = clean[: -len(suffix)].strip()
                break

        if clean:
            return clean

    return None
