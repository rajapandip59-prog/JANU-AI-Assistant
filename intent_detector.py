# -*- coding: utf-8 -*-
"""
intent_detector.py — JANU AI Intent Classifier
Pure keyword + substring matching. No ML required.
Fast, deterministic, zero-latency classification.

NOTE: We avoid regex \b word boundaries for Tamil Unicode strings
because \b is undefined for non-ASCII chars and causes re engine hangs
on Windows cp1252 locale. Simple `in text` checks are used instead.
"""

from dataclasses import dataclass
from enum import Enum
import re


class Intent(str, Enum):
    GREETING      = "GREETING"
    TIME          = "TIME"
    DATE          = "DATE"
    KNOWLEDGE     = "KNOWLEDGE"
    TASK_ADD      = "TASK_ADD"
    TASK_VIEW     = "TASK_VIEW"
    TASK_DELETE   = "TASK_DELETE"
    REMINDER_ADD  = "REMINDER_ADD"
    AI_QUERY      = "AI_QUERY"
    SEARCH        = "SEARCH"
    SELF_INFO     = "SELF_INFO"
    SHUTDOWN      = "SHUTDOWN"
    ADMIN_OPEN_DBSQ = "ADMIN_OPEN_DBSQ"
    ADMIN_OPEN_DBE  = "ADMIN_OPEN_DBSQ"
    RAG_QUERY     = "RAG_QUERY"
    MEMORY_STORE  = "MEMORY_STORE"
    MEMORY_RECALL = "MEMORY_RECALL"
    SYSTEM_OPEN   = "SYSTEM_OPEN"
    FILE_SEARCH   = "FILE_SEARCH"
    UNKNOWN       = "UNKNOWN"


@dataclass
class DetectedIntent:
    intent: Intent
    confidence: float        # 0.0 - 1.0
    extracted: dict          # Extracted entities


# ------------------------------------------------------------------ #
#  Keyword Lists (substring matching — safe for Tamil Unicode)        #
# ------------------------------------------------------------------ #

_KEYWORDS = {
    Intent.ADMIN_OPEN_DBSQ: [
        "janu admin open dbsq", "admin open dbsq", "open dbsq", "admin dbsq",
        "open sqlite", "janu admin open sqlite", "janu admin open dbe", "admin open dbe",
    ],
    Intent.RAG_QUERY: [
        "document", "doc info", "guide", "pdf", "file info", "knowledge doc", "rag",
    ],
    Intent.SHUTDOWN: [
        "janu shutdown", "janu stop", "janu close", "janu off",
        "janu bye", "janu exit", "janu quit", "shutdown janu",
        "close janu", "stop janu", "bye janu", "off janu",
        "janu vida",         # janu vida
        "janu ponnu",        # janu ponnu
        "janu povuthu",
    ],
    Intent.GREETING: [
        "vanakkam", "hello", "hi", "hey",
        "\u0bb5\u0ba3\u0b95\u0bcd\u0b95\u0bae\u0bcd",   # வணக்கம்
        "\u0ba8\u0bae\u0bb8\u0bcd\u0b95\u0bbe\u0bb0\u0bae\u0bcd",  # நமஸ்காரம்
        "good morning", "good evening", "good afternoon", "good night",
        "how are you", "nalama", "saptiya", "fine", "nice", "super",
        "\u0ba8\u0bb2\u0bae\u0bbe", # நலமா
    ],
    Intent.SELF_INFO: [
        "who are you", "what are you", "your name", "un peyar", "un peru",
        "\u0b9f\u0bc0 \u0baf\u0bbe\u0bb0\u0bc1",  # நீ யாரு
        "\u0b9f\u0bc0 \u0baf\u0bbe\u0bb0\u0bcd",  # நீ யார்
        "janu yaru", "janu yaaru",
        "\u0b9c\u0bbe\u0ba9\u0bc1",  # ஜானு
    ],
    Intent.TIME: [
        "time", "neram", "what time", "current time", "ippo neram",
        "\u0ba8\u0bc7\u0bb0\u0bae\u0bcd",   # நேரம்
        "\u0b87\u0baa\u0bcd\u0baa\u0bcb \u0ba8\u0bc7\u0bb0\u0bae\u0bcd",  # இப்போ நேரம்
    ],
    Intent.DATE: [
        "date", "thedi", "today date", "innaiku date",
        "\u0ba4\u0bc7\u0ba4\u0bbf",   # தேதி
        "\u0b87\u0ba9\u0bcd\u0bb1\u0bc8\u0b95\u0bcd\u0b95\u0bc1",  # இன்றைக்கு
    ],
    Intent.TASK_ADD: [
        "task add", "add task", "task create", "create task",
        "task:", "task seer", "task kuri",
        "\u0b95\u0bc1\u0bb1\u0bbf",   # குறி
    ],
    Intent.TASK_VIEW: [
        "tasks list", "list tasks", "show tasks", "tasks show",
        "my tasks", "en tasks", "tasks enna",
        "task kattu",
        "\u0b95\u0bbe\u0b9f\u0bcd\u0b9f\u0bc1",  # காட்டு
    ],
    Intent.TASK_DELETE: [
        "task delete", "delete task", "task remove", "remove task",
        "task azhi",
        "\u0b85\u0bb4\u0bbf",  # அழி
    ],
    Intent.REMINDER_ADD: [
        "remind", "reminder", "set reminder", "minit", "minute",
        "\u0ba8\u0bbf\u0ba9\u0bc8\u0bb5\u0bc2\u0b9f\u0bcd\u0b9f\u0bc1",  # நினைவூட்டு
        "\u0ba8\u0bbf\u0bae\u0bbf\u0b9f\u0bae\u0bcd",  # நிமிடம்
    ],
    Intent.SEARCH: [
        "search", "google", "find", "lookup", "browse",
        "\u0ba4\u0bc7\u0b9f\u0bc1",  # தேடு
    ],
    Intent.SYSTEM_OPEN: [
        "open", "launch", "start", "thira", "play",
        "\u0ba4\u0bbf\u0bb1", # திற
    ],
    Intent.FILE_SEARCH: [
        "file kaatu", "folder kaatu", "file kattu", "folder kattu",
        "show file", "show folder", "find file", "find folder",
        "file thedu", "folder thedu",
    ],
    Intent.AI_QUERY: [
        "help me", "write", "poem", "story", "summarize", "translate",
        "kavithai",
        "\u0b95\u0bb5\u0bbf\u0ba4\u0bc8",  # கவிதை
        "\u0b95\u0ba4\u0bc8",   # கதை
        "\u0bae\u0bcb\u0bb4\u0bbf\u0baa\u0bc6\u0baf\u0bb0\u0bcd",  # மொழிபெயர்
    ],
    Intent.MEMORY_STORE: [
        "ithu yen",    # "bharathi ithu yen friend name"
        "idu yen",
        "ithu en",
        "idu en",
        "ithu my",
        "store this",
        "remember this",
        "note this",
        "save this",
        "note panniko",
        "store panniko",
        "remember panniko",
        # Update/correct keywords
        "maathu",       # "yen X ita maathu Y"
        "correct my",
        "update my",
        "change my",
        "correct yen",
        "update yen",
        "change yen",
    ],
    Intent.MEMORY_RECALL: [
        "yen ",        # "yen friend name yenna"
        "en ",         # "en sister name enna"
        "my ",         # "my friend name"
        "name", "number", "address", "details", # Allow direct queries like "chithappa son name"
    ],
    Intent.KNOWLEDGE: [
        "enna", "yaru", "eppo", "enga", "eppadi", "en", "why",
        "what is", "who is", "when", "where", "how", "explain", "tell me",
        "\u0b8e\u0ba9\u0bcd\u0ba9",   # என்ன
        "\u0baf\u0bbe\u0bb0\u0bc1",  # யாரு
        "\u0baf\u0bbe\u0bb0\u0bcd",  # யார்
        "\u0b8e\u0baa\u0bcd\u0baa\u0bcb",  # எப்போ
        "\u0b8e\u0bae\u0bcd\u0baa\u0b9f\u0bbf",  # எப்படி
        "\u0b8f\u0ba9\u0bcd",   # ஏன்
        "\u0b9a\u0bca\u0bb2\u0bcd\u0bb2\u0bc1",  # சொல்லு
        "\u0baa\u0ba4\u0bcd\u0ba4\u0bbf",  # பத்தி
    ],
}

# Number + time unit pattern for reminders
_REMINDER_NUM_RE = re.compile(r"(\d+)\s*(minute|min|hour|hr)", re.IGNORECASE)
# Tamil numeral units (raw bytes safe — no \b)
_NUM_RE = re.compile(r"\d+")


# ------------------------------------------------------------------ #
#  IntentDetector                                                      #
# ------------------------------------------------------------------ #

class IntentDetector:
    """
    Classifies a Tamil/English query string into a structured DetectedIntent.
    Uses pure substring keyword matching — runs in microseconds.
    """

    def detect(self, text: str) -> DetectedIntent:
        if not text:
            return DetectedIntent(Intent.UNKNOWN, 0.0, {})

        lower = text.lower().strip()
        extracted: dict = {"raw": text}

        # Walk intent priority order
        priority = [
            Intent.ADMIN_OPEN_DBSQ,
            Intent.SHUTDOWN,
            Intent.MEMORY_STORE,   # check before KNOWLEDGE ("ithu yen" must win)
            Intent.MEMORY_RECALL,  # check before KNOWLEDGE ("yen X yenna" must win)
            Intent.GREETING,
            Intent.SELF_INFO,
            Intent.TIME,
            Intent.DATE,
            Intent.TASK_ADD,
            Intent.TASK_VIEW,
            Intent.TASK_DELETE,
            Intent.REMINDER_ADD,
            Intent.SYSTEM_OPEN,
            Intent.FILE_SEARCH,
            Intent.SEARCH,
            Intent.AI_QUERY,
            Intent.KNOWLEDGE,
        ]

        for intent in priority:
            keywords = _KEYWORDS.get(intent, [])
            for kw in keywords:
                if kw.lower() in lower:
                    entities = self._extract_entities(intent, text, lower)
                    return DetectedIntent(intent, 0.9, {**extracted, **entities})

        return DetectedIntent(Intent.UNKNOWN, 0.3, extracted)

    # ------------------------------------------------------------------ #
    #  Entity Extraction                                                   #
    # ------------------------------------------------------------------ #

    def _extract_entities(self, intent: Intent, text: str, lower: str) -> dict:
        entities: dict = {}

        if intent == Intent.TASK_ADD:
            # Extract text after "task:" or "task add"
            for marker in ["task:", "task add", "task create"]:
                if marker in lower:
                    idx = lower.index(marker) + len(marker)
                    entities["task_text"] = text[idx:].strip()
                    break
            if "task_text" not in entities:
                entities["task_text"] = text

        elif intent == Intent.TASK_DELETE:
            nums = _NUM_RE.findall(text)
            entities["task_id"] = int(nums[0]) if nums else None

        elif intent == Intent.REMINDER_ADD:
            m = _REMINDER_NUM_RE.search(text)
            if m:
                n    = int(m.group(1))
                unit = m.group(2).lower()
                if unit in ("hour", "hr"):
                    entities["delay_seconds"] = n * 3600
                    entities["delay_label"]   = f"{n} hour"
                else:
                    entities["delay_seconds"] = n * 60
                    entities["delay_label"]   = f"{n} minute"
            else:
                entities["delay_seconds"] = 0

        elif intent == Intent.SYSTEM_OPEN:
            # Remove keywords to find app name e.g. "notepad open pannu" -> "notepad"
            clean = text.lower()
            for kw in ["open pannu", "open", "thira", "start", "launch", "play", "pannu"]:
                clean = clean.replace(kw, "")
            entities["app_name"] = clean.strip()

        elif intent == Intent.FILE_SEARCH:
            clean = text.lower()
            for kw in ["file", "folder", "kaatu", "kattu", "show", "find", "thedu", "search", "pannu"]:
                clean = clean.replace(kw, "")
            entities["file_name"] = clean.strip()

        return entities
