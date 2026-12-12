#!/usr/bin/env python3
"""
JARVIS Cinematic UI
-------------------
Standalone animated holographic interface inspired by the supplied reference video.

States:
    idle       -> slow breathing / orbit
    listening  -> stronger outward waves
    thinking   -> faster particles + rotating rings
    speaking   -> energetic pulse

Integration:
    ui.set_state("listening")
    ui.set_command("open instagram")
    ui.set_response("Opening Instagram")
    ui.set_state("speaking")

Run:
    python3 jarvis_cinematic_ui.py
"""

import math
import random
import time
import tkinter as tk


W, H = 1100, 700
CX, CY = W // 2, H // 2 + 10


class Particle:
    __slots__ = ("lat", "lon", "speed", "size", "phase", "bright")

    def __init__(self):
        self.lat = random.uniform(-math.pi / 2, math.pi / 2)
        self.lon = random.uniform(-math.pi, math.pi)
        self.speed = random.uniform(0.0015, 0.0045)
        self.size = random.choice([1, 1, 1, 2, 2, 3])
        self.phase = random.random() * math.tau
        self.bright = random.random()

    def project(self, t, radius, tilt):
        lon = self.lon + t * self.speed * 90.0
        lat = self.lat

        # Sphere coordinates
        x = math.cos(lat) * math.cos(lon)
        y = math.sin(lat)
        z = math.cos(lat) * math.sin(lon)

        # Gentle tilt so the sphere feels 3D rather than flat
        cy, sy = math.cos(tilt), math.sin(tilt)
        yy = y * cy - z * sy
        zz = y * sy + z * cy

        scale = 0.62 + 0.38 * ((zz + 1) / 2)
        px = CX + x * radius
        py = CY - yy * radius
        return px, py, zz, scale


class JarvisCinematicUI:
    def __init__(self, root):
        self.root = root
        self.root.title("JARVIS")
        self.root.configure(bg="#02070b")
        self.root.geometry(f"{W}x{H}")
        self.root.minsize(900, 580)

        self.canvas = tk.Canvas(
            root, width=W, height=H, bg="#02070b",
            highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)

        self.state = "idle"
        self.command = ""
        self.response = ""
        self.started = time.perf_counter()
        self.last_frame = self.started

        self.particles = [Particle() for _ in range(950)]
        self.stars = [
            (
                random.randint(20, W - 20),
                random.randint(20, H - 20),
                random.choice([1, 1, 1, 2]),
                random.random() * math.tau,
            )
            for _ in range(130)
        ]

        self.wave_start = -10.0
        self.wave_strength = 0.0
        self.audio_level = 0.0

        self.bindings()
        self.animate()

    def bindings(self):
        self.root.bind("<Escape>", lambda e: self.root.destroy())
        self.root.bind("<Key-1>", lambda e: self.set_state("idle"))
        self.root.bind("<Key-2>", lambda e: self.set_state("listening"))
        self.root.bind("<Key-3>", lambda e: self.set_state("thinking"))
        self.root.bind("<Key-4>", lambda e: self.set_state("speaking"))

    # Public integration API
    def set_state(self, state):
        if state not in ("idle", "listening", "thinking", "speaking"):
            state = "idle"
        self.state = state
        self.wave_start = time.perf_counter()
        self.wave_strength = 1.0

    def set_command(self, text):
        self.command = str(text)

    def set_response(self, text):
        self.response = str(text)

    def set_audio_level(self, level):
        self.audio_level = max(0.0, min(1.0, float(level)))

    def clear_text(self):
        self.command = ""
        self.response = ""

    def colors(self):
        # Keep the visual language close to the reference:
        # deep black/navy background with electric cyan holographic energy.
        return {
            "bg": "#02070b",
            "cyan": "#53e7ff",
            "cyan2": "#19bfe0",
            "dim": "#145568",
            "faint": "#092936",
            "white": "#d9fbff",
        }

    def glow_ellipse(self, x1, y1, x2, y2, levels=6, base="#53e7ff"):
        # Canvas has no blur, so fake bloom using nested transparent-looking rings.
        # Each ring is progressively darker.
        palette = [
            "#08242d", "#0a3540", "#0d4c5a",
            "#126779", "#1b9bb2", base
        ]
        for i in range(levels):
            pad = (levels - i) * 2
            self.canvas.create_oval(
                x1 - pad, y1 - pad, x2 + pad, y2 + pad,
                outline=palette[min(i, len(palette)-1)],
                width=1
            )

    def draw_background(self, t):
        c = self.colors()
        self.canvas.delete("all")

        # Fine technical grid
        for x in range(0, W, 55):
            self.canvas.create_line(x, 0, x, H, fill="#06151b")
        for y in range(0, H, 55):
            self.canvas.create_line(0, y, W, y, fill="#06151b")

        # Tiny drifting stars
        for sx, sy, size, phase in self.stars:
            a = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 0.8 + phase))
            color = "#0b4655" if a < 0.65 else "#16768b"
            self.canvas.create_oval(
                sx, sy, sx + size, sy + size, fill=color, outline=""
            )

        # Corner HUD brackets
        self.hud_bracket(34, 34, 1, 1)
        self.hud_bracket(W - 34, 34, -1, 1)
        self.hud_bracket(34, H - 34, 1, -1)
        self.hud_bracket(W - 34, H - 34, -1, -1)

    def hud_bracket(self, x, y, dx, dy):
        col = "#155464"
        self.canvas.create_line(x, y, x + dx * 52, y, fill=col, width=2)
        self.canvas.create_line(x, y, x, y + dy * 52, fill=col, width=2)
        self.canvas.create_line(
            x + dx * 10, y + dy * 10,
            x + dx * 30, y + dy * 10,
            fill="#0b3541"
        )

    def draw_rings(self, t, radius):
        c = self.colors()
        pulse = 1.0 + 0.035 * math.sin(t * 2.2)

        # Multiple orbital rings with different speeds/tilts.
        for i, (rx, ry, speed, phase, width) in enumerate([
            (1.00, 0.30, 0.55, 0.0, 1),
            (1.04, 0.18, -0.42, 1.7, 1),
            (0.86, 0.50, 0.30, 2.8, 1),
        ]):
            ang = t * speed + phase
            # Rotating ellipse orientation
            x1 = CX - radius * rx * pulse
            y1 = CY - radius * ry
            x2 = CX + radius * rx * pulse
            y2 = CY + radius * ry
            self.canvas.create_oval(
                x1, y1, x2, y2,
                outline=c["dim"], width=width
            )

            # Bright traveling segment
            a = (ang % math.tau) / math.tau
            px = CX + radius * rx * math.cos(a)
            py = CY + radius * ry * math.sin(a)
            self.canvas.create_oval(
                px - 3, py - 3, px + 3, py + 3,
                fill=c["cyan"], outline=""
            )

        # Vertical scan ellipse
        self.canvas.create_oval(
            CX - radius * 0.18, CY - radius,
            CX + radius * 0.18, CY + radius,
            outline="#0d4d5d"
        )

    def draw_wave(self, t, radius):
        if self.wave_strength <= 0:
            return

        age = t - self.wave_start
        progress = (age * 0.48) % 1.0
        r = radius * (0.75 + progress * 0.75)
        alpha_index = int((1.0 - progress) * 5)

        colors = ["#16798e", "#126477", "#0e5060", "#0b3b48", "#082c36", "#061e26"]
        col = colors[min(alpha_index, len(colors)-1)]

        self.canvas.create_oval(
            CX - r, CY - r * 0.88,
            CX + r, CY + r * 0.88,
            outline=col, width=2
        )

        # A second tighter wave gives the "energy propagation" feeling.
        r2 = r * 0.88
        self.canvas.create_oval(
            CX - r2, CY - r2 * 0.88,
            CX + r2, CY + r2 * 0.88,
            outline="#0a3540"
        )

    def draw_core(self, t, radius):
        c = self.colors()

        state_speed = {
            "idle": 1.0,
            "listening": 1.7,
            "thinking": 2.2,
            "speaking": 1.9,
        }[self.state]

        pulse = (
            1.0
            + 0.045 * math.sin(t * 3.0 * state_speed)
            + 0.018 * math.sin(t * 9.0)
            + self.audio_level * 0.09
        )

        # Holographic bloom rings
        for i in range(7, 0, -1):
            rr = radius * 0.22 * pulse * (i / 7)
            col = "#061d25" if i > 3 else "#0b5362"
            self.canvas.create_oval(
                CX - rr, CY - rr, CX + rr, CY + rr,
                outline=col, width=2
            )

        # Central energy nucleus
        rr = radius * 0.075 * pulse
        self.canvas.create_oval(
            CX - rr, CY - rr, CX + rr, CY + rr,
            fill="#a9f7ff", outline=c["cyan"], width=2
        )
        rr2 = rr * 0.52
        self.canvas.create_oval(
            CX - rr2, CY - rr2, CX + rr2, CY + rr2,
            fill="#ffffff", outline=""
        )

    def draw_sphere(self, t, radius):
        c = self.colors()
        tilt = 0.24 + 0.08 * math.sin(t * 0.35)

        projected = []
        for p in self.particles:
            x, y, z, scale = p.project(t, radius, tilt)

            # Subtle breathing / turbulence
            drift = 1.0 + 0.015 * math.sin(t * 2.0 + p.phase)
            x = CX + (x - CX) * drift
            y = CY + (y - CY) * drift

            # Front particles brighter and slightly larger
            brightness = max(0.08, (z + 1.0) / 2.0)
            pulse = 0.5 + 0.5 * math.sin(t * 2.4 + p.phase)
            size = max(1, int(p.size * scale * (0.75 + brightness * 0.7)))

            # State-driven turbulence
            if self.state in ("thinking", "speaking"):
                x += math.sin(t * 4 + p.phase) * 1.3 * brightness
                y += math.cos(t * 3 + p.phase) * 1.0 * brightness

            col = "#0a3540"
            if brightness > 0.62:
                col = "#16839a"
            if brightness > 0.78 and pulse > 0.58:
                col = c["cyan"]
            if self.state == "speaking" and brightness > 0.82 and pulse > 0.72:
                col = "#9af5ff"

            projected.append((z, x, y, size, col))

        # Back to front
        projected.sort(key=lambda q: q[0])
        for _, x, y, size, col in projected:
            self.canvas.create_oval(
                x - size, y - size, x + size, y + size,
                fill=col, outline=""
            )

        # Fine latitude arcs
        for lat_deg in (-55, -30, 0, 30, 55):
            lat = math.radians(lat_deg)
            rr = radius * math.cos(lat)
            yy = CY - radius * math.sin(lat)
            self.canvas.create_arc(
                CX - rr, yy - rr * 0.08,
                CX + rr, yy + rr * 0.08,
                start=180, extent=180,
                style=tk.ARC, outline="#0a4b59"
            )

    def draw_labels(self, t):
        c = self.colors()
        state_label = self.state.upper()

        self.canvas.create_text(
            62, 62, anchor="w",
            text="J A R V I S",
            fill=c["cyan"], font=("DejaVu Sans", 20, "bold")
        )
        self.canvas.create_text(
            63, 88, anchor="w",
            text="NEURAL INTERFACE // ONLINE",
            fill="#176075", font=("DejaVu Sans", 9)
        )

        self.canvas.create_text(
            W - 62, 62, anchor="e",
            text=f"STATE // {state_label}",
            fill=c["cyan"], font=("DejaVu Sans", 11, "bold")
        )
        self.canvas.create_text(
            W - 62, 84, anchor="e",
            text="CORE SYNCHRONIZED",
            fill="#176075", font=("DejaVu Sans", 9)
        )

        # Bottom command / response panel
        panel_y = H - 92
        self.canvas.create_line(62, panel_y, W - 62, panel_y, fill="#0b3541")

        cmd = self.command[-78:] if self.command else "Awaiting command..."
        rsp = self.response[-78:] if self.response else "Systems nominal."

        self.canvas.create_text(
            62, panel_y + 20, anchor="w",
            text="YOU  >  " + cmd,
            fill="#73d8e8", font=("DejaVu Sans Mono", 11)
        )
        self.canvas.create_text(
            62, panel_y + 47, anchor="w",
            text="AI   >  " + rsp,
            fill="#b6f6ff", font=("DejaVu Sans Mono", 11)
        )

        # Animated status tick
        tick = int(t * 3) % 4
        dots = "." * tick
        self.canvas.create_text(
            W - 62, panel_y + 34, anchor="e",
            text="SYNC" + dots,
            fill="#176075", font=("DejaVu Sans Mono", 9)
        )

    def animate(self):
        now = time.perf_counter()
        t = now - self.started

        self.draw_background(t)

        radius = min(W, H) * 0.285
        self.draw_rings(t, radius * 1.12)
        self.draw_wave(t, radius)
        self.draw_sphere(t, radius)
        self.draw_core(t, radius)
        self.draw_labels(t)

        # Fade wave strength after each state transition.
        self.wave_strength = max(0.0, self.wave_strength - 0.012)

        self.root.after(16, self.animate)


def main():
    root = tk.Tk()
    ui = JarvisCinematicUI(root)

    # Demo cycle so the animation can be evaluated immediately.
    def demo():
        sequence = [
            ("idle", 4.0),
            ("listening", 4.0),
            ("thinking", 4.0),
            ("speaking", 5.0),
        ]
        state, duration = sequence[demo.index % len(sequence)]
        ui.set_state(state)
        ui.set_command({
            "idle": "",
            "listening": "HEY JARVIS",
            "thinking": "Processing request...",
            "speaking": "Here is your response.",
        }[state])
        ui.set_response({
            "idle": "",
            "listening": "I'm listening.",
            "thinking": "Working...",
            "speaking": "Task completed.",
        }[state])
        demo.index += 1
        root.after(int(duration * 1000), demo)

    demo.index = 0
    demo()

    root.mainloop()


if __name__ == "__main__":
    main()
