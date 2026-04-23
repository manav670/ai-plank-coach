# ── voice_coach.py ───────────────────────────────────────────────────────────
# Background voice-coaching thread.
# Uses Gradium TTS when an API key is set; falls back to macOS `say` or
# pyttsx3 so the app still works without a key.
# ─────────────────────────────────────────────────────────────────────────────

import os
import sys
import time
import queue
import threading
import tempfile
import subprocess
import requests

from config import GRADIUM_API_KEY, VOICE_MESSAGES


class VoiceCoach:
    """
    Thread-safe voice coach.
    Call .speak(issue_key) from the main thread; audio plays in the background.
    """

    def __init__(self, cooldown: float = 4.0):
        self.cooldown      = cooldown
        self._last_spoken  = {}      # issue_key → timestamp
        self._msg_index    = {k: 0 for k in VOICE_MESSAGES}
        self._queue        = queue.Queue()
        self._stop_event   = threading.Event()
        self._thread       = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    # ── public API ──────────────────────────────────────────────────────────

    def set_cooldown(self, seconds: float):
        self.cooldown = seconds

    def speak(self, issue_key: str):
        """Queue a spoken message for *issue_key* if cooldown has elapsed."""
        now = time.time()
        last = self._last_spoken.get(issue_key, 0)
        if now - last < self.cooldown:
            return
        self._last_spoken[issue_key] = now
        text = self._next_message(issue_key)
        if text:
            self._queue.put(text)

    def stop(self):
        self._stop_event.set()
        self._queue.put(None)   # unblock worker
        self._thread.join(timeout=3)

    # ── internals ───────────────────────────────────────────────────────────

    def _next_message(self, issue_key: str) -> str:
        messages = VOICE_MESSAGES.get(issue_key, [])
        if not messages:
            return ""
        idx = self._msg_index.get(issue_key, 0)
        text = messages[idx % len(messages)]
        self._msg_index[issue_key] = (idx + 1) % len(messages)
        return text

    def _worker(self):
        while not self._stop_event.is_set():
            try:
                text = self._queue.get(timeout=0.5)
            except queue.Empty:
                continue
            if text is None:
                break
            self._play(text)

    def _play(self, text: str):
        """Try Gradium → macOS say → pyttsx3 → print fallback."""
        if GRADIUM_API_KEY:
            if self._play_gradium(text):
                return
        if self._play_system(text):
            return
        if self._play_pyttsx3(text):
            return
        # Last resort: just print
        print(f"[COACH] {text}")

    def _play_gradium(self, text: str) -> bool:
        try:
            resp = requests.post(
                "https://api.gradium.ai/v1/tts",
                headers={"Authorization": f"Bearer {GRADIUM_API_KEY}",
                         "Content-Type": "application/json"},
                json={"text": text, "voice": "nova", "speed": 1.0},
                timeout=8,
            )
            if resp.status_code != 200:
                return False
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                f.write(resp.content)
                tmp = f.name
            if sys.platform == "darwin":
                subprocess.run(["afplay", tmp], check=False)
            else:
                subprocess.run(["mpg123", "-q", tmp], check=False)
            os.unlink(tmp)
            return True
        except Exception:
            return False

    def _play_system(self, text: str) -> bool:
        try:
            if sys.platform == "darwin":
                subprocess.run(["say", text], check=True, timeout=10)
                return True
            elif sys.platform.startswith("linux"):
                subprocess.run(["espeak", text], check=True, timeout=10)
                return True
        except Exception:
            pass
        return False

    def _play_pyttsx3(self, text: str) -> bool:
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
            return True
        except Exception:
            return False
