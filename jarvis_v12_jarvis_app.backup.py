import math
import random
import time
import threading
import tkinter as tk

from PIL import Image, ImageDraw, ImageFilter, ImageTk

from jarvis_bridge import JarvisBridge


class Particle:
    def __init__(self):
        self.lon = random.uniform(-math.pi, math.pi)
        self.lat = random.uniform(-math.pi / 2, math.pi / 2)

        self.phase = random.uniform(0, math.pi * 2)
        self.speed = random.uniform(0.65, 1.45)
        self.size = random.choice([1, 1, 1, 2, 2, 3])
        self.bright = random.uniform(0.55, 1.0)


class JarvisV12:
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

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("JARVIS")

        try:
            self.root.state("zoomed")
        except Exception:
            self.root.geometry("1600x900")

        self.root.configure(bg="#020508")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.canvas = tk.Canvas(
            self.root,
            bg="#020508",
            highlightthickness=0,
            bd=0
        )
        self.canvas.pack(fill="both", expand=True)

        # ---------------------------------------------------------
        # STATE
        # ---------------------------------------------------------

        self.state = "STANDBY"
        self.mode = "idle"

        self.visual_scale = 1.0
        self.scale_velocity = 0.0

        self.motion_energy = 0.0
        self.motion_target = 0.0

        self.state_started = time.perf_counter()
        self.motion_burst = 0.0

        self.pulse = 0.0

        self.t0 = time.perf_counter()

        # These are deliberately different for each state.
        #
        # STANDBY   = large calm sphere
        # LISTENING = hard compression
        # THINKING  = compressed but active
        # SPEAKING  = strong expansion
        self.scale_targets = {
            "STANDBY": 1.00,
            "LISTENING": 0.48,
            "THINKING": 0.55,
            "SPEAKING": 1.12,
        }

        # ---------------------------------------------------------
        # PARTICLES
        # ---------------------------------------------------------

        self.particles = [
            Particle()
            for _ in range(3400)
        ]

        # ---------------------------------------------------------
        # UI
        # ---------------------------------------------------------

        self.title_text = self.canvas.create_text(
            0,
            0,
            text="J A R V I S",
            fill="#b9f8ff",
            font=("DejaVu Sans", 22, "bold"),
            anchor="center",
        )

        self.state_text = self.canvas.create_text(
            0,
            0,
            text="STANDBY",
            fill="#ffffff",
            font=("DejaVu Sans", 11, "bold"),
            anchor="center",
        )

        self.capability_text = self.canvas.create_text(
            0,
            0,
            text=self.CAPABILITIES["STANDBY"],
            fill="#77eaff",
            font=("DejaVu Sans", 10),
            anchor="center",
        )

        self.subtext = self.canvas.create_text(
            0,
            0,
            text=self.SUBTEXT["STANDBY"],
            fill="#6c8790",
            font=("DejaVu Sans", 8),
            anchor="center",
        )

        # ---------------------------------------------------------
        # COMMAND ENTRY
        # ---------------------------------------------------------

        self.entry = tk.Entry(
            self.root,
            bg="#071116",
            fg="#c9fbff",
            insertbackground="#c9fbff",
            relief="flat",
            bd=0,
            font=("DejaVu Sans", 12),
            justify="center",
        )

        self.entry.place(
            relx=0.5,
            rely=0.93,
            relwidth=0.42,
            height=38,
            anchor="center"
        )

        self.entry.bind("<Return>", self.send_text)

        # ---------------------------------------------------------
        # KEYBOARD
        # ---------------------------------------------------------

        self.root.bind("<space>", self.listen)
        self.root.bind("<F11>", self.toggle_fullscreen)
        self.root.bind("<Escape>", lambda e: self.close())

        self.root.bind("1", lambda e: self.set_state("STANDBY"))
        self.root.bind("2", lambda e: self.set_state("LISTENING"))
        self.root.bind("3", lambda e: self.set_state("THINKING"))
        self.root.bind("4", lambda e: self.set_state("SPEAKING"))

        # ---------------------------------------------------------
        # BRIDGE
        # ---------------------------------------------------------

        self.bridge = None
        self.bridge_thread = None

        self.start_bridge()

        # ---------------------------------------------------------
        # START ANIMATION
        # ---------------------------------------------------------

        self.animate()

    # =============================================================
    # BRIDGE
    # =============================================================

    def start_bridge(self):
        def worker():
            try:
                self.bridge = JarvisBridge()
                self.bridge.startup_system()

            except Exception as exc:
                print("JARVIS bridge startup error:", exc)

        self.bridge_thread = threading.Thread(
            target=worker,
            daemon=True
        )
        self.bridge_thread.start()

    # =============================================================
    # STATE
    # =============================================================

    def set_state(self, state):
        if state not in self.STATE_MODE:
            return

        previous = self.state

        self.state = state
        self.mode = self.STATE_MODE[state]

        self.state_started = time.perf_counter()

        # Every state change creates a short physical burst.
        self.motion_burst = 1.0
        self.pulse = 1.0

        if state == "STANDBY":
            self.motion_target = 0.12

        elif state == "LISTENING":
            self.motion_target = 0.72

        elif state == "THINKING":
            self.motion_target = 0.55

        elif state == "SPEAKING":
            self.motion_target = 1.0

        self.root.after(0, self.update_labels)

    def update_labels(self):
        self.canvas.itemconfig(
            self.state_text,
            text=self.state
        )

        self.canvas.itemconfig(
            self.capability_text,
            text=self.CAPABILITIES[self.state]
        )

        self.canvas.itemconfig(
            self.subtext,
            text=self.SUBTEXT[self.state]
        )

    # =============================================================
    # GEOMETRY / MOTION
    # =============================================================

    def geometry(self):
        w = max(1100, self.canvas.winfo_width())
        h = max(700, self.canvas.winfo_height())

        t = time.perf_counter() - self.t0
        age = time.perf_counter() - self.state_started

        # ---------------------------------------------------------
        # NORMAL BREATHING
        # ---------------------------------------------------------

        breathe = (
            1.0
            + 0.015 * math.sin(t * 0.72)
            + 0.008 * math.sin(t * 1.31)
        )

        # ---------------------------------------------------------
        # STATE TARGET
        # ---------------------------------------------------------

        target = self.scale_targets.get(
            self.state,
            1.0
        )

        # ---------------------------------------------------------
        # LISTENING
        #
        # Fast inward contraction.
        # ---------------------------------------------------------

        if self.state == "LISTENING":

            target += (
                0.018 * math.sin(t * 8.0)
                + 0.010 * math.sin(t * 13.0)
            )

            # Small repeated listening contractions.
            target += 0.025 * (
                0.5 + 0.5 * math.sin(t * 4.8)
            )

        # ---------------------------------------------------------
        # THINKING
        #
        # Smaller sphere with flowing energy.
        # ---------------------------------------------------------

        elif self.state == "THINKING":

            target += (
                0.025 * math.sin(t * 3.8)
                + 0.012 * math.sin(t * 7.4)
            )

        # ---------------------------------------------------------
        # SPEAKING
        #
        # Strong outward expansion.
        # ---------------------------------------------------------

        elif self.state == "SPEAKING":

            target += (
                0.065 * math.sin(t * 7.5)
                + 0.035 * math.sin(t * 13.5)
                + 0.018 * math.sin(t * 19.0)
            )

        # ---------------------------------------------------------
        # SPRING PHYSICS
        # ---------------------------------------------------------

        difference = target - self.visual_scale

        self.scale_velocity += difference * 0.42
        self.scale_velocity *= 0.58

        self.visual_scale += self.scale_velocity

        self.visual_scale = max(
            0.42,
            min(1.25, self.visual_scale)
        )

        # ---------------------------------------------------------
        # MOTION ENERGY
        # ---------------------------------------------------------

        motion_difference = (
            self.motion_target - self.motion_energy
        )

        self.motion_energy += motion_difference * 0.18

        # Burst fades rapidly.
        self.motion_burst *= 0.91

        # ---------------------------------------------------------
        # STATE-SPECIFIC OUTER MOTION
        # ---------------------------------------------------------

        if self.state == "STANDBY":

            motion_breath = (
                1.0
                + 0.012 * math.sin(t * 0.8)
            )

        elif self.state == "LISTENING":

            motion_breath = (
                1.0
                + 0.035 * math.sin(t * 5.5)
                + 0.015 * math.sin(t * 11.0)
            )

        elif self.state == "THINKING":

            motion_breath = (
                1.0
                + 0.045 * math.sin(t * 3.2)
                + 0.018 * math.sin(t * 8.0)
            )

        else:

            motion_breath = (
                1.0
                + 0.075 * math.sin(t * 6.8)
                + 0.032 * math.sin(t * 14.0)
                + 0.015 * math.sin(t * 22.0)
            )

        # ---------------------------------------------------------
        # FINAL RADIUS
        # ---------------------------------------------------------

        R = (
            min(w, h)
            * 0.35
            * breathe
            * self.visual_scale
            * motion_breath
        )

        return (
            w,
            h,
            w * 0.50,
            h * 0.48,
            R
        )

    # =============================================================
    # PARTICLE FIELD
    # =============================================================

    def project_particle(
        self,
        p,
        R,
        cx,
        cy,
        t,
        index
    ):
        # ---------------------------------------------------------
        # State deformation
        # ---------------------------------------------------------

        if self.state == "LISTENING":

            compression = 0.88

            flow_strength = 0.75

        elif self.state == "THINKING":

            compression = 0.93

            flow_strength = 1.15

        elif self.state == "SPEAKING":

            compression = 1.05

            flow_strength = 1.55

        else:

            compression = 1.0

            flow_strength = 1.0

        # ---------------------------------------------------------
        # Base coordinates
        # ---------------------------------------------------------

        lon = p.lon
        lat = p.lat

        # ---------------------------------------------------------
        # Flow field
        # ---------------------------------------------------------

        flow = (
            math.sin(
                lat * 4.0
                + t * 0.42
            )
            + 0.55 * math.sin(
                lon * 2.0
                - t * 0.68
            )
            + 0.30 * math.cos(
                lon * 7.0
                + lat * 3.0
            )
        )

        # More energetic flow during speech.
        flow *= flow_strength

        lon += (
            0.0024
            * p.speed
            * (1.0 + 0.55 * flow)
        )

        lon += (
            0.0015
            * flow
        )

        lat += (
            0.0026
            * math.sin(
                p.lon * 2.7
                - t * 0.92
                + p.phase
            )
        )

        lat += 0.0010 * flow

        # ---------------------------------------------------------
        # Fine holographic deformation
        # ---------------------------------------------------------

        deformation = (
            0.025
            * math.sin(
                lon * 8.0
                + lat * 5.0
                + t * 1.8
                + p.phase
            )
        )

        if self.state == "SPEAKING":
            deformation *= 1.8

        elif self.state == "LISTENING":
            deformation *= 0.65

        # ---------------------------------------------------------
        # Sphere
        # ---------------------------------------------------------

        x3 = (
            math.cos(lat)
            * math.cos(lon)
        )

        y3 = (
            math.sin(lat)
        )

        z3 = (
            math.cos(lat)
            * math.sin(lon)
        )

        # Apply deformation.
        x3 *= compression + deformation
        y3 *= compression + deformation * 0.7
        z3 *= compression + deformation

        # ---------------------------------------------------------
        # Rotation
        # ---------------------------------------------------------

        rotation_speed = 0.14

        if self.state == "THINKING":
            rotation_speed = 0.22

        elif self.state == "SPEAKING":
            rotation_speed = 0.38

        elif self.state == "LISTENING":
            rotation_speed = 0.25

        angle = t * rotation_speed

        rx = (
            x3 * math.cos(angle)
            - z3 * math.sin(angle)
        )

        rz = (
            x3 * math.sin(angle)
            + z3 * math.cos(angle)
        )

        ry = y3

        # ---------------------------------------------------------
        # Perspective
        # ---------------------------------------------------------

        depth = (rz + 1.0) * 0.5

        scale = 0.68 + depth * 0.42

        sx = cx + rx * R * scale
        sy = cy - ry * R * scale

        return sx, sy, depth

    # =============================================================
    # DRAW HOLOGRAM
    # =============================================================

    def draw_hologram(self):
        w, h, cx, cy, R = self.geometry()

        t = time.perf_counter() - self.t0

        # ---------------------------------------------------------
        # Glow layer
        # ---------------------------------------------------------

        glow = Image.new(
            "RGBA",
            (w, h),
            (0, 0, 0, 0)
        )

        gd = ImageDraw.Draw(glow)

        # Main soft aura.
        aura_strength = 28

        if self.state == "LISTENING":
            aura_strength = 22

        elif self.state == "THINKING":
            aura_strength = 30

        elif self.state == "SPEAKING":
            aura_strength = 48

        for i in range(5):
            rr = R * (
                0.92
                + i * 0.065
            )

            alpha = int(
                aura_strength
                * (1.0 - i / 5.5)
            )

            gd.ellipse(
                (
                    cx - rr,
                    cy - rr,
                    cx + rr,
                    cy + rr
                ),
                fill=(30, 210, 255, alpha)
            )

        glow = glow.filter(
            ImageFilter.GaussianBlur(24)
        )

        # ---------------------------------------------------------
        # Particle layer
        # ---------------------------------------------------------

        layer = Image.new(
            "RGBA",
            (w, h),
            (0, 0, 0, 0)
        )

        d = ImageDraw.Draw(layer)

        particle_count = len(self.particles)

        # Draw particles.
        for index, p in enumerate(self.particles):

            sx, sy, depth = self.project_particle(
                p,
                R,
                cx,
                cy,
                t,
                index
            )

            # Ignore off-screen particles.
            if (
                sx < -10
                or sx > w + 10
                or sy < -10
                or sy > h + 10
            ):
                continue

            # Front particles brighter.
            brightness = (
                0.25
                + depth * 0.95
            )

            brightness *= p.bright

            # State brightness.
            if self.state == "LISTENING":
                brightness *= 0.82

            elif self.state == "THINKING":
                brightness *= 1.08

            elif self.state == "SPEAKING":
                brightness *= (
                    1.18
                    + 0.18 * math.sin(
                        t * 9.0
                        + p.phase
                    )
                )

            brightness = max(
                0.05,
                min(1.0, brightness)
            )

            size = p.size

            if self.state == "SPEAKING":
                size *= (
                    1.0
                    + 0.35 * depth
                )

            elif self.state == "LISTENING":
                size *= 0.90

            alpha = int(
                55
                + 185 * brightness
            )

            alpha = max(
                20,
                min(245, alpha)
            )

            # Slight cyan-white particle variation.
            if brightness > 0.82:
                fill = (
                    175,
                    245,
                    255,
                    alpha
                )
            else:
                fill = (
                    65,
                    200,
                    235,
                    alpha
                )

            d.ellipse(
                (
                    sx - size,
                    sy - size,
                    sx + size,
                    sy + size
                ),
                fill=fill
            )

        # ---------------------------------------------------------
        # MOVING ENERGY BANDS
        # ---------------------------------------------------------

        self.draw_energy_bands(
            d,
            cx,
            cy,
            R,
            t
        )

        # ---------------------------------------------------------
        # COMPOSITE
        # ---------------------------------------------------------

        glow.alpha_composite(layer)

        return glow

    # =============================================================
    # ENERGY BANDS
    # =============================================================

    def draw_energy_bands(
        self,
        draw,
        cx,
        cy,
        R,
        t
    ):
        # ---------------------------------------------------------
        # Energy strength
        # ---------------------------------------------------------

        if self.state == "STANDBY":
            strength = 0.55

        elif self.state == "LISTENING":
            strength = 0.42

        elif self.state == "THINKING":
            strength = 0.70

        else:
            strength = 1.25

        # ---------------------------------------------------------
        # Large broken ribbons
        # ---------------------------------------------------------

        ribbon_count = 11

        for ribbon in range(ribbon_count):

            phase = (
                ribbon
                * (math.pi * 2 / ribbon_count)
            )

            points = []

            for i in range(95):

                u = i / 94.0

                angle = (
                    u * math.pi * 2
                    + phase
                    + t * (
                        0.28
                        + ribbon * 0.006
                    )
                )

                wave = (
                    math.sin(
                        angle * 2.2
                        + t * 1.2
                    )
                    * 0.06
                )

                wave += (
                    math.sin(
                        angle * 5.0
                        - t * 0.8
                        + ribbon
                    )
                    * 0.025
                )

                # State deformation.
                if self.state == "LISTENING":
                    radius_factor = (
                        0.78
                        + wave
                    )

                elif self.state == "THINKING":
                    radius_factor = (
                        0.90
                        + wave
                    )

                elif self.state == "SPEAKING":
                    radius_factor = (
                        1.03
                        + wave
                        + 0.025 * math.sin(
                            t * 10.0
                            + ribbon
                        )
                    )

                else:
                    radius_factor = (
                        0.96
                        + wave
                    )

                radius = R * radius_factor

                x = (
                    cx
                    + math.cos(angle)
                    * radius
                )

                y = (
                    cy
                    + math.sin(angle)
                    * radius
                    * 0.42
                )

                points.append((x, y))

            # Broken segments.
            segment_size = 7

            for start in range(
                0,
                len(points) - segment_size,
                segment_size * 2
            ):

                segment = points[
                    start:
                    start + segment_size
                ]

                if len(segment) < 2:
                    continue

                alpha = int(
                    28
                    + 38 * strength
                )

                width = 1

                if self.state == "SPEAKING":
                    width = 2

                draw.line(
                    segment,
                    fill=(
                        70,
                        215,
                        255,
                        alpha
                    ),
                    width=width
                )

        # ---------------------------------------------------------
        # SECONDARY FRAGMENTED FLOW
        # ---------------------------------------------------------

        secondary_count = 22

        for ribbon in range(secondary_count):

            phase = (
                ribbon
                * (math.pi * 2 / secondary_count)
            )

            points = []

            for i in range(34):

                u = i / 33.0

                angle = (
                    phase
                    + u * 1.35
                    + t * 0.45
                )

                radius = (
                    R
                    * (
                        0.68
                        + 0.15 * math.sin(
                            u * 7.0
                            + phase
                            + t
                        )
                    )
                )

                x = (
                    cx
                    + math.cos(angle)
                    * radius
                )

                y = (
                    cy
                    + math.sin(angle)
                    * radius
                    * 0.50
                )

                points.append((x, y))

            for i in range(
                0,
                len(points) - 3,
                5
            ):

                if (
                    (i + ribbon) % 3
                    == 0
                ):
                    continue

                segment = points[
                    i:i + 3
                ]

                alpha = int(
                    18
                    + 30 * strength
                )

                draw.line(
                    segment,
                    fill=(
                        60,
                        190,
                        240,
                        alpha
                    ),
                    width=1
                )

    # =============================================================
    # ANIMATION
    # =============================================================

    def animate(self):
        try:
            w = self.canvas.winfo_width()
            h = self.canvas.winfo_height()

            if w < 100 or h < 100:
                self.root.after(
                    30,
                    self.animate
                )
                return

            # -----------------------------------------------------
            # Update particles
            # -----------------------------------------------------

            t = time.perf_counter() - self.t0

            for p in self.particles:

                flow = (
                    math.sin(
                        p.lat * 4.0
                        + t * 0.42
                    )
                    + 0.55 * math.sin(
                        p.lon * 2.0
                        - t * 0.68
                    )
                )

                p.lon += (
                    0.0012
                    * p.speed
                    * (
                        1.0
                        + 0.25 * flow
                    )
                )

                p.lat += (
                    0.0010
                    * math.sin(
                        p.lon * 2.7
                        - t * 0.9
                        + p.phase
                    )
                )

                # Keep longitude bounded.
                if p.lon > math.pi:
                    p.lon -= math.pi * 2

                elif p.lon < -math.pi:
                    p.lon += math.pi * 2

                # Keep latitude bounded.
                if p.lat > math.pi / 2:
                    p.lat = math.pi / 2

                elif p.lat < -math.pi / 2:
                    p.lat = -math.pi / 2

            # -----------------------------------------------------
            # Pulse decay
            # -----------------------------------------------------

            self.pulse *= 0.90

            # -----------------------------------------------------
            # Render
            # -----------------------------------------------------

            image = self.draw_hologram()

            photo = ImageTk.PhotoImage(
                image
            )

            self.canvas.delete(
                "hologram"
            )

            self.canvas.create_image(
                w * 0.5,
                h * 0.48,
                image=photo,
                anchor="center",
                tags="hologram"
            )

            self.canvas.image = photo

            # -----------------------------------------------------
            # UI positioning
            # -----------------------------------------------------

            self.canvas.coords(
                self.title_text,
                w * 0.5,
                h * 0.075
            )

            self.canvas.coords(
                self.state_text,
                w * 0.5,
                h * 0.875
            )

            self.canvas.coords(
                self.capability_text,
                w * 0.5,
                h * 0.90
            )

            self.canvas.coords(
                self.subtext,
                w * 0.5,
                h * 0.925
            )

        except Exception as exc:
            print(
                "Animation error:",
                exc
            )

        self.root.after(
            16,
            self.animate
        )

    # =============================================================
    # VOICE
    # =============================================================

    def listen(self, event=None):
        if self.bridge is None:
            return

        def worker():
            try:
                self.bridge.listen_once(
                    on_state=self.set_state,
                    on_text=self.show_user_text,
                    on_reply=self.show_reply,
                )

            except Exception as exc:
                print(
                    "Listen error:",
                    exc
                )

                self.root.after(
                    0,
                    lambda: self.set_state(
                        "STANDBY"
                    )
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    # =============================================================
    # TEXT COMMAND
    # =============================================================

    def send_text(self, event=None):
        text = self.entry.get().strip()

        if not text:
            return

        self.entry.delete(
            0,
            tk.END
        )

        self.show_user_text(text)

        if self.bridge is None:
            return

        def worker():
            try:
                self.bridge.process_text(
                    text,
                    on_state=self.set_state,
                    on_reply=self.show_reply,
                )

            except Exception as exc:
                print(
                    "Command error:",
                    exc
                )

                self.root.after(
                    0,
                    lambda: self.set_state(
                        "STANDBY"
                    )
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    # =============================================================
    # DISPLAY RESPONSE
    # =============================================================

    def show_user_text(self, text):
        self.root.after(
            0,
            lambda: self.canvas.itemconfig(
                self.subtext,
                text=text[:100]
            )
        )

    def show_reply(self, reply):
        def update():
            self.canvas.itemconfig(
                self.subtext,
                text=str(reply)[:120]
            )

        self.root.after(
            0,
            update
        )

    # =============================================================
    # FULLSCREEN
    # =============================================================

    def toggle_fullscreen(self, event=None):
        current = self.root.attributes(
            "-fullscreen"
        )

        self.root.attributes(
            "-fullscreen",
            not current
        )

    # =============================================================
    # CLOSE
    # =============================================================

    def close(self):
        try:
            if self.bridge is not None:
                self.bridge.shutdown()

        except Exception as exc:
            print(
                "Bridge shutdown error:",
                exc
            )

        try:
            self.root.destroy()

        except Exception:
            pass

    # =============================================================
    # RUN
    # =============================================================

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = JarvisV12()
    app.run()
