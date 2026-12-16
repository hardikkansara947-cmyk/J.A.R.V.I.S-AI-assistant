#!/usr/bin/env python3
"""First-run graphical setup wizard for J.A.R.V.I.S.

All long-running work is performed in a worker thread. The existing Plasma UI
and backend are only started after the user completes this wizard.
"""
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

try:
    import psutil
except Exception:
    psutil = None

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / ".jarvis_setup.json"
MODEL_REPO = "Qwen/Qwen3-8B-GGUF"
MODEL_FILE = "Qwen3-8B-Q4_K_M.gguf"
PIPER_MODEL_URL = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/"
    "en/en_US/lessac/medium/en_US-lessac-medium.onnx"
)
PIPER_CONFIG_URL = PIPER_MODEL_URL + ".json"

PACKAGES = [
    "requests", "numpy", "sounddevice", "faster-whisper",
    "openwakeword", "onnxruntime", "piper-tts", "huggingface_hub", "Pillow",
    "psutil",
]


def read_config():
    try:
        return json.loads(CONFIG_PATH.read_text())
    except Exception:
        return {}


def write_config(data):
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = CONFIG_PATH.with_suffix(".json.tmp")
    temp_path.write_text(json.dumps(data, indent=2))
    temp_path.replace(CONFIG_PATH)


def find_existing_qwen_model():
    """Find a complete local Qwen3 8B Q4_K_M GGUF before downloading."""
    candidates = []
    configured = os.getenv("JARVIS_QWEN_MODEL") or read_config().get("qwen_model")
    if configured:
        candidates.append(Path(configured).expanduser())

    candidates.extend([
        PROJECT_ROOT / MODEL_FILE,
        PROJECT_ROOT / "models" / MODEL_FILE,
        Path.home() / "models" / MODEL_FILE,
    ])

    hf_cache = Path.home() / ".cache" / "huggingface" / "hub"
    candidates.extend(hf_cache.glob(
        "models--Qwen--Qwen3-8B-GGUF/snapshots/*/" + MODEL_FILE
    ))

    # Also look for a prior download stored in a project-local model folder.
    for folder in (PROJECT_ROOT / "models", PROJECT_ROOT / "jarvis_core" / "models"):
        if folder.is_dir():
            candidates.extend(folder.glob("**/" + MODEL_FILE))

    seen = set()
    for candidate in candidates:
        try:
            resolved = candidate.expanduser().resolve()
            if str(resolved) in seen:
                continue
            seen.add(str(resolved))
            # A Q4_K_M 8B GGUF should be multi-gigabyte. Reject placeholders
            # and interrupted downloads rather than treating them as installed.
            if resolved.is_file() and resolved.stat().st_size >= 2_000_000_000:
                return str(resolved)
        except (OSError, RuntimeError):
            continue
    return ""


def detect_hardware():
    info = {
        "os": f"{platform.system()} {platform.release()}",
        "machine": platform.machine(),
        "python": platform.python_version(),
        "cpu": platform.processor() or "Unknown CPU",
        "ram_gb": None,
        "disk_gb": None,
        "gpu": "Not detected",
    }
    if psutil:
        info["ram_gb"] = round(psutil.virtual_memory().total / 1024**3, 1)
        info["disk_gb"] = round(shutil.disk_usage(PROJECT_ROOT).free / 1024**3, 1)
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0 and result.stdout.strip():
            info["gpu"] = result.stdout.strip().splitlines()[0]
    except Exception:
        pass
    return info


class FirstRunWizard:
    def __init__(self, root, on_complete):
        self.root = root
        self.on_complete = on_complete
        self.config = read_config()
        self.busy = False
        self.root.title("J.A.R.V.I.S • First-run setup")
        self.root.configure(bg="#050b12")
        self.root.geometry("780x620")
        self.root.minsize(680, 540)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TProgressbar", troughcolor="#122332", background="#22bce8")
        style.configure("TButton", padding=8)

        outer = tk.Frame(root, bg="#050b12", padx=28, pady=22)
        outer.pack(fill="both", expand=True)
        tk.Label(outer, text="J A R V I S   V 1 8", bg="#050b12",
                 fg="#75dcff", font=("DejaVu Sans", 13, "bold")).pack(anchor="w")
        self.heading = tk.Label(outer, text="Let's get JARVIS ready.",
                 bg="#050b12", fg="#e5f8ff", font=("DejaVu Sans", 24, "bold"))
        self.heading.pack(anchor="w", pady=(18, 4))
        self.subheading = tk.Label(outer,
                 text="This guided setup runs inside the application.",
                 bg="#050b12", fg="#8bb7c8", font=("DejaVu Sans", 10))
        self.subheading.pack(anchor="w", pady=(0, 16))

        self.body = tk.Frame(outer, bg="#081521", padx=18, pady=16,
                             highlightthickness=1, highlightbackground="#16445a")
        self.body.pack(fill="both", expand=True)
        self.progress = ttk.Progressbar(outer, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(14, 8))
        self.status = tk.Label(outer, text="STEP 1 OF 4",
                 bg="#050b12", fg="#61cde9", font=("DejaVu Sans", 9, "bold"))
        self.status.pack(anchor="w")
        controls = tk.Frame(outer, bg="#050b12")
        controls.pack(fill="x", pady=(10, 0))
        self.back_btn = tk.Button(controls, text="Back", command=self.back,
                 bg="#122332", fg="#d7f5ff", relief="flat", padx=18, pady=9)
        self.back_btn.pack(side="left")
        self.next_btn = tk.Button(controls, text="Continue", command=self.next,
                 bg="#087da5", fg="white", relief="flat", padx=22, pady=9)
        self.next_btn.pack(side="right")
        self.page = 0
        self.model_var = tk.BooleanVar(value=True)
        self.piper_var = tk.BooleanVar(value=True)
        self.log = None
        self.show_page()

    def clear_body(self):
        for child in self.body.winfo_children():
            child.destroy()

    def show_page(self):
        self.clear_body()
        self.back_btn.config(state="normal" if self.page else "disabled")
        self.next_btn.config(state="normal", text="Continue")
        self.status.config(text=f"STEP {self.page + 1} OF 4")
        if self.page == 0:
            self.heading.config(text="Welcome to JARVIS.")
            self.subheading.config(text="A few steps to prepare your local AI assistant.")
            hw = detect_hardware()
            lines = [
                f"Operating system: {hw['os']}",
                f"Architecture: {hw['machine']}",
                f"Processor: {hw['cpu']}",
                f"Memory: {hw['ram_gb']} GB" if hw["ram_gb"] else "Memory: not detected",
                f"Free storage: {hw['disk_gb']} GB" if hw["disk_gb"] is not None else "Free storage: not detected",
                f"Graphics: {hw['gpu']}",
                f"Python: {hw['python']}",
            ]
            tk.Label(self.body, text="SYSTEM CHECK", bg="#081521", fg="#64d5f5",
                     font=("DejaVu Sans", 10, "bold")).pack(anchor="w")
            for line in lines:
                tk.Label(self.body, text="•  " + line, bg="#081521", fg="#d2eaf2",
                         font=("DejaVu Sans", 10)).pack(anchor="w", pady=5)
            tk.Label(self.body, text="Downloads can be several gigabytes. You will confirm before the Qwen model is downloaded.",
                     bg="#081521", fg="#f1c979", wraplength=660, justify="left").pack(anchor="w", pady=(16, 0))
            if sys.prefix == sys.base_prefix:
                tk.Label(self.body, text="Tip: launch JARVIS from its .venv Python environment so packages install locally instead of into system Python.",
                    bg="#081521", fg="#f1c979", wraplength=660, justify="left").pack(anchor="w", pady=(10, 0))
        elif self.page == 1:
            self.heading.config(text="Choose what to install.")
            self.subheading.config(text="JARVIS checks existing files and reuses them where possible.")
            existing_model = find_existing_qwen_model()
            if existing_model:
                self.config["qwen_model"] = existing_model
                tk.Label(self.body, text="✓ Compatible Qwen3 8B Q4_K_M model found — download will be skipped.",
                    bg="#081521", fg="#7be0a2", font=("DejaVu Sans", 10, "bold"),
                    wraplength=650, justify="left").pack(anchor="w", pady=(8, 2))
                tk.Label(self.body, text=existing_model, bg="#081521", fg="#9abac7",
                    wraplength=650, justify="left").pack(anchor="w", pady=(0, 8))
                self.model_var.set(False)
            else:
                tk.Label(self.body, text="No complete compatible Qwen3 8B Q4_K_M model was found.",
                    bg="#081521", fg="#f1c979", font=("DejaVu Sans", 10, "bold")).pack(anchor="w", pady=(8, 2))
                self.model_var.set(True)
            tk.Checkbutton(self.body, text="Download Qwen3 8B Q4_K_M only if no compatible copy exists",
                variable=self.model_var, bg="#081521", fg="#e0f5fb",
                selectcolor="#102b3b", activebackground="#081521",
                activeforeground="#ffffff", font=("DejaVu Sans", 11)).pack(anchor="w", pady=8)
            tk.Checkbutton(self.body, text="Install Piper English voice model",
                variable=self.piper_var, bg="#081521", fg="#e0f5fb",
                selectcolor="#102b3b", activebackground="#081521",
                activeforeground="#ffffff", font=("DejaVu Sans", 11)).pack(anchor="w", pady=12)
            tk.Label(self.body, text="Python packages will be installed into the Python environment running JARVIS. System packages such as Tkinter and audio libraries may still need your Linux package manager.",
                bg="#081521", fg="#9abac7", wraplength=650, justify="left").pack(anchor="w", pady=(22, 0))
        elif self.page == 2:
            self.heading.config(text="Install and prepare components.")
            self.subheading.config(text="Keep this window open while setup runs.")
            self.log = tk.Text(self.body, bg="#02080e", fg="#bceeff",
                insertbackground="white", relief="flat", wrap="word",
                font=("DejaVu Sans Mono", 9), height=15)
            self.log.pack(fill="both", expand=True)
            self.log_line("Ready. Click Start setup to install dependencies and selected models.")
            self.next_btn.config(text="Start setup")
        else:
            self.heading.config(text="Final system check.")
            self.subheading.config(text="JARVIS will verify its local AI runtime before opening the Plasma screen.")
            checks = self.final_checks()
            for label, ok, detail in checks:
                color = "#7be0a2" if ok else "#f0c36b"
                tk.Label(self.body, text=("✓ " if ok else "• ") + label,
                    bg="#081521", fg=color, font=("DejaVu Sans", 11, "bold")).pack(anchor="w", pady=(4, 1))
                tk.Label(self.body, text=detail, bg="#081521", fg="#9abac7",
                    wraplength=650, justify="left").pack(anchor="w", padx=(22, 0), pady=(0, 8))
            tk.Label(self.body, text="If llama-server is missing, install/build llama.cpp and set JARVIS_LLAMA_SERVER to its executable path. The rest of setup is saved and can be resumed.",
                bg="#081521", fg="#f1c979", wraplength=650, justify="left").pack(anchor="w", pady=(8, 0))
            self.next_btn.config(text="Launch JARVIS")

    def final_checks(self):
        cfg = read_config()
        model = find_existing_qwen_model() or cfg.get("qwen_model", "")
        piper = cfg.get("piper_model", "")
        server = cfg.get("llama_server") or shutil.which("llama-server") or str(Path.home() / "llama.cpp/build/bin/llama-server")
        return [
            ("Python dependencies", self.dependencies_present(), "Core Python modules are importable." if self.dependencies_present() else "Some packages are missing; rerun setup."),
            ("Qwen model", bool(model and Path(model).is_file()), model or "Qwen model not configured."),
            ("Piper voice model", bool(piper and Path(piper).is_file()), piper or "Piper model not configured."),
            ("llama-server", Path(server).is_file(), server if Path(server).is_file() else "Not found. Install llama.cpp before using local chat."),
        ]

    @staticmethod
    def dependencies_present():
        try:
            import requests, numpy, sounddevice, faster_whisper, openwakeword
            return True
        except Exception:
            return False

    def log_line(self, text):
        if self.log:
            self.log.insert("end", text + "\n")
            self.log.see("end")

    def next(self):
        if self.busy:
            return
        if self.page == 0:
            self.page = 1
            self.show_page()
        elif self.page == 1:
            self.page = 2
            self.show_page()
        elif self.page == 2:
            self.start_setup()
        else:
            self.launch()

    def back(self):
        if self.busy or self.page == 0:
            return
        self.page -= 1
        self.show_page()

    def start_setup(self):
        existing_model = find_existing_qwen_model()
        if not existing_model and self.model_var.get():
            if not messagebox.askyesno("Confirm Qwen download",
                "No compatible local Qwen3 8B Q4_K_M model was found. The download is several gigabytes. Continue?"):
                return
        self.selected_model = self.model_var.get()
        self.selected_piper = self.piper_var.get()
        self.busy = True
        self.next_btn.config(state="disabled")
        self.back_btn.config(state="disabled")
        threading.Thread(target=self.install_worker, daemon=True).start()

    def install_worker(self):
        cfg = read_config()
        cfg["project_root"] = str(PROJECT_ROOT)
        try:
            self.log_line("Installing Python packages...")
            subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", *PACKAGES],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            self.log_line("✓ Python packages installed.")
            existing_model = find_existing_qwen_model()
            if existing_model:
                cfg["qwen_model"] = existing_model
                self.log_line("✓ Existing compatible Qwen3 model found. Reusing it; download skipped.")
                self.log_line("Model: " + existing_model)
            elif self.model_var.get():
                self.log_line("No compatible local model found. Downloading Qwen3 from Hugging Face...")
                from huggingface_hub import hf_hub_download
                model_path = hf_hub_download(repo_id=MODEL_REPO, filename=MODEL_FILE)
                model_path = Path(model_path).resolve()
                if not model_path.is_file() or model_path.stat().st_size < 2_000_000_000:
                    raise RuntimeError("Downloaded Qwen model failed the file integrity/size check.")
                cfg["qwen_model"] = str(model_path)
                self.log_line("✓ Qwen model downloaded and validated: " + cfg["qwen_model"])
            else:
                cfg["qwen_model"] = ""
                self.log_line("Qwen download skipped by choice; no local compatible model is configured.")
            if self.piper_var.get():
                self.log_line("Preparing Piper voice model...")
                from urllib.request import urlretrieve
                voice_dir = PROJECT_ROOT / "voices"
                voice_dir.mkdir(parents=True, exist_ok=True)
                model_path = voice_dir / "en_US-lessac-medium.onnx"
                json_path = voice_dir / "en_US-lessac-medium.onnx.json"
                if not model_path.is_file():
                    urlretrieve(PIPER_MODEL_URL, model_path)
                if not json_path.is_file():
                    urlretrieve(PIPER_CONFIG_URL, json_path)
                cfg["piper_model"] = str(model_path.resolve())
                self.log_line("✓ Piper voice model ready.")
            cfg.setdefault("qwen_model", "")
            cfg.setdefault("piper_model", str(PROJECT_ROOT / "voices/en_US-lessac-medium.onnx"))
            server = os.getenv("JARVIS_LLAMA_SERVER") or shutil.which("llama-server") or str(Path.home() / "llama.cpp/build/bin/llama-server")
            cfg["llama_server"] = server
            write_config(cfg)
            self.log_line("✓ Setup settings saved.")
            self.root.after(0, self.setup_finished)
        except Exception as exc:
            self.root.after(0, lambda e=str(exc): self.setup_failed(e))

    def setup_finished(self):
        self.busy = False
        self.progress["value"] = 100
        self.page = 3
        self.show_page()

    def setup_failed(self, error):
        self.busy = False
        self.next_btn.config(state="normal", text="Retry setup")
        self.back_btn.config(state="normal")
        self.log_line("ERROR: " + error)
        messagebox.showerror("Setup could not finish", error)

    def launch(self):
        checks = self.final_checks()
        missing = [name for name, ok, _ in checks if not ok]
        if missing:
            if not messagebox.askyesno("Some components need attention",
                "Not ready: " + ", ".join(missing) + ".\n\nLaunch the JARVIS interface anyway?"):
                return
        cfg = read_config()
        cfg["setup_complete"] = True
        write_config(cfg)
        self.root.destroy()
        self.on_complete()

    def close(self):
        if self.busy:
            messagebox.showwarning("Setup running", "Please wait for the current setup task to finish.")
            return
        if messagebox.askyesno("Exit setup", "Exit JARVIS setup? You can run it again next time."):
            self.root.destroy()

def run_first_run_setup(root, on_complete):
    wizard = FirstRunWizard(root, on_complete)
    return wizard
