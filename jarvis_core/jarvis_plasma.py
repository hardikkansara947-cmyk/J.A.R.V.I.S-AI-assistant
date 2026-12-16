#!/usr/bin/env python3
import math
import random
import time
import threading
import tkinter as tk
from PIL import Image, ImageDraw, ImageFilter, ImageTk
from jarvis_bridge import JarvisBridge

random.seed(41)


class Particle:
    __slots__ = ("lon", "lat", "phase", "speed", "size", "bright")

    def __init__(self):
        self.lon = random.random() * math.tau
        self.lat = math.asin(random.uniform(-1, 1))
        self.phase = random.random() * math.tau
        self.speed = random.uniform(.35, 1.15)
        self.size = random.choice((1, 1, 1, 1, 2))
        self.bright = random.random()


class JarvisPlasma:
    STATE_MODE = {
        "STANDBY": "idle",
        "LISTENING": "listen",
        "THINKING": "think",
        "SPEAKING": "speak",
    }

    CAPABILITIES = {
        "STANDBY": "HEY JARVIS",
        "LISTENING": "LISTENING",
        "THINKING": "THINK • UNDERSTAND • PLAN",
        "SPEAKING": "OPERATION RUNNING",
    }

    SUBTEXT = {
        "STANDBY": "YOUR AI COMPUTER ASSISTANT",
        "LISTENING": "I'M LISTENING",
        "THINKING": "PROCESSING YOUR COMMAND",
        "SPEAKING": "HANDLING YOUR REQUEST",
    }

    TARGET = {
        "STANDBY": 1.00,
        "LISTENING": .34,
        "THINKING": .40,
        "SPEAKING": 1.00,
    }

    def __init__(self, root):
        self.root = root
        root.title("J.A.R.V.I.S • PLASMA EDITION")
        root.configure(bg="#000106")
        try:
            root.state("zoomed")
        except Exception:
            root.geometry("1600x900")

        self.canvas = tk.Canvas(
            root, bg="#000106", bd=0, highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)

        self.particles = [Particle() for _ in range(2400)]
        self.t0 = time.perf_counter()
        self.visual_scale = 1.0
        self.scale_velocity = 0.0
        self.pulse = 0.0
        self.state_burst = 0.0
        self.state = "STANDBY"
        self.mode = "idle"
        self.running = True
        self.bridge_ready = False
        self.fullscreen = False

        self.header = tk.Label(
            root, text="J A R V I S", bg="#000106", fg="#79dfff",
            font=("DejaVu Sans", 15, "bold"))
        self.header.place(relx=.5, rely=.035, anchor="center")

        self.capability = tk.Label(
            root, text=self.CAPABILITIES["STANDBY"],
            bg="#000106", fg="#b7ecff",
            font=("DejaVu Sans", 27, "bold"))
        self.capability.place(relx=.5, rely=.095, anchor="center")

        self.subtext = tk.Label(
            root, text=self.SUBTEXT["STANDBY"],
            bg="#000106", fg="#4e8da5",
            font=("DejaVu Sans", 10))
        self.subtext.place(relx=.5, rely=.135, anchor="center")

        self.status = tk.Label(
            root, text="JARVIS ONLINE • SPACE = VOICE • ENTER = TEXT",
            bg="#000106", fg="#4d8ca4",
            font=("DejaVu Sans", 9))
        self.status.place(relx=.5, rely=.91, anchor="center")

        self.command = tk.Entry(
            root, bg="#02070c", fg="#b9efff",
            insertbackground="#b9efff", relief="flat",
            font=("DejaVu Sans", 11), justify="center")
        self.command.place(
            relx=.5, rely=.95, anchor="center", relwidth=.42)
        self.command.bind("<Return>", self.send_text)

        root.bind("<space>", self.listen)
        root.bind("<F11>", lambda e: self.toggle_fullscreen())
        root.bind("<Escape>", lambda e: self.close())
        root.bind("<Key-1>", lambda e: self.set_state("STANDBY"))
        root.bind("<Key-2>", lambda e: self.set_state("LISTENING"))
        root.bind("<Key-3>", lambda e: self.set_state("THINKING"))
        root.bind("<Key-4>", lambda e: self.set_state("SPEAKING"))

        self.bridge = JarvisBridge(on_startup_status=self.on_startup_status)
        threading.Thread(target=self.start_bridge, daemon=True).start()
        self.animate()

    # ---------------- backend ----------------

    def start_bridge(self):
        ok = self.bridge.startup_system()
        if self.running:
            self.root.after(0, lambda: self.bridge_status(ok))

    def bridge_status(self, ok):
        self.bridge_ready = ok
        self.status.config(
            text=("JARVIS ONLINE • SPACE = VOICE • ENTER = TEXT"
                  if ok else
                  "JARVIS UI ONLINE • BACKEND STARTUP FAILED"))

    def on_startup_status(self, message):
        if self.running:
            try:
                self.root.after(
                    0, lambda: self.status.config(text=str(message)[:95]))
            except Exception:
                pass

    def set_state(self, state):
        if state not in self.STATE_MODE:
            return
        self.state = state
        self.mode = self.STATE_MODE[state]
        self.pulse = 1.0
        self.state_burst = 1.0
        self.root.after(0, self.update_labels)

    def update_labels(self):
        self.capability.config(text=self.CAPABILITIES[self.state])
        self.subtext.config(text=self.SUBTEXT[self.state])
        text = {
            "STANDBY": "JARVIS ONLINE • SPACE = VOICE • ENTER = TEXT",
            "LISTENING": "LISTENING FOR YOUR COMMAND...",
            "THINKING": "THINKING...",
            "SPEAKING": "JARVIS IS RESPONDING...",
        }[self.state]
        self.status.config(text=text)

    def on_text(self, text):
        self.root.after(
            0, lambda: self.status.config(text=f"YOU: {str(text)[:95]}"))

    def on_reply(self, reply):
        self.root.after(
            0, lambda: self.status.config(
                text=f"JARVIS: {str(reply)[:95]}"))

    def listen(self, event=None):
        if not self.bridge_ready or self.bridge.processing:
            return
        self.command.delete(0, "end")
        self.set_state("LISTENING")
        self.bridge.listen_once(
            on_state=self.set_state,
            on_text=self.on_text,
            on_reply=self.on_reply)

    def send_text(self, event=None):
        text = self.command.get().strip()
        if not text or not self.bridge_ready or self.bridge.processing:
            return
        self.command.delete(0, "end")
        self.set_state("THINKING")
        self.bridge.process_text(
            text, on_state=self.set_state, on_reply=self.on_reply)

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    # ---------------- motion ----------------

    def geometry(self, t):
        w = max(1100, self.canvas.winfo_width())
        h = max(700, self.canvas.winfo_height())
        target = self.TARGET[self.state]

        if self.state == "LISTENING":
            k, d = .72, .48
        elif self.state == "SPEAKING":
            k, d = .92, .46
        elif self.state == "THINKING":
            k, d = .55, .55
        else:
            k, d = .32, .65

        if self.state == "SPEAKING":
            target += .055 * math.sin(t * 8.0) + .018 * math.sin(t * 15)
        elif self.state == "LISTENING":
            target += .008 * math.sin(t * 5.2)
        elif self.state == "THINKING":
            target += .014 * math.sin(t * 6.0)

        self.scale_velocity += (target - self.visual_scale) * k
        self.scale_velocity *= d
        self.visual_scale += self.scale_velocity
        self.visual_scale = max(.29, min(1.12, self.visual_scale))

        breathe = 1 + .016 * math.sin(t * .72) + .006 * math.sin(t * 1.31)
        R = min(w, h) * .35 * breathe * self.visual_scale
        return w, h, w * .5, h * .48, R

    def project(self, lon, lat, t, R, cx, cy):
        a = lon + t * .052
        cl = math.cos(lat)
        x = cl * math.cos(a)
        z = cl * math.sin(a)
        y = math.sin(lat)

        ct, st = math.cos(.10), math.sin(.10)
        yy = y * ct - z * st
        zz = y * st + z * ct
        perspective = 1 / (1.13 - zz * .15)

        return (
            cx + x * R * perspective,
            cy - yy * R * perspective,
            zz)

    def flow(self, p, t):
        return (
            .42 * math.sin(p.lon * 2.0 - t * .9 + p.phase) +
            .30 * math.sin(p.lon * 5.0 + p.lat * 3.0 + t * .55) +
            .20 * math.cos(p.lon * 9.0 - p.lat * 4.0 - t * .38) +
            .16 * math.sin(p.lon * 13.0 + p.lat * 8.0 + t * .72)
        )

    def render(self, t):
        w, h, cx, cy, R = self.geometry(t)

        power = {"idle": .25, "listen": .58,
                 "think": .82, "speak": 1.0}[self.mode]

        base = Image.new("RGBA", (w, h), (0, 1, 5, 255))
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        dots = ImageDraw.Draw(base)

        # Deep spherical glow
        for i in range(16, 0, -1):
            rr = R * (1 + i * .022)
            a = int((17 - i) * (2.0 + power * 2.4))
            gd.ellipse(
                (cx-rr, cy-rr, cx+rr, cy+rr),
                fill=(0, 100, 145, a))

        # Faint inner core
        core = R * (.23 + .025 * math.sin(t * 2.1))
        gd.ellipse(
            (cx-core, cy-core, cx+core, cy+core),
            fill=(15, 130, 180, 22))

        visible = []

        for p in self.particles:
            f = self.flow(p, t)
            speed_gain = {
                "idle": 1.0, "listen": 1.55,
                "think": 1.8, "speak": 2.15
            }[self.mode]

            p.lon += .0020 * p.speed * speed_gain * (1 + .35*f)
            p.lat += (
                .0017 * math.sin(
                    p.lon * 2.7 - t * speed_gain + p.phase)
                + .0007 * f)

            if p.lat > math.pi/2:
                p.lat = math.pi - p.lat
            elif p.lat < -math.pi/2:
                p.lat = -math.pi - p.lat

            x, y, z = self.project(
                p.lon, p.lat, t, R, cx, cy)

            # Two moving plasma bands.
            band1 = math.exp(-(
                (math.sin(
                    p.lon * 1.75 - t * 1.35 + p.phase) * .72
                    + math.sin(p.lat * 3 + t * .55)) / .27
            )**2)

            band2 = math.exp(-(
                (math.sin(
                    p.lon * 3.15 + p.lat * 2 + t * 1.05) - .18) / .22
            )**2)

            front = .16 + .84 * max(0, (z + 1) / 2)
            compact = 1 + .24 * (1 - min(1, self.visual_scale))

            energy = (
                .04 + .13 * p.bright**2 +
                .15 * max(0, f) +
                .48 * band1 + .34 * band2 +
                .08 * power + .12 * self.pulse
            ) * front * compact

            if energy > .065:
                visible.append((z, x, y, energy, p.size, p.lon, p.lat))

        visible.sort(key=lambda q: q[0])

        for z, x, y, e, size, lon, lat in visible:
            r = max(1, int(size * (.65 + 1.65 * e)))

            if e > .62:
                col = (105, 225, 255, min(255, int(120 + 180*e)))
            elif e > .30:
                col = (32, 145, 190, min(245, int(75 + 180*e)))
            else:
                col = (8, 70, 96, min(190, int(40 + 120*e)))

            dots.ellipse((x-r, y-r, x+r, y+r), fill=col)

            # Short plasma streaks.
            if e > .32 and int((lon + lat) * 18) % 4 == 0:
                tx = x - math.cos(lon + t*.25) * (2 + e*7)
                ty = y + math.sin(lat*2 + t*.3) * (1 + e*5)
                dots.line((tx, ty, x, y), fill=col, width=1)

            if e > .60:
                q = 1.4 + e * 2.7
                gd.ellipse(
                    (x-q, y-q, x+q, y+q),
                    fill=(70, 205, 245, int(10 + 45*e)))

        # Broken energetic rings/filaments.
        rings = 1 if self.mode in ("idle", "listen") else 2
        for n in range(rings):
            pts = []
            segments = 110
            for j in range(segments):
                a = math.tau * j / segments
                wave = (
                    .035 * math.sin(a*7 - t*2.0 + n) +
                    .018 * math.sin(a*13 + t*3.1)
                )
                rr = R * (1.015 + wave + n*.045)
                x = cx + math.cos(a) * rr
                y = cy + math.sin(a) * rr * .33
                if (j + int(t*8) + n*17) % 13 < 3:
                    pts.append((x, y))
                elif len(pts) > 1:
                    gd.line(pts, fill=(35, 180, 220, 70),
                            width=1)
                    pts = []

        # Speaking burst: the orb expands and flashes without becoming a
        # flat circle.
        if self.state == "SPEAKING":
            beat = .5 + .5 * math.sin(t * 7.8)
            rr = R * (1.02 + .035 * beat)
            gd.ellipse(
                (cx-rr, cy-rr*.52, cx+rr, cy+rr*.52),
                outline=(65, 205, 245, int(28 + 35*beat)),
                width=2)

        # Blur the glow at a reduced resolution. Full-screen GaussianBlur
        # every frame is very expensive and was causing the Tkinter callback
        # to stall when the window is large.
        gw = max(320, w // 4)
        gh = max(180, h // 4)
        small_glow = glow.resize((gw, gh), Image.Resampling.BILINEAR)
        small_glow = small_glow.filter(ImageFilter.GaussianBlur(3))
        glow = small_glow.resize((w, h), Image.Resampling.BILINEAR)
        base = Image.alpha_composite(base, glow)

        photo = ImageTk.PhotoImage(base)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=photo, anchor="nw")
        self.canvas.image = photo

    def animate(self):
        if not self.running:
            return
        self.render(time.perf_counter() - self.t0)
        self.pulse *= .925
        self.state_burst *= .90
        self.root.after(28, self.animate)

    def close(self):
        self.running = False
        try:
            self.bridge.shutdown()
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass


def _launch_plasma():
    root = tk.Tk()
    app = JarvisPlasma(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()


def main():
    # First launch: show the installer as a native part of the application.
    # Once setup is marked complete, subsequent launches go straight to Plasma.
    try:
        import json
        from pathlib import Path
        config_path = Path(__file__).resolve().parents[1] / ".jarvis_setup.json"
        config = json.loads(config_path.read_text()) if config_path.is_file() else {}
    except Exception:
        config = {}

    if config.get("setup_complete"):
        _launch_plasma()
        return

    from jarvis_installer_ui import run_first_run_setup
    setup_root = tk.Tk()
    run_first_run_setup(setup_root, _launch_plasma)
    setup_root.mainloop()


if __name__ == "__main__":
    main()
