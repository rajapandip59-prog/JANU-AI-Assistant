# -*- coding: utf-8 -*-
"""
web_search.py -- JANU AI Internet Search
Strategy (3-tier fallback):
  1. Wikipedia REST API  (best for "what is X" questions)
  2. DuckDuckGo Instant Answers API
  Both are free, no API key needed.

Tamil query cleaning:
  "quantum na enna"   -> "quantum"
  "python pathi sollu" -> "python"
  "elon musk yaru"    -> "elon musk"
"""

import requests
import re

_TIMEOUT = 3  # seconds

# Tamil/English suffix words to strip before searching
_STRIP_SUFFIXES = [
    "na enna", "nu enna", "na yenna", "nu yenna",
    "enna", "yenna", "nu", "na",
    "pathi sollu", "pathi solunga", "pathi",
    "yaru", "yaar", "yar",
    "enga", "eppo", "eppadi",
    "what is", "what are", "who is", "tell me about",
    "explain", "define", "definition of",
    "search", "google", "find",
]


def _clean_query(text: str) -> str:
    """
    Strip Tamil/English question words so we search the core topic.
    e.g. "quantum na enna" --> "quantum"
         "elon musk yaru"  --> "elon musk"
    """
    t = text.strip().lower()

    # Remove leading search/google words
    for prefix in ("search ", "google ", "find ", "browse "):
        if t.startswith(prefix):
            t = t[len(prefix):]

    # Remove trailing question suffixes
    for suffix in _STRIP_SUFFIXES:
        if t.endswith(suffix):
            t = t[: -len(suffix)].strip()
            break   # only strip one suffix

    # Remove common Tamil question patterns from anywhere in short texts
    # "quantum na enna" => remove " na enna"
    for suffix in _STRIP_SUFFIXES:
        pattern = r"\s+" + re.escape(suffix) + r"\s*$"
        t = re.sub(pattern, "", t, flags=re.IGNORECASE).strip()

    return t.strip() if t.strip() else text.strip()


# ------------------------------------------------------------------ #
#  Wikipedia API                                                       #
# ------------------------------------------------------------------ #

def _wikipedia_search(topic: str) -> str | None:
    """
    Fetch the summary paragraph for 'topic' from Wikipedia REST API.
    Returns a 2-3 sentence string or None.
    """
    # Replace spaces with underscores for the URL
    url_topic = topic.strip().replace(" ", "_")
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{url_topic}"
    try:
        resp = requests.get(
            url,
            timeout=_TIMEOUT,
            headers={"User-Agent": "JANU-AI/1.0 (personal assistant)"},
        )
        if resp.status_code == 404:
            return None   # article not found -- try DuckDuckGo
        resp.raise_for_status()
        data = resp.json()

        extract = data.get("extract", "").strip()
        if extract:
            # Trim to max 3 sentences
            sentences = extract.split(". ")
            short = ". ".join(sentences[:3]).strip()
            if not short.endswith("."):
                short += "."
            return short

        return None

    except requests.exceptions.ConnectionError:
        print("[Wikipedia] No internet connection.")
        return None
    except requests.exceptions.Timeout:
        print("[Wikipedia] Timed out.")
        return None
    except Exception as e:
        print(f"[Wikipedia] Error: {e}")
        return None


# ------------------------------------------------------------------ #
#  DuckDuckGo Instant Answers API                                     #
# ------------------------------------------------------------------ #

def _ddg_search(query: str) -> str | None:
    """
    DuckDuckGo Instant Answers API fallback.
    Returns a short answer or None.
    """
    try:
        params = {
            "q":             query,
            "format":        "json",
            "no_html":       "1",
            "skip_disambig": "1",
            "t":             "janu_ai",
        }
        resp = requests.get(
            "https://api.duckduckgo.com/",
            params=params,
            timeout=_TIMEOUT,
            headers={"User-Agent": "JANU-AI/1.0 (personal assistant)"},
        )
        resp.raise_for_status()
        data = resp.json()

        # Check each source in priority order
        for key in ("AbstractText", "Answer", "Definition"):
            val = data.get(key, "").strip()
            if val:
                sentences = val.split(". ")
                short = ". ".join(sentences[:3]).strip()
                return short + ("" if short.endswith(".") else ".")

        # Related topics snippets
        for topic in data.get("RelatedTopics", []):
            snippet = topic.get("Text", "").strip()
            if snippet and len(snippet) > 20:
                sentences = snippet.split(". ")
                return ". ".join(sentences[:2]).strip() + "."

        return None

    except requests.exceptions.ConnectionError:
        print("[DuckDuckGo] No internet connection.")
        return None
    except requests.exceptions.Timeout:
        print("[DuckDuckGo] Timed out.")
        return None
    except Exception as e:
        print(f"[DuckDuckGo] Error: {e}")
        return None


# ------------------------------------------------------------------ #
#  Public API                                                          #
# ------------------------------------------------------------------ #

def web_search(query: str) -> str | None:
    """
    Main search entry point.
    Cleans Tamil question words, then tries Wikipedia then DuckDuckGo.
    Returns answer string or None.
    """
    if not query or not query.strip():
        return None

    clean = _clean_query(query)
    print(f"[WebSearch] Query: '{query}' --> cleaned: '{clean}'")

    # 1. Wikipedia (best for definitions)
    result = _wikipedia_search(clean)
    if result:
        print(f"[WebSearch] Wikipedia hit for '{clean}'")
        return result

    # 2. DuckDuckGo fallback
    result = _ddg_search(clean)
    if result:
        print(f"[WebSearch] DuckDuckGo hit for '{clean}'")
        return result

    # 3. Try original (uncleaned) query on DuckDuckGo as last resort
    if clean.lower() != query.strip().lower():
        result = _ddg_search(query.strip())
        if result:
            print(f"[WebSearch] DuckDuckGo hit (original query) for '{query}'")
            return result

    print(f"[WebSearch] No result found for '{clean}'")
    return None


def format_search_result(query: str, result: str | None) -> str:
    """Wrap the raw search result in a friendly JANU response."""
    if not result:
        return (
            f'Sorry boss, "{_clean_query(query)}" pathi '
            "internet-lum theriyala. "
            "Internet connection sari irruka nu check pannunga!"
        )
    topic = _clean_query(query).title()
    return f"{topic}:\n\n{result}"
