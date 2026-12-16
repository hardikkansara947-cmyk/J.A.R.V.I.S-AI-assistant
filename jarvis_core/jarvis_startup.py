import os
import json
import time
import subprocess
import threading
import requests
import shutil
from pathlib import Path
from glob import glob

# Resolve paths relative to the extracted project instead of one developer's home.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
try:
    _setup_config = json.loads((PROJECT_ROOT / ".jarvis_setup.json").read_text())
except Exception:
    _setup_config = {}
LLAMA_SERVER = os.getenv("JARVIS_LLAMA_SERVER") or _setup_config.get("llama_server") or shutil.which("llama-server") or str(
    Path.home() / "llama.cpp" / "build" / "bin" / "llama-server"
)
_model_candidates = [
    os.getenv("JARVIS_QWEN_MODEL", ""),
    _setup_config.get("qwen_model", ""),
    str(Path.home() / ".cache/huggingface/hub/models--Qwen--Qwen3-8B-GGUF/snapshots/*/Qwen3-8B-Q4_K_M.gguf"),
    str(PROJECT_ROOT / "models" / "Qwen3-8B-Q4_K_M.gguf"),
]
def _find_model():
    for pattern in _model_candidates:
        if not pattern:
            continue
        matches = [pattern] if Path(pattern).is_file() else glob(pattern)
        for candidate in matches:
            if Path(candidate).is_file():
                return candidate
    return ""

QWEN_MODEL = _find_model()
LLAMA_HOST = os.getenv("JARVIS_HOST", "127.0.0.1")
LLAMA_PORT = int(os.getenv("JARVIS_PORT", "8080"))
LLM_URL = f"http://{LLAMA_HOST}:{LLAMA_PORT}/v1/chat/completions"
PIPER_MODEL = os.getenv(
    "JARVIS_PIPER_MODEL",
    _setup_config.get("piper_model", str(PROJECT_ROOT / "voices" / "en_US-lessac-medium.onnx"))
)

# Previous manual test succeeded with these settings; override with environment
# variables if the machine has different VRAM capacity.
LLAMA_GPU_LAYERS = os.getenv("JARVIS_GPU_LAYERS", "20")
LLAMA_CONTEXT = os.getenv("JARVIS_CONTEXT", "4096")


class JarvisStartup:
    def __init__(self, on_status=None):
        self.on_status = on_status
        self.llama_process = None
        self.started_llama = False
        self.ready = False

    def status(self, message):
        print(message)
        if self.on_status:
            try:
                self.on_status(message)
            except Exception:
                pass

    def llama_is_ready(self):
        try:
            return requests.get(
                f"http://{LLAMA_HOST}:{LLAMA_PORT}/v1/models", timeout=2
            ).status_code == 200
        except Exception:
            return False

    def start_llama(self):
        self.status("\n🧠 Checking local Qwen server...")
        if self.llama_is_ready():
            self.status("✅ Qwen / llama-server already running.")
            return True
        if not os.path.isfile(LLAMA_SERVER):
            raise FileNotFoundError(f"llama-server not found:\n{LLAMA_SERVER}")
        if not os.path.isfile(QWEN_MODEL):
            raise FileNotFoundError(f"Qwen model not found:\n{QWEN_MODEL}")

        command = [
            LLAMA_SERVER, "-m", QWEN_MODEL,
            "--host", LLAMA_HOST, "--port", str(LLAMA_PORT),
            "-ngl", LLAMA_GPU_LAYERS, "-c", LLAMA_CONTEXT,
        ]
        self.status(
            f"🚀 Starting Qwen3 (GPU layers={LLAMA_GPU_LAYERS}, "
            f"context={LLAMA_CONTEXT})..."
        )
        self.llama_process = subprocess.Popen(
            command, stdout=subprocess.DEVNULL,
            stderr=subprocess.STDOUT, start_new_session=True
        )
        self.started_llama = True
        start = time.time()
        while time.time() - start < 180:
            if self.llama_process.poll() is not None:
                raise RuntimeError("llama-server stopped while starting.")
            if self.llama_is_ready():
                self.status("✅ Qwen3 8B is READY.")
                return True
            time.sleep(1)
        raise TimeoutError("Qwen3 8B did not become ready within 180 seconds.")

    def verify_piper(self):
        self.status("\n🔊 Checking Piper voice...")
        if not os.path.isfile(PIPER_MODEL):
            raise FileNotFoundError(f"Piper model not found:\n{PIPER_MODEL}")
        self.status("✅ Piper voice READY.")

    def load_voice_models(self):
        self.status("\n🧠 Loading Whisper...")
        from voice_jarvis import initialize_voice_models
        initialize_voice_models()
        self.status("✅ Whisper READY.")
        self.status("🎙️ HEY JARVIS model READY.")

    def start(self):
        self.status("\n========================================\n        JARVIS SYSTEM STARTUP\n========================================")
        self.start_llama()
        self.verify_piper()
        self.load_voice_models()
        self.status("\n⚙️ Initializing PC action system...")
        from tools.actions import handle_command
        if not callable(handle_command):
            raise RuntimeError("PC action system failed to initialize.")
        self.status("✅ PC action system READY.")
        self.ready = True
        self.status("\n========================================\n       🟢 JARVIS CORE READY\n========================================")
        return True

    def shutdown(self):
        if self.llama_process and self.started_llama:
            self.status("\n🛑 Stopping JARVIS-started Qwen server...")
            try:
                self.llama_process.terminate()
                self.llama_process.wait(timeout=10)
            except Exception:
                try:
                    self.llama_process.kill()
                except Exception:
                    pass
            self.llama_process = None
            self.started_llama = False
