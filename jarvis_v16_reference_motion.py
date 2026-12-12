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
        self.lat = math.asin(random.uniform(-1.0, 1.0))
        self.phase = random.random() * math.tau
        self.speed = random.uniform(0.35, 1.15)
        self.size = random.choice((1, 1, 1, 1, 1, 2))
        self.bright = random.random()


class JarvisV16:
    """
    JARVIS cinematic app.

    Motion is based on the supplied reference video:
      STANDBY  -> large, calm breathing sphere
      LISTENING -> rapid contraction to a compact sphere
      THINKING  -> compact, slightly more active sphere
      SPEAKING  -> rapid expansion with a strong energy pulse
      STANDBY  -> smooth return to the large sphere

    The existing JarvisBridge is kept intact.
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

    # Reference-video proportions.
    TARGET_SCALE = {
        "STANDBY": 1.00,
        "LISTENING": 0.34,
        "THINKING": 0.40,
        "SPEAKING": 1.00,
    }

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

        self.particles = [Particle() for _ in range(2200)]

        self.t0 = time.perf_counter()
        self.visual_scale = 1.0
        self.scale_velocity = 0.0
        self.pulse = 0.0
        self.transition = 0.0
        self.mode = "idle"
        self.state = "STANDBY"
        self.fullscreen = False
        self.last_text = ""
        self.last_reply = ""
        self.bridge_ready = False
        self.running = True

        # UI deliberately contains no emoji.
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
            justify="center",
        )
        self.command.place(
            relx=.5, rely=.95, anchor="center", relwidth=.42
        )
        self.command.bind("<Return>", self.send_text)

        root.bind("<space>", self.listen)
        root.bind("<F11>", lambda e: self.toggle_fullscreen())
        root.bind("<Escape>", lambda e: self.close())
        root.bind("<Key-1>", lambda e: self.set_state("STANDBY"))
        root.bind("<Key-2>", lambda e: self.set_state("LISTENING"))
        root.bind("<Key-3>", lambda e: self.set_state("THINKING"))
        root.bind("<Key-4>", lambda e: self.set_state("SPEAKING"))

        self.bridge = JarvisBridge(
            on_startup_status=self.on_startup_status
        )
        threading.Thread(
            target=self.start_bridge, daemon=True
        ).start()

        self.animate()

    # ------------------------------------------------------------
    # Bridge / app state
    # ------------------------------------------------------------

    def start_bridge(self):
        ok = self.bridge.startup_system()
        if self.running:
            self.root.after(0, lambda: self.bridge_status(ok))

    def bridge_status(self, ok):
        self.bridge_ready = ok
        if ok:
            self.status.config(
                text="JARVIS ONLINE • SPACE = VOICE • ENTER = TEXT"
            )
        else:
            self.status.config(
                text="JARVIS UI ONLINE • BACKEND STARTUP FAILED"
            )

    def on_startup_status(self, message):
        if not self.running:
            return
        try:
            self.root.after(
                0,
                lambda: self.status.config(text=str(message)[:90])
            )
        except Exception:
            pass

    def set_state(self, state):
        if state not in self.STATE_MODE:
            return

        previous = self.state
        self.state = state
        self.mode = self.STATE_MODE[state]

        # Every state change creates a visible, short transition burst.
        self.transition = 1.0
        self.pulse = 1.0

        if previous != state:
            self.scale_velocity *= 0.35

        try:
            self.root.after(0, self.update_labels)
        except Exception:
            pass

    def update_labels(self):
        self.capability.config(text=self.CAPABILITIES[self.state])
        self.subtext.config(text=self.SUBTEXT[self.state])

        if self.state == "STANDBY":
            self.status.config(
                text="JARVIS ONLINE • SPACE = VOICE • ENTER = TEXT"
            )
        elif self.state == "LISTENING":
            self.status.config(text="LISTENING FOR YOUR COMMAND...")
        elif self.state == "THINKING":
            self.status.config(text="THINKING...")
        elif self.state == "SPEAKING":
            self.status.config(text="JARVIS IS RESPONDING...")

    def on_text(self, text):
        self.last_text = text
        try:
            self.root.after(
                0,
                lambda: self.status.config(
                    text=f"YOU: {str(text)[:95]}"
                )
            )
        except Exception:
            pass

    def on_reply(self, reply):
        self.last_reply = reply or ""
        try:
            self.root.after(
                0,
                lambda: self.status.config(
                    text=f"JARVIS: {str(reply)[:95]}"
                )
            )
        except Exception:
            pass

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

    # ------------------------------------------------------------
    # Cinematic motion
    # ------------------------------------------------------------

    @staticmethod
    def ease_out_cubic(x):
        x = max(0.0, min(1.0, x))
        return 1.0 - (1.0 - x) ** 3

    @staticmethod
    def ease_in_out_cubic(x):
        x = max(0.0, min(1.0, x))
        if x < .5:
            return 4.0 * x * x * x
        return 1.0 - ((-2.0 * x + 2.0) ** 3) / 2.0

    def geometry(self):
        w = max(1100, self.canvas.winfo_width())
        h = max(700, self.canvas.winfo_height())
        t = time.perf_counter() - self.t0

        target = self.TARGET_SCALE[self.state]

        # The reference has a noticeably fast collapse and expansion.
        # Use different spring strengths by state.
        if self.state == "LISTENING":
            stiffness, damping = .68, .52
        elif self.state == "SPEAKING":
            stiffness, damping = .92, .48
        elif self.state == "THINKING":
            stiffness, damping = .52, .58
        else:
            stiffness, damping = .34, .64

        # A small state-specific pulse, strongest while speaking.
        if self.state == "SPEAKING":
            target += (
                .055 * math.sin(t * 8.2)
                + .020 * math.sin(t * 14.7)
            )
        elif self.state == "LISTENING":
            target += .010 * math.sin(t * 5.8)
        elif self.state == "THINKING":
            target += .018 * math.sin(t * 6.2)

        self.scale_velocity += (
            target - self.visual_scale
        ) * stiffness
        self.scale_velocity *= damping
        self.visual_scale += self.scale_velocity

        self.visual_scale = max(
            .30, min(1.12, self.visual_scale)
        )

        # Slow breathing remains visible in all states.
        breathe_amp = .014 if self.state == "STANDBY" else .009
        breathe = (
            1.0
            + breathe_amp * math.sin(t * .72)
            + .005 * math.sin(t * 1.31)
        )

        R = min(w, h) * .35 * self.visual_scale * breathe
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

        ct = math.cos(.10)
        st = math.sin(.10)

        yy = y * ct - z * st
        zz = y * st + z * ct

        perspective = 1.0 / (1.13 - zz * .15)

        return (
            cx + x * R * perspective,
            cy - yy * R * perspective,
            zz,
        )

    # ------------------------------------------------------------
    # Renderer
    # ------------------------------------------------------------

    def render(self, t):
        w, h, cx, cy, R = self.geometry()

        power = {
            "idle": .25,
            "listen": .58,
            "think": .78,
            "speak": .95,
        }[self.mode]

        base = Image.new("RGB", (w, h), (0, 1, 5))
        dots = ImageDraw.Draw(base)

        glow = Image.new(
            "RGBA", (w, h), (0, 0, 0, 0)
        )
        gd = ImageDraw.Draw(glow)

        # Soft spherical halo. It follows the exact orb scale.
        halo_strength = {
            "idle": 22,
            "listen": 27,
            "think": 32,
            "speak": 42,
        }[self.mode]

        for i in range(13, 0, -1):
            rr = R * (1.0 + i * .020)
            alpha = int(
                halo_strength * (14 - i) / 14
            )
            gd.ellipse(
                (cx - rr, cy - rr, cx + rr, cy + rr),
                fill=(0, 82, 122, alpha),
            )

        visible = []

        for p in self.particles:
            f = self.field(
                p.lon, p.lat, t, p.phase
            )

            # Continuous surface flow.
            flow = (
                math.sin(p.lat * 4 + t * .42)
                + .55 * math.sin(p.lon * 2 - t * .68)
                + .30 * math.cos(
                    p.lon * 7 + p.lat * 3
                )
            )

            p.lon += (
                .0021 * p.speed * (1.0 + .50 * f)
                + .00125 * flow
            )
            p.lat += (
                .0022
                * math.sin(
                    p.lon * 2.7 - t * .92 + p.phase
                )
                + .00085 * flow
            )

            if p.lat > math.pi / 2:
                p.lat = math.pi - p.lat
            if p.lat < -math.pi / 2:
                p.lat = -math.pi - p.lat

            x, y, z = self.project(
                p.lon, p.lat, t, R, cx, cy
            )

            # Moving luminous currents across the sphere.
            band_a = math.exp(
                -(
                    (
                        math.sin(
                            p.lon * 1.8
                            - t * 1.35
                            + p.phase
                        ) * .78
                        + math.sin(
                            p.lat * 3 + t * .58
                        )
                    ) / .29
                ) ** 2
            )

            band_b = math.exp(
                -(
                    (
                        math.sin(
                            p.lon * 3.1
                            + p.lat * 2
                            + t * 1.02
                        ) - .30
                    ) / .25
                ) ** 2
            )

            front = .18 + .82 * max(
                0.0, (z + 1.0) / 2.0
            )

            # Keep the shell readable when it is small.
            compact_boost = (
                1.0
                + .20 * (1.0 - min(
                    1.0, self.visual_scale
                ))
            )

            energy = (
                .045
                + .115 * (p.bright ** 2)
                + .16 * max(0.0, f)
                + .43 * band_a
                + .28 * band_b
                + .075 * power
                + .11 * self.pulse
            ) * front * compact_boost

            if energy < .075:
                continue

            visible.append(
                (
                    z, x, y, energy,
                    p.size, p.lon, p.lat,
                    p.phase,
                )
            )

        visible.sort(key=lambda q: q[0])

        for (
            z, x, y, energy,
            size, lon, lat, phase
        ) in visible:

            radius = max(
                1,
                int(size * (
                    .62 + 1.50 * energy
                ))
            )

            if energy > .62:
                col = (
                    int(55 + 78 * energy),
                    int(155 + 76 * energy),
                    int(190 + 58 * energy),
                )
            elif energy > .30:
                col = (
                    int(18 + 48 * energy),
                    int(102 + 92 * energy),
                    int(143 + 78 * energy),
                )
            else:
                col = (8, 58, 82)

            dots.ellipse(
                (
                    x - radius, y - radius,
                    x + radius, y + radius
                ),
                fill=col,
            )

            # Tiny directional particle tails.
            if (
                energy > .34
                and int((lon + phase) * 17) % 4 == 0
            ):
                tx = x - math.cos(
                    lon + t * .25
                ) * (1.5 + energy * 5.5)
                ty = y + math.sin(
                    lat * 2 + t * .31
                ) * (1.0 + energy * 4.0)

                dots.line(
                    (tx, ty, x, y),
                    fill=col,
                    width=1,
                )

            if energy > .60:
                rr = 1.5 + energy * 2.3
                gd.ellipse(
                    (
                        x - rr, y - rr,
                        x + rr, y + rr
                    ),
                    fill=(
                        55, 190, 235,
                        int(16 + 50 * energy)
                    ),
                )

        # During speaking, add a restrained burst around the shell.
        # This is an energy field, not a separate ribbon system.
        if self.state == "SPEAKING":
            burst = (
                .5 + .5 * math.sin(t * 7.5)
            )
            rr = R * (
                1.025
                + .025 * burst
            )

            gd.ellipse(
                (
                    cx - rr, cy - rr,
                    cx + rr, cy + rr
                ),
                outline=(
                    35, 170, 215,
                    int(15 + 18 * burst)
                ),
                width=2,
            )

        glow = glow.filter(
            ImageFilter.GaussianBlur(7)
        )

        base = Image.alpha_composite(
            base.convert("RGBA"), glow
        )

        photo = ImageTk.PhotoImage(base)

        self.canvas.delete("all")
        self.canvas.create_image(
            0, 0, image=photo, anchor="nw"
        )
        self.canvas.image = photo

    def animate(self):
        if not self.running:
            return

        self.render(
            time.perf_counter() - self.t0
        )

        self.pulse *= .925
        self.transition *= .92

        self.root.after(24, self.animate)

    def close(self):
        self.running = False

        try:
            self.bridge.shutdown()
        except Exception:
            pass

        try:
            self.root.destroy()
        except Exception:
            pass


def main():
    root = tk.Tk()
    app = JarvisV16(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()


if __name__ == "__main__":
    main()
