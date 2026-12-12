#!/usr/bin/env python3
"""
JARVIS V7
A dark cyan "living sphere" inspired by the supplied reference video.

Design:
- large central 3-D spherical field
- particles distributed over a sphere, not a flat disk
- particles drift along the sphere surface with turbulent local flow
- bright patches travel across the globe
- short particle trails create the wispy motion seen in the reference
- soft blue bloom around the sphere
- no orbit/radar/wireframe geometry
"""

import math
import random
import time
import tkinter as tk
from PIL import Image, ImageDraw, ImageFilter, ImageTk

random.seed(23)


class P:
    __slots__ = ("u", "v", "r", "du", "dv", "phase", "size", "energy", "depth")

    def __init__(self):
        # u = longitude, v = latitude parameter
        self.u = random.random() * math.tau
        self.v = random.uniform(-math.pi / 2, math.pi / 2)
        self.r = 0.88 + random.random() * 0.18
        self.du = random.uniform(0.35, 0.85)
        self.dv = random.uniform(-0.08, 0.08)
        self.phase = random.random() * math.tau
        self.size = random.choice([1, 1, 1, 1, 2, 2, 2, 3])
        self.energy = random.random()
        self.depth = 0.0


class JarvisSphere:
    def __init__(self, root):
        self.root = root
        root.title("JARVIS")
        root.configure(bg="#000207")

        try:
            root.state("zoomed")
        except Exception:
            root.geometry("1600x900")

        self.canvas = tk.Canvas(
            root, bg="#000207", highlightthickness=0, bd=0
        )
        self.canvas.pack(fill="both", expand=True)

        # Dense field, but deliberately not a uniform cloud.
        self.ps = [P() for _ in range(3600)]

        self.t0 = time.perf_counter()
        self.pulse = 0.0
        self.mode = "idle"

        root.bind("<Escape>", lambda e: root.destroy())
        root.bind("<space>", lambda e: self.pulse_now())
        root.bind("<F11>", lambda e: self.fullscreen())
        root.bind("<Key-1>", lambda e: self.set_mode("idle"))
        root.bind("<Key-2>", lambda e: self.set_mode("listen"))
        root.bind("<Key-3>", lambda e: self.set_mode("think"))
        root.bind("<Key-4>", lambda e: self.set_mode("speak"))

        self.full = False
        self.animate()

    def fullscreen(self):
        self.full = not self.full
        self.root.attributes("-fullscreen", self.full)

    def set_mode(self, mode):
        self.mode = mode
        self.pulse = 1.0

    def pulse_now(self):
        self.pulse = 1.0

    def sphere(self):
        w = max(1100, self.canvas.winfo_width())
        h = max(700, self.canvas.winfo_height())

        # The reference globe is large and dominant.
        R = min(w, h) * 0.285

        # Keep it centered, with a subtle vertical lift.
        return w, h, w * 0.50, h * 0.47, R

    @staticmethod
    def noise(a, b, t, phase):
        return (
            0.40 * math.sin(3.0 * a - 0.75 * t + phase)
            + 0.28 * math.sin(7.0 * a + 2.0 * b + 1.10 * t)
            + 0.20 * math.cos(11.0 * a - 4.0 * b - 0.65 * t)
            + 0.12 * math.sin(17.0 * a + 5.0 * b + 1.7 * t)
        )

    def update(self, p, t):
        mode_energy = {
            "idle": 0.35,
            "listen": 0.70,
            "think": 1.00,
            "speak": 0.82,
        }[self.mode]

        n = self.noise(p.u, p.v, t, p.phase)

        # A travelling vector field. The important visual is that
        # particles actually slide around the spherical surface.
        p.u += (0.0038 + 0.0022 * p.du) * (1.0 + 0.35 * n)
        p.v += (
            0.0018 * math.sin(p.u * 4.0 - t * 1.2 + p.phase)
            + 0.0010 * math.sin(p.u * 9.0 + t * .6)
        )

        # Keep latitude away from a hard edge.
        if p.v > math.pi / 2:
            p.v = math.pi / 2 - (p.v - math.pi / 2)
        if p.v < -math.pi / 2:
            p.v = -math.pi / 2 - (p.v + math.pi / 2)

        # Shell breathing is tiny, so it remains a globe rather than a ball.
        p.r = (
            0.91
            + 0.055 * math.sin(t * .72 + p.phase)
            + 0.028 * n
            + 0.020 * mode_energy * math.sin(t * 1.7 + p.phase)
        )

        # Travelling luminous bands. These create the bright patches visible
        # in the reference instead of making every point equally bright.
        band1 = math.exp(
            -((math.sin(p.u * 2.0 - t * .72 + p.phase) + .12) / .22) ** 2
        )
        band2 = math.exp(
            -((math.sin(p.u * 3.0 + p.v * 2.5 + t * .48) - .35) / .26) ** 2
        )
        patch = max(0.0, band1 * .95 + band2 * .70)

        latitude = 0.45 + 0.55 * math.cos(p.v)
        p.energy = (
            0.16
            + 0.22 * latitude
            + 0.33 * patch
            + 0.16 * (0.5 + 0.5 * n)
            + 0.10 * mode_energy
        )

        p.depth = (
            math.cos(p.v) * math.cos(p.u - t * .055)
        )

    def render(self, t):
        w, h, cx, cy, R = self.sphere()

        # High resolution working image gives a much nicer bloom.
        scale = 1
        img = Image.new("RGB", (w, h), (0, 2, 7))
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)

        # Very subtle atmospheric halo, not a geometric ring.
        for k in range(9, 0, -1):
            rr = R * (1.04 + k * 0.018)
            alpha = int(2 + (10 - k) * 1.2)
            gd.ellipse(
                (cx - rr, cy - rr, cx + rr, cy + rr),
                fill=(0, 105, 150, alpha),
            )

        # Update and project.
        visible = []
        for p in self.ps:
            self.update(p, t)

            # Camera rotation.
            a = p.u - t * 0.045
            ca, sa = math.cos(a), math.sin(a)

            lat = p.v
            x = math.cos(lat) * ca
            z = math.cos(lat) * sa
            y = math.sin(lat)

            # Gentle camera tilt.
            ct, st = math.cos(.10), math.sin(.10)
            yy = y * ct - z * st
            zz = y * st + z * ct

            # Perspective makes the sphere feel genuinely 3-D.
            persp = 1.0 / (1.18 - zz * 0.18)
            sx = cx + x * R * p.r * persp
            sy = cy - yy * R * p.r * persp

            # Front points are brighter, but rear particles remain visible.
            front = 0.35 + 0.65 * max(0.0, (zz + 1.0) * .5)
            e = p.energy * front

            if e < 0.18:
                continue

            visible.append((zz, sx, sy, e, p.size, x, yy, zz))

        # Back to front.
        visible.sort(key=lambda q: q[0])

        d = ImageDraw.Draw(img)

        for zz, sx, sy, e, size, x, yy, z in visible:
            # Organic wisps: a short tangent trail behind moving particles.
            # Trail length is small enough to remain particulate.
            trail = (2.0 + 6.0 * e) * (0.65 + .35 * (zz + 1) / 2)
            tx = sx - math.sin(t * .55 + x * 5.0) * trail
            ty = sy - math.cos(t * .72 + yy * 4.0) * trail * .65

            if e > .38:
                col = (
                    int(15 + 70 * e),
                    int(85 + 130 * e),
                    int(120 + 120 * e),
                )
                width = max(1, int(size * (0.55 + e)))
                d.line((tx, ty, sx, sy), fill=col, width=width)

            r = max(1, int(size * (0.65 + 1.55 * e)))
            col = (
                int(18 + 80 * e),
                int(105 + 135 * e),
                int(145 + 110 * e),
            )
            d.ellipse((sx-r, sy-r, sx+r, sy+r), fill=col)

            # A small fraction of bright particles get a luminous core.
            if e > .67 and random.random() < .13:
                rr = r + 2
                gd.ellipse(
                    (sx-rr, sy-rr, sx+rr, sy+rr),
                    fill=(75, 205, 255, int(35 + 75 * e)),
                )

        # Add a faint, irregular inner glow rather than a clean center dot.
        core = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        cd = ImageDraw.Draw(core)
        for i in range(85):
            ang = i * 2.399 + t * .2
            rr = (8 + (i % 17) * 2.4) * (1.0 + .08 * math.sin(t + i))
            x = cx + math.cos(ang) * rr
            y = cy + math.sin(ang) * rr * .72
            s = 1 + (i % 3)
            cd.ellipse((x-s, y-s, x+s, y+s),
                       fill=(70, 205, 245, 45 + (i % 5) * 8))

        core = core.filter(ImageFilter.GaussianBlur(5))
        glow = Image.alpha_composite(glow, core)
        glow = glow.filter(ImageFilter.GaussianBlur(8))

        img = Image.alpha_composite(img.convert("RGBA"), glow)
        photo = ImageTk.PhotoImage(img)

        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=photo, anchor="nw")
        self.canvas.image = photo

    def animate(self):
        t = time.perf_counter() - self.t0
        self.render(t)
        self.pulse *= .96
        self.root.after(16, self.animate)


def main():
    root = tk.Tk()
    JarvisSphere(root)

    # Demonstration cycle.
    def demo():
        JarvisSphere.mode = "idle"

    root.mainloop()


if __name__ == "__main__":
    main()
