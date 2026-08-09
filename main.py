"""
main.py — JANU AI Entry Point & Pipeline Orchestrator
Wires all modules together:
  Wake Word → STT → Intent → Answer Engine → Response → Text+Audio (parallel)
"""

import sys
import os
import threading
import warnings
warnings.filterwarnings("ignore")
from functools import lru_cache
from datetime import datetime

# ------------------------------------------------------------------ #
#  Bootstrap: ensure we can import from project root                  #
# ------------------------------------------------------------------ #
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# ------------------------------------------------------------------ #
#  Module Imports                                                      #
# ------------------------------------------------------------------ #
from wake_word        import WakeWordDetector
from speech_to_text   import SpeechToText
from intent_detector  import IntentDetector, Intent
from response_generator import ResponseGenerator
from text_to_speech   import get_tts
from futuristic_ui  import create_app
from PyQt5.QtWidgets  import QApplication

from actions.excel_search import ExcelSearch
from actions.task_manager import add_task, list_tasks, delete_task
from actions.reminder     import add_reminder, ReminderDaemon
from actions.ai_handler   import ask_ai
from actions.memory       import store_memory, recall_memory, update_memory, parse_store, parse_update, parse_recall
from actions.web_search   import web_search, format_search_result
from actions.system_ops   import open_app, find_file
from actions.admin_ops    import verify_admin_code, open_database_excel, load_admin_config
from actions.rag_engine    import RAGEngine
from actions.personal_data import store_personal, get_personal, parse_personal_store, parse_personal_recall


# ------------------------------------------------------------------ #
#  JANU AI Core Engine                                                 #
# ------------------------------------------------------------------ #

class JanuEngine:
    """
    Orchestrates the full voice pipeline.
    All heavy work runs in background threads; UI is updated via Qt signals.
    """

    def __init__(self, signals):
        self.signals = signals

        # Module instances
        self.stt        = SpeechToText()
        self.intent     = IntentDetector()
        self.formatter  = ResponseGenerator()
        self.tts        = get_tts()   # shared singleton queue-based TTS
        self.excel      = ExcelSearch()
        self.rag        = RAGEngine()

        # Wake word detector – listens continuously in background
        self.wake       = WakeWordDetector(
            on_wake=self._on_wake_word,
            on_error=self._on_wake_error,
        )

        # Reminder daemon
        self.reminder_daemon = ReminderDaemon(on_remind=self._on_reminder_fire)

        # State flags
        self._mic_enabled            = False
        self._processing             = False
        self._awaiting_admin_code    = False
        self._awaiting_personal_code = False
        self._pending_personal_key   = None
        self._pending_personal_val   = None

    # ------------------------------------------------------------------ #
    #  Public API (called by UI)                                           #
    # ------------------------------------------------------------------ #

    def start(self):
        """Start background services."""
        self.reminder_daemon.start()
        print("[JANU] Engine started")

    def enable_mic(self, active: bool):
        """Toggle microphone / wake word listener."""
        self._mic_enabled = active
        if active:
            self.wake.start()
            self.signals.set_status.emit("● Listening for 'Oi Janu'…")
            self._post_janu("Mic on! \"Oi Janu\" என்று சொல்லுங்கள் 🎙️")
        else:
            self.wake.stop()
            self.signals.set_status.emit("● Ready")
            self._post_janu("Mic off! ✋")

    def process_text(self, text: str):
        """Process a text query (from UI text box)."""
        if self._processing:
            return
        threading.Thread(target=self._run_pipeline, args=(text,), daemon=True).start()

    # ------------------------------------------------------------------ #
    #  Wake Word → STT flow                                               #
    # ------------------------------------------------------------------ #

    def _on_wake_word(self):
        """Called from wake word thread when 'Oi Janu' is detected."""
        if self._processing:
            return

        self.signals.set_status.emit("● Listening for command…")
        self.signals.set_listening.emit(True)
        self._post_janu(self.formatter.wake_word_response())

        # Record actual command in same thread context
        threading.Thread(target=self._capture_command, daemon=True).start()

    def _capture_command(self):
        """Record voice and push through pipeline."""
        try:
            text = self.stt.listen(timeout=4, phrase_limit=5)
            self.signals.set_listening.emit(False)

            if not text:
                self._post_janu("கேட்கவில்லை 😔 மீண்டும் சொல்லுங்கள்!")
                self.signals.set_status.emit("● Listening for 'Oi Janu'…")
                return

            # Echo user speech in UI
            self.signals.add_message.emit(text, "user")
            self._run_pipeline(text)

        except Exception as e:
            print(f"[JANU] Capture error: {e}")
            self.signals.set_listening.emit(False)
            self.signals.set_status.emit("● Ready")

    # ------------------------------------------------------------------ #
    #  Core Pipeline                                                       #
    # ------------------------------------------------------------------ #

    def _run_pipeline(self, text: str):
        """
        Full pipeline:
        Text → Intent → Answer Engine (priority order) → Format → Output
        """
        if not text or not text.strip():
            return

        self._processing = True
        self.signals.set_status.emit("● Thinking…")

        try:
            # Check if awaiting admin secret confirmation code
            if self._awaiting_admin_code:
                self._awaiting_admin_code = False
                if verify_admin_code(text):
                    msg = open_database_sqlite()
                    self._dual_output(f"Opening SQLite database file, Boss! 📁")
                else:
                    self._dual_output("Invalid confirmation code, Boss! Access denied. ❌")
                return

            # Check if awaiting personal data recall confirmation code
            if self._awaiting_personal_code:
                self._awaiting_personal_code = False
                key = self._pending_personal_key
                val = self._pending_personal_val
                self._pending_personal_key = None
                self._pending_personal_val = None

                if verify_admin_code(text):
                    self._dual_output(f"Boss itha unga {key} : {val}")
                else:
                    self._dual_output("Invalid confirmation code, Boss! Access denied. ❌")
                return

            # --- Check for Personal Data Store Command ---
            p_store = parse_personal_store(text)
            if p_store:
                key, val = p_store
                msg = store_personal(key, val)
                self._dual_output(msg)
                return

            # --- Check for Personal Data Recall Command ---
            p_recall_key = parse_personal_recall(text)
            if p_recall_key:
                found_key, found_val = get_personal(p_recall_key)
                if found_key and found_val:
                    self._awaiting_personal_code = True
                    self._pending_personal_key  = found_key
                    self._pending_personal_val  = found_val
                    cfg = load_admin_config()
                    prompt_msg = cfg.get("confirmation_prompt", "Boss confirmation code")
                    self._dual_output(prompt_msg)
                    return
                elif "password" in text.lower() or "dob" in text.lower() or "personal" in text.lower():
                    self._dual_output(f"Boss, '{p_recall_key}' உங்கள் personal file-ல் இல்லை! 😔")
                    return

            # 1. Detect intent
            result   = self.intent.detect(text)
            intent   = result.intent
            entities = result.extracted

            print(f"[JANU] Intent: {intent} | Text: {text}")

            # --- Admin Open DBSQ command ---
            if intent in (Intent.ADMIN_OPEN_DBSQ, Intent.ADMIN_OPEN_DBE):
                self._awaiting_admin_code = True
                cfg = load_admin_config()
                prompt_msg = cfg.get("confirmation_prompt", "Boss confirmation code")
                self._dual_output(prompt_msg)
                return

            # --- Shutdown: speak farewell then quit ---
            if intent == Intent.SHUTDOWN:
                farewell = self.formatter.format("", Intent.SHUTDOWN, entities)
                self.signals.add_message.emit(farewell, "janu")
                self.tts.speak(farewell)
                import time; time.sleep(2.5)   # let TTS finish
                QApplication.quit()
                return

            # 2. Answer Engine (priority order)
            raw_answer = self._answer_engine(intent, text, entities)

            # 3. Format response
            response = self.formatter.format(raw_answer, intent, entities)

            # 4. Output: text + audio in parallel
            self._dual_output(response)

        except Exception as e:
            print(f"[JANU] Pipeline error: {e}")
            self._post_janu(self.formatter.error())

        finally:
            self._processing = False
            status = "● Listening for 'Oi Janu'…" if self._mic_enabled else "● Ready"
            self.signals.set_status.emit(status)

    # ------------------------------------------------------------------ #
    #  Answer Engine — Priority Stack                                      #
    # ------------------------------------------------------------------ #

    def _answer_engine(self, intent: Intent, text: str, entities: dict) -> str:
        """
        Returns the best available answer following priority order:
        1. System intents (time, date, greeting, self) — no I/O needed
        2. Task/Reminder management
        3. In-memory LRU cache → Excel fuzzy match (Knowledge)
        4. OpenAI fallback (AI_QUERY / KNOWLEDGE miss)
        """

        # --- Priority 1: System Intents (instant, no I/O) ---
        if intent in (Intent.GREETING, Intent.SELF_INFO,
                      Intent.TIME, Intent.DATE, Intent.UNKNOWN):
            return ""   # formatter handles these without a raw answer

        # --- Priority 2: Task Management ---
        if intent == Intent.TASK_ADD:
            task_text = entities.get("task_text", text)
            return add_task(task_text)

        if intent == Intent.TASK_VIEW:
            return list_tasks()

        if intent == Intent.TASK_DELETE:
            task_id = entities.get("task_id")
            if task_id:
                return delete_task(task_id)
            return "நீக்க வேண்டிய task-இன் number சொல்லுங்கள்!"

        # --- Priority 3: Reminder ---
        if intent == Intent.REMINDER_ADD:
            delay = entities.get("delay_seconds", 0)
            if delay > 0:
                add_reminder("Reminder time!", delay)
            return ""   # formatter builds the confirmation

        # --- Priority 4: Memory Store / Update ---
        if intent == Intent.MEMORY_STORE:
            # Try update pattern first: "yen X maathu Y" / "correct my X to Y"
            upd = parse_update(text)
            if upd:
                key, new_val = upd
                result = update_memory(key, new_val)
                self.excel.reload()  # Reload Excel to pick up changes
                entities["memory_key"] = key
                return result
            # Fall back to store pattern: "X ithu yen Y"
            parsed = parse_store(text)
            if parsed:
                key, value = parsed
                result = store_memory(key, value)
                self.excel.reload()  # Reload Excel to pick up changes
                entities["memory_key"] = key
                return result
            return "Enna store/update pannanum nu puriyala boss. 'X ithu yen Y' or 'yen X maathu Y' format-la solunga!"

        # --- Priority 5: Memory Recall ---
        if intent == Intent.MEMORY_RECALL:
            key = parse_recall(text)
            if key:
                entities["memory_key"] = key
                answer = recall_memory(key)
                return answer or ""
            return ""

        # --- Priority 6: Internet Search (for SEARCH intent or explicit search) ---
        if intent == Intent.SEARCH:
            print(f"[JANU] Searching internet for: {text}")
            result = web_search(text)
            return format_search_result(text, result)

        # --- Priority 7: System Control (Open Apps) ---
        if intent == Intent.SYSTEM_OPEN:
            app_name = entities.get("app_name", "")
            return open_app(app_name)

        # --- Priority 8: File Search ---
        if intent == Intent.FILE_SEARCH:
            fname = entities.get("file_name", "")
            return find_file(fname)

        # --- Priority 8: Excel Q&A (cache + fuzzy) ---
        excel_answer = self._cached_excel_search(text)
        if excel_answer:
            print(f"[JANU] Excel hit.")
            return excel_answer

        # --- Priority 8.5: Document RAG Search (knowledge_docs) ---
        if intent == Intent.RAG_QUERY or intent in (Intent.KNOWLEDGE, Intent.AI_QUERY, Intent.UNKNOWN):
            rag_answer = self.rag.query(text)
            if rag_answer:
                print(f"[JANU] RAG Document hit.")
                return rag_answer

        # --- Priority 9: OpenAI AI Handler ---
        if intent in (Intent.KNOWLEDGE, Intent.AI_QUERY, Intent.UNKNOWN):
            ai_answer = ask_ai(text)
            if ai_answer:
                return ai_answer

        # --- Priority 9: Internet Search (last resort for KNOWLEDGE/UNKNOWN) ---
        if intent in (Intent.KNOWLEDGE, Intent.AI_QUERY, Intent.UNKNOWN):
            print(f"[JANU] No local answer. Searching internet...")
            result = web_search(text)
            if result:
                return format_search_result(text, result)

        # --- No answer found ---
        return ""

    def _cached_excel_search(self, query: str) -> str | None:
        """Excel search with instant hot-reload support on manual data.xlsx edits."""
        return self.excel.search(query)

    # ------------------------------------------------------------------ #
    #  Dual Output                                                         #
    # ------------------------------------------------------------------ #

    def _dual_output(self, response: str):
        """Show text in UI immediately, queue audio to the TTS worker."""
        # Text output — instant (Qt signal, thread-safe)
        self.signals.add_message.emit(response, "janu")
        # Audio — put in queue; single TTS worker thread plays sequentially
        self.tts.speak(response)

    # ------------------------------------------------------------------ #
    #  Helpers                                                             #
    # ------------------------------------------------------------------ #

    def _post_janu(self, text: str):
        """Post JANU message to UI + enqueue audio."""
        self.signals.add_message.emit(text, "janu")
        self.tts.speak(text)   # non-blocking; worker thread handles playback

    def _on_wake_error(self, error: str):
        print(f"[JANU] Wake word error: {error}")

    def _on_reminder_fire(self, message: str):
        """Called from reminder daemon when a reminder is due."""
        reminder_text = f"⏰ Reminder: {message}"
        self._post_janu(reminder_text)


# ------------------------------------------------------------------ #
#  Entry Point                                                         #
# ------------------------------------------------------------------ #

import logging

logging.basicConfig(filename='app.log', filemode='w', level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    try:
        logging.info("Starting application")
        # Create Qt app + window
        app, window, signals = create_app(
            on_mic_toggle=lambda active: engine.enable_mic(active),
            on_text_send=lambda text: engine.process_text(text),
        )
        logging.info("App created")

        # Create engine (pass signals for thread-safe UI updates)
        engine = JanuEngine(signals)
        logging.info("Engine created")
        engine.start()
        logging.info("Engine started")

        # Show main window
        window.show()
        logging.info("Window shown")

        # Run Qt event loop
        sys.exit(app.exec_())
    except Exception as e:
        logging.exception("An error occurred")
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()



if __name__ == "__main__":
    main()
