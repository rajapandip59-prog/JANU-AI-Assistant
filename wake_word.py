# -*- coding: utf-8 -*-
"""
wake_word.py -- JANU AI Wake Word Detector
Continuously listens in background for "Oi Janu" / "Hey Janu".

Key fixes:
  1. STRICT matching: "janu" or "jana" MUST appear in recognised text.
     This eliminates false positives like "ajith kumar yaar".
  2. Fuzzy match is applied ONLY after the substring guard passes.
  3. Configurable threshold (default 60) for the fuzzy part.
"""

import threading
import speech_recognition as sr
from rapidfuzz import fuzz

# Accepted wake patterns (all lowercase)
_WAKE_WORDS = ["oi janu", "hey janu", "hi janu", "janu", "jana"]
# "janu" or "jana" MUST be in the transcript (hard guard)
_MUST_CONTAIN = ["janu", "jana"]
# Fuzzy threshold — text must score >= this against any wake word
_FUZZY_THRESHOLD = 58


class WakeWordDetector:
    """
    Runs a background thread that listens for the wake word.
    Calls on_wake() when detected, on_error(msg) on persistent errors.
    """

    def __init__(self, on_wake, on_error=None):
        self._on_wake   = on_wake
        self._on_error  = on_error or (lambda e: None)
        self._running   = False
        self._thread    = None
        self._recognizer = sr.Recognizer()
        self._recognizer.pause_threshold    = 0.3
        self._recognizer.non_speaking_duration = 0.2
        self._recognizer.dynamic_energy_threshold = True

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(
            target=self._listen_loop, daemon=True, name="WakeWord"
        )
        self._thread.start()
        print("[WakeWord] Listening for 'Oi Janu'...")

    def stop(self):
        self._running = False
        print("[WakeWord] Stopped.")

    # ------------------------------------------------------------------ #
    #  Listening Loop                                                      #
    # ------------------------------------------------------------------ #

    def _listen_loop(self):
        """Continuous listening loop — runs in a daemon thread."""
        with sr.Microphone() as mic:
            self._recognizer.adjust_for_ambient_noise(mic, duration=1)
            while self._running:
                try:
                    audio = self._recognizer.listen(
                        mic, timeout=1.5, phrase_time_limit=2
                    )
                    text = self._recognizer.recognize_google(
                        audio, language="en-IN"
                    ).lower().strip()

                    print(f"[WakeWord] Heard: {text}")

                    if self._is_wake_word(text):
                        print(f"[WakeWord] TRIGGERED by: '{text}'")
                        if self._running:
                            self._on_wake()

                except sr.WaitTimeoutError:
                    continue   # silence — keep waiting
                except sr.UnknownValueError:
                    continue   # couldn't understand — keep waiting
                except sr.RequestError as e:
                    self._on_error(f"STT service error: {e}")
                    continue
                except Exception as e:
                    print(f"[WakeWord] Unexpected error: {e}")
                    continue

    # ------------------------------------------------------------------ #
    #  Wake Word Matching                                                  #
    # ------------------------------------------------------------------ #

    def _is_wake_word(self, text: str) -> bool:
        """
        Two-gate matching:
          Gate 1 (HARD): "janu" or "jana" must appear as substring.
          Gate 2 (SOFT): fuzzy similarity >= threshold against any wake word.
        Both gates must pass.
        """
        # Gate 1: strict substring guard — eliminates false positives
        has_janu = any(kw in text for kw in _MUST_CONTAIN)
        if not has_janu:
            return False

        # Gate 2: fuzzy match for exact phrase
        for wake in _WAKE_WORDS:
            score = fuzz.partial_ratio(wake, text)
            if score >= _FUZZY_THRESHOLD:
                return True

        # Also accept if text IS just "janu" / "jana"
        return text.strip() in _MUST_CONTAIN
