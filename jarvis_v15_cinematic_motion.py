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

        self.particles = [Particle() for _ in range(2100)]
        self.t0 = time.perf_counter()
        self.pulse = 0.0
        self.mode = "idle"
        self.state = "STANDBY"
        self.fullscreen = False
        self.last_text = ""
        self.last_reply = ""
        self.bridge_ready = False
        self.bridge_error = ""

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

        self.send_button = tk.Button(
            root,
            text="SEND",
            command=self.send_text,
            bg="#031019",
            fg="#8fe8ff",
            activebackground="#08212d",
            activeforeground="#d7f8ff",
            relief="flat",
            bd=0,
            font=("DejaVu Sans", 9, "bold"),
            padx=14,
            pady=5,
        )
        self.send_button.place(relx=.735, rely=.95, anchor="center")

        self.voice_button = tk.Button(
            root,
            text="VOICE",
            command=self.listen,
            bg="#031019",
            fg="#8fe8ff",
            activebackground="#08212d",
            activeforeground="#d7f8ff",
            relief="flat",
            bd=0,
            font=("DejaVu Sans", 9, "bold"),
            padx=14,
            pady=5,
        )
        self.voice_button.place(relx=.265, rely=.95, anchor="center")

        root.bind("<space>", self.listen)
        root.bind_all("<F11>", lambda e: self.toggle_fullscreen())
        root.bind("<F11>", lambda e: self.toggle_fullscreen())
        root.bind("<Escape>", lambda e: root.destroy())
        root.bind("<Key-1>", lambda e: self.set_state("STANDBY"))
        root.bind("<Key-2>", lambda e: self.set_state("LISTENING"))
        root.bind("<Key-3>", lambda e: self.set_state("THINKING"))
        root.bind("<Key-4>", lambda e: self.set_state("SPEAKING"))
        root.bind_all("<Escape>", lambda e: self.close())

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
            self.status.config(text="JARVIS ONLINE • VOICE / TEXT READY")
        else:
            self.status.config(
                text="BACKEND NOT READY • CHECK TERMINAL FOR STARTUP ERROR"
            )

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
        if not self.bridge_ready:
            self.status.config(text="JARVIS BACKEND IS STILL STARTING — CHECK TERMINAL")
            return "break"

        if self.bridge.processing:
            self.status.config(text="JARVIS IS ALREADY PROCESSING A COMMAND…")
            return "break"

        self.command.delete(0, "end")
        self.set_state("LISTENING")
        self.bridge.listen_once(
            on_state=self.set_state,
            on_text=self.on_text,
            on_reply=self.on_reply,
        )

    def send_text(self, event=None):
        text = self.command.get().strip()
        if not text:
            return "break"

        if not self.bridge_ready:
            self.status.config(text="JARVIS BACKEND IS STILL STARTING — WAIT OR CHECK TERMINAL")
            return "break"

        if self.bridge.processing:
            self.status.config(text="JARVIS IS ALREADY PROCESSING A COMMAND…")
            return "break"

        self.command.delete(0, "end")
        self.set_state("THINKING")
        self.bridge.process_text(
            text,
            on_state=self.set_state,
            on_reply=self.on_reply,
        )
        return "break"

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def geometry(self):
        w = max(1100, self.canvas.winfo_width())
        h = max(700, self.canvas.winfo_height())
        t = time.perf_counter() - self.t0
        breathe = 1 + .018 * math.sin(t * .72) + .009 * math.sin(t * 1.31)
        R = min(w, h) * .35 * breathe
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

        # The animation is deliberately much more active than V13:
        # rotating surface currents + orbiting energy bands + scan sweep
        # + breathing core + expanding pulse rings.
        power = {
            "idle": .28,
            "listen": .78,
            "think": 1.25,
            "speak": 1.05,
        }[self.mode]

        speed = {
            "idle": 1.0,
            "listen": 1.55,
            "think": 2.15,
            "speak": 1.75,
        }[self.mode]

        base = Image.new("RGB", (w, h), (0, 1, 5))
        dots = ImageDraw.Draw(base)
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)

        # ------------------------------------------------------------
        # BREATHING ATMOSPHERE
        # ------------------------------------------------------------
        breath = 1.0 + .035 * math.sin(t * 1.55 * speed) + .018 * math.sin(t * 3.1)
        halo_r = R * (1.02 + .035 * math.sin(t * 1.25))

        for i in range(28, 0, -1):
            rr = halo_r * (1.0 + i * .010)
            a = int((30 - i) * (1.4 + power * 1.8))
            gd.ellipse(
                (cx - rr, cy - rr, cx + rr, cy + rr),
                fill=(0, 95, 145, max(1, a))
            )

        # ------------------------------------------------------------
        # CORE: multiple breathing rings
        # ------------------------------------------------------------
        core = R * (.018 + .008 * math.sin(t * 2.7 * speed))
        for k in range(4):
            rr = core * (2.2 + k * 1.9 + .55 * math.sin(t * 2.0 + k))
            gd.ellipse(
                (cx-rr, cy-rr, cx+rr, cy+rr),
                outline=(70, 205, 245, int(18 + power * 20)),
                width=1
            )

        gd.ellipse(
            (cx-core, cy-core, cx+core, cy+core),
            fill=(65, 190, 235, int(80 + power * 55))
        )

        # ------------------------------------------------------------
        # EXPANDING PULSE RINGS — strong visual response to activity
        # ------------------------------------------------------------
        for k in range(3):
            phase = (t * (.34 + .10 * power) + k / 3.0) % 1.0
            rr = R * (.30 + phase * .78)
            alpha = int((1.0 - phase) * (58 + power * 70))
            gd.ellipse(
                (cx-rr, cy-rr, cx+rr, cy+rr),
                outline=(35, 175, 225, max(0, alpha)),
                width=1
            )

        # ------------------------------------------------------------
        # PARTICLE GLOBE
        # ------------------------------------------------------------
        visible = []

        for p in self.particles:
            f = (
                .36 * math.sin(p.lon * 2 - t * .44 * speed + p.phase)
                + .27 * math.sin(p.lon * 5 + p.lat * 3 + t * .72 * speed)
                + .21 * math.cos(p.lon * 9 - p.lat * 4 - t * .55 + p.phase)
                + .16 * math.sin(p.lon * 13 + p.lat * 8 + t * .95)
            )

            flow = (
                math.sin(p.lat * 4 + t * .72 * speed)
                + .65 * math.sin(p.lon * 2 - t * 1.05 * speed)
                + .42 * math.cos(p.lon * 7 + p.lat * 3 - t * .45)
            )

            p.lon += .0030 * p.speed * speed * (1 + .50 * f) + .0018 * flow
            p.lat += (
                .0030 * math.sin(
                    p.lon * 2.7 - t * 1.15 * speed + p.phase
                )
                + .0012 * flow
            )

            if p.lat > math.pi / 2:
                p.lat = math.pi - p.lat
            if p.lat < -math.pi / 2:
                p.lat = -math.pi - p.lat

            x, y, z = self.project(p.lon, p.lat, t * speed, R * breath, cx, cy)

            # Fast-moving luminous surface waves.
            wave1 = math.exp(-(
                (
                    math.sin(p.lon * 2.0 - t * 1.9 * speed + p.phase) * .78
                    + math.sin(p.lat * 3.4 + t * 1.0) * .42
                ) / .22
            ) ** 2)

            wave2 = math.exp(-(
                (
                    math.sin(p.lon * 4.2 + p.lat * 2.2 + t * 1.45 * speed)
                    - .20
                ) / .19
            ) ** 2)

            front = .18 + .82 * max(0, (z + 1) / 2)

            e = (
                .045
                + .12 * (p.bright ** 2)
                + .18 * max(0, f)
                + .72 * wave1
                + .48 * wave2
                + .10 * power
                + .16 * self.pulse
            ) * front

            if e < .075:
                continue

            visible.append(
                (z, x, y, e, p.size, p.lon, p.lat, p.phase)
            )

        visible.sort(key=lambda q: q[0])

        for z, x, y, e, size, lon, lat, phase in visible:
            r = max(1, int(size * (.65 + 1.8 * e)))

            if e > .72:
                col = (
                    min(255, int(65 + 115 * e)),
                    min(255, int(165 + 85 * e)),
                    min(255, int(205 + 50 * e))
                )
            elif e > .32:
                col = (
                    int(15 + 65 * e),
                    int(90 + 115 * e),
                    int(135 + 100 * e)
                )
            else:
                col = (7, 58, 82)

            # Directional trails make the surface visibly flow.
            if e > .22:
                dx = math.cos(lon + t * .55 * speed)
                dy = math.sin(lat * 2.0 + t * .65 * speed)
                trail = 3 + e * (9 + 8 * power)
                dots.line(
                    (x - dx * trail, y - dy * trail, x, y),
                    fill=col,
                    width=1
                )

            dots.ellipse((x-r, y-r, x+r, y+r), fill=col)

            if e > .52:
                rr = 2 + e * 3.5
                gd.ellipse(
                    (x-rr, y-rr, x+rr, y+rr),
                    fill=(55, 200, 240, int(20 + 70 * e))
                )

        # ------------------------------------------------------------
        # ORBITAL ENERGY RIBBONS
        # ------------------------------------------------------------
        for j in range(14):
            pts = []
            offset = j * (math.tau / 14)

            for k in range(72):
                q = k / 71.0

                lon = (
                    offset
                    + q * (2.9 + .45 * math.sin(j))
                    + t * (.52 + .055 * math.sin(j * 1.7)) * speed
                    + .20 * math.sin(q * 12 - t * 1.3 + j)
                )

                lat = (
                    -.66
                    + q * 1.30
                    + .20 * math.sin(q * 8 + j * 1.9 + t * 1.15 * speed)
                    + .07 * math.sin(q * 19 - t * 1.8)
                )

                px, py, pz = self.project(
                    lon, lat, t * .22, R * 1.008, cx, cy
                )

                # Break the ribbons into animated dashes.
                dash = int(q * 36 + j * 3 + t * 9 * speed) % 8
                if pz > -.42 and dash not in (0, 1, 2):
                    pts.append((px, py))

            if len(pts) > 8:
                gd.line(
                    pts,
                    fill=(45, 180, 225, int(18 + power * 18)),
                    width=1,
                    joint="curve"
                )

        # ------------------------------------------------------------
        # EQUATORIAL FAST FLOW
        # ------------------------------------------------------------
        for j in range(9):
            pts = []
            for k in range(55):
                q = k / 54.0
                lon = (
                    q * math.tau
                    + j * .13
                    + t * (.75 + j * .035) * speed
                )
                lat = (
                    -.06
                    + .055 * math.sin(q * 12 + j + t * 2.2 * speed)
                    + .035 * math.sin(q * 27 - t * 3.1)
                )

                px, py, pz = self.project(
                    lon, lat, t * speed, R * (1.01 + j*.001), cx, cy
                )

                if pz > -.25 and (k + int(t * 8)) % 5 not in (0, 1):
                    pts.append((px, py))

            if len(pts) > 5:
                gd.line(
                    pts,
                    fill=(65, 205, 240, int(15 + power * 20)),
                    width=1,
                    joint="curve"
                )

        # ------------------------------------------------------------
        # ROTATING SCAN ARC
        # ------------------------------------------------------------
        scan_angle = t * (1.1 + .5 * power)
        for radius_factor, width, alpha in (
            (.98, 2, 75),
            (.93, 1, 45),
        ):
            pts = []
            for q in range(55):
                a = scan_angle - .75 + q * 1.5 / 54
                rr = R * radius_factor
                px = cx + math.cos(a) * rr
                py = cy + math.sin(a) * rr * .72
                pts.append((px, py))
            gd.line(
                pts,
                fill=(75, 210, 245, int(alpha * (.75 + power*.35))),
                width=width
            )

        # ------------------------------------------------------------
        # SMALL ORBITING NODES
        # ------------------------------------------------------------
        for j in range(10):
            a = t * (0.35 + j*.025) + j * math.tau/10
            rr = R * (.72 + .08 * math.sin(t*1.7+j))
            px = cx + math.cos(a) * rr
            py = cy + math.sin(a) * rr * .60
            node_r = 2.0 + 1.5 * (.5 + .5*math.sin(t*3+j))

            gd.ellipse(
                (px-node_r, py-node_r, px+node_r, py+node_r),
                fill=(90, 220, 250, int(75 + power*60))
            )

        # Soft final bloom.
        glow = glow.filter(ImageFilter.GaussianBlur(6))
        base = Image.alpha_composite(base.convert("RGBA"), glow)

        photo = ImageTk.PhotoImage(base)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=photo, anchor="nw")
        self.canvas.image = photo

    def animate(self):
        self.render(time.perf_counter() - self.t0)
        self.pulse *= .955
        self.root.after(28, self.animate)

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
