#!/usr/bin/env python3
"""
JARVIS V13 — fast cinematic hologram UI
Designed to feel closer to a real-time video animation:
- GPU-independent PIL/Tk rendering
- low-resolution internal render + smooth upscale
- fast particle flow
- sweeping plasma ribbons
- rotating orbital rings
- reactive pulse / listening / thinking / speaking states
- HUD capability labels
"""

import math
import random
import time
import tkinter as tk
from PIL import Image, ImageDraw, ImageFilter, ImageTk

random.seed(73)


class Particle:
    __slots__ = ("lon", "lat", "phase", "speed", "size", "energy")

    def __init__(self):
        self.lon = random.random() * math.tau
        self.lat = math.asin(random.uniform(-1.0, 1.0))
        self.phase = random.random() * math.tau
        self.speed = random.uniform(0.55, 1.45)
        self.size = random.choice((1, 1, 1, 1, 2))
        self.energy = random.random()


class JarvisV13:
    def __init__(self, root):
        self.root = root
        root.title("JARVIS — V13")
        root.configure(bg="#000106")

        try:
            root.state("zoomed")
        except Exception:
            root.geometry("1600x900")

        self.canvas = tk.Canvas(
            root, bg="#000106", bd=0, highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)

        # Much lighter than V11: the old 3400-particle full-resolution
        # render was the main reason animation felt slow.
        self.particles = [Particle() for _ in range(1450)]

        self.t0 = time.perf_counter()
        self.last_frame = self.t0
        self.pulse = 0.0
        self.mode = "idle"
        self.fullscreen = False
        self.frame = 0

        root.bind("<space>", lambda e: self.pulse_now())
        root.bind("<Key-1>", lambda e: self.set_mode("idle"))
        root.bind("<Key-2>", lambda e: self.set_mode("listen"))
        root.bind("<Key-3>", lambda e: self.set_mode("think"))
        root.bind("<Key-4>", lambda e: self.set_mode("speak"))
        root.bind("<F11>", lambda e: self.toggle_fullscreen())
        root.bind("<Escape>", lambda e: root.destroy())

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

        # Render internally at ~2/3 resolution for a much higher frame rate.
        scale = 0.68
        rw = max(760, int(w * scale))
        rh = max(500, int(h * scale))

        t = time.perf_counter() - self.t0
        breathe = 1.0 + 0.025 * math.sin(t * 1.05) + 0.010 * math.sin(t * 2.3)

        R = min(rw, rh) * 0.345 * breathe
        return w, h, rw, rh, rw * 0.50, rh * 0.48, R

    def project(self, lon, lat, t, R, cx, cy):
        # Noticeably faster globe rotation than V11.
        a = lon + t * 0.125
        cl = math.cos(lat)

        x = cl * math.cos(a)
        z = cl * math.sin(a)
        y = math.sin(lat)

        # Slight camera tilt gives the "floating hologram" feeling.
        ct = math.cos(0.13)
        st = math.sin(0.13)

        yy = y * ct - z * st
        zz = y * st + z * ct

        p = 1.0 / (1.08 - zz * 0.18)
        return cx + x * R * p, cy - yy * R * p, zz

    def flow_field(self, lon, lat, t, phase):
        return (
            0.46 * math.sin(lon * 2.0 - t * 1.25 + phase)
            + 0.30 * math.sin(lon * 5.0 + lat * 3.0 + t * 1.75)
            + 0.22 * math.cos(lon * 9.0 - lat * 4.0 - t * 1.10)
            + 0.16 * math.sin(lon * 14.0 + lat * 7.0 + t * 1.90)
        )

    def add_ring(self, gd, cx, cy, rx, ry, angle, alpha, width=1):
        pts = []
        ca = math.cos(angle)
        sa = math.sin(angle)

        for i in range(90):
            a = math.tau * i / 89.0
            x = math.cos(a) * rx
            y = math.sin(a) * ry

            xx = cx + x * ca - y * sa
            yy = cy + x * sa + y * ca
            pts.append((xx, yy))

        gd.line(pts, fill=(40, 165, 215, alpha), width=width, joint="curve")

    def render(self, t):
        (
            screen_w, screen_h,
            w, h, cx, cy, R
        ) = self.geometry()

        power = {
            "idle": 0.28,
            "listen": 0.72,
            "think": 1.00,
            "speak": 0.86,
        }[self.mode]

        # Base image.
        base = Image.new("RGB", (w, h), (0, 1, 5))
        dots = ImageDraw.Draw(base)

        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)

        # Deep atmospheric halo.
        for i in range(12, 0, -1):
            rr = R * (1.02 + i * 0.028)
            alpha = int(2 + (12 - i) * 2.0 + power * 2.0)
            gd.ellipse(
                (cx - rr, cy - rr, cx + rr, cy + rr),
                fill=(0, 80, 125, alpha),
            )

        # Three fast orbital rings — a stronger motion cue than V11.
        orbit_speed = t * 0.70
        self.add_ring(
            gd, cx, cy, R * 1.19, R * 0.32,
            orbit_speed, 38, 2
        )
        self.add_ring(
            gd, cx, cy, R * 1.28, R * 0.22,
            -orbit_speed * 0.72 + 0.7, 28, 1
        )
        self.add_ring(
            gd, cx, cy, R * 1.08, R * 0.46,
            orbit_speed * 0.44 - 0.9, 20, 1
        )

        visible = []

        # Surface particles.
        for p in self.particles:
            f = self.flow_field(p.lon, p.lat, t, p.phase)

            # Large coherent motion. This is intentionally faster than V11.
            p.lon += 0.0049 * p.speed * (1.0 + 0.48 * f)
            p.lon += 0.0020 * math.sin(p.lat * 5.0 + t * 1.6 + p.phase)

            p.lat += (
                0.0036 * math.sin(p.lon * 3.0 - t * 1.7 + p.phase)
                + 0.0017 * f
            )

            if p.lat > math.pi / 2:
                p.lat = math.pi - p.lat
            elif p.lat < -math.pi / 2:
                p.lat = -math.pi - p.lat

            x, y, z = self.project(p.lon, p.lat, t, R, cx, cy)

            # Two bright traveling fronts.
            front_a = math.exp(
                -(
                    (
                        math.sin(
                            p.lon * 1.9 - t * 2.25 + p.phase
                        ) * 0.78
                        + math.sin(p.lat * 3.0 + t * 1.0)
                    )
                    / 0.25
                ) ** 2
            )

            front_b = math.exp(
                -(
                    (
                        math.sin(
                            p.lon * 3.5
                            + p.lat * 2.0
                            + t * 1.70
                            + p.phase
                        )
                        - 0.22
                    )
                    / 0.20
                ) ** 2
            )

            facing = 0.16 + 0.84 * max(0.0, (z + 1.0) / 2.0)

            e = (
                0.05
                + 0.11 * p.energy * p.energy
                + 0.14 * max(0.0, f)
                + 0.58 * front_a
                + 0.36 * front_b
                + 0.10 * power
                + 0.25 * self.pulse
            ) * facing

            if e < 0.10:
                continue

            visible.append(
                (z, x, y, e, p.size, p.lon, p.lat, p.phase)
            )

        visible.sort(key=lambda q: q[0])

        for z, x, y, e, size, lon, lat, phase in visible:
            r = max(1, int(size * (0.65 + 1.8 * e)))

            if e > 0.72:
                col = (
                    int(75 + 100 * e),
                    int(175 + 75 * e),
                    int(205 + 50 * e),
                )
            elif e > 0.38:
                col = (
                    int(22 + 55 * e),
                    int(110 + 105 * e),
                    int(150 + 85 * e),
                )
            else:
                col = (7, 55, 80)

            dots.ellipse(
                (x - r, y - r, x + r, y + r),
                fill=col,
            )

            # Short directional streaks.
            if e > 0.25 and int((lon * 9 + phase * 7)) % 3 == 0:
                dx = math.cos(lon + t * 0.7) * (2.0 + e * 10.0)
                dy = math.sin(lat * 2.5 - t * 0.5) * (1.5 + e * 7.0)
                dots.line(
                    (x - dx, y - dy, x, y),
                    fill=col,
                    width=1,
                )

            if e > 0.62:
                rr = 2.0 + e * 3.0
                gd.ellipse(
                    (x - rr, y - rr, x + rr, y + rr),
                    fill=(45, 185, 235, int(20 + 70 * e)),
                )

        # Main flowing plasma ribbons.
        # They travel around the globe instead of slowly wobbling in place.
        for j in range(9):
            pts = []
            for k in range(58):
                q = k / 57.0

                lon = (
                    j * 0.69
                    + q * 2.85
                    + t * (0.75 + j * 0.025)
                    + 0.28 * math.sin(q * 8.0 - t * 1.55 + j)
                )

                lat = (
                    -0.58
                    + q * 1.16
                    + 0.19
                    * math.sin(q * 6.0 + j * 1.6 + t * 1.05)
                    + 0.08 * math.sin(q * 18.0 - t * 1.3)
                )

                px, py, pz = self.project(
                    lon, lat, t, R * 1.008, cx, cy
                )

                # Hide the far side.
                if pz > -0.42:
                    pts.append((px, py))

            if len(pts) > 10:
                gd.line(
                    pts,
                    fill=(42, 174, 220, 26 + (j % 3) * 8),
                    width=1,
                    joint="curve",
                )

        # Bright broken arcs crossing the sphere.
        for j in range(15):
            pts = []
            start = j * math.tau / 15.0 + t * (0.28 + j * 0.008)

            for k in range(31):
                q = k / 30.0
                lon = start + q * (1.5 + 0.45 * math.sin(j))
                lat = (
                    0.25 * math.sin(q * math.tau * 1.15 + j * 1.7 - t)
                    + 0.10 * math.sin(q * 12.0 + j)
                )

                px, py, pz = self.project(
                    lon, lat, t, R * 1.012, cx, cy
                )

                if pz > -0.34 and (k + j) % 5 not in (0, 1):
                    pts.append((px, py))

            if len(pts) > 4:
                gd.line(
                    pts,
                    fill=(70, 195, 235, 17 + (j % 4) * 5),
                    width=1,
                    joint="curve",
                )

        # Core glow.
        core = R * (0.12 + 0.018 * math.sin(t * 2.0))
        gd.ellipse(
            (cx - core, cy - core, cx + core, cy + core),
            fill=(20, 150, 205, int(20 + 20 * power + 35 * self.pulse)),
        )

        # HUD labels: capabilities/state, not static decoration only.
        hud = ImageDraw.Draw(base)
        font = None

        state_text = {
            "idle": "STANDBY",
            "listen": "LISTENING",
            "think": "ANALYZING",
            "speak": "RESPONDING",
        }[self.mode]

        hud.text(
            (26, 24),
            "J A R V I S",
            fill=(72, 180, 220),
            font=font,
        )
        hud.text(
            (26, 48),
            state_text,
            fill=(70, 145, 175),
            font=font,
        )

        caps = [
            "VOICE",
            "VISION",
            "PC CONTROL",
            "ANDROID",
            "AUTOMATION",
        ]

        right_x = w - 145
        for idx, cap in enumerate(caps):
            yy = 25 + idx * 22
            # A tiny traveling indicator gives the HUD motion.
            active = (self.frame // 10 + idx) % 7 == 0
            hud.text(
                (right_x, yy),
                ("● " if active else "○ ") + cap,
                fill=(55, 160, 200) if active else (35, 92, 112),
                font=font,
            )

        # Composite and upscale.
        glow = glow.filter(ImageFilter.GaussianBlur(max(3, int(w * 0.004))))
        frame = Image.alpha_composite(base.convert("RGBA"), glow)

        if frame.size != (screen_w, screen_h):
            frame = frame.resize(
                (screen_w, screen_h),
                Image.Resampling.BILINEAR,
            )

        photo = ImageTk.PhotoImage(frame)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=photo, anchor="nw")
        self.canvas.image = photo

    def animate(self):
        now = time.perf_counter()
        t = now - self.t0

        # Cap at ~30 FPS instead of forcing expensive 60 FPS PIL rendering.
        # This is both smoother in practice and much less CPU-heavy.
        self.render(t)

        self.pulse *= 0.91
        self.frame += 1

        elapsed = time.perf_counter() - now
        delay = max(8, int(33 - elapsed * 1000))
        self.root.after(delay, self.animate)


def main():
    root = tk.Tk()
    JarvisV13(root)
    root.mainloop()


if __name__ == "__main__":
    main()
