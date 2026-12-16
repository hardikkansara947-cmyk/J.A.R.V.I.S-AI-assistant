#!/usr/bin/env python3
"""J.A.R.V.I.S desktop dashboard. Flat UI; no hologram/orb."""
import threading
import tkinter as tk
from tkinter import ttk
from jarvis_bridge import JarvisBridge
from jarvis_link_server import JarvisLinkServer


BG = "#07111d"
PANEL = "#0d1d2c"
PANEL2 = "#10263a"
CYAN = "#55d9ff"
TEXT = "#e4f5ff"
MUTED = "#82a7bd"


class JarvisDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("J.A.R.V.I.S")
        self.root.geometry("1440x900")
        self.root.minsize(1000, 650)
        self.root.configure(bg=BG)
        self.running = True
        self.bridge_ready = False
        self.link = None

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TProgressbar", troughcolor=PANEL2, background=CYAN)

        header = tk.Frame(root, bg=BG)
        header.pack(fill="x", padx=28, pady=(20, 12))
        tk.Label(header, text="J.A.R.V.I.S", bg=BG, fg=CYAN,
                 font=("DejaVu Sans", 21, "bold")).pack(side="left")
        self.online = tk.Label(header, text="● INITIALIZING", bg=BG, fg="#e0b45b",
                               font=("DejaVu Sans", 10, "bold"))
        self.online.pack(side="right", pady=8)

        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True, padx=24, pady=8)
        left = tk.Frame(body, bg=PANEL, highlightbackground="#1b3b50", highlightthickness=1)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))
        right = tk.Frame(body, bg=BG, width=330)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        tk.Label(left, text="GOOD EVENING", bg=PANEL, fg=MUTED,
                 font=("DejaVu Sans", 10, "bold")).pack(anchor="w", padx=24, pady=(24, 4))
        tk.Label(left, text="How can I help?", bg=PANEL, fg=TEXT,
                 font=("DejaVu Sans", 30, "bold")).pack(anchor="w", padx=24)
        self.reply = tk.Text(left, bg="#091522", fg=TEXT, insertbackground=TEXT,
                             relief="flat", wrap="word", font=("DejaVu Sans", 12),
                             height=18, padx=18, pady=16)
        self.reply.pack(fill="both", expand=True, padx=22, pady=20)
        self.reply.insert("end", "J.A.R.V.I.S is initializing. Your existing local AI, voice and PC action modules are retained.\n")
        self.reply.configure(state="disabled")

        entryrow = tk.Frame(left, bg=PANEL)
        entryrow.pack(fill="x", padx=22, pady=(0, 22))
        self.command = tk.Entry(entryrow, bg=PANEL2, fg=TEXT, insertbackground=TEXT,
                                relief="flat", font=("DejaVu Sans", 12))
        self.command.pack(side="left", fill="x", expand=True, ipady=13, padx=(0, 10))
        self.command.bind("<Return>", self.send_text)
        tk.Button(entryrow, text="SEND", command=self.send_text, bg="#126080",
                  fg="white", activebackground="#16799e", relief="flat",
                  padx=22, pady=10).pack(side="right")

        self._panel(right, "SYSTEM STATUS")
        self.status = tk.Label(right, text="Starting local Qwen and voice services...",
                               bg=PANEL, fg=MUTED, justify="left", wraplength=280,
                               font=("DejaVu Sans", 10))
        self.status.pack(fill="x", padx=14, pady=(0, 14))
        self._panel(right, "VOICE ASSISTANT")
        tk.Label(right, text="SPACE  •  Speak to JARVIS\nENTER  •  Send a text command",
                 bg=PANEL, fg=TEXT, justify="left", font=("DejaVu Sans", 10)).pack(
                     fill="x", padx=14, pady=(0, 14))
        tk.Button(right, text="🎙  START LISTENING", command=self.listen,
                  bg="#126080", fg="white", relief="flat", pady=12).pack(
                      fill="x", padx=14, pady=(0, 18))
        self._panel(right, "DEVICE LINK")
        self.link_info = tk.Label(right, text="Starting local Wi-Fi link...",
                                  bg=PANEL, fg=MUTED, justify="left", wraplength=280,
                                  font=("DejaVu Sans", 10))
        self.link_info.pack(fill="x", padx=14, pady=(0, 14))
        tk.Label(right, text="Same Wi-Fi • Pair with the temporary PIN",
                 bg=BG, fg=MUTED, font=("DejaVu Sans", 9)).pack(anchor="w", pady=8)

        root.bind("<space>", self.listen)
        root.bind("<Escape>", lambda _e: self.close())
        self.bridge = JarvisBridge(on_startup_status=self.startup_status)
        threading.Thread(target=self.start_bridge, daemon=True).start()

    def _panel(self, parent, title):
        f = tk.Frame(parent, bg=PANEL, highlightbackground="#1b3b50", highlightthickness=1)
        f.pack(fill="x", pady=(0, 10))
        tk.Label(f, text=title, bg=PANEL, fg=CYAN,
                 font=("DejaVu Sans", 10, "bold")).pack(anchor="w", padx=14, pady=12)

    def startup_status(self, message):
        if self.running:
            self.root.after(0, lambda: self.status.configure(text=str(message)[:400]))

    def start_bridge(self):
        ok = self.bridge.startup_system()
        if self.running:
            self.root.after(0, lambda: self.bridge_status(ok))
        try:
            self.link = JarvisLinkServer(
                command_callback=lambda text: self.bridge.process_text(
                    text, on_state=self.set_state, on_reply=self.show_reply
                ),
                status_callback=self.startup_status
            )
            ip, port, pin = self.link.start()
            if self.running:
                self.root.after(0, lambda: self.link_info.configure(
                    text=f"PC: {ip}:{port}\nPairing PIN: {pin}\nKeep both devices on the same trusted Wi-Fi."
                ))
        except Exception as e:
            self.startup_status(f"JARVIS Link unavailable: {e}")

    def bridge_status(self, ok):
        self.bridge_ready = ok
        self.online.configure(text="● ONLINE" if ok else "● CORE ERROR",
                              fg="#54d68b" if ok else "#e06b6b")
        if ok:
            self.status.configure(text="Qwen, Whisper, Piper and PC action system initialized.")

    def set_state(self, state):
        if self.running:
            self.root.after(0, lambda: self.status.configure(text=f"Assistant state: {state}"))

    def show_reply(self, text):
        if not self.running:
            return
        def update():
            self.reply.configure(state="normal")
            self.reply.insert("end", f"\nJARVIS  >  {text}\n")
            self.reply.see("end")
            self.reply.configure(state="disabled")
        self.root.after(0, update)

    def send_text(self, _event=None):
        text = self.command.get().strip()
        if not text:
            return
        self.command.delete(0, "end")
        if not self.bridge_ready:
            self.show_reply("The JARVIS core is not ready yet.")
            return
        accepted = self.bridge.process_text(text, on_state=self.set_state, on_reply=self.show_reply)
        if not accepted:
            self.show_reply("JARVIS is busy or not ready. Please try again shortly.")

    def listen(self, _event=None):
        if not self.bridge_ready:
            return
        accepted = self.bridge.listen_once(on_state=self.set_state, on_reply=self.show_reply)
        if not accepted:
            self.status.configure(text="JARVIS is busy or not ready.")

    def close(self):
        self.running = False
        try:
            if self.link:
                self.link.stop()
            self.bridge.shutdown()
        except Exception:
            pass
        self.root.destroy()


def main():
    root = tk.Tk()
    app = JarvisDashboard(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()


if __name__ == "__main__":
    main()
