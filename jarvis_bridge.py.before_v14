import threading
import re

from jarvis_startup import JarvisStartup


def speech_safe_text(text):
    """
    Keep emoji in the UI reply, but remove pictographic/symbol emoji
    before sending text to the TTS engine.
    """
    if not text:
        return text

    # Common Unicode emoji/pictographic ranges.
    emoji_ranges = (
        r"\U0001F1E6-\U0001F1FF|"  # flags
        r"\U0001F300-\U0001FAFF|"  # pictographs, symbols, emoji
        r"\U00002700-\U000027BF|"  # dingbats
        r"\U00002600-\U000026FF|"  # misc symbols
        r"\U00002300-\U000023FF|"  # misc technical/symbols
        r"\U00002B00-\U00002BFF"   # arrows/symbols
    )
    cleaned = re.sub(f"[{emoji_ranges}]", "", str(text))

    # Remove variation selectors and emoji joiners left behind.
    cleaned = re.sub(r"[\uFE0E\uFE0F\u200D]", "", cleaned)

    # Remove empty/extra whitespace created by emoji removal.
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip()


class JarvisBridge:

    def __init__(self, on_startup_status=None):
        self.processing = False
        self.startup = JarvisStartup(on_status=on_startup_status)
        self.ready = False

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
        if not self.ready or self.processing:
            return

        text = text.strip()
        if not text:
            return

        self.processing = True

        def worker():
            try:
                from voice_jarvis import process_user_command, speak

                if on_state:
                    on_state("THINKING")

                reply = process_user_command(text)

                # UI gets the ORIGINAL reply, including emoji.
                if on_state:
                    on_state("SPEAKING")

                if on_reply:
                    on_reply(reply)

                # TTS gets a speech-safe copy with emoji removed.
                tts_reply = speech_safe_text(reply)
                if tts_reply:
                    speak(tts_reply)

                if on_state:
                    on_state("STANDBY")

            except Exception as e:
                print(f"❌ Text bridge error: {e}")
                error_message = "I encountered an error while processing that."

                if on_reply:
                    on_reply(error_message)

                if on_state:
                    on_state("STANDBY")

            finally:
                self.processing = False

        threading.Thread(target=worker, daemon=True).start()

    def listen_once(self, on_state=None, on_text=None, on_reply=None):
        if not self.ready or self.processing:
            return

        self.processing = True

        def worker():
            try:
                from voice_jarvis import record_until_silence, process_user_command, speak

                if on_state:
                    on_state("LISTENING")

                text = record_until_silence()

                if not text:
                    if on_state:
                        on_state("STANDBY")
                    return

                if on_text:
                    on_text(text)

                if on_state:
                    on_state("THINKING")

                reply = process_user_command(text)

                if on_state:
                    on_state("SPEAKING")

                if on_reply:
                    on_reply(reply)

                # Again: preserve emoji in UI, remove only for TTS.
                tts_reply = speech_safe_text(reply)
                if tts_reply:
                    speak(tts_reply)

                if on_state:
                    on_state("STANDBY")

            except Exception as e:
                print(f"❌ Voice bridge error: {e}")
                error_message = "I encountered an error while processing that."

                if on_reply:
                    on_reply(error_message)

                if on_state:
                    on_state("STANDBY")

            finally:
                self.processing = False

        threading.Thread(target=worker, daemon=True).start()

    def shutdown(self):
        self.startup.shutdown()
        self.ready = False
