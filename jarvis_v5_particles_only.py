#!/usr/bin/env python3
# JARVIS V5 - PARTICLE-FLOW CORE
#
# IMPORTANT:
# This version is intentionally PARTICLES ONLY.
# There are no orbit lines, radar rings, wireframes, or decorative curves.
# The visual is a large, soft, continuously moving cyan energy cloud.

import tkinter as tk
import math
import random
import time


class Particle:
    __slots__ = (
        "a", "r", "z", "speed", "phase", "seed",
        "size", "band", "life"
    )

    def __init__(self):
        self.reset()

    def reset(self, outer=False):
        self.a = random.random() * math.tau

        # Most particles live in the broad middle of the cloud.
        # A smaller population creates the fuzzy outer atmosphere.
        if outer:
            self.r = 0.55 + random.random() * 0.62
        else:
            self.r = random.random() ** 0.62 * 1.03

        self.z = random.uniform(-0.92, 0.92)
        self.speed = 0.45 + random.random() * 1.25
        self.phase = random.random() * math.tau
        self.seed = random.random() * 100000.0
        self.size = random.choice((1, 1, 1, 1, 1, 2, 2, 3))
        self.band = random.random()
        self.life = random.random()

        # Flatten the volume slightly so it reads as a holographic core.
        self.z *= 0.72


class Jarvis:
    def __init__(self, root):
        self.root = root
        root.title("JARVIS")
        root.configure(bg="#000205")
        root.minsize(1100, 700)

        try:
            root.state("zoomed")
        except Exception:
            root.geometry("1600x900")

        self.canvas = tk.Canvas(
            root,
            bg="#000205",
            bd=0,
            highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)

        # Dense enough to look like a volume, but still reasonable for Tk.
        self.particles = [Particle() for _ in range(5200)]

        self.t0 = time.perf_counter()
        self.state = "idle"
        self.pulse = 0.0
        self.audio = 0.0
        self.fullscreen = False

        root.bind("<Key-1>", lambda e: self.state_set("idle"))
        root.bind("<Key-2>", lambda e: self.state_set("listening"))
        root.bind("<Key-3>", lambda e: self.state_set("thinking"))
        root.bind("<Key-4>", lambda e: self.state_set("speaking"))
        root.bind("<space>", lambda e: self.pulse_now())
        root.bind("<F11>", lambda e: self.full())
        root.bind("<Escape>", lambda e: root.destroy())

        self.animate()

    def state_set(self, s):
        self.state = s
        self.pulse = 1.0

    def pulse_now(self):
        self.pulse = 1.0

    def full(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def dimensions(self):
        w = max(1100, self.canvas.winfo_width())
        h = max(700, self.canvas.winfo_height())

        # Large and dominant, rather than the tiny object in the old UI.
        radius = min(w, h) * 0.315
        return w, h, w * 0.50, h * 0.49, radius

    @staticmethod
    def field_noise(a, r, z, t, seed):
        # Several low-frequency fields make bright/dark structures drift.
        n1 = math.sin(a * 3.0 + t * 0.73 + seed)
        n2 = math.sin(a * 7.0 - t * 1.17 + r * 5.0 + seed * 1.7)
        n3 = math.cos(a * 11.0 + t * 0.41 - z * 8.0 + seed * .31)
        n4 = math.sin(r * 9.0 - t * 1.52 + seed * .13)
        return 0.42*n1 + 0.30*n2 + 0.18*n3 + 0.10*n4

    def update_particle(self, p, t, energy):
        # Angular flow is the main movement.
        n = self.field_noise(p.a, p.r, p.z, t, p.seed * .0001)

        angular_speed = (
            0.0045
            + 0.0028 * p.speed
            + 0.0020 * energy
            + 0.0012 * n
        )

        p.a += angular_speed

        # Radial breathing and turbulent drift.
        radial_wave = (
            math.sin(t * 1.08 + p.phase) * 0.018
            + math.sin(t * 2.13 + p.seed * .001) * 0.010
            + n * 0.012
            + self.audio * 0.020
            + self.pulse * 0.055
        )

        # Particles closer to the center move more strongly.
        center_pull = (0.54 - p.r) * 0.0008

        p.r += radial_wave + center_pull
        p.z += (
            math.sin(p.a * 4.0 + t * 1.05 + p.phase) * 0.0028
            + math.cos(p.a * 9.0 - t * .65 + p.seed) * 0.0012
        )

        p.life += 0.0025 + p.speed * 0.0008

        # Soft containment, followed by a respawn that creates continuous
        # circulation through the outer cloud.
        if p.r > 1.22:
            p.r = 0.35 + random.random() * 0.40
            p.a = random.random() * math.tau
            p.z = random.uniform(-0.55, 0.55)

        if p.r < 0.08:
            p.r = 0.10 + random.random() * 0.18

        if abs(p.z) > 1.0:
            p.z *= 0.82

    def project(self, p, t, cx, cy, R):
        # Slow 3D turn.
        yaw = t * 0.045
        ca, sa = math.cos(yaw), math.sin(yaw)

        x = math.cos(p.a) * p.r
        y = math.sin(p.a) * p.r
        z = p.z

        rx = x * ca - z * sa
        rz = x * sa + z * ca

        # Slight camera tilt.
        tilt = 0.12
        ct, st = math.cos(tilt), math.sin(tilt)
        ry = y * ct - rz * st
        rz = y * st + rz * ct

        perspective = 1.0 / (1.48 - rz * 0.27)

        # Organic vertical wobble prevents a perfect circle.
        wobble = (
            1.0
            + 0.055 * math.sin(p.a * 3.0 + t * .9 + p.phase)
            + 0.025 * math.sin(p.a * 8.0 - t * 1.4)
        )

        sx = cx + rx * R * perspective * wobble
        sy = cy + ry * R * perspective * 0.84 * wobble

        return sx, sy, rz

    def particle_color(self, brightness):
        if brightness > 0.88:
            return "#b9f8ff"
        if brightness > 0.72:
            return "#76e6f7"
        if brightness > 0.57:
            return "#42c9e4"
        if brightness > 0.41:
            return "#2298b7"
        if brightness > 0.28:
            return "#11627c"
        return "#07374a"

    def render(self, t):
        self.canvas.delete("all")

        w, h, cx, cy, R = self.dimensions()

        energy = {
            "idle": 0.28,
            "listening": 0.58,
            "thinking": 0.95,
            "speaking": 0.74,
        }[self.state]

        breathe = (
            1.0
            + 0.025 * math.sin(t * 1.1)
            + 0.015 * math.sin(t * 2.4)
            + self.audio * 0.045
            + self.pulse * 0.055
        )

        R *= breathe

        # Sort by depth so front particles naturally sit over rear particles.
        draw_list = []

        for p in self.particles:
            self.update_particle(p, t, energy)

            sx, sy, rz = self.project(p, t, cx, cy, R)

            # Radial location.
            rr = p.r

            # Brightness is volumetric and dynamic, not a clean shell.
            center = math.exp(-((rr / 0.44) ** 2))
            middle = math.exp(-(((rr - 0.58) / 0.30) ** 2))
            outer = math.exp(-(((rr - 0.91) / 0.25) ** 2))

            moving_band = 0.5 + 0.5 * math.sin(
                p.a * 5.0 - t * 1.65 + p.phase
            )

            flicker = 0.5 + 0.5 * math.sin(
                t * (1.8 + p.speed) + p.seed
            )

            brightness = (
                0.10
                + center * 0.28
                + middle * 0.32
                + outer * 0.25
                + moving_band * 0.16
                + flicker * 0.07
            )

            brightness *= 0.60 + 0.40 * max(
                0.0, min(1.0, 0.5 + rz * 0.7)
            )

            brightness += energy * 0.05

            if brightness < 0.18:
                continue

            # A small fraction become the brilliant foreground particles.
            size = p.size
            if brightness > 0.67 and random.random() < 0.20:
                size += 1

            col = self.particle_color(brightness)
            draw_list.append((rz, sx, sy, size, col))

        draw_list.sort(key=lambda q: q[0])

        # ONLY PARTICLES. No connecting geometry.
        for _, x, y, size, col in draw_list:
            self.canvas.create_oval(
                x - size,
                y - size,
                x + size,
                y + size,
                fill=col,
                outline=""
            )

        # A soft luminous nucleus made from overlapping particles,
        # not rings.
        beat = (
            0.5
            + 0.5 * math.sin(t * 3.0)
            + 0.12 * math.sin(t * 7.1)
            + self.audio
            + self.pulse
        )

        core = 5.0 + max(0.0, beat) * 8.0

        self.canvas.create_oval(
            cx - core * 1.8,
            cy - core * 1.8,
            cx + core * 1.8,
            cy + core * 1.8,
            fill="#063d50",
            outline=""
        )
        self.canvas.create_oval(
            cx - core,
            cy - core,
            cx + core,
            cy + core,
            fill="#1185a2",
            outline=""
        )
        self.canvas.create_oval(
            cx - 2.5,
            cy - 2.5,
            cx + 2.5,
            cy + 2.5,
            fill="#e4fdff",
            outline=""
        )

    def animate(self):
        t = time.perf_counter() - self.t0
        self.render(t)

        self.pulse *= 0.965
        self.audio *= 0.94

        self.root.after(16, self.animate)


def main():
    root = tk.Tk()
    app = Jarvis(root)

    # Visual demo only. These states alter energy, not the UI structure.
    sequence = [
        ("idle", 5),
        ("listening", 5),
        ("thinking", 5),
        ("speaking", 5),
    ]
    index = [0]

    def demo():
        state, seconds = sequence[index[0] % len(sequence)]
        app.state_set(state)
        app.pulse_now()
        index[0] += 1
        root.after(seconds * 1000, demo)

    demo()
    root.mainloop()


if __name__ == "__main__":
    main()
