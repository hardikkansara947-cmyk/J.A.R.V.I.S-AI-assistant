import threading
import re
from jarvis_startup import JarvisStartup


def speech_safe_text(text):
    if not text:
        return text
    emoji_ranges = (
        r"\U0001F1E6-\U0001F1FF|"
        r"\U0001F300-\U0001FAFF|"
        r"\U00002700-\U000027BF|"
        r"\U00002600-\U000026FF|"
        r"\U00002300-\U000023FF|"
        r"\U00002B00-\U00002BFF"
    )
    cleaned = re.sub(f"[{emoji_ranges}]", "", str(text))
    cleaned = re.sub(r"[\uFE0E\uFE0F\u200D]", "", cleaned)
    return re.sub(r"[ \t]{2,}", " ", cleaned).strip()


class JarvisBridge:
    def __init__(self, on_startup_status=None):
        self.processing = False
        self.startup = JarvisStartup(on_status=on_startup_status)
        self.ready = False
        self._lock = threading.Lock()

    def startup_system(self):
        try:
            self.startup.start()
            self.ready = True
            return True
        except Exception as e:
            print(f"❌ JARVIS startup failed: {e}")
            self.ready = False
            self.startup.shutdown()
            return False

    def process_text(self, text, on_state=None, on_reply=None):
        text = (text or "").strip()
        if not self.ready or not text:
            return False
        with self._lock:
            if self.processing:
                return False
            self.processing = True

        def worker():
            try:
                from voice_jarvis import process_user_command, speak
                if on_state:
                    on_state("THINKING")
                reply = process_user_command(text)
                if on_state:
                    on_state("SPEAKING")
                if on_reply:
                    on_reply(reply)
                safe = speech_safe_text(reply)
                if safe:
                    speak(safe)
                if on_state:
                    on_state("STANDBY")
            except Exception as e:
                print(f"❌ Text bridge error: {e}")
                if on_reply:
                    on_reply("I encountered an error while processing that.")
                if on_state:
                    on_state("STANDBY")
            finally:
                with self._lock:
                    self.processing = False

        threading.Thread(target=worker, daemon=True).start()
        return True

    def listen_once(self, on_state=None, on_text=None, on_reply=None):
        if not self.ready:
            return False
        with self._lock:
            if self.processing:
                return False
            self.processing = True

        def worker():
            try:
                from voice_jarvis import record_until_silence, process_user_command, speak
                if on_state:
                    on_state("LISTENING")
                text = record_until_silence()
                if text and on_text:
                    on_text(text)
                if not text:
                    if on_state:
                        on_state("STANDBY")
                    return
                if on_state:
                    on_state("THINKING")
                reply = process_user_command(text)
                if on_state:
                    on_state("SPEAKING")
                if on_reply:
                    on_reply(reply)
                safe = speech_safe_text(reply)
                if safe:
                    speak(safe)
                if on_state:
                    on_state("STANDBY")
            except Exception as e:
                print(f"❌ Voice bridge error: {e}")
                if on_reply:
                    on_reply("I encountered an error while processing that.")
                if on_state:
                    on_state("STANDBY")
            finally:
                with self._lock:
                    self.processing = False

        threading.Thread(target=worker, daemon=True).start()
        return True

    def shutdown(self):
        self.startup.shutdown()
        self.ready = False
