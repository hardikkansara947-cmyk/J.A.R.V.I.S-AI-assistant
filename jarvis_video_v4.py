#!/usr/bin/env python3
"""
JARVIS VIDEO-DIRECTION CORE

This renderer deliberately does NOT make a normal particle sphere.
The particles form a living, flowing energy vortex:
  * broad luminous cloud
  * several curved streams moving around the center
  * particles constantly travel through the field
  * center is bright and active
  * outer edge is irregular
  * no radar rings
  * no wireframe
  * no static globe

Keys:
  1 idle       2 listening       3 thinking       4 speaking
  SPACE pulse  F11 fullscreen    ESC quit
"""

import math
import random
import time
import tkinter as tk


class Particle:
    __slots__ = ("x", "y", "z", "speed", "phase", "size", "seed", "lane")

    def __init__(self):
        self.reset()

    def reset(self):
        self.x = random.uniform(-1.0, 1.0)
        self.y = random.uniform(-1.0, 1.0)
        self.z = random.uniform(-1.0, 1.0)
        self.speed = random.uniform(0.65, 1.45)
        self.phase = random.random() * math.tau
        self.size = random.choice((1, 1, 1, 1, 2, 2, 3))
        self.seed = random.random() * 10000.0
        self.lane = random.randrange(0, 12)

        # Reject points too far outside the initial cloud.
        while self.x*self.x + self.y*self.y > 1.35:
            self.x = random.uniform(-1.0, 1.0)
            self.y = random.uniform(-1.0, 1.0)


class VideoStyleCore:
    def __init__(self, root):
        self.root = root
        self.root.title("JARVIS")
        self.root.configure(bg="#000307")
        self.root.minsize(1000, 650)

        try:
            root.state("zoomed")
        except Exception:
            root.geometry("1600x900")

        self.cv = tk.Canvas(
            root, bg="#000307", highlightthickness=0, bd=0
        )
        self.cv.pack(fill="both", expand=True)

        self.particles = [Particle() for _ in range(4200)]
        self.dust = [
            (random.random(), random.random(), random.random())
            for _ in range(160)
        ]

        self.t0 = time.perf_counter()
        self.state = "idle"
        self.audio = 0.0
        self.pulse = 0.0
        self.fullscreen = False

        root.bind("<Key-1>", lambda e: self.set_state("idle"))
        root.bind("<Key-2>", lambda e: self.set_state("listening"))
        root.bind("<Key-3>", lambda e: self.set_state("thinking"))
        root.bind("<Key-4>", lambda e: self.set_state("speaking"))
        root.bind("<space>", lambda e: self.trigger())
        root.bind("<F11>", lambda e: self.toggle_fullscreen())
        root.bind("<Escape>", lambda e: root.destroy())

        self.animate()

    def set_state(self, state):
        if state in ("idle", "listening", "thinking", "speaking"):
            self.state = state
            self.pulse = 1.0

    def set_audio_level(self, value):
        self.audio = max(0.0, min(1.0, float(value)))

    def trigger(self):
        self.pulse = 1.0

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def layout(self):
        w = max(1000, self.cv.winfo_width())
        h = max(650, self.cv.winfo_height())
        return w, h, w * .50, h * .49, min(w, h) * .30

    def draw_dust(self, w, h, t):
        for sx, sy, phase in self.dust:
            if math.sin(t * .25 + phase * 20.0) > .35:
                self.cv.create_oval(
                    sx*w, sy*h, sx*w+1, sy*h+1,
                    fill="#041b24", outline=""
                )

    def animate_particle(self, p, t, energy, R):
        # Normalized local coordinates.
        x, y, z = p.x, p.y, p.z

        # The field is centered on a vortex, not a globe.
        r = math.sqrt(x*x + y*y) + .0001
        ang = math.atan2(y, x)

        # Angular flow. Speed rises toward the center, producing
        # visible movement instead of a frozen particle arrangement.
        angular = (
            .0040
            + .0060 * energy
            + .0025 / (0.20 + r)
        )

        # Different lanes have different phase, so the cloud does
        # not rotate as one rigid object.
        angular *= 0.72 + 0.42 * math.sin(
            t * .55 + p.phase + p.lane
        )

        ang += angular * p.speed

        # Strong but smooth deformation field.
        wave1 = math.sin(ang * 3.0 - t * 1.05 + p.seed) * .055
        wave2 = math.sin(ang * 7.0 + t * .72 + p.phase) * .025
        wave3 = math.cos(r * 8.0 - t * 1.35 + p.seed) * .035

        # Radial breathing. This is deliberately irregular.
        breathing = (
            .010 * math.sin(t * 1.10 + p.phase)
            + .008 * math.sin(t * 2.35 + p.seed)
            + self.audio * .018
            + self.pulse * .035
        )

        target_r = r + wave1 + wave2 + wave3 + breathing

        # Elongated vertical deformation, giving the cloud the
        # slightly organic, holographic silhouette.
        vertical = (
            math.sin(ang * 2.0 + t * .8 + p.seed) * .10
            + math.sin(t * 1.4 + p.phase) * .035
        )

        nx = math.cos(ang) * target_r
        ny = math.sin(ang) * target_r + vertical * r

        # Z is a depth layer that also oscillates. This prevents
        # everything from looking like a flat 2D circle.
        nz = (
            z * .94
            + math.sin(ang * 4.0 + t * 1.1 + p.phase) * .08
            + math.cos(r * 6.0 - t * 1.3 + p.seed) * .035
        )

        # Keep the whole field bounded, then let particles escape
        # and respawn at the back edge.
        if abs(nx) > 1.18 or abs(ny) > 1.18 or abs(nz) > 1.15:
            p.reset()
            return None

        p.x = nx
        p.y = ny
        p.z = nz

        # Perspective.
        depth = 1.0 / (1.55 - nz * .35)

        sx = nx * R * depth
        sy = ny * R * depth * .84

        # Energy distribution: bright active center and migrating
        # bright regions around the flow, with a fuzzy edge.
        rr = math.sqrt(nx*nx + ny*ny)

        center = math.exp(-((rr / .48) ** 2))
        edge = math.exp(-(((rr - .78) / .22) ** 2))
        stream = .5 + .5 * math.sin(
            ang * 5.0 - t * (1.7 + energy) + p.phase
        )
        flicker = .5 + .5 * math.sin(
            t * (2.2 + p.speed) + p.phase
        )

        brightness = (
            .12
            + center * .22
            + edge * .30
            + stream * .20
            + flicker * .12
            + energy * .08
        )

        # Front-facing particles are brighter.
        brightness *= .55 + .45 * max(0.0, min(1.0, .5 + nz*.6))

        if brightness < .15:
            return None

        if brightness > .78:
            col = "#9af1ff"
        elif brightness > .63:
            col = "#59d5f0"
        elif brightness > .49:
            col = "#2da6c7"
        elif brightness > .34:
            col = "#146d8c"
        else:
            col = "#0a394d"

        size = p.size
        if brightness > .65 and size < 3:
            size += 1

        return nz, sx, sy, size, col

    def draw_energy(self, t, cx, cy, R, energy):
        # Curved luminous particle trails are drawn as very short
        # segments. They are not orbit/radar circles.
        for lane in range(34):
            phase = lane * math.tau / 34.0
            pts = []

            for j in range(8):
                u = j / 7.0
                a = (
                    phase
                    + t * (.20 + energy*.07)
                    + u * (1.8 + energy*.65)
                )

                rr = R * (
                    .08
                    + u * .73
                    + .035 * math.sin(
                        t * 1.5 + phase + u * 5.0
                    )
                )

                x = cx + math.cos(a) * rr
                y = cy + math.sin(a * 1.18 + phase) * rr * .70

                # Break trails into faint segments by using only
                # every other lane strongly.
                pts.extend((x, y))

            if lane % 3 == 0:
                self.cv.create_line(
                    *pts,
                    fill="#0a4358",
                    width=1,
                    smooth=True
                )

    def draw_core(self, t, cx, cy, R):
        energy = {
            "idle": .30,
            "listening": .62,
            "thinking": 1.0,
            "speaking": .78,
        }[self.state]

        # Breathing size changes the whole vortex.
        R *= (
            1.0
            + .035 * math.sin(t * 1.0)
            + .018 * math.sin(t * 2.6)
            + self.audio * .045
            + self.pulse * .07
        )

        # Subtle trails behind the particle cloud.
        self.draw_energy(t, cx, cy, R, energy)

        visible = []

        for p in self.particles:
            q = self.animate_particle(p, t, energy, 1.0)
            if q is None:
                continue

            depth, x, y, size, col = q
            visible.append((
                depth,
                cx + x * R / R,
                cy + y * R / R,
                size,
                col
            ))

        visible.sort(key=lambda q: q[0])

        for _, x, y, size, col in visible:
            self.cv.create_oval(
                x-size, y-size,
                x+size, y+size,
                fill=col, outline=""
            )

        # Tiny central energy kernel. No radar rings.
        pulse = (
            .5
            + .5 * math.sin(t * 3.0)
            + .18 * math.sin(t * 7.3)
            + self.audio
            + self.pulse
        )
        r = 3.0 + max(0.0, pulse) * 8.0

        for i in range(3, 0, -1):
            rr = r * i
            self.cv.create_oval(
                cx-rr, cy-rr*.75,
                cx+rr, cy+rr*.75,
                outline="#0a4d64" if i > 1 else "#0c7692",
                width=1
            )

        self.cv.create_oval(
            cx-3, cy-3, cx+3, cy+3,
            fill="#d7fbff", outline=""
        )

    def animate(self):
        t = time.perf_counter() - self.t0
        self.cv.delete("all")

        w, h, cx, cy, R = self.layout()

        self.draw_dust(w, h, t)
        self.draw_core(t, cx, cy, R)

        self.pulse *= .965
        self.audio *= .94

        self.root.after(16, self.animate)


def main():
    root = tk.Tk()
    ui = VideoStyleCore(root)

    # Preview states. The visual stays the same; only energy changes.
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
        ui.trigger()
        index[0] += 1
        root.after(seconds * 1000, demo)

    demo()
    root.mainloop()


if __name__ == "__main__":
    main()
