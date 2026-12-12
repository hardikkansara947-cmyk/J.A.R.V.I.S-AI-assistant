#!/usr/bin/env python3
"""
JARVIS holographic core
A closer recreation of the supplied reference:
- almost black background
- no HUD rings/grid
- dense blue particle shell
- bright, turbulent central neural/energy cloud
- particles continuously flow and rotate
- sphere expands/contracts and can collapse/fade
- state changes alter the motion

Keys:
  1 = IDLE
  2 = LISTENING
  3 = THINKING
  4 = SPEAKING
  SPACE = trigger a pulse/collapse
  ESC = quit

Public API:
  ui.set_state("idle"|"listening"|"thinking"|"speaking")
  ui.set_command("...")
  ui.set_response("...")
"""

import math
import random
import time
import tkinter as tk


WIDTH, HEIGHT = 1100, 720
CX, CY = WIDTH / 2, HEIGHT / 2 - 10


class Particle:
    __slots__ = ("a", "b", "r", "speed", "phase", "size", "kind", "seed")

    def __init__(self, kind="shell"):
        self.kind = kind
        self.a = random.uniform(0, math.tau)
        self.b = random.uniform(-1, 1)
        self.r = random.random()
        self.speed = random.uniform(.15, .75)
        self.phase = random.random() * math.tau
        self.size = random.choice((1, 1, 1, 1, 2, 2, 3))
        self.seed = random.random() * 1000

        if kind == "core":
            self.r = random.random() ** 1.7
            self.size = random.choice((1, 1, 2, 2, 3))

    def position(self, t, scale, state_energy, pulse):
        # Spherical coordinates
        theta = self.a + t * (0.10 + self.speed * .045)
        phi = math.asin(max(-.999, min(.999, self.b)))

        # Organic breathing and turbulence.
        noise = (
            math.sin(t * 1.7 + self.phase) * .018 +
            math.sin(t * 3.9 + self.seed) * .010
        )

        if self.kind == "shell":
            rr = .82 + .18 * self.r
            rr += noise
            rr += .025 * math.sin(theta * 5 + t * .8 + self.phase)

            x = math.cos(phi) * math.cos(theta) * rr
            y = math.sin(phi) * rr
            z = math.cos(phi) * math.sin(theta) * rr

        else:
            # Dense inner plasma. The central cloud flows through itself
            # rather than behaving like a solid sphere.
            rr = self.r
            twist = theta + 1.7 * rr + math.sin(t * .8 + self.phase) * .12

            x = math.cos(phi) * math.cos(twist) * rr
            y = math.sin(phi) * rr
            z = math.cos(phi) * math.sin(twist) * rr

            # Vertical filaments and irregular energy currents.
            x += .10 * math.sin(y * 15 + t * 1.8 + self.phase) * (1 - rr)
            z += .10 * math.cos(x * 14 - t * 1.4 + self.phase) * (1 - rr)

        # State-dependent expansion.
        expansion = (
            1.0
            + .06 * math.sin(t * 1.25)
            + .04 * math.sin(t * 2.7 + self.phase)
            + pulse * .13
        )
        expansion += state_energy * .05

        # A short "collapse" effect pulls everything toward the center.
        x *= scale * expansion
        y *= scale * expansion
        z *= scale * expansion

        # Camera tilt.
        tilt = .23 + .04 * math.sin(t * .25)
        yy = y * math.cos(tilt) - z * math.sin(tilt)
        zz = y * math.sin(tilt) + z * math.cos(tilt)

        # Perspective.
        depth = 1.0 / (1.8 - zz * .62)
        sx = CX + x * depth
        sy = CY - yy * depth

        return sx, sy, zz, depth


class JarvisHologram:
    def __init__(self, root):
        self.root = root
        self.root.title("JARVIS")
        self.root.configure(bg="#000307")
        self.root.geometry(f"{WIDTH}x{HEIGHT}")
        self.root.minsize(850, 560)

        self.canvas = tk.Canvas(
            root,
            bg="#000307",
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self.state = "idle"
        self.command = ""
        self.response = ""

        self.t0 = time.perf_counter()
        self.transition = self.t0
        self.pulse = 0.0
        self.collapse = 0.0
        self.audio = 0.0

        self.shell = [Particle("shell") for _ in range(1450)]
        self.core = [Particle("core") for _ in range(900)]

        self.stars = [
            (
                random.uniform(0, WIDTH),
                random.uniform(0, HEIGHT),
                random.uniform(.15, .7),
            )
            for _ in range(100)
        ]

        root.bind("<Key-1>", lambda e: self.set_state("idle"))
        root.bind("<Key-2>", lambda e: self.set_state("listening"))
        root.bind("<Key-3>", lambda e: self.set_state("thinking"))
        root.bind("<Key-4>", lambda e: self.set_state("speaking"))
        root.bind("<space>", lambda e: self.trigger_pulse())
        root.bind("<Escape>", lambda e: root.destroy())

        self.animate()

    # ---- Integration API -------------------------------------------------

    def set_state(self, state):
        if state not in ("idle", "listening", "thinking", "speaking"):
            state = "idle"
        self.state = state
        self.transition = time.perf_counter()
        self.pulse = 1.0

    def set_command(self, text):
        self.command = str(text)

    def set_response(self, text):
        self.response = str(text)

    def set_audio_level(self, level):
        self.audio = max(0.0, min(1.0, float(level)))

    def trigger_pulse(self):
        self.pulse = 1.0
        self.collapse = 1.0

    # ---- Rendering -------------------------------------------------------

    def draw_stars(self, t):
        for x, y, phase in self.stars:
            a = .18 + .32 * (0.5 + .5 * math.sin(t * .35 + phase * 10))
            r = 1 if a < .38 else 2
            self.canvas.create_oval(
                x-r, y-r, x+r, y+r,
                fill="#06141a",
                outline=""
            )

    def draw_particles(self, t):
        energy = {
            "idle": .15,
            "listening": .45,
            "thinking": .75,
            "speaking": .60,
        }[self.state]

        # Camera scale changes are deliberately stronger than a normal
        # screensaver. This is what creates the "breathing hologram" feel.
        base = min(WIDTH, HEIGHT) * .335
        beat = (
            .94
            + .035 * math.sin(t * 1.2)
            + .025 * math.sin(t * 2.35)
            + self.audio * .07
        )

        # Temporary contraction followed by a release.
        if self.collapse > 0:
            collapse_scale = 1.0 - .45 * self.collapse
        else:
            collapse_scale = 1.0

        scale = base * beat * collapse_scale

        points = []

        for p in self.shell:
            x, y, z, depth = p.position(
                t, scale, energy, self.pulse
            )
            visible = z > -.55
            if not visible:
                continue

            # Shell is dim at the rear and brighter at the front.
            front = (z + .55) / 1.55
            flicker = .55 + .45 * math.sin(t * 3.0 + p.phase)

            if front > .78 and flicker > .62:
                brightness = 1
            elif front > .50:
                brightness = 2
            else:
                brightness = 3

            points.append(
                (z, x, y, max(1, brightness * p.size / 2), "shell", front)
            )

        for p in self.core:
            x, y, z, depth = p.position(
                t * 1.18, scale * .92, energy, self.pulse * 1.35
            )

            # Core should stay concentrated in the middle.
            if abs(x - CX) > scale * .95 or abs(y - CY) > scale * .95:
                continue

            front = max(0, (z + .5) / 1.5)
            points.append(
                (z, x, y, max(1, p.size * (1.0 + energy)), "core", front)
            )

        points.sort(key=lambda q: q[0])

        for z, x, y, size, kind, front in points:
            if kind == "core":
                # Blue-white central plasma.
                if front > .72:
                    col = "#7bdfff"
                elif front > .42:
                    col = "#2386ad"
                else:
                    col = "#0c3e59"
            else:
                if front > .82:
                    col = "#55cfff"
                elif front > .57:
                    col = "#1c6685"
                elif front > .30:
                    col = "#0c354a"
                else:
                    col = "#061b2a"

            self.canvas.create_oval(
                x-size, y-size, x+size, y+size,
                fill=col,
                outline=""
            )

    def draw_energy_filaments(self, t):
        # Curving blue streams inside the particle cloud.
        energy = {
            "idle": .55,
            "listening": .85,
            "thinking": 1.20,
            "speaking": 1.0,
        }[self.state]

        r = min(WIDTH, HEIGHT) * .23
        lines = 30

        for i in range(lines):
            phase = i * .73
            pts = []

            for j in range(15):
                u = j / 14
                a = (
                    phase
                    + u * 4.5
                    + t * (.45 + energy * .10)
                )
                rr = r * (
                    .18
                    + .70 * u
                    + .10 * math.sin(t * 1.6 + phase)
                )

                x = CX + math.cos(a) * rr
                y = CY + math.sin(a * 1.35 + phase) * rr * .62

                # Make the filaments brightest near the center.
                bend = math.sin(u * math.pi)
                x += math.sin(t * 2.0 + phase + u * 5) * 12 * bend
                y += math.cos(t * 1.6 + phase + u * 4) * 9 * bend

                pts.extend((x, y))

            if len(pts) >= 4:
                self.canvas.create_line(
                    *pts,
                    fill="#0b4865",
                    width=1,
                    smooth=True
                )

    def draw_core_flash(self, t):
        # Small bright nucleus, not a fixed glowing circle.
        p = (
            .5
            + .5 * math.sin(t * 3.4)
            + .25 * math.sin(t * 7.7)
        )
        r = 8 + 12 * max(0, p) + 12 * self.audio

        for k in range(4, 0, -1):
            rr = r * k
            col = "#062537" if k > 2 else "#0b5c7b"
            self.canvas.create_oval(
                CX-rr, CY-rr*.72,
                CX+rr, CY+rr*.72,
                outline=col,
                width=1
            )

        self.canvas.create_oval(
            CX-3, CY-3, CX+3, CY+3,
            fill="#b8f4ff",
            outline=""
        )

    def draw_minimal_text(self):
        # The reference is visually dominated by the core. Keep text tiny.
        if self.state == "idle" and not self.command and not self.response:
            return

        label = {
            "idle": "STANDBY",
            "listening": "LISTENING",
            "thinking": "PROCESSING",
            "speaking": "SPEAKING",
        }[self.state]

        self.canvas.create_text(
            28, HEIGHT - 28,
            anchor="w",
            text=f"JARVIS  //  {label}",
            fill="#17465b",
            font=("DejaVu Sans Mono", 9)
        )

        if self.command:
            self.canvas.create_text(
                WIDTH - 28, HEIGHT - 48,
                anchor="e",
                text=self.command[-65:],
                fill="#285f73",
                font=("DejaVu Sans Mono", 9)
            )

        if self.response:
            self.canvas.create_text(
                WIDTH - 28, HEIGHT - 28,
                anchor="e",
                text=self.response[-65:],
                fill="#4c9bb0",
                font=("DejaVu Sans Mono", 9)
            )

    def animate(self):
        now = time.perf_counter()
        t = now - self.t0

        self.canvas.delete("all")
        self.draw_stars(t)

        # Energy filaments behind particles.
        self.draw_energy_filaments(t)
        self.draw_particles(t)
        self.draw_core_flash(t)
        self.draw_minimal_text()

        # Decay effects.
        self.pulse *= .965
        self.collapse *= .955
        self.audio *= .94

        self.root.after(16, self.animate)


def main():
    root = tk.Tk()
    ui = JarvisHologram(root)

    # Preview loop. Remove this block when connecting to the real assistant.
    sequence = [
        ("idle", 5.0, "", ""),
        ("listening", 5.0, "HEY JARVIS", "I'm listening."),
        ("thinking", 5.0, "What is on my screen?", "Analyzing..."),
        ("speaking", 5.0, "", "Here is what I found."),
    ]
    index = [0]

    def demo():
        state, seconds, command, response = sequence[index[0] % len(sequence)]
        ui.set_state(state)
        ui.set_command(command)
        ui.set_response(response)
        if state in ("listening", "thinking", "speaking"):
            ui.trigger_pulse()
        index[0] += 1
        root.after(int(seconds * 1000), demo)

    demo()
    root.mainloop()


if __name__ == "__main__":
    main()
