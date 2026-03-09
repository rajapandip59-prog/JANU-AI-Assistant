# -*- coding: utf-8 -*-
"""
text_to_speech.py — JANU AI Tamil Text-to-Speech
Uses a single background worker thread with a queue to avoid
pygame mixer conflicts when multiple responses arrive quickly.

Architecture:
  speak(text) -> puts text into queue (non-blocking, instant return)
  _worker thread -> reads queue one-by-one, plays each audio fully
"""

import os
import queue
import threading
import tempfile

# Lazy imports (avoid slow init at module load)
_pygame = None
_gtts   = None


def _init_pygame():
    global _pygame
    if _pygame is None:
        import pygame
        pygame.mixer.pre_init(frequency=22050, size=-16, channels=1, buffer=512)
        pygame.mixer.init()
        _pygame = pygame
    return _pygame


# ------------------------------------------------------------------ #
#  TextToSpeech                                                        #
# ------------------------------------------------------------------ #

class TextToSpeech:
    """
    Thread-safe TTS engine using a single worker thread and a FIFO queue.
    Only one audio track plays at a time — no mixer conflicts.
    """

    def __init__(self):
        self._queue   = queue.Queue()
        self._stop    = threading.Event()
        self._worker  = threading.Thread(target=self._run, daemon=True, name="TTS-Worker")
        self._worker.start()

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def speak(self, text: str, block: bool = False):
        """Put text in the TTS queue. Returns immediately (non-blocking)."""
        if text and text.strip():
            clean = _strip_emojis(text).strip()
            if clean:
                self._queue.put(clean)

    def stop(self):
        """Clear the queue and stop current playback."""
        # Drain queue
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
        # Stop pygame playback
        try:
            pg = _init_pygame()
            if pg.mixer.music.get_busy():
                pg.mixer.music.stop()
        except Exception:
            pass

    def shutdown(self):
        """Gracefully stop the worker thread."""
        self._stop.set()
        self._queue.put(None)   # unblock the worker

    # ------------------------------------------------------------------ #
    #  Worker Thread                                                       #
    # ------------------------------------------------------------------ #

    def _run(self):
        """Single worker: reads one text at a time, speaks it fully, repeat."""
        while not self._stop.is_set():
            try:
                text = self._queue.get(timeout=1)
                if text is None:
                    break
                self._speak_one(text)
                self._queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"[TTS] Worker error: {e}")

    def _speak_one(self, text: str):
        """Speak a single text to completion using gTTS → pygame."""
        tmp_path = None
        try:
            from gtts import gTTS
            pg = _init_pygame()

            tts = gTTS(text=text, lang="ta", slow=False)

            # Write to a temp file
            fd, tmp_path = tempfile.mkstemp(suffix=".mp3")
            os.close(fd)
            tts.save(tmp_path)

            # Load and play
            pg.mixer.music.load(tmp_path)
            pg.mixer.music.play()

            # Block this thread until playback is done
            while pg.mixer.music.get_busy():
                pg.time.wait(50)

        except Exception as e:
            print(f"[TTS] gTTS/pygame failed: {e} — trying pyttsx3")
            self._speak_pyttsx3(text)
        finally:
            # Clean up temp file after playback
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass   # File in use on Windows — ignore

    def _speak_pyttsx3(self, text: str):
        """Offline fallback: pyttsx3 (runs in the same worker thread — safe)."""
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty("rate", 155)
            # Try female voice
            voices = engine.getProperty("voices")
            for v in voices:
                if "zira" in v.name.lower() or "female" in v.name.lower():
                    engine.setProperty("voice", v.id)
                    break
            engine.say(text)
            engine.runAndWait()
            engine.stop()
        except Exception as e:
            print(f"[TTS] pyttsx3 also failed: {e}")


# ------------------------------------------------------------------ #
#  Singleton instance shared across the app                           #
# ------------------------------------------------------------------ #

_tts_instance: TextToSpeech | None = None
_tts_lock = threading.Lock()


def get_tts() -> TextToSpeech:
    """Return the shared TextToSpeech singleton."""
    global _tts_instance
    if _tts_instance is None:
        with _tts_lock:
            if _tts_instance is None:
                _tts_instance = TextToSpeech()
    return _tts_instance


# ------------------------------------------------------------------ #
#  Helper                                                              #
# ------------------------------------------------------------------ #

def _strip_emojis(text: str) -> str:
    """Remove emoji characters — gTTS reads them as garbage sounds."""
    import re
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"
        "\U0001F300-\U0001F5FF"
        "\U0001F680-\U0001F6FF"
        "\U0001F1E0-\U0001F1FF"
        "\U00002500-\U00002BEF"
        "\U00002702-\U000027B0"
        "\U000024C2-\U0001F251"
        "]+",
        flags=re.UNICODE,
    )
    return emoji_pattern.sub("", text)
