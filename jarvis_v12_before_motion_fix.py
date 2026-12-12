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
        self.size = random.choice([1, 1, 1, 1, 1, 2])
        self.bright = random.random()


class JarvisV12:
    """
    Real JARVIS front-end:
      - keeps the V11 moving particle/orb treatment
      - connects to the existing JarvisBridge
      - reflects STANDBY/LISTENING/THINKING/SPEAKING
      - Space = one voice command
      - Enter = send typed command
    """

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

    def __init__(self, root):


        # Cinematic hologram motion
        self.visual_scale = 1.0
        self.scale_velocity = 0.0
        self.scale_targets = {
            "STANDBY": 1.00,
            "LISTENING": 0.48,
            "THINKING": 0.52,
            "SPEAKING": 1.18,
        }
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

        self.particles = [Particle() for _ in range(3400)]
        self.t0 = time.perf_counter()
        self.pulse = 0.0
        self.mode = "idle"
        self.state = "STANDBY"
        self.fullscreen = False
        self.last_text = ""
        self.last_reply = ""
        self.bridge_ready = False

        # UI overlay
        self.header = tk.Label(
            root, text="J A R V I S",
            bg="#000106", fg="#79dfff",
            font=("DejaVu Sans", 15, "bold")
        )
        self.header.place(relx=.5, rely=.035, anchor="center")

        self.capability = tk.Label(
            root, text="HEY JARVIS",
            bg="#000106", fg="#b7ecff",
            font=("DejaVu Sans", 27, "bold")
        )
        self.capability.place(relx=.5, rely=.095, anchor="center")

        self.subtext = tk.Label(
            root, text="YOUR AI COMPUTER ASSISTANT",
            bg="#000106", fg="#4e8da5",
            font=("DejaVu Sans", 10)
        )
        self.subtext.place(relx=.5, rely=.135, anchor="center")

        self.status = tk.Label(
            root, text="STANDBY • PRESS SPACE OR SAY HEY JARVIS",
            bg="#000106", fg="#4d8ca4",
            font=("DejaVu Sans", 9)
        )
        self.status.place(relx=.5, rely=.91, anchor="center")

        self.command = tk.Entry(
            root,
            bg="#02070c",
            fg="#b9efff",
            insertbackground="#b9efff",
            relief="flat",
            font=("DejaVu Sans", 11),
            justify="center"
        )
        self.command.place(relx=.5, rely=.95, anchor="center", relwidth=.42)
        self.command.bind("<Return>", self.send_text)

        root.bind("<space>", self.listen)
        root.bind("<F11>", lambda e: self.toggle_fullscreen())
        root.bind("<Escape>", lambda e: root.destroy())
        root.bind("<Key-1>", lambda e: self.set_state("STANDBY"))
        root.bind("<Key-2>", lambda e: self.set_state("LISTENING"))
        root.bind("<Key-3>", lambda e: self.set_state("THINKING"))
        root.bind("<Key-4>", lambda e: self.set_state("SPEAKING"))

        # Build the bridge but start it outside the Tk event loop.
        self.bridge = JarvisBridge(on_startup_status=self.on_startup_status)
        threading.Thread(target=self.start_bridge, daemon=True).start()

        self.animate()

    def start_bridge(self):
        ok = self.bridge.startup_system()
        self.root.after(0, lambda: self.bridge_status(ok))

    def bridge_status(self, ok):
        self.bridge_ready = ok
        if ok:
            self.status.config(text="JARVIS ONLINE • SPACE = VOICE • ENTER = TEXT")
        else:
            self.status.config(text="JARVIS UI ONLINE • BACKEND STARTUP FAILED")

    def on_startup_status(self, message):
        try:
            self.root.after(
                0, lambda: self.status.config(text=str(message)[:90])
            )
        except Exception:
            pass

    def set_state(self, state):
        if state not in self.STATE_MODE:
            return
        self.state = state
        self.mode = self.STATE_MODE[state]
        self.pulse = 1.0

        # Cinematic hologram motion


        # Cinematic hologram size targets.
        # The actual scale is animated smoothly in animate().


        self.root.after(0, self.update_labels)

    def update_labels(self):
        self.capability.config(text=self.CAPABILITIES[self.state])
        self.subtext.config(text=self.SUBTEXT[self.state])

        if self.state == "STANDBY":
            self.status.config(
                text="JARVIS ONLINE • SPACE = VOICE • ENTER = TEXT"
            )
        elif self.state == "LISTENING":
            self.status.config(text="LISTENING FOR YOUR COMMAND…")
        elif self.state == "THINKING":
            self.status.config(text="THINKING…")
        elif self.state == "SPEAKING":
            self.status.config(text="JARVIS IS RESPONDING…")

    def on_text(self, text):
        self.last_text = text
        self.root.after(
            0, lambda: self.status.config(
                text=f"YOU: {text[:95]}"
            )
        )

    def on_reply(self, reply):
        self.last_reply = reply or ""
        self.root.after(
            0, lambda: self.status.config(
                text=f"JARVIS: {str(reply)[:95]}"
            )
        )

    def listen(self, event=None):
        if not self.bridge_ready or self.bridge.processing:
            return
        self.command.delete(0, "end")
        self.set_state("LISTENING")
        self.bridge.listen_once(
            on_state=self.set_state,
            on_text=self.on_text,
            on_reply=self.on_reply,
        )

    def send_text(self, event=None):
        text = self.command.get().strip()
        if not text or not self.bridge_ready or self.bridge.processing:
            return
        self.command.delete(0, "end")
        self.set_state("THINKING")
        self.bridge.process_text(
            text,
            on_state=self.set_state,
            on_reply=self.on_reply,
        )

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def geometry(self):
        w = max(1100, self.canvas.winfo_width())
        h = max(700, self.canvas.winfo_height())

        t = time.perf_counter() - self.t0

        breathe = (
            1
            + .018 * math.sin(t * .72)
            + .009 * math.sin(t * 1.31)
        )

        # Strong cinematic state motion.
        target = self.scale_targets.get(self.state, 1.0)

        # Speaking pushes the hologram outward with an energetic pulse.
        if self.state == "SPEAKING":
            pulse = (
                .065 * math.sin(t * 8.5)
                + .025 * math.sin(t * 15.0)
            )
            target += pulse

        # Spring-style movement:
        # fast collapse when listening/thinking,
        # fast expansion when speaking,
        # smooth settling back to standby.
        self.scale_velocity += (target - self.visual_scale) * 0.30
        self.scale_velocity *= 0.68
        self.visual_scale += self.scale_velocity

        # Prevent overshoot from becoming excessive.
        self.visual_scale = max(.40, min(1.28, self.visual_scale))

        R = min(w, h) * .35 * breathe * self.visual_scale

        return w, h, w * .50, h * .48, R

    def field(self, lon, lat, t, phase):
        return (
            .36 * math.sin(lon * 2 - t * .32 + phase)
            + .27 * math.sin(lon * 5 + lat * 3 + t * .51)
            + .21 * math.cos(lon * 9 - lat * 4 - t * .37 + phase)
            + .16 * math.sin(lon * 13 + lat * 8 + t * .73)
        )

    def project(self, lon, lat, t, R, cx, cy):
        a = lon + t * .045
        cl = math.cos(lat)
        x = cl * math.cos(a)
        z = cl * math.sin(a)
        y = math.sin(lat)
        ct, st = math.cos(.10), math.sin(.10)
        yy = y * ct - z * st
        zz = y * st + z * ct
        p = 1 / (1.13 - zz * .15)
        return cx + x * R * p, cy - yy * R * p, zz

    def wisp(self, gd, pts, alpha, width=1):
        if len(pts) > 1:
            gd.line(
                pts,
                fill=(45, 165, 205, alpha),
                width=width,
                joint="curve"
            )

    def render(self, t):
        w, h, cx, cy, R = self.geometry()
        power = {
            "idle": .25, "listen": .55, "think": .90, "speak": .72
        }[self.mode]

        base = Image.new("RGB", (w, h), (0, 1, 5))
        dots = ImageDraw.Draw(base)
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)

        for i in range(18, 0, -1):
            rr = R * (1 + i * .014)
            gd.ellipse(
                (cx - rr, cy - rr, cx + rr, cy + rr),
                fill=(0, 82, 122, max(1, int(2.2 * (19 - i))))
            )

        visible = []
        for p in self.particles:
            f = self.field(p.lon, p.lat, t, p.phase)

            flow = (
                math.sin(p.lat * 4 + t * .42)
                + .55 * math.sin(p.lon * 2 - t * .68)
                + .30 * math.cos(p.lon * 7 + p.lat * 3)
            )
            p.lon += .0024 * p.speed * (1 + .55 * f) + .0015 * flow
            p.lat += (
                .0026 * math.sin(p.lon * 2.7 - t * .92 + p.phase)
                + .0010 * flow
            )

            if p.lat > math.pi / 2:
                p.lat = math.pi - p.lat
            if p.lat < -math.pi / 2:
                p.lat = -math.pi - p.lat

            x, y, z = self.project(
                p.lon, p.lat, t, R, cx, cy
            )

            band_a = math.exp(-(
                (
                    math.sin(p.lon * 1.8 - t * 1.35 + p.phase) * .78
                    + math.sin(p.lat * 3 + t * .58)
                ) / .27
            ) ** 2)

            band_b = math.exp(-(
                (
                    math.sin(p.lon * 3.1 + p.lat * 2 + t * 1.02)
                    - .30
                ) / .23
            ) ** 2)

            front = .20 + .80 * max(0, (z + 1) / 2)
            e = (
                .060
                + .125 * (p.bright ** 2)
                + .19 * max(0, f)
                + .48 * band_a
                + .34 * band_b
                + .07 * power
                + .10 * self.pulse
            ) * front

            if e < .095:
                continue

            visible.append(
                (z, x, y, e, p.size, p.lon, p.lat, p.phase)
            )

        visible.sort(key=lambda q: q[0])

        for z, x, y, e, size, lon, lat, phase in visible:
            r = max(1, int(size * (.65 + 1.45 * e)))

            if e > .63:
                col = (
                    int(55 + 80 * e),
                    int(155 + 80 * e),
                    int(190 + 60 * e)
                )
            elif e > .34:
                col = (
                    int(20 + 50 * e),
                    int(105 + 95 * e),
                    int(145 + 80 * e)
                )
            else:
                col = (9, 63, 87)

            dots.ellipse((x-r, y-r, x+r, y+r), fill=col)

            if e > .30 and int((lon + phase) * 17) % 3 == 0:
                tx = x - math.cos(lon + t * .25) * (2 + e * 7)
                ty = y + math.sin(lat * 2 + t * .31) * (1.5 + e * 5)
                dots.line((tx, ty, x, y), fill=col, width=1)

            if e > .66:
                rr = 2 + e * 2
                gd.ellipse(
                    (x-rr, y-rr, x+rr, y+rr),
                    fill=(55, 190, 235, int(18 + 55 * e))
                )

        # ============================================================
        # DENSE HOLOGRAPHIC ENERGY FIELD
        # ============================================================
        # This layer gives the orb the atmospheric/cloud-like density
        # seen in the reference instead of leaving empty space between
        # individual particles.

        state_energy = {
            "idle": 0.72,
            "listen": 1.05,
            "think": 1.18,
            "speak": 1.35,
        }[self.mode]

        # Dense internal plasma/cloud structures.
        cloud_glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        cgd = ImageDraw.Draw(cloud_glow)

        cloud_count = 260

        for i in range(cloud_count):
            u = (i + 0.5) / cloud_count

            # Deterministic pseudo-random spherical distribution.
            lat = math.asin(1.0 - 2.0 * u)
            lon = (
                i * 2.3999632297
                + t * (0.035 + 0.012 * math.sin(i * .17))
            )

            # Moving internal turbulence.
            turbulence = (
                .50 * math.sin(lon * 3.0 - t * 1.25)
                + .32 * math.sin(lat * 7.0 + lon * 2.0 + t * .8)
                + .20 * math.cos(lon * 11.0 - lat * 4.0 - t * 1.1)
            )

            # Concentrate energy around several moving bands.
            equator = math.exp(
                -((lat
                   + .08 * math.sin(lon * 2.0 + t * .9)
                   + .035 * math.sin(lon * 7.0 - t * 1.7))
                  / .19) ** 2
            )

            cloud = (
                .25
                + .25 * max(0.0, turbulence)
                + .55 * equator
                + .15 * math.sin(i * 1.73 + t * 2.0) ** 2
            )

            cloud *= state_energy

            if cloud < .20:
                continue

            x, y, z = self.project(
                lon, lat, t, R * (.94 + .035 * turbulence),
                cx, cy
            )

            front = .25 + .75 * max(0.0, (z + 1.0) / 2.0)

            alpha = int(
                max(3, min(42, cloud * 27.0 * front))
            )

            size = max(
                1,
                int(
                    1.0
                    + 2.2 * cloud
                    + 1.5 * equator
                )
            )

            cgd.ellipse(
                (x-size, y-size, x+size, y+size),
                fill=(35, 155, 205, alpha)
            )

        # Broad atmospheric haze around the energy field.
        for i in range(8, 0, -1):
            rr = R * (0.72 + i * .035)

            alpha = int(
                (10 - i) * 1.8 * state_energy
            )

            cgd.ellipse(
                (cx-rr, cy-rr*.88, cx+rr, cy+rr*.88),
                fill=(15, 105, 160, max(1, alpha))
            )

        cloud_glow = cloud_glow.filter(
            ImageFilter.GaussianBlur(5.5)
        )

        glow = Image.alpha_composite(glow, cloud_glow)
        gd = ImageDraw.Draw(glow)

        # ============================================================
        # BRIGHT MOVING EQUATORIAL ENERGY BAND
        # ============================================================

        for band in range(4):
            pts = []

            for k in range(90):
                q = k / 89.0

                lon = (
                    q * math.tau
                    + t * (.34 + band * .035)
                    + band * 1.45
                )

                lat = (
                    .045 * math.sin(lon * 2.7 + t * 1.2 + band)
                    + .035 * math.sin(lon * 7.0 - t * 1.8)
                    + (band - 1.5) * .025
                )

                px, py, pz = self.project(
                    lon, lat, t, R * 1.015, cx, cy
                )

                if pz > -.55:
                    pts.append((px, py))

            if len(pts) > 2:
                self.wisp(
                    gd,
                    pts,
                    int(
                        (30 + band * 10)
                        * state_energy
                    ),
                    width=1 + (1 if band == 1 else 0)
                )

        # A few bright moving plasma streaks crossing the sphere.
        for j in range(7):
            pts = []

            for k in range(35):
                q = k / 34.0

                lon = (
                    j * .88
                    + q * 1.75
                    + t * (.55 + j * .018)
                )

                lat = (
                    -.30
                    + q * .60
                    + .10 * math.sin(q * 8.0 + j + t * 1.4)
                )

                px, py, pz = self.project(
                    lon, lat, t, R * 1.012, cx, cy
                )

                if pz > -.30:
                    pts.append((px, py))

            if len(pts) > 3:
                self.wisp(
                    gd,
                    pts,
                    int(24 * state_energy),
                    width=1
                )

        # Large broken energy ribbons.
        ribbon_boost = {
            "idle": 1.0,
            "listen": 1.15,
            "think": 1.35,
            "speak": 1.22,
        }[self.mode]

        for j in range(11):
            pts = []
            for k in range(46):
                q = k / 45
                lon = (
                    j * .57
                    + q * 2.65
                    + t * (.28 + .025 * math.sin(j))
                    + .22 * math.sin(q * 9 - t * .9 + j)
                )
                lat = (
                    -.52 + q * 1.04
                    + .16 * math.sin(q * 6.5 + j * 1.7 + t * .55)
                    + .07 * math.sin(q * 17 - t * .8)
                )
                px, py, pz = self.project(
                    lon, lat, t, R * 1.006, cx, cy
                )
                if pz > -.48 and (k + j) % 6 not in (0, 1):
                    pts.append((px, py))
            if len(pts) > 8:
                self.wisp(
                    gd, pts,
                    int((14 + (j % 4) * 5) * ribbon_boost)
                )

        for j in range(22):
            pts = []
            start = (j / 22) * math.tau + t * (.14 + j * .003)
            for k in range(22):
                q = k / 21
                lon = start + q * (1 + .55 * math.sin(j * 2.7))
                lat = (
                    math.sin(q * math.tau * 1.15 + j * 1.7 + t * .78)
                    * (.18 + .28 * (j % 5) / 5)
                    + .10 * math.sin(q * 11 + j)
                )
                px, py, pz = self.project(
                    lon, lat, t, R * 1.002, cx, cy
                )
                if (k + j * 3) % 7 not in (0, 1):
                    pts.append((px, py))
            if len(pts) > 4:
                self.wisp(gd, pts, 9 + (j % 5) * 3)

        glow = glow.filter(ImageFilter.GaussianBlur(7))
        base = Image.alpha_composite(base.convert("RGBA"), glow)
        photo = ImageTk.PhotoImage(base)

        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=photo, anchor="nw")
        self.canvas.image = photo

    def animate(self):
        self.render(time.perf_counter() - self.t0)
        self.pulse *= .955
        self.root.after(16, self.animate)

    def close(self):
        try:
            self.bridge.shutdown()
        except Exception:
            pass
        self.root.destroy()


def main():
    root = tk.Tk()
    app = JarvisV12(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()


if __name__ == "__main__":
    main()
