#!/usr/bin/env python3
# JARVIS VIDEO-STYLE CORE
# A flowing, deforming particle energy cloud.
#
# Controls:
#   1 = idle
#   2 = listening
#   3 = thinking
#   4 = speaking
#   SPACE = energy pulse
#   F11 = fullscreen
#   ESC = quit
#
# The important difference from the previous versions:
# particles MOVE THROUGH THE VOLUME continuously. They are not
# placed on a static sphere and they are not connected by orbit lines.

import math
import random
import time
import tkinter as tk


class P:
    __slots__ = ("x","y","z","vx","vy","vz","seed","size","life","phase")
    def __init__(self, R):
        # Start throughout a spherical volume, with more particles
        # near the luminous outer region.
        a = random.random() * math.tau
        b = math.acos(random.uniform(-1, 1))
        r = R * (0.20 + 0.80 * (random.random() ** 0.42))

        sb = math.sin(b)
        self.x = math.cos(a) * sb * r
        self.y = math.cos(b) * r
        self.z = math.sin(a) * sb * r

        self.vx = random.uniform(-.002, .002)
        self.vy = random.uniform(-.002, .002)
        self.vz = random.uniform(-.002, .002)

        self.seed = random.random() * 10000
        self.size = random.choice((1,1,1,1,2,2,3))
        self.life = random.random()
        self.phase = random.random() * math.tau


class JarvisVideoCore:
    def __init__(self, root):
        self.root = root
        self.root.title("JARVIS")
        self.root.configure(bg="#000307")
        self.root.minsize(1000, 650)

        try:
            root.state("zoomed")
        except Exception:
            root.geometry("1600x900")

        self.c = tk.Canvas(
            root, bg="#000307", bd=0, highlightthickness=0
        )
        self.c.pack(fill="both", expand=True)

        self.t0 = time.perf_counter()
        self.state = "idle"
        self.audio = 0.0
        self.pulse = 0.0
        self.fullscreen = False

        # A large population gives a soft holographic volume.
        self.R0 = 330.0
        self.ps = [P(self.R0) for _ in range(2800)]

        self.dust = [
            (random.random(), random.random(), random.random())
            for _ in range(180)
        ]

        root.bind("<Key-1>", lambda e: self.set_state("idle"))
        root.bind("<Key-2>", lambda e: self.set_state("listening"))
        root.bind("<Key-3>", lambda e: self.set_state("thinking"))
        root.bind("<Key-4>", lambda e: self.set_state("speaking"))
        root.bind("<space>", lambda e: self.trigger())
        root.bind("<F11>", lambda e: self.toggle_fullscreen())
        root.bind("<Escape>", lambda e: root.destroy())

        self.animate()

    def set_state(self, state):
        self.state = state if state in (
            "idle", "listening", "thinking", "speaking"
        ) else "idle"
        self.pulse = 1.0

    def set_audio_level(self, value):
        self.audio = max(0.0, min(1.0, float(value)))

    def trigger(self):
        self.pulse = 1.0

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def layout(self):
        w = max(1000, self.c.winfo_width())
        h = max(650, self.c.winfo_height())
        return w, h, w * .5, h * .48, min(w, h) * .31

    def reset_particle(self, p, R):
        a = random.random() * math.tau
        b = math.acos(random.uniform(-1, 1))
        r = R * (0.18 + 0.84 * random.random() ** 0.45)
        s = math.sin(b)
        p.x = math.cos(a) * s * r
        p.y = math.cos(b) * r
        p.z = math.sin(a) * s * r
        p.vx = p.vy = p.vz = 0.0
        p.life = 0.0

    def draw(self, t):
        w, h, cx, cy, R = self.layout()

        # ---------------- background ----------------
        for sx, sy, q in self.dust:
            if q < .45:
                continue
            self.c.create_oval(
                sx*w, sy*h, sx*w+1.0, sy*h+1.0,
                fill="#041821", outline=""
            )

        state_energy = {
            "idle": .32,
            "listening": .62,
            "thinking": 1.0,
            "speaking": .78,
        }[self.state]

        # The cloud continuously breathes.
        breath = (
            1.0
            + .055 * math.sin(t * 1.12)
            + .024 * math.sin(t * 2.37 + 1.3)
            + self.audio * .08
            + self.pulse * .10
        )

        # Particle positions are stored in a local 3D volume.
        # They are advected every frame through a vortex/noise field.
        visible = []

        for p in self.ps:
            # Normalized coordinates.
            x = p.x / R
            y = p.y / R
            z = p.z / R

            rr = math.sqrt(x*x + y*y + z*z)

            # Tangential vortex around the vertical axis.
            swirl = (
                .0038
                + .0045 * state_energy
                + .0020 * math.sin(t * .7 + p.phase)
            )

            p.vx += (-y * swirl)
            p.vy += (
                math.sin(z * 5.0 + t * 1.15 + p.seed) * .0009
                + (0.5 - rr) * .00035
            )
            p.vz += (x * swirl)

            # Several independent turbulence scales.
            p.vx += math.sin(y*8.2 + z*5.1 + t*1.7 + p.seed) * .00075
            p.vy += math.cos(z*9.0 + x*4.7 - t*1.4 + p.seed) * .00065
            p.vz += math.sin(x*7.4 - y*6.0 + t*1.55 + p.seed) * .00075

            # Radial breathing field.
            radial = (
                .0009 * math.sin(t*1.25 + p.phase)
                + .00055 * self.audio
                + .0012 * self.pulse
            )
            p.vx += x * radial
            p.vy += y * radial
            p.vz += z * radial

            # Damping prevents the cloud from exploding.
            p.vx *= .985
            p.vy *= .985
            p.vz *= .985

            p.x += p.vx * R
            p.y += p.vy * R
            p.z += p.vz * R

            # Soft spherical containment.
            rr = math.sqrt(
                p.x*p.x + p.y*p.y + p.z*p.z
            ) / R

            if rr > 1.08:
                # Pull particles back smoothly rather than snapping
                # them onto a shell.
                pull = (rr - 1.0) * .055
                p.x -= p.x * pull
                p.y -= p.y * pull
                p.z -= p.z * pull

            # Occasional flowing births at the outside keep the edge
            # changing, like the reference animation.
            if rr > 1.16 or p.life > 1.0:
                self.reset_particle(p, R)

            p.life += .006 + state_energy * .003

            # ---------------- projection ----------------
            # Slow 3D rotation.
            ang = t * .105
            ca, sa = math.cos(ang), math.sin(ang)
            rx = p.x * ca - p.z * sa
            rz = p.x * sa + p.z * ca

            # Gentle vertical tilt.
            tilt = .17
            ct, st = math.cos(tilt), math.sin(tilt)
            ry = p.y * ct - rz * st
            rz = p.y * st + rz * ct

            depth = 1.0 / (1.70 - rz / R * .42)

            sx = cx + rx * depth * breath
            sy = cy - ry * depth * breath

            front = max(0.0, min(1.0, .5 + rz / (2.0*R)))

            # Edge particles are not a clean ring. Their brightness
            # fluctuates and migrates.
            edge = math.exp(-((rr - .82) / .23) ** 2)
            cloud = (
                .22
                + front * .30
                + edge * .34
                + .16 * (
                    .5 + .5 * math.sin(
                        t*2.0 + p.phase + p.seed
                    )
                )
            )

            # Dark rear particles remain barely visible.
            cloud *= (.30 + .70 * front)

            if cloud < .14:
                continue

            if cloud > .78:
                col = "#8feeff"
            elif cloud > .64:
                col = "#5bd1ef"
            elif cloud > .50:
                col = "#32a9cb"
            elif cloud > .35:
                col = "#16718f"
            else:
                col = "#0a3b50"

            size = p.size
            if cloud > .62:
                size += 1

            visible.append((rz, sx, sy, size, col))

        # Correct depth ordering.
        visible.sort(key=lambda q: q[0])

        for _, x, y, s, col in visible:
            self.c.create_oval(
                x-s, y-s, x+s, y+s,
                fill=col, outline=""
            )

        # ---------------- energy center ----------------
        # No radar rings. Only a tiny living luminous nucleus.
        beat = (
            .5
            + .5 * math.sin(t*3.2)
            + .17 * math.sin(t*7.0)
            + self.audio*.8
            + self.pulse*.7
        )
        cr = 4.0 + max(0.0, beat) * 10.0

        for i in range(4, 0, -1):
            rr = cr * i
            self.c.create_oval(
                cx-rr, cy-rr*.82,
                cx+rr, cy+rr*.82,
                outline="#06425a" if i > 2 else "#0a6580",
                width=1
            )

        self.c.create_oval(
            cx-3, cy-3, cx+3, cy+3,
            fill="#d9fbff", outline=""
        )

    def animate(self):
        t = time.perf_counter() - self.t0
        self.c.delete("all")
        self.draw(t)

        self.pulse *= .962
        self.audio *= .94

        self.root.after(16, self.animate)


def main():
    root = tk.Tk()
    ui = JarvisVideoCore(root)

    # Preview the same type of state transitions the real assistant
    # will use. The visual itself never changes into a different UI.
    states = [
        ("idle", 4),
        ("listening", 4),
        ("thinking", 4),
        ("speaking", 4),
    ]
    i = [0]

    def demo():
        s, seconds = states[i[0] % len(states)]
        ui.set_state(s)
        ui.trigger()
        i[0] += 1
        root.after(seconds * 1000, demo)

    demo()
    root.mainloop()


if __name__ == "__main__":
    main()
