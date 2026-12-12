import os
import time
import subprocess
import threading
import requests


# ============================================================
# JARVIS STARTUP CONFIG
# ============================================================

LLAMA_SERVER = "/home/hardik/llama.cpp/build/bin/llama-server"

QWEN_MODEL = (
    "/home/hardik/.cache/huggingface/hub/"
    "models--Qwen--Qwen3-8B-GGUF/"
    "snapshots/7c41481f57cb95916b40956ab2f0b139b296d974/"
    "Qwen3-8B-Q4_K_M.gguf"
)

LLAMA_HOST = "127.0.0.1"
LLAMA_PORT = 8080

LLM_URL = (
    f"http://{LLAMA_HOST}:{LLAMA_PORT}/v1/chat/completions"
)

PIPER_MODEL = (
    "/home/hardik/jarvis/"
    "voices/en_US-lessac-medium.onnx"
)


class JarvisStartup:

    def __init__(self, on_status=None):

        self.on_status = on_status

        self.llama_process = None
        self.started_llama = False

        self.ready = False

    # ========================================================
    # STATUS
    # ========================================================

    def status(self, message):

        print(message)

        if self.on_status:

            try:
                self.on_status(message)
            except Exception:
                pass

    # ========================================================
    # CHECK LLAMA SERVER
    # ========================================================

    def llama_is_ready(self):

        try:

            response = requests.get(
                f"http://{LLAMA_HOST}:{LLAMA_PORT}/v1/models",
                timeout=2
            )

            return response.status_code == 200

        except Exception:

            return False

    # ========================================================
    # START LLAMA SERVER
    # ========================================================

    def start_llama(self):

        self.status(
            "\n🧠 Checking local Qwen server..."
        )

        # ----------------------------------------------------
        # Already running?
        # ----------------------------------------------------

        if self.llama_is_ready():

            self.status(
                "✅ Qwen / llama-server already running."
            )

            return True

        # ----------------------------------------------------
        # Verify files
        # ----------------------------------------------------

        if not os.path.isfile(LLAMA_SERVER):

            raise FileNotFoundError(
                f"llama-server not found:\n{LLAMA_SERVER}"
            )

        if not os.path.isfile(QWEN_MODEL):

            raise FileNotFoundError(
                f"Qwen model not found:\n{QWEN_MODEL}"
            )

        self.status(
            "🚀 Starting llama-server..."
        )

        command = [
            LLAMA_SERVER,

            "-m",
            QWEN_MODEL,

            "--host",
            LLAMA_HOST,

            "--port",
            str(LLAMA_PORT),

            "-ngl",
            "99",

            "-c",
            "8192",
        ]

        self.llama_process = subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.STDOUT,
            start_new_session=True
        )

        self.started_llama = True

        self.status(
            "⏳ Loading Qwen3 8B..."
        )

        # ----------------------------------------------------
        # Wait for API
        # ----------------------------------------------------

        timeout = 180

        start = time.time()

        while time.time() - start < timeout:

            if self.llama_process.poll() is not None:

                raise RuntimeError(
                    "llama-server stopped while starting."
                )

            if self.llama_is_ready():

                self.status(
                    "✅ Qwen3 8B is READY."
                )

                return True

            time.sleep(1)

        raise TimeoutError(
            "Qwen3 8B did not become ready within 180 seconds."
        )

    # ========================================================
    # VERIFY PIPER
    # ========================================================

    def verify_piper(self):

        self.status(
            "\n🔊 Checking Piper voice..."
        )

        if not os.path.isfile(PIPER_MODEL):

            raise FileNotFoundError(
                f"Piper model not found:\n{PIPER_MODEL}"
            )

        self.status(
            "✅ Piper voice READY."
        )

    # ========================================================
    # LOAD VOICE MODELS
    # ========================================================

    def load_voice_models(self):

        self.status(
            "\n🧠 Loading Whisper..."
        )

        from voice_jarvis import initialize_voice_models

        initialize_voice_models()

        self.status(
            "✅ Whisper READY."
        )

        self.status(
            "🎙️ HEY JARVIS model READY."
        )

    # ========================================================
    # ANDROID CONNECTION
    # ========================================================

    def start_android_background(self):

        def worker():

            try:

                self.status(
                    "📱 Starting Android auto-connect..."
                )

                from tools.android_wifi import (
                    start_android_connection
                )

                start_android_connection()

                self.status(
                    "📡 Android Companion connected."
                )

            except Exception as e:

                # Android must NOT prevent PC startup
                self.status(
                    f"⚠️ Android connection unavailable: {e}"
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    # ========================================================
    # FULL STARTUP
    # ========================================================

    def start(self):

        self.status(
            "\n"
            "========================================\n"
            "        JARVIS SYSTEM STARTUP\n"
            "========================================"
        )

        # ----------------------------------------------------
        # 1. QWEN
        # ----------------------------------------------------

        self.start_llama()

        # ----------------------------------------------------
        # 2. PIPER
        # ----------------------------------------------------

        self.verify_piper()

        # ----------------------------------------------------
        # 3. WHISPER + WAKE WORD
        # ----------------------------------------------------

        self.load_voice_models()

        # ----------------------------------------------------
        # 4. PC ACTION SYSTEM
        # ----------------------------------------------------

        self.status(
            "\n⚙️ Initializing PC action system..."
        )

        from tools.actions import handle_command

        if not callable(handle_command):

            raise RuntimeError(
                "PC action system failed to initialize."
            )

        self.status(
            "✅ PC action system READY."
        )

        # ----------------------------------------------------
        # 5. ANDROID
        # ----------------------------------------------------

        self.start_android_background()

        # ----------------------------------------------------
        # READY
        # ----------------------------------------------------

        self.ready = True

        self.status(
            "\n"
            "========================================\n"
            "       🟢 JARVIS FULLY READY\n"
            "========================================"
        )

        return True

    # ========================================================
    # SHUTDOWN
    # ========================================================

    def shutdown(self):

        if (
            self.llama_process
            and self.started_llama
        ):

            self.status(
                "\n🛑 Stopping JARVIS-started Qwen server..."
            )

            try:

                self.llama_process.terminate()

                self.llama_process.wait(
                    timeout=10
                )

            except Exception:

                try:

                    self.llama_process.kill()

                except Exception:

                    pass

            self.llama_process = None
            self.started_llama = False

            self.status(
                "✅ Qwen server stopped."
            )
