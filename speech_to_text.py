# -*- coding: utf-8 -*-
"""
speech_to_text.py — JANU AI Speech Recognition Module
Handles microphone input and converts speech to text using Google Speech Recognition.
"""

import speech_recognition as sr

class SpeechToText:
    """
    Wrapper for speech_recognition to handle microphone listening
    and Google STT API calls (defaulting to Tamil).
    """

    def __init__(self):
        self.recognizer = sr.Recognizer()
        # Adjust thresholds for typical desktop usage
        self.recognizer.energy_threshold = 300
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.3
        self.recognizer.non_speaking_duration = 0.3

    def listen(self, timeout: int = 5, phrase_limit: int = 10) -> str | None:
        """
        Listen to the microphone and return recognized text.

        Args:
            timeout (int): Max seconds to wait for speech to start.
            phrase_limit (int): Max seconds to record once speech starts.

        Returns:
            str | None: Recognized text in Tamil/English, or None if failed.
        """
        try:
            with sr.Microphone() as source:
                # Brief adjustment for ambient noise
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                # Listen
                audio = self.recognizer.listen(
                    source, 
                    timeout=timeout, 
                    phrase_time_limit=phrase_limit
                )

            # Recognize using Google (Tamil India)
            text = self.recognizer.recognize_google(audio, language="ta-IN")
            return text

        except sr.WaitTimeoutError:
            return None
        except sr.UnknownValueError:
            return None
        except sr.RequestError as e:
            print(f"[STT] API Error: {e}")
            return None
        except Exception as e:
            print(f"[STT] Error: {e}")
            return None