#!/usr/bin/env python3
# JARVIS V8
# Built from the supplied reference video:
# a dark, thin, atmospheric sphere made of sparse particles,
# wispy surface filaments and moving luminous structures.
#
# Controls:
#   SPACE = energy pulse
#   1 = idle
#   2 = listening
#   3 = thinking
#   4 = speaking
#   F11 = fullscreen
#   ESC = quit

import math
import random
import time
import tkinter as tk
from PIL import Image, ImageDraw, ImageFilter, ImageTk

random.seed(41)


class Particle:
    __slots__ = ("lon", "lat", "phase", "speed", "size", "bright", "band")

    def __init__(self):
        self.lon = random.random() * math.tau
        self.lat = math.asin(random.uniform(-1, 1))
        self.phase = random.random() * math.tau
        self.speed = random.uniform(.35, 1.15)
        self.size = random.choice([1, 1, 1, 1, 1, 2])
        self.bright = random.random()
        self.band = random.random()


class Jarvis:
    def __init__(self, root):
        self.root = root
        root.title("JARVIS")
        root.configure(bg="#000106")

        try:
            root.state("zoomed")
        except Exception:
            root.geometry("1600x900")

        self.canvas = tk.Canvas(
            root, bg="#000106", bd=0, highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)

        # The reference is intentionally sparse, not a solid particle ball.
        self.particles = [Particle() for _ in range(3000)]

        self.t0 = time.perf_counter()
        self.pulse = 0.0
        self.mode = "idle"

        root.bind("<space>", lambda e: self.pulse_now())
        root.bind("<Key-1>", lambda e: self.set_mode("idle"))
        root.bind("<Key-2>", lambda e: self.set_mode("listen"))
        root.bind("<Key-3>", lambda e: self.set_mode("think"))
        root.bind("<Key-4>", lambda e: self.set_mode("speak"))
        root.bind("<F11>", lambda e: self.toggle_fullscreen())
        root.bind("<Escape>", lambda e: root.destroy())

        self.fullscreen = False
        self.animate()

    def set_mode(self, mode):
        self.mode = mode
        self.pulse = 1.0

    def pulse_now(self):
        self.pulse = 1.0

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def geometry(self):
        w = max(1100, self.canvas.winfo_width())
        h = max(700, self.canvas.winfo_height())

        # Very subtle breathing motion, like a living energy field.
        t = time.perf_counter() - self.t0
        breathe = 1.0 + 0.012 * math.sin(t * 0.72) + 0.006 * math.sin(t * 1.31)
        radius = min(w, h) * 0.35 * breathe
        return w, h, w * .50, h * .48, radius

    def field(self, lon, lat, t, phase):
        # Low-frequency deformation fields.
        a = math.sin(lon * 2.0 - t * .32 + phase)
        b = math.sin(lon * 5.0 + lat * 3.0 + t * .51)
        c = math.cos(lon * 9.0 - lat * 4.0 - t * .37 + phase)
        d = math.sin(lon * 13.0 + lat * 8.0 + t * .73)
        return .36*a + .27*b + .21*c + .16*d

    def project(self, lon, lat, t, R, cx, cy):
        # Rotate the globe very slowly.
        a = lon + t * .045
        ca, sa = math.cos(a), math.sin(a)

        cl = math.cos(lat)
        x = cl * ca
        z = cl * sa
        y = math.sin(lat)

        # Slight 3D camera tilt.
        ct, st = math.cos(.10), math.sin(.10)
        yy = y * ct - z * st
        zz = y * st + z * ct

        # Subtle perspective.
        p = 1.0 / (1.13 - zz * .15)

        return (
            cx + x * R * p,
            cy - yy * R * p,
            zz
        )

    def draw_wisp(self, gd, points, alpha, width):
        if len(points) < 2:
            return
        gd.line(
            points,
            fill=(45, 165, 205, alpha),
            width=width,
            joint="curve"
        )

    def render(self, t):
        w, h, cx, cy, R = self.geometry()

        mode_power = {
            "idle": .25,
            "listen": .55,
            "think": .90,
            "speak": .72,
        }[self.mode]

        # Black base.
        base = Image.new("RGB", (w, h), (0, 1, 5))
        dots = ImageDraw.Draw(base)

        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)

        # Extremely soft atmosphere. No visible ring.
        for i in range(18, 0, -1):
            rr = R * (1.00 + i * .014)
            gd.ellipse(
                (cx-rr, cy-rr, cx+rr, cy+rr),
                fill=(0, 82, 122, max(1, int(2.2 * (19-i))))
            )

        visible = []

        for p in self.particles:
            f = self.field(p.lon, p.lat, t, p.phase)

            # Surface flow.
            p.lon += .0034 * p.speed * (1.0 + .42*f)
            p.lat += .0019 * math.sin(p.lon*3.0 - t*.72 + p.phase)

            # Keep latitude valid.
            if p.lat > math.pi/2:
                p.lat = math.pi/2 - (p.lat-math.pi/2)
            if p.lat < -math.pi/2:
                p.lat = -math.pi/2 - (p.lat+math.pi/2)

            x, y, z = self.project(p.lon, p.lat, t, R, cx, cy)

            # Several moving luminous regions. These create the
            # travelling "energy continents" seen in the reference.
            band_a = math.exp(
                -((math.sin(p.lon*1.8 - t*.92 + p.phase)*.78 +
                   math.sin(p.lat*3.0 + t*.37)) / .27) ** 2
            )
            band_b = math.exp(
                -((math.sin(p.lon*3.1 + p.lat*2.0 + t*.68) - .30) / .23) ** 2
            )

            # Brightness remains sparse.
            front = .20 + .80 * max(0, (z+1)/2)
            e = (
                .060
                + .125 * (p.bright ** 2)
                + .19 * max(0, f)
                + .48 * band_a
                + .34 * band_b
                + .07 * mode_power
                + .10 * self.pulse
            ) * front

            if e < .095:
                continue

            visible.append((z, x, y, e, p.size, p.lon, p.lat, p.phase))

        visible.sort(key=lambda q: q[0])

        # Sparse particle shell.
        for z, x, y, e, size, lon, lat, phase in visible:
            r = max(1, int(size * (.65 + 1.45*e)))

            if e > .63:
                col = (
                    int(55 + 80*e),
                    int(155 + 80*e),
                    int(190 + 60*e)
                )
            elif e > .34:
                col = (
                    int(20 + 50*e),
                    int(105 + 95*e),
                    int(145 + 80*e)
                )
            else:
                col = (9, 63, 87)

            dots.ellipse((x-r, y-r, x+r, y+r), fill=col)

            # Very short directional particle tails.
            if e > .30 and (int((lon+phase)*17) % 3 == 0):
                tx = x - math.cos(lon + t*.25) * (2 + e*7)
                ty = y + math.sin(lat*2 + t*.31) * (1.5 + e*5)
                dots.line((tx, ty, x, y), fill=col, width=1)

            if e > .66:
                rr = 2 + e*2
                gd.ellipse(
                    (x-rr, y-rr, x+rr, y+rr),
                    fill=(55, 190, 235, int(18+55*e))
                )

        # WISPY STRUCTURES:
        # A handful of broken, irregular curves around the sphere.
        # These are dim and fragmented, matching the reference instead
        # of becoming clean orbit lines.
        for j in range(22):
            pts = []
            start = (j/22)*math.tau + t*(.075 + j*.0012)
            for k in range(22):
                q = k/21
                lon = start + q*(1.0 + .55*math.sin(j*2.7))
                lat = (
                    math.sin(q*math.tau*1.15 + j*1.7 + t*.55)
                    * (.18 + .28*(j % 5)/5)
                    + .10*math.sin(q*11+j)
                )

                px, py, pz = self.project(lon, lat, t, R*1.002, cx, cy)

                # Break curves into fragments.
                if (k + j*3) % 7 not in (0, 1):
                    pts.append((px, py))

            if len(pts) > 4:
                self.draw_wisp(
                    gd, pts,
                    alpha=9 + (j % 5)*3,
                    width=1
                )

        # A few stronger flowing structures inside the sphere.
        for j in range(7):
            pts = []
            for k in range(32):
                q = k/31
                lon = (
                    j*.83
                    + q*2.1
                    + t*(.15 + j*.018)
                    + .20*math.sin(q*8+t*.4+j)
                )
                lat = (
                    -.42 + q*.84
                    + .10*math.sin(q*10 - t*.6+j)
                )
                px, py, pz = self.project(lon, lat, t, R*.99, cx, cy)
                if pz > -.55:
                    pts.append((px, py))

            if len(pts) > 8:
                self.draw_wisp(gd, pts, 18 + j*2, 1)

        # Blur only the glow layer.
        glow = glow.filter(ImageFilter.GaussianBlur(7))
        base = Image.alpha_composite(base.convert("RGBA"), glow)

        photo = ImageTk.PhotoImage(base)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=photo, anchor="nw")
        self.canvas.image = photo

    def animate(self):
        t = time.perf_counter() - self.t0
        self.render(t)

        self.pulse *= .955
        self.root.after(16, self.animate)


def main():
    root = tk.Tk()
    Jarvis(root)
    root.mainloop()


if __name__ == "__main__":
    main()
