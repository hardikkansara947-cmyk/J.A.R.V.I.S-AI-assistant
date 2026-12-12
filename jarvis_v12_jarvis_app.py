#!/usr/bin/env python3

import math
import random
import time
import threading
import tkinter as tk

from PIL import Image, ImageDraw, ImageFilter, ImageTk

from jarvis_bridge import JarvisBridge


random.seed(41)


# ============================================================
# PARTICLE
# ============================================================

class Particle:

    __slots__ = (
        "lon",
        "lat",
        "phase",
        "speed",
        "size",
        "bright",
    )

    def __init__(self):

        self.lon = random.random() * math.tau
        self.lat = math.asin(random.uniform(-1, 1))

        self.phase = random.random() * math.tau

        self.speed = random.uniform(.35, 1.15)

        self.size = random.choice(
            [1, 1, 1, 1, 1, 2]
        )

        self.bright = random.random()


# ============================================================
# JARVIS
# ============================================================

class JarvisV12:

    STATE_MODE = {

        "STANDBY": "idle",
        "LISTENING": "listen",
        "THINKING": "think",
        "SPEAKING": "speak",
    }

    CAPABILITIES = {

        "STANDBY":
            "HEY JARVIS",

        "LISTENING":
            "LISTENING",

        "THINKING":
            "THINK • UNDERSTAND • PLAN",

        "SPEAKING":
            "OPERATION RUNNING",
    }

    SUBTEXT = {

        "STANDBY":
            "YOUR AI COMPUTER ASSISTANT",

        "LISTENING":
            "I'M LISTENING",

        "THINKING":
            "PROCESSING YOUR COMMAND",

        "SPEAKING":
            "HANDLING YOUR REQUEST",
    }


    # ========================================================
    # INIT
    # ========================================================

    def __init__(self, root):

        self.root = root

        root.title("JARVIS")

        root.configure(
            bg="#000106"
        )

        try:
            root.state("zoomed")
        except Exception:
            root.geometry("1600x900")


        self.canvas = tk.Canvas(
            root,
            bg="#000106",
            bd=0,
            highlightthickness=0
        )

        self.canvas.pack(
            fill="both",
            expand=True
        )


        # ----------------------------------------------------
        # PARTICLES
        # ----------------------------------------------------

        self.particles = [
            Particle()
            for _ in range(3400)
        ]


        # ----------------------------------------------------
        # TIME
        # ----------------------------------------------------

        self.t0 = time.perf_counter()


        # ----------------------------------------------------
        # STATE
        # ----------------------------------------------------

        self.state = "STANDBY"
        self.mode = "idle"

        self.pulse = 0.0

        self.fullscreen = False

        self.last_text = ""
        self.last_reply = ""

        self.bridge_ready = False


        # ----------------------------------------------------
        # CINEMATIC MOTION
        # ----------------------------------------------------

        self.visual_scale = 1.0

        self.scale_velocity = 0.0

        self.scale_targets = {

            "STANDBY":
                1.00,

            "LISTENING":
                0.47,

            "THINKING":
                0.54,

            "SPEAKING":
                1.16,
        }


        # ----------------------------------------------------
        # STATE TRANSITION
        # ----------------------------------------------------

        self.transition_from = 1.0
        self.transition_start = time.perf_counter()

        self.last_state_change = time.perf_counter()


        # ====================================================
        # UI
        # ====================================================

        self.header = tk.Label(

            root,

            text="J A R V I S",

            bg="#000106",

            fg="#79dfff",

            font=(
                "DejaVu Sans",
                15,
                "bold"
            )
        )

        self.header.place(
            relx=.5,
            rely=.035,
            anchor="center"
        )


        self.capability = tk.Label(

            root,

            text=self.CAPABILITIES["STANDBY"],

            bg="#000106",

            fg="#b7ecff",

            font=(
                "DejaVu Sans",
                27,
                "bold"
            )
        )

        self.capability.place(
            relx=.5,
            rely=.095,
            anchor="center"
        )


        self.subtext = tk.Label(

            root,

            text=self.SUBTEXT["STANDBY"],

            bg="#000106",

            fg="#4e8da5",

            font=(
                "DejaVu Sans",
                10
            )
        )

        self.subtext.place(
            relx=.5,
            rely=.135,
            anchor="center"
        )


        self.status = tk.Label(

            root,

            text="STANDBY • PRESS SPACE OR SAY HEY JARVIS",

            bg="#000106",

            fg="#4d8ca4",

            font=(
                "DejaVu Sans",
                9
            )
        )

        self.status.place(
            relx=.5,
            rely=.91,
            anchor="center"
        )


        self.command = tk.Entry(

            root,

            bg="#02070c",

            fg="#b9efff",

            insertbackground="#b9efff",

            relief="flat",

            font=(
                "DejaVu Sans",
                11
            ),

            justify="center"
        )

        self.command.place(

            relx=.5,

            rely=.95,

            anchor="center",

            relwidth=.42
        )

        self.command.bind(
            "<Return>",
            self.send_text
        )


        # ====================================================
        # KEYBOARD
        # ====================================================

        root.bind(
            "<space>",
            self.listen
        )

        root.bind(
            "<F11>",
            lambda e:
            self.toggle_fullscreen()
        )

        root.bind(
            "<Escape>",
            lambda e:
            self.close()
        )


        # Debug state controls

        root.bind(
            "<Key-1>",
            lambda e:
            self.set_state("STANDBY")
        )

        root.bind(
            "<Key-2>",
            lambda e:
            self.set_state("LISTENING")
        )

        root.bind(
            "<Key-3>",
            lambda e:
            self.set_state("THINKING")
        )

        root.bind(
            "<Key-4>",
            lambda e:
            self.set_state("SPEAKING")
        )


        # ====================================================
        # BRIDGE
        # ====================================================

        self.bridge = JarvisBridge(
            on_startup_status=
            self.on_startup_status
        )

        threading.Thread(

            target=self.start_bridge,

            daemon=True

        ).start()


        # ====================================================
        # ANIMATION
        # ====================================================

        self.animate()


    # ========================================================
    # BRIDGE
    # ========================================================

    def start_bridge(self):

        ok = self.bridge.startup_system()

        self.root.after(
            0,
            lambda:
            self.bridge_status(ok)
        )


    def bridge_status(self, ok):

        self.bridge_ready = ok

        if ok:

            self.status.config(
                text=
                "JARVIS ONLINE • SPACE = VOICE • ENTER = TEXT"
            )

        else:

            self.status.config(
                text=
                "JARVIS UI ONLINE • VOICE BRIDGE OFFLINE"
            )


    def on_startup_status(self, message):

        try:

            self.root.after(

                0,

                lambda:
                self.status.config(
                    text=str(message)[:100]
                )
            )

        except Exception:
            pass


    # ========================================================
    # STATE
    # ========================================================

    def set_state(self, state):

        if state not in self.STATE_MODE:
            return

        old = self.state

        self.state = state

        self.mode = self.STATE_MODE[state]

        self.pulse = 1.0

        self.transition_from = self.visual_scale

        self.transition_start = time.perf_counter()

        self.last_state_change = time.perf_counter()


        # Strong state-specific pulse

        if state == "LISTENING":

            self.pulse = 1.5

        elif state == "THINKING":

            self.pulse = 1.15

        elif state == "SPEAKING":

            self.pulse = 2.0


        self.root.after(
            0,
            self.update_labels
        )


    def update_labels(self):

        self.capability.config(
            text=self.CAPABILITIES[self.state]
        )

        self.subtext.config(
            text=self.SUBTEXT[self.state]
        )


        if self.state == "STANDBY":

            self.status.config(
                text=
                "JARVIS ONLINE • SPACE = VOICE • ENTER = TEXT"
            )

        elif self.state == "LISTENING":

            self.status.config(
                text=
                "LISTENING FOR YOUR COMMAND…"
            )

        elif self.state == "THINKING":

            self.status.config(
                text=
                "THINKING…"
            )

        elif self.state == "SPEAKING":

            self.status.config(
                text=
                "JARVIS IS RESPONDING…"
            )


    # ========================================================
    # COMMANDS
    # ========================================================

    def on_text(self, text):

        self.last_text = text

        self.root.after(

            0,

            lambda:
            self.status.config(
                text=
                f"YOU: {text[:95]}"
            )
        )


    def on_reply(self, reply):

        self.last_reply = reply or ""

        self.root.after(

            0,

            lambda:
            self.status.config(
                text=
                f"JARVIS: {str(reply)[:95]}"
            )
        )


    def listen(self, event=None):

        if (
            not self.bridge_ready
            or self.bridge.processing
        ):
            return

        self.command.delete(
            0,
            "end"
        )

        self.set_state(
            "LISTENING"
        )

        self.bridge.listen_once(

            on_state=self.set_state,

            on_text=self.on_text,

            on_reply=self.on_reply,
        )


    def send_text(self, event=None):

        text = self.command.get().strip()

        if (
            not text
            or not self.bridge_ready
            or self.bridge.processing
        ):
            return

        self.command.delete(
            0,
            "end"
        )

        self.set_state(
            "THINKING"
        )

        self.bridge.process_text(

            text,

            on_state=self.set_state,

            on_reply=self.on_reply,
        )


    # ========================================================
    # FULLSCREEN
    # ========================================================

    def toggle_fullscreen(self):

        self.fullscreen = not self.fullscreen

        self.root.attributes(
            "-fullscreen",
            self.fullscreen
        )


    # ========================================================
    # CINEMATIC SCALE
    # ========================================================

    def cinematic_scale(self, t):

        target = self.scale_targets.get(
            self.state,
            1.0
        )


        # ----------------------------------------------------
        # LISTENING
        # ----------------------------------------------------
        # Fast collapse followed by tiny breathing.

        if self.state == "LISTENING":

            local = (
                t -
                self.last_state_change
            )

            target += (
                .018 *
                math.sin(local * 7.0)
            )


        # ----------------------------------------------------
        # THINKING
        # ----------------------------------------------------

        elif self.state == "THINKING":

            local = (
                t -
                self.last_state_change
            )

            target += (
                .025 *
                math.sin(local * 5.0)
            )


        # ----------------------------------------------------
        # SPEAKING
        # ----------------------------------------------------
        # Expansion + energetic oscillation.

        elif self.state == "SPEAKING":

            local = (
                t -
                self.last_state_change
            )

            target += (
                .075 *
                math.sin(local * 8.0)
            )

            target += (
                .025 *
                math.sin(local * 15.0)
            )


        # ----------------------------------------------------
        # SPRING
        # ----------------------------------------------------

        difference = (
            target -
            self.visual_scale
        )


        # Much stronger transition than V12.

        force = difference * .42

        self.scale_velocity += force

        self.scale_velocity *= .62

        self.visual_scale += (
            self.scale_velocity
        )


        # ----------------------------------------------------
        # HARD LIMIT
        # ----------------------------------------------------

        self.visual_scale = max(

            .38,

            min(
                1.30,
                self.visual_scale
            )
        )


        return self.visual_scale


    # ========================================================
    # GEOMETRY
    # ========================================================

    def geometry(self):

        w = max(
            1100,
            self.canvas.winfo_width()
        )

        h = max(
            700,
            self.canvas.winfo_height()
        )

        t = (
            time.perf_counter()
            - self.t0
        )


        breathe = (

            1

            + .012 *
            math.sin(t * .72)

            + .006 *
            math.sin(t * 1.31)
        )


        scale = self.cinematic_scale(t)


        R = (
            min(w, h)
            * .35
            * breathe
            * scale
        )


        return (
            w,
            h,
            w * .50,
            h * .48,
            R
        )


    # ========================================================
    # FIELD
    # ========================================================

    def field(
        self,
        lon,
        lat,
        t,
        phase
    ):

        return (

            .36 *
            math.sin(
                lon * 2 -
                t * .32 +
                phase
            )

            +

            .27 *
            math.sin(
                lon * 5 +
                lat * 3 +
                t * .51
            )

            +

            .21 *
            math.cos(
                lon * 9 -
                lat * 4 -
                t * .37 +
                phase
            )

            +

            .16 *
            math.sin(
                lon * 13 +
                lat * 8 +
                t * .73
            )
        )


    # ========================================================
    # PROJECT
    # ========================================================

    def project(
        self,
        lon,
        lat,
        t,
        R,
        cx,
        cy
    ):

        a = (
            lon +
            t * .045
        )

        cl = math.cos(lat)

        x = (
            cl *
            math.cos(a)
        )

        z = (
            cl *
            math.sin(a)
        )

        y = math.sin(lat)


        ct = math.cos(.10)
        st = math.sin(.10)


        yy = (
            y * ct -
            z * st
        )

        zz = (
            y * st +
            z * ct
        )


        p = (
            1 /
            (1.13 - zz * .15)
        )


        return (

            cx +
            x * R * p,

            cy -
            yy * R * p,

            zz
        )


    # ========================================================
    # WISP
    # ========================================================

    def wisp(
        self,
        gd,
        pts,
        alpha,
        width=1
    ):

        if len(pts) > 1:

            gd.line(

                pts,

                fill=(
                    45,
                    165,
                    205,
                    alpha
                ),

                width=width,

                joint="curve"
            )


    # ========================================================
    # RENDER
    # ========================================================

    def render(self, t):

        w, h, cx, cy, R = (
            self.geometry()
        )


        power = {

            "idle": .25,

            "listen": .70,

            "think": .95,

            "speak": .85,

        }[self.mode]


        base = Image.new(

            "RGB",

            (w, h),

            (0, 1, 5)
        )


        dots = ImageDraw.Draw(
            base
        )


        glow = Image.new(

            "RGBA",

            (w, h),

            (0, 0, 0, 0)
        )


        gd = ImageDraw.Draw(
            glow
        )


        # ====================================================
        # OUTER AURA
        # ====================================================

        aura_strength = {

            "idle": 1.0,

            "listen": .70,

            "think": 1.0,

            "speak": 1.55,

        }[self.mode]


        for i in range(
            22,
            0,
            -1
        ):

            rr = (
                R *
                (
                    1 +
                    i * .018
                )
            )


            alpha = int(

                (
                    2.0 *
                    (23 - i)
                )
                *
                aura_strength
            )


            gd.ellipse(

                (
                    cx - rr,
                    cy - rr,
                    cx + rr,
                    cy + rr
                ),

                fill=(
                    0,
                    82,
                    122,
                    max(
                        1,
                        alpha
                    )
                )
            )


        # ====================================================
        # PARTICLES
        # ====================================================

        visible = []


        # Physical compression factor.

        compression = (
            self.visual_scale
        )


        for p in self.particles:

            f = self.field(
                p.lon,
                p.lat,
                t,
                p.phase
            )


            # ------------------------------------------------
            # FLOW
            # ------------------------------------------------

            flow = (

                math.sin(
                    p.lat * 4 +
                    t * .42
                )

                +

                .55 *
                math.sin(
                    p.lon * 2 -
                    t * .68
                )

                +

                .30 *
                math.cos(
                    p.lon * 7 +
                    p.lat * 3
                )
            )


            p.lon += (

                .0024 *
                p.speed *
                (
                    1 +
                    .55 * f
                )

                +

                .0015 *
                flow
            )


            p.lat += (

                .0026 *
                math.sin(
                    p.lon * 2.7 -
                    t * .92 +
                    p.phase
                )

                +

                .0010 *
                flow
            )


            if p.lat > math.pi / 2:

                p.lat = (
                    math.pi -
                    p.lat
                )


            if p.lat < -math.pi / 2:

                p.lat = (
                    -math.pi -
                    p.lat
                )


            # ------------------------------------------------
            # PROJECT USING COMPRESSED OR EXPANDED RADIUS
            # ------------------------------------------------

            x, y, z = self.project(

                p.lon,
                p.lat,
                t,
                R,
                cx,
                cy
            )


            # ------------------------------------------------
            # EXTRA INWARD PULL WHEN LISTENING
            # ------------------------------------------------

            if self.state == "LISTENING":

                pull = (
                    1.0 -
                    compression
                ) * .16

                x = (
                    cx +
                    (x - cx) *
                    (1.0 - pull)
                )

                y = (
                    cy +
                    (y - cy) *
                    (1.0 - pull)
                )


            # ------------------------------------------------
            # EXTRA OUTWARD PUSH WHEN SPEAKING
            # ------------------------------------------------

            if self.state == "SPEAKING":

                local = (
                    t -
                    self.last_state_change
                )

                wave = (

                    math.sin(
                        local * 8.0
                    )
                    * .035
                )


                x = (
                    cx +
                    (x - cx) *
                    (1.0 + wave)
                )

                y = (
                    cy +
                    (y - cy) *
                    (1.0 + wave)
                )


            # ------------------------------------------------
            # ENERGY BANDS
            # ------------------------------------------------

            band_a = math.exp(

                -(

                    (
                        math.sin(
                            p.lon * 1.8 -
                            t * 1.35 +
                            p.phase
                        )
                        * .78

                        +

                        math.sin(
                            p.lat * 3 +
                            t * .58
                        )
                    )
                    / .27

                ) ** 2
            )


            band_b = math.exp(

                -(

                    (
                        math.sin(
                            p.lon * 3.1 +
                            p.lat * 2 +
                            t * 1.02
                        )
                        - .30
                    )
                    / .23

                ) ** 2
            )


            front = (
                .20 +
                .80 *
                max(
                    0,
                    (z + 1) / 2
                )
            )


            # ------------------------------------------------
            # ENERGY
            # ------------------------------------------------

            e = (

                .060

                +

                .125 *
                (p.bright ** 2)

                +

                .19 *
                max(0, f)

                +

                .48 *
                band_a

                +

                .34 *
                band_b

                +

                .07 *
                power

                +

                .13 *
                self.pulse

            ) * front


            if e < .095:
                continue


            visible.append(

                (
                    z,
                    x,
                    y,
                    e,
                    p.size,
                    p.lon,
                    p.lat,
                    p.phase
                )
            )


        visible.sort(
            key=lambda q: q[0]
        )


        # ====================================================
        # PARTICLE DRAW
        # ====================================================

        for (

            z,
            x,
            y,
            e,
            size,
            lon,
            lat,
            phase

        ) in visible:


            # Speaking particles become larger.

            size_boost = (

                1.0

                +

                .35 *
                max(
                    0,
                    self.visual_scale - 1
                )
            )


            r = max(

                1,

                int(
                    size *
                    (
                        .65 +
                        1.45 * e
                    )
                    *
                    size_boost
                )
            )


            if e > .63:

                col = (

                    int(
                        55 +
                        80 * e
                    ),

                    int(
                        155 +
                        80 * e
                    ),

                    int(
                        190 +
                        60 * e
                    )
                )


            elif e > .34:

                col = (

                    int(
                        20 +
                        50 * e
                    ),

                    int(
                        105 +
                        95 * e
                    ),

                    int(
                        145 +
                        80 * e
                    )
                )


            else:

                col = (
                    9,
                    63,
                    87
                )


            dots.ellipse(

                (
                    x - r,
                    y - r,
                    x + r,
                    y + r
                ),

                fill=col
            )


            # ------------------------------------------------
            # MOTION STREAK
            # ------------------------------------------------

            if (

                e > .30

                and

                int(
                    (lon + phase) *
                    17
                ) % 3 == 0

            ):

                streak = (
                    2 +
                    e * 7
                )


                tx = (
                    x -
                    math.cos(
                        lon +
                        t * .25
                    ) *
                    streak
                )


                ty = (
                    y +
                    math.sin(
                        lat * 2 +
                        t * .31
                    ) *
                    (
                        1.5 +
                        e * 5
                    )
                )


                dots.line(

                    (
                        tx,
                        ty,
                        x,
                        y
                    ),

                    fill=col,

                    width=1
                )


            # ------------------------------------------------
            # PARTICLE GLOW
            # ------------------------------------------------

            if e > .66:

                rr = (
                    2 +
                    e * 2
                )


                gd.ellipse(

                    (
                        x - rr,
                        y - rr,
                        x + rr,
                        y + rr
                    ),

                    fill=(

                        55,
                        190,
                        235,

                        int(
                            18 +
                            55 * e
                        )
                    )
                )


        # ====================================================
        # LARGE ENERGY RIBBONS
        # ====================================================

        ribbon_boost = {

            "idle": 1.0,

            "listen": 1.30,

            "think": 1.45,

            "speak": 1.65,

        }[self.mode]


        for j in range(11):

            pts = []


            for k in range(46):

                q = k / 45


                lon = (

                    j * .57

                    +

                    q * 2.65

                    +

                    t *
                    (
                        .28 +
                        .025 *
                        math.sin(j)
                    )

                    +

                    .22 *
                    math.sin(
                        q * 9 -
                        t * .9 +
                        j
                    )
                )


                lat = (

                    -.52

                    +

                    q * 1.04

                    +

                    .16 *
                    math.sin(
                        q * 6.5 +
                        j * 1.7 +
                        t * .55
                    )

                    +

                    .07 *
                    math.sin(
                        q * 17 -
                        t * .8
                    )
                )


                px, py, pz = self.project(

                    lon,
                    lat,
                    t,
                    R * 1.006,
                    cx,
                    cy
                )


                if (

                    pz > -.48

                    and

                    (k + j) % 6
                    not in (0, 1)

                ):

                    pts.append(
                        (px, py)
                    )


            if len(pts) > 8:

                self.wisp(

                    gd,

                    pts,

                    int(
                        (
                            14 +
                            (j % 4) * 5
                        )
                        *
                        ribbon_boost
                    )
                )


        # ====================================================
        # SECONDARY FLOW
        # ====================================================

        for j in range(22):

            pts = []


            start = (

                (j / 22) *
                math.tau

                +

                t *
                (
                    .14 +
                    j * .003
                )
            )


            for k in range(22):

                q = k / 21


                lon = (

                    start

                    +

                    q *
                    (
                        1 +
                        .55 *
                        math.sin(
                            j * 2.7
                        )
                    )
                )


                lat = (

                    math.sin(
                        q *
                        math.tau *
                        1.15 +
                        j * 1.7 +
                        t * .78
                    )

                    *

                    (
                        .18 +
                        .28 *
                        (j % 5) /
                        5
                    )

                    +

                    .10 *
                    math.sin(
                        q * 11 +
                        j
                    )
                )


                px, py, pz = self.project(

                    lon,
                    lat,
                    t,
                    R * 1.002,
                    cx,
                    cy
                )


                if (
                    k +
                    j * 3
                ) % 7 not in (0, 1):

                    pts.append(
                        (px, py)
                    )


            if len(pts) > 4:

                self.wisp(

                    gd,

                    pts,

                    9 +
                    (j % 5) * 3
                )


        # ====================================================
        # STATE SHOCKWAVE
        # ====================================================

        if self.state in (
            "LISTENING",
            "SPEAKING"
        ):

            age = (
                t -
                self.last_state_change
            )


            # Short repeating energy ring.

            ring_phase = (
                age * 1.9
            ) % 1.0


            if ring_phase < .72:

                ring_r = (
                    R *
                    (
                        .72 +
                        ring_phase *
                        .72
                    )
                )


                ring_alpha = int(

                    55 *
                    (
                        1 -
                        ring_phase
                    )
                )


                if self.state == "SPEAKING":

                    ring_alpha = int(
                        ring_alpha * 1.8
                    )


                gd.ellipse(

                    (
                        cx - ring_r,
                        cy - ring_r,
                        cx + ring_r,
                        cy + ring_r
                    ),

                    outline=(

                        40,
                        175,
                        225,
                        ring_alpha
                    ),

                    width=2
                )


        # ====================================================
        # GLOW
        # ====================================================

        glow = glow.filter(
            ImageFilter.GaussianBlur(7)
        )


        base = Image.alpha_composite(

            base.convert("RGBA"),

            glow
        )


        photo = ImageTk.PhotoImage(
            base
        )


        self.canvas.delete(
            "all"
        )


        self.canvas.create_image(

            0,
            0,

            image=photo,

            anchor="nw"
        )


        self.canvas.image = photo


    # ========================================================
    # ANIMATION LOOP
    # ========================================================

    def animate(self):

        self.render(

            time.perf_counter()
            - self.t0
        )


        # Faster pulse decay.

        self.pulse *= .92


        self.root.after(
            16,
            self.animate
        )


    # ========================================================
    # CLOSE
    # ========================================================

    def close(self):

        try:

            self.bridge.shutdown()

        except Exception:
            pass


        self.root.destroy()


# ============================================================
# MAIN
# ============================================================

def main():

    root = tk.Tk()

    app = JarvisV12(
        root
    )

    root.protocol(
        "WM_DELETE_WINDOW",
        app.close
    )

    root.mainloop()


if __name__ == "__main__":

    main()
