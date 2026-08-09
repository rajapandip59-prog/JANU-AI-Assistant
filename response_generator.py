"""
response_generator.py — JANU AI Response Formatter
Converts raw answer text into natural, friendly Tamil responses with emoji.
"""

from intent_detector import Intent
from datetime import datetime


class ResponseGenerator:
    """
    Wraps raw answers in friendly Tamil language templates.
    Each intent has its own template style.
    """

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def format(self, raw_answer: str, intent: Intent, entities: dict = None) -> str:
        """
        Format a raw answer based on its intent.

        Returns:
            A friendly Tamil-formatted response string.
        """
        entities = entities or {}

        handler = {
            Intent.GREETING:      self._greeting,
            Intent.TIME:          self._time_response,
            Intent.DATE:          self._date_response,
            Intent.KNOWLEDGE:     self._knowledge,
            Intent.TASK_ADD:      self._task_add,
            Intent.TASK_VIEW:     self._task_view,
            Intent.TASK_DELETE:   self._task_delete,
            Intent.REMINDER_ADD:  self._reminder_add,
            Intent.AI_QUERY:      self._ai_query,
            Intent.SEARCH:        self._search,
            Intent.SYSTEM_OPEN:   self._system_open,
            Intent.FILE_SEARCH:   self._file_search,
            Intent.SELF_INFO:     self._self_info,
            Intent.SHUTDOWN:        self._shutdown,
            Intent.ADMIN_OPEN_DBSQ: self._admin_open_dbe,
            Intent.ADMIN_OPEN_DBE:  self._admin_open_dbe,
            Intent.RAG_QUERY:       self._rag_query,
            Intent.MEMORY_STORE:  self._memory_store,
            Intent.MEMORY_RECALL: self._memory_recall,
            Intent.UNKNOWN:       self._unknown,
        }.get(intent, self._knowledge)

        return handler(raw_answer, entities)

    # ------------------------------------------------------------------ #
    #  Intent Templates                                                    #
    # ------------------------------------------------------------------ #

    def _greeting(self, answer: str, _) -> str:
        return "Hi boss! How can I help you? 😊"

    def _time_response(self, answer: str, _) -> str:
        now = datetime.now()
        time_str = now.strftime("%I:%M %p")
        return f"⏰ இப்போது நேரம்: **{time_str}**"

    def _date_response(self, answer: str, _) -> str:
        now = datetime.now()
        days   = ["திங்கள்", "செவ்வாய்", "புதன்", "வியாழன்", "வெள்ளி", "சனி", "ஞாயிறு"]
        months = ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்",
                  "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"]
        day_name   = days[now.weekday()]
        month_name = months[now.month - 1]
        return f"📅 இன்றைய தேதி: **{now.day} {month_name} {now.year}** ({day_name})"

    def _knowledge(self, answer: str, _) -> str:
        if not answer:
            return "மன்னிக்கவும், அதற்கான பதில் என்னிடம் இல்லை 😔"
        return f"📖 {answer}"

    def _task_add(self, answer: str, entities: dict) -> str:
        task = entities.get("task_text", "Task")
        return f"✅ Task சேர்க்கப்பட்டது!\n\"{task}\" என் list-ல் சேர்த்துவிட்டேன் 📝"

    def _task_view(self, answer: str, _) -> str:
        if not answer or answer.strip() == "":
            return "📋 இப்போது எந்த task-உம் இல்லை.\nஒரு task சேர்க்கணுமா? சொல்லுங்க! 😊"
        return f"📋 உங்கள் Tasks:\n{answer}"

    def _task_delete(self, answer: str, entities: dict) -> str:
        task_id = entities.get("task_id", "")
        if task_id:
            return f"🗑️ Task #{task_id} நீக்கப்பட்டது!"
        return f"🗑️ {answer}"

    def _reminder_add(self, answer: str, entities: dict) -> str:
        delay = entities.get("delay_label", "குறிப்பிட்ட நேரம்")
        return f"⏰ Reminder set! {delay} கழித்து உங்களுக்கு நினைவூட்டுவேன் 😊"

    def _ai_query(self, answer: str, _) -> str:
        if not answer:
            return "மன்னிக்கவும், இப்போது AI பதில் கிடைக்கவில்லை 😔"
        return f"🤖 {answer}"

    def _search(self, answer: str, _) -> str:
        return f"🔍 {answer}" if answer else "தேடல் முடிவுகள் கிடைக்கவில்லை."

    def _system_open(self, answer: str, _) -> str:
        return f"💻 {answer}"

    def _file_search(self, answer: str, _) -> str:
        return f"📂 {answer}"

    def _self_info(self, answer: str, _) -> str:
        return (
            "👋 நான் JANU — உங்கள் தனிப்பட்ட Tamil AI Assistant! 🤖\n"
            "நான் உங்கள் கேள்விகளுக்கு பதில் சொல்வேன்,\n"
            "Tasks manage பண்ணுவேன், Reminders வைப்பேன்! 😊"
        )

    def _shutdown(self, answer: str, _) -> str:
        return (
            "Sari, poren! Maedum thevai pattaal 'Oi Janu' sollunga!\n"
            "Vanakkam! Kalai vaazhthukkal! "
        )

    def _memory_store(self, answer: str, entities: dict) -> str:
        # answer carries the confirmation from memory.store_memory()
        return f"Got it boss! {answer} "

    def _memory_recall(self, answer: str, entities: dict) -> str:
        if answer:
            if answer.startswith("MULTIPLE:"):
                opts = answer.replace("MULTIPLE:", "").strip()
                return f"🤔 நிறைய இருக்கு: {opts}. எது வேணும்?"
            key = entities.get("memory_key", "")
            return f"{key.title()} — {answer} "
        key = entities.get("memory_key", "adhu")
        return f"Sorry boss, yen kitta {key} pathi theriyala yet!  Try storing it first."

    def _unknown(self, answer: str, _) -> str:
        if answer:
            return f"💬 {answer}"
        return (
            "மன்னிக்கவும்! எனக்கு பதில் தெரியவில்லை 😔\n"
            "வேறேதாவது கேளுங்கள்!"
        )

    def _admin_open_dbe(self, answer: str, _) -> str:
        if answer:
            return answer
        return "Boss confirmation code"

    def _rag_query(self, answer: str, _) -> str:
        if not answer:
            return "மன்னிக்கவும், document-களில் இதற்கான தகவல் கிடைக்கவில்லை 😔"
        return answer

    # ------------------------------------------------------------------ #
    #  Error Response                                                      #
    # ------------------------------------------------------------------ #

    def error(self, message: str = "") -> str:
        return (
            f"⚠️ ஒரு சிறிய பிழை வந்துவிட்டது. மீண்டும் முயற்சி செய்யுங்கள்!\n{message}"
        ).strip()

    def listening_prompt(self) -> str:
        return "🎙️ கேட்கிறேன்... சொல்லுங்கள்!"

    def wake_word_response(self) -> str:
        return "✨ சொல்லுங்கள்! நான் கேட்கிறேன் 😊"
