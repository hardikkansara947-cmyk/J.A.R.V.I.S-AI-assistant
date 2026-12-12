import sys
import math
import random
import threading
from jarvis_startup import JarvisStartup
import time

from PySide6.QtCore import (
    Qt,
    QTimer,
    QPointF,
    Signal,
    QObject,
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPen,
    QBrush,
    QFont,
)
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QMainWindow,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QScrollArea,
    QSizePolicy,
)

from jarvis_bridge import JarvisBridge


# ============================================================
# SIGNALS
# ============================================================

class JarvisSignals(QObject):
    state_changed = Signal(str)
    user_text = Signal(str)
    jarvis_text = Signal(str)


# ============================================================
# JARVIS HOLOGRAPHIC CORE
# ============================================================

class JarvisCore(QWidget):

    def __init__(self):
        super().__init__()

        self.state = "STANDBY"
        self.time_value = 0.0

        self.particles = []

        random.seed(42)

        # Stable spherical/aspherical particle field.
        for i in range(1800):

            theta = random.uniform(0, math.pi * 2)
            phi = math.acos(random.uniform(-1, 1))

            # Interior-biased radius.
            r = random.random() ** 0.55

            x = math.sin(phi) * math.cos(theta) * r
            y = math.sin(phi) * math.sin(theta) * r
            z = math.cos(phi) * r

            # Slightly wider than tall.
            x *= 1.12
            y *= 1.12
            z *= 0.95

            self.particles.append({
                "x": x,
                "y": y,
                "z": z,
                "phase": random.uniform(0, math.pi * 2),
                "speed": random.uniform(0.15, 0.45),
                "size": random.uniform(0.5, 1.7),
                "brightness": random.uniform(0.35, 1.0),
            })

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(16)

        self.setMinimumSize(500, 500)

    def set_state(self, state):
        self.state = state.upper()
        self.update()

    def animate(self):
        self.time_value += 0.016
        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        w = self.width()
        h = self.height()

        cx = w / 2
        cy = h / 2

        # ----------------------------------------------------
        # DARK BACKGROUND
        # ----------------------------------------------------

        painter.fillRect(
            0,
            0,
            w,
            h,
            QColor(2, 5, 10)
        )

        # ----------------------------------------------------
        # SUBTLE BLUE ATMOSPHERE
        # ----------------------------------------------------

        gradient_radius = min(w, h) * 0.48

        for i in range(10, 0, -1):

            radius = gradient_radius * i / 10

            alpha = int(4 * (11 - i))

            painter.setBrush(
                QColor(0, 100, 180, alpha)
            )

            painter.setPen(Qt.NoPen)

            painter.drawEllipse(
                QPointF(cx, cy),
                radius,
                radius
            )

        # ----------------------------------------------------
        # STATE INTENSITY
        # ----------------------------------------------------

        intensity = {
            "STANDBY": 0.55,
            "LISTENING": 0.9,
            "THINKING": 1.0,
            "SPEAKING": 0.8,
        }.get(self.state, 0.55)

        # ----------------------------------------------------
        # PARTICLE FIELD
        # ----------------------------------------------------

        projected = []

        for p in self.particles:

            phase = (
                p["phase"]
                + self.time_value * p["speed"]
            )

            # Small stable movement.
            drift_x = math.sin(phase * 1.7) * 0.008
            drift_y = math.cos(phase * 1.3) * 0.008
            drift_z = math.sin(phase * 0.9) * 0.006

            x = p["x"] + drift_x
            y = p["y"] + drift_y
            z = p["z"] + drift_z

            # Tiny breathing effect.
            breathe = 1.0 + math.sin(
                self.time_value * 0.7 + p["phase"]
            ) * 0.012

            x *= breathe
            y *= breathe
            z *= breathe

            # Perspective projection.
            camera = 3.0

            scale = camera / (camera - z)

            sx = cx + x * min(w, h) * 0.39 * scale
            sy = cy + y * min(w, h) * 0.39 * scale

            particle_size = (
                p["size"]
                * scale
                * (1.0 + z * 0.15)
            )

            brightness = (
                p["brightness"]
                * intensity
                * (0.65 + z * 0.35)
            )

            alpha = int(
                max(
                    15,
                    min(220, brightness * 180)
                )
            )

            projected.append(
                (
                    z,
                    sx,
                    sy,
                    particle_size,
                    alpha
                )
            )

        # Back particles first.
        projected.sort(key=lambda item: item[0])

        for z, x, y, size, alpha in projected:

            # Soft cyan/blue JARVIS palette.
            outer_alpha = max(5, alpha // 5)

            painter.setPen(Qt.NoPen)

            painter.setBrush(
                QColor(
                    0,
                    130,
                    255,
                    outer_alpha
                )
            )

            painter.drawEllipse(
                QPointF(x, y),
                size * 2.2,
                size * 2.2
            )

            painter.setBrush(
                QColor(
                    40,
                    190,
                    255,
                    alpha
                )
            )

            painter.drawEllipse(
                QPointF(x, y),
                size,
                size
            )

        # ----------------------------------------------------
        # INTERNAL COMPUTATIONAL STRUCTURE
        # ----------------------------------------------------

        self.draw_computational_field(
            painter,
            cx,
            cy,
            min(w, h),
            intensity
        )

        # ----------------------------------------------------
        # STATE RESPONSE
        # ----------------------------------------------------

        if self.state == "LISTENING":
            self.draw_scan(
                painter,
                cx,
                cy,
                min(w, h)
            )

        elif self.state == "THINKING":
            self.draw_thinking(
                painter,
                cx,
                cy,
                min(w, h)
            )

        elif self.state == "SPEAKING":
            self.draw_speaking(
                painter,
                cx,
                cy,
                min(w, h)
            )

    # ========================================================
    # COMPUTATIONAL FIELD
    # ========================================================

    def draw_computational_field(
        self,
        painter,
        cx,
        cy,
        size,
        intensity
    ):

        radius = size * 0.30

        painter.setBrush(Qt.NoBrush)

        # Fragmented technical arcs.
        for layer in range(5):

            r = radius * (
                0.55 + layer * 0.11
            )

            start = (
                self.time_value * (3 + layer)
                + layer * 70
            )

            for segment in range(3):

                a1 = start + segment * 120
                a2 = a1 + 38 + layer * 3

                pen = QPen(
                    QColor(
                        20,
                        150,
                        255,
                        int(25 * intensity)
                    )
                )

                pen.setWidthF(1.0)

                painter.setPen(pen)

                painter.drawArc(
                    int(cx - r),
                    int(cy - r),
                    int(r * 2),
                    int(r * 2),
                    int(a1 * 16),
                    int((a2 - a1) * 16)
                )

        # Fine internal data lines.
        for i in range(22):

            angle = (
                i / 22 * math.pi * 2
            )

            inner = radius * 0.45
            outer = radius * (
                0.72 +
                0.08 * math.sin(
                    self.time_value + i
                )
            )

            x1 = cx + math.cos(angle) * inner
            y1 = cy + math.sin(angle) * inner

            x2 = cx + math.cos(angle) * outer
            y2 = cy + math.sin(angle) * outer

            pen = QPen(
                QColor(
                    30,
                    160,
                    255,
                    int(18 * intensity)
                )
            )

            pen.setWidthF(0.7)

            painter.setPen(pen)

            painter.drawLine(
                QPointF(x1, y1),
                QPointF(x2, y2)
            )

    # ========================================================
    # LISTENING
    # ========================================================

    def draw_scan(
        self,
        painter,
        cx,
        cy,
        size
    ):

        radius = size * 0.34

        phase = (
            self.time_value * 80
        ) % 360

        painter.setPen(
            QPen(
                QColor(40, 190, 255, 70),
                1
            )
        )

        painter.setBrush(Qt.NoBrush)

        painter.drawArc(
            int(cx - radius),
            int(cy - radius),
            int(radius * 2),
            int(radius * 2),
            int(phase * 16),
            70 * 16
        )

    # ========================================================
    # THINKING
    # ========================================================

    def draw_thinking(
        self,
        painter,
        cx,
        cy,
        size
    ):

        pulse = (
            math.sin(self.time_value * 4)
            + 1
        ) / 2

        radius = size * (
            0.27 + pulse * 0.025
        )

        painter.setPen(
            QPen(
                QColor(
                    40,
                    190,
                    255,
                    int(45 + pulse * 45)
                ),
                1
            )
        )

        painter.setBrush(Qt.NoBrush)

        painter.drawEllipse(
            QPointF(cx, cy),
            radius,
            radius
        )

    # ========================================================
    # SPEAKING
    # ========================================================

    def draw_speaking(
        self,
        painter,
        cx,
        cy,
        size
    ):

        pulse = (
            math.sin(self.time_value * 7)
            + 1
        ) / 2

        radius = size * (
            0.30 + pulse * 0.035
        )

        painter.setPen(
            QPen(
                QColor(
                    70,
                    210,
                    255,
                    int(35 + pulse * 60)
                ),
                1
            )
        )

        painter.setBrush(Qt.NoBrush)

        painter.drawEllipse(
            QPointF(cx, cy),
            radius,
            radius
        )


# ============================================================
# MESSAGE LABEL
# ============================================================

class MessageLabel(QLabel):

    def __init__(self, text, user=False):

        super().__init__(text)

        self.setWordWrap(True)

        self.setTextInteractionFlags(
            Qt.TextSelectableByMouse
        )

        self.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Minimum
        )

        if user:
            self.setStyleSheet("""
                QLabel {
                    background: rgba(10, 80, 130, 150);
                    color: #d9f7ff;
                    border: 1px solid rgba(40, 180, 255, 80);
                    border-radius: 12px;
                    padding: 10px 14px;
                    font-size: 14px;
                }
            """)
        else:
            self.setStyleSheet("""
                QLabel {
                    background: rgba(5, 20, 35, 150);
                    color: #bceeff;
                    border: 1px solid rgba(30, 150, 220, 45);
                    border-radius: 12px;
                    padding: 10px 14px;
                    font-size: 14px;
                }
            """)


# ============================================================
# MAIN WINDOW
# ============================================================

class JarvisWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle("JARVIS")

        self.setMinimumSize(900, 700)

        self.signals = JarvisSignals()

        self.bridge = JarvisBridge()

        self.setup_ui()

        self.signals.state_changed.connect(
            self.update_state
        )

        self.signals.user_text.connect(
            self.add_user_message
        )

        self.signals.jarvis_text.connect(
            self.add_jarvis_message
        )

    # ========================================================
    # UI
    # ========================================================

    def setup_ui(self):

        central = QWidget()

        central.setStyleSheet("""
            QWidget {
                background: #02050a;
                color: #bceeff;
            }

            QLineEdit {
                background: rgba(5, 15, 25, 230);
                border: 1px solid rgba(30, 150, 220, 100);
                border-radius: 10px;
                color: #d8f7ff;
                padding: 12px;
                font-size: 15px;
            }

            QPushButton {
                background: rgba(5, 45, 75, 220);
                border: 1px solid rgba(30, 160, 230, 100);
                border-radius: 9px;
                color: #bceeff;
                padding: 10px 16px;
                font-weight: bold;
            }

            QPushButton:hover {
                background: rgba(10, 80, 120, 230);
            }
        """)

        self.setCentralWidget(central)

        layout = QVBoxLayout(central)

        layout.setContentsMargins(
            24,
            18,
            24,
            18
        )

        # ----------------------------------------------------
        # HEADER
        # ----------------------------------------------------

        title = QLabel("J A R V I S")

        title.setAlignment(
            Qt.AlignCenter
        )

        title.setStyleSheet("""
            QLabel {
                color: #69dfff;
                font-size: 28px;
                font-weight: 300;
                letter-spacing: 8px;
            }
        """)

        layout.addWidget(title)

        subtitle = QLabel(
            "PERSONAL ARTIFICIAL INTELLIGENCE"
        )

        subtitle.setAlignment(
            Qt.AlignCenter
        )

        subtitle.setStyleSheet("""
            QLabel {
                color: rgba(100, 210, 255, 150);
                font-size: 10px;
                letter-spacing: 3px;
            }
        """)

        layout.addWidget(subtitle)

        # ----------------------------------------------------
        # CORE
        # ----------------------------------------------------

        self.core = JarvisCore()

        layout.addWidget(
            self.core,
            stretch=5
        )

        # ----------------------------------------------------
        # STATUS
        # ----------------------------------------------------

        self.status = QLabel(
            "● STANDBY"
        )

        self.status.setAlignment(
            Qt.AlignCenter
        )

        self.status.setStyleSheet("""
            QLabel {
                color: #58d8ff;
                font-size: 12px;
                letter-spacing: 3px;
            }
        """)

        layout.addWidget(self.status)

        # ----------------------------------------------------
        # CHAT
        # ----------------------------------------------------

        self.scroll = QScrollArea()

        self.scroll.setWidgetResizable(True)

        self.scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
        """)

        self.chat_widget = QWidget()

        self.chat_layout = QVBoxLayout(
            self.chat_widget
        )

        self.chat_layout.setAlignment(
            Qt.AlignTop
        )

        self.scroll.setWidget(
            self.chat_widget
        )

        layout.addWidget(
            self.scroll,
            stretch=2
        )

        # ----------------------------------------------------
        # INPUT
        # ----------------------------------------------------

        input_row = QHBoxLayout()

        self.input = QLineEdit()

        self.input.setPlaceholderText(
            "Type a message to JARVIS..."
        )

        self.input.returnPressed.connect(
            self.send_text
        )

        self.mic_button = QPushButton("🎙")

        self.mic_button.setFixedWidth(55)

        self.mic_button.clicked.connect(
            self.start_listening
        )

        self.send_button = QPushButton(
            "SEND"
        )

        self.send_button.clicked.connect(
            self.send_text
        )

        input_row.addWidget(
            self.input,
            stretch=1
        )

        input_row.addWidget(
            self.mic_button
        )

        input_row.addWidget(
            self.send_button
        )

        layout.addLayout(
            input_row
        )

    # ========================================================
    # SEND TEXT
    # ========================================================

    def send_text(self):

        text = self.input.text().strip()

        if not text:
            return

        self.input.clear()

        self.signals.user_text.emit(text)

        self.bridge.process_text(
            text,
            on_state=self.thread_state,
            on_reply=self.thread_reply
        )

    # ========================================================
    # LISTEN
    # ========================================================

    def start_listening(self):

        self.bridge.listen_once(
            on_state=self.thread_state,
            on_text=self.thread_user_text,
            on_reply=self.thread_reply
        )

    # ========================================================
    # THREAD CALLBACKS
    # ========================================================

    def thread_state(self, state):

        self.signals.state_changed.emit(
            state
        )

    def thread_user_text(self, text):

        self.signals.user_text.emit(
            text
        )

    def thread_reply(self, text):

        self.signals.jarvis_text.emit(
            text
        )

    # ========================================================
    # STATE
    # ========================================================

    def update_state(self, state):

        self.core.set_state(state)

        self.status.setText(
            f"● {state}"
        )

    # ========================================================
    # CHAT
    # ========================================================

    def add_user_message(self, text):

        label = MessageLabel(
            f"You  •  {text}",
            user=True
        )

        self.chat_layout.addWidget(
            label
        )

        self.scroll_to_bottom()

    def add_jarvis_message(self, text):

        label = MessageLabel(
            f"JARVIS  •  {text}",
            user=False
        )

        self.chat_layout.addWidget(
            label
        )

        self.scroll_to_bottom()

    def scroll_to_bottom(self):

        QTimer.singleShot(
            50,
            lambda:
            self.scroll.verticalScrollBar().setValue(
                self.scroll.verticalScrollBar().maximum()
            )
        )


# ============================================================
# APPLICATION
# ============================================================

def main():

    app = QApplication(sys.argv)

    app.setApplicationName(
        "JARVIS"
    )

    # --------------------------------------------------------
    # JARVIS BACKEND STARTUP
    # --------------------------------------------------------

    startup = JarvisStartup()

    startup_thread = threading.Thread(
        target=startup.start,
        daemon=True
    )

    startup_thread.start()

    # --------------------------------------------------------
    # GUI
    # --------------------------------------------------------

    window = JarvisWindow()

    window.showMaximized()

    # Keep startup manager alive for the lifetime of the GUI.
    window.jarvis_startup = startup

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()
