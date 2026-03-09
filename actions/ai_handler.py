"""
ai_handler.py — JANU AI OpenAI Fallback Handler
Called ONLY when no local answer is found.
Generates a 2–3 line simple Tamil response via GPT.
"""

import os

# OpenAI key loaded from environment — gracefully disabled if not set
_API_KEY = os.environ.get("OPENAI_API_KEY", "")

_SYSTEM_PROMPT = """
நீ JANU — ஒரு friendly Tamil AI assistant.
எந்த கேள்விக்கும் simple, friendly Tamil-ல் பதில் சொல்.
பதில் maximum 3 வரிகளுக்கு மேல் போகக்கூடாது.
Emoji பயன்படுத்தலாம். Technical words-ஐ Tamil-ல் explain செய்.
"""


def ask_ai(query: str) -> str | None:
    """
    Ask OpenAI GPT for a Tamil answer.

    Returns:
        Answer string, or None if API key missing / request fails.
    """
    if not _API_KEY:
        print("[AI] OpenAI API key not set — skipping AI.")
        return None

    try:
        from openai import OpenAI
        client = OpenAI(api_key=_API_KEY, timeout=3.0)

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT.strip()},
                {"role": "user",   "content": query},
            ],
            max_tokens=150,
            temperature=0.7,
        )
        answer = response.choices[0].message.content.strip()
        print(f"[AI] Response: {answer}")
        return answer

    except Exception as e:
        print(f"[AI] OpenAI error: {e}")
        return None


def is_available() -> bool:
    """Check if the AI handler is configured."""
    return bool(_API_KEY)
