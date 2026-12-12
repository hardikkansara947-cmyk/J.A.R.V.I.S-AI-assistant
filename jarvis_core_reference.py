#!/usr/bin/env python3
"""
JARVIS CORE
Reference-matched particle hologram.

The visual target is the supplied video:
a large, centered, blue circular cloud made from thousands of
tiny particles. There are NO atom/orbit lines, no HUD rings,
and no tiny object sitting in the corner.

Controls:
  1 idle
  2 listening
  3 thinking
  4 speaking
  SPACE pulse
  F11 fullscreen
  ESC quit

Integration:
  ui.set_state("idle"|"listening"|"thinking"|"speaking")
  ui.set_audio_level(0.0..1.0)
"""

import math
import random
import time
import tkinter as tk


class Particle:
    __slots__ = (
        "u", "v", "theta", "radius", "speed",
        "phase", "size", "band", "seed"
    )

    def __init__(self):
        # u/v describe a point on a roughly spherical shell.
        self.u = random.random()
        self.v = random.random()
        self.theta = random.random() * math.tau
        self.radius = random.random()
        self.speed = random.uniform(.25, 1.15)
        self.phase = random.random() * math.tau
        self.size = random.choice((1, 1, 1, 1, 1, 2, 2, 3))
        self.band = random.randrange(0, 8)
        self.seed = random.random() * 1000.0


class JarvisCore:
    def __init__(self, root):
        self.root = root
        self.root.title("JARVIS")
        self.root.configure(bg="#000307")
        self.root.minsize(1000, 650)

        try:
            self.root.state("zoomed")
        except Exception:
            self.root.geometry("1600x900")

        self.canvas = tk.Canvas(
            root,
            bg="#000307",
            highlightthickness=0,
            bd=0
        )
        self.canvas.pack(fill="both", expand=True)

        self.state = "idle"
        self.audio = 0.0
        self.pulse = 0.0
        self.t0 = time.perf_counter()

        # Dense particle population. The reference is a CLOUD,
        # not a wireframe sphere.
        self.particles = [Particle() for _ in range(3600)]

        # Very faint background dust.
        self.dust = [
            (
                random.random(),
                random.random(),
                random.uniform(.15, .7)
            )
            for _ in range(220)
        ]

        root.bind("<Key-1>", lambda e: self.set_state("idle"))
        root.bind("<Key-2>", lambda e: self.set_state("listening"))
        root.bind("<Key-3>", lambda e: self.set_state("thinking"))
        root.bind("<Key-4>", lambda e: self.set_state("speaking"))
        root.bind("<space>", lambda e: self.trigger_pulse())
        root.bind("<F11>", lambda e: self.toggle_fullscreen())
        root.bind("<Escape>", lambda e: root.destroy())

        self.fullscreen = False
        self.animate()

    # ---------------- public API ----------------

    def set_state(self, state):
        if state not in ("idle", "listening", "thinking", "speaking"):
            state = "idle"
        self.state = state
        self.pulse = 1.0

    def set_audio_level(self, level):
        self.audio = max(0.0, min(1.0, float(level)))

    def trigger_pulse(self):
        self.pulse = 1.0

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    # ---------------- geometry ----------------

    def layout(self):
        w = max(1000, self.canvas.winfo_width())
        h = max(650, self.canvas.winfo_height())

        # Always CENTER the core in the real canvas.
        cx = w * .5
        cy = h * .48

        # Large enough to look like the reference on a laptop display.
        radius = min(w, h) * .285

        return w, h, cx, cy, radius

    # ---------------- background ----------------

    def draw_background(self, t, w, h):
        for sx, sy, p in self.dust:
            a = .12 + .20 * (
                .5 + .5 * math.sin(t * .25 + p * 13.0)
            )
            if a > .25:
                self.canvas.create_oval(
                    sx * w, sy * h,
                    sx * w + 1.2, sy * h + 1.2,
                    fill="#06202b",
                    outline=""
                )

    # ---------------- core ----------------

    def draw_core(self, t, cx, cy, R):
        state_energy = {
            "idle": .28,
            "listening": .58,
            "thinking": .92,
            "speaking": .72,
        }[self.state]

        # Slow breathing, plus voice-reactive expansion.
        breathe = (
            1.0
            + .045 * math.sin(t * 1.05)
            + .018 * math.sin(t * 2.4 + 1.0)
            + self.audio * .075
        )

        # A pulse briefly expands the outer cloud.
        pulse = self.pulse
        breathe *= 1.0 + pulse * .055

        # Subtle global rotation.
        rotation = t * (.075 + state_energy * .035)

        points = []

        for p in self.particles:
            # ---- spherical distribution ----
            # v is biased toward the outer shell, creating the
            # luminous circular boundary seen in the reference.
            shell = .58 + .42 * (p.radius ** .42)

            # A few particles live deeper inside the sphere.
            if p.band in (0, 1):
                shell *= .82 + .18 * p.radius

            theta = p.theta + rotation * p.speed

            # Latitude is intentionally uneven. This breaks the
            # perfect mathematical globe and gives the cloud life.
            latitude = (p.u - .5) * math.pi
            latitude += (
                math.sin(t * .55 + p.phase) * .045
                + math.sin(theta * 3.0 + p.seed) * .035
            )

            # Flow field: particles travel around curved paths.
            flow = (
                math.sin(theta * 2.0 + t * 1.05 + p.phase)
                * .055 * state_energy
            )
            flow += (
                math.cos(latitude * 4.0 - t * .8 + p.seed)
                * .032
            )

            rr = shell + flow

            x = math.cos(latitude) * math.cos(theta) * rr
            y = math.sin(latitude) * rr
            z = math.cos(latitude) * math.sin(theta) * rr

            # Dense turbulence in the plasma.
            turbulence = .022 + .030 * state_energy
            x += math.sin(y * 12.0 + t * 1.6 + p.phase) * turbulence
            y += math.cos(x * 11.0 - t * 1.3 + p.phase) * turbulence
            z += math.sin(z * 13.0 + t * 1.5 + p.seed) * turbulence

            # Tilt.
            tilt = .18 + .025 * math.sin(t * .23)
            yy = y * math.cos(tilt) - z * math.sin(tilt)
            zz = y * math.sin(tilt) + z * math.cos(tilt)

            # Perspective depth.
            depth = 1.0 / (1.70 - zz * .42)

            sx = cx + x * R * breathe * depth
            sy = cy - yy * R * breathe * depth

            # Visibility and brightness.
            front = max(0.0, min(1.0, (zz + .25) / 1.25))
            edge = max(0.0, 1.0 - abs(rr - .82) / .38)

            flicker = .5 + .5 * math.sin(
                t * (1.5 + p.speed) + p.phase
            )

            # Dense interior, bright rim, darker rear.
            brightness = (
                .12
                + front * .42
                + edge * .36
                + flicker * .12
                + state_energy * .08
            )

            if brightness < .17:
                continue

            if brightness > .80:
                col = "#8beaff"
            elif brightness > .66:
                col = "#4ec6e8"
            elif brightness > .50:
                col = "#2586a9"
            elif brightness > .34:
                col = "#14506d"
            else:
                col = "#0b2d42"

            size = p.size
            if brightness > .62 and p.size < 3:
                size += 1

            points.append((zz, sx, sy, size, col))

        # Back-to-front gives the cloud a 3D depth.
        points.sort(key=lambda item: item[0])

        for _, x, y, size, col in points:
            self.canvas.create_oval(
                x - size, y - size,
                x + size, y + size,
                fill=col,
                outline=""
            )

        # ---- soft blue atmospheric halo ----
        # Very faint rings, only to make the particle cloud read as
        # luminous. They are not HUD graphics.
        for i in range(7, 0, -1):
            rr = R * (0.84 + i * .035) * breathe
            col = "#031521" if i > 3 else "#052334"
            self.canvas.create_oval(
                cx - rr, cy - rr,
                cx + rr, cy + rr,
                outline=col,
                width=1
            )

        # Core glow.
        beat = (
            .5
            + .5 * math.sin(t * 2.8)
            + .18 * math.sin(t * 6.2)
            + self.audio * .7
        )
        core_r = 7 + max(0, beat) * 14

        for i in range(5, 0, -1):
            rr = core_r * i
            self.canvas.create_oval(
                cx - rr, cy - rr,
                cx + rr, cy + rr,
                outline="#063b50" if i > 2 else "#0b617d",
                width=1
            )

        self.canvas.create_oval(
            cx - 3, cy - 3,
            cx + 3, cy + 3,
            fill="#d7faff",
            outline=""
        )

    # ---------------- animation ----------------

    def animate(self):
        now = time.perf_counter()
        t = now - self.t0

        self.canvas.delete("all")

        w, h, cx, cy, R = self.layout()

        self.draw_background(t, w, h)
        self.draw_core(t, cx, cy, R)

        # No command panels, no grids, no atom lines.
        # The hologram is the interface.

        self.pulse *= .965
        self.audio *= .94

        self.root.after(16, self.animate)


def main():
    root = tk.Tk()
    ui = JarvisCore(root)

    # Preview cycle. Replace this with your actual JARVIS callbacks.
    sequence = [
        ("idle", 5),
        ("listening", 5),
        ("thinking", 5),
        ("speaking", 5),
    ]
    index = [0]

    def demo():
        state, seconds = sequence[index[0] % len(sequence)]
        ui.set_state(state)
        ui.trigger_pulse()
        index[0] += 1
        root.after(seconds * 1000, demo)

    demo()
    root.mainloop()


if __name__ == "__main__":
    main()
