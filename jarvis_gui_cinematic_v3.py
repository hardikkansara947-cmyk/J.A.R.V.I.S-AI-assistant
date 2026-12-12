import math
import random
import sys

from PySide6.QtCore import Qt, QTimer, QPointF, QRectF, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QRadialGradient, QLinearGradient
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class HoloCoreV2(QWidget):
    stateChanged = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.phase = 0.0
        self.state = "STANDBY"
        self.state_energy = 0.25
        self.particles = []
        self.nodes = []
        self._build_field()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

    def _build_field(self):
        random.seed(19)

        self.particles = []
        for _ in range(2600):
            a = random.random() * math.tau
            b = math.acos(2 * random.random() - 1)
            radius = random.uniform(0.55, 1.06)
            self.particles.append(
                (
                    a,
                    b,
                    radius,
                    random.uniform(0.35, 1.0),
                    random.uniform(0.45, 1.8),
                )
            )

        self.nodes = []
        for _ in range(165):
            a = random.random() * math.tau
            b = random.uniform(-1.0, 1.0)
            radius = random.uniform(0.35, 0.92)
            self.nodes.append((a, b, radius))

    def set_state(self, state):
        self.state = state.upper()
        self.state_energy = {"STANDBY": 0.22, "READY": 0.28, "LISTENING": 0.75, "THINKING": 1.0, "SPEAKING": 0.9, "WAKE_FLASH": 1.35}.get(self.state, 0.35)
        self.update()

    def _tick(self):
        speed = 0.014 + self.state_energy * 0.010
        self.phase += speed
        self.update()

    def _project(self, lon, lat, radius, cx, cy, r, spin):
        lon += spin
        lat = max(-1.0, min(1.0, lat))

        cp = math.sqrt(max(0.0, 1.0 - lat * lat))
        x3 = radius * cp * math.cos(lon)
        y3 = radius * lat
        z3 = radius * cp * math.sin(lon)

        perspective = 1.0 / (1.0 + z3 * 0.30)

        return (
            cx + x3 * r * perspective,
            cy + y3 * r * perspective,
            z3,
            perspective,
        )

    def paintEvent(self, event):
        w = self.width()
        h = self.height()
        cx = w * 0.5
        cy = h * 0.48
        r = min(w, h) * 0.355

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        p.fillRect(self.rect(), QColor(1, 4, 9))

        # Atmospheric glow.
        glow = QRadialGradient(QPointF(cx, cy), r * 1.7)
        glow.setColorAt(0.0, QColor(0, 115, 220, 42))
        glow.setColorAt(0.35, QColor(0, 70, 160, 20))
        glow.setColorAt(0.75, QColor(0, 25, 65, 8))
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(cx, cy), r * 1.7, r * 1.7)

        self._draw_outer_hud(p, cx, cy, r)
        self._draw_orbits(p, cx, cy, r)

        spin = self.phase * 0.48

        projected = []
        for lon, lat, radius, alpha, size in self.particles:
            x, y, z, scale = self._project(
                lon, lat, radius, cx, cy, r, spin
            )
            depth = max(0.12, 0.52 + z * 0.48)
            a = int(35 + 185 * alpha * depth)
            s = max(0.5, size * scale)
            projected.append((z, x, y, a, s))

        projected.sort(key=lambda item: item[0])

        # Dense particle shell.
        for z, x, y, a, s in projected:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(20, 165, 255, a))
            p.drawEllipse(QPointF(x, y), s, s)

        self._draw_network(p, cx, cy, r, spin)
        self._draw_wire_sphere(p, cx, cy, r, spin)
        self._draw_hex_core(p, cx, cy, r)
        self._draw_scan(p, cx, cy, r)
        self._draw_axis(p, cx, cy, r)

        # Floating holographic fragments outside the main field.
        for i in range(95):
            a = (i * 2.399 + self.phase * (0.20 + (i % 5) * 0.015)) % math.tau
            band = 1.10 + 0.28 * ((i * 37) % 100) / 100.0
            wobble = math.sin(self.phase * 1.7 + i * 0.83) * 0.035
            fx = cx + math.cos(a) * r * (band + wobble)
            fy = cy + math.sin(a) * r * (band + wobble)
            alpha = int(18 + 90 * self.state_energy)
            size = 0.7 + ((i * 17) % 10) * 0.11
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(35, 190, 255, alpha))
            p.drawEllipse(QPointF(fx, fy), size, size)

        p.end()

    def _draw_outer_hud(self, p, cx, cy, r):
        p.setBrush(Qt.NoBrush)

        rings = [
            (1.08, 0.0, 360, 55, 1),
            (1.18, 8, 105, 100, 1.2),
            (1.18, 132, 245, 75, 1.2),
            (1.18, 270, 345, 85, 1.2),
            (1.34, 28, 78, 62, 1),
            (1.34, 154, 205, 52, 1),
            (1.34, 286, 342, 65, 1),
            (1.48, 200, 330, 34, 0.8),
        ]

        for scale, start, span, alpha, width in rings:
            rr = r * scale
            p.setPen(QPen(QColor(0, 178, 255, alpha), width))
            p.drawArc(
                QRectF(cx - rr, cy - rr, rr * 2, rr * 2),
                int(start * 16),
                int(span * 16),
            )

        # segmented diagnostic ring
        rr = r * 1.25
        base = self.phase * 28
        p.setPen(QPen(QColor(40, 205, 255, 135), 2))
        for i in range(24):
            a = base + i * 15
            if i % 3 != 1:
                p.drawArc(
                    QRectF(cx - rr, cy - rr, rr * 2, rr * 2),
                    int(a * 16),
                    int(8 * 16),
                )

    def _draw_orbits(self, p, cx, cy, r):
        # Elliptical depth rings.
        p.setBrush(Qt.NoBrush)

        for tilt, alpha, speed in [
            (0.34, 62, 0.38),
            (0.52, 48, -0.29),
            (0.72, 42, 0.21),
        ]:
            rect = QRectF(
                cx - r * 1.10,
                cy - r * tilt,
                r * 2.20,
                r * tilt * 2,
            )
            p.setPen(QPen(QColor(25, 180, 255, alpha), 1))
            p.drawArc(
                rect,
                int((self.phase * 70 * speed) * 16),
                int(295 * 16),
            )

    def _draw_wire_sphere(self, p, cx, cy, r, spin):
        p.setBrush(Qt.NoBrush)

        # Stronger latitude/longitude framework.
        for i in range(16):
            lon = i * math.tau / 16
            points = []
            for j in range(60):
                lat = -1 + 2 * j / 59
                points.append(
                    self._project(
                        lon, lat, 0.99, cx, cy, r, spin
                    )
                )

            p.setPen(QPen(QColor(20, 145, 230, 46), 0.7))
            for k in range(len(points) - 1):
                x1, y1, z1, _ = points[k]
                x2, y2, z2, _ = points[k + 1]
                if z1 > -0.78 or z2 > -0.78:
                    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        for j in range(1, 12):
            lat = -1 + 2 * j / 12
            points = []
            for i in range(80):
                lon = math.tau * i / 79
                points.append(
                    self._project(
                        lon, lat, 1.0, cx, cy, r, spin
                    )
                )

            p.setPen(QPen(QColor(10, 125, 215, 42), 0.65))
            for k in range(len(points) - 1):
                x1, y1, z1, _ = points[k]
                x2, y2, z2, _ = points[k + 1]
                if z1 > -0.70 or z2 > -0.70:
                    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    def _draw_network(self, p, cx, cy, r, spin):
        projected = []

        for lon, lat, radius in self.nodes:
            x, y, z, scale = self._project(
                lon, lat, radius, cx, cy, r, spin
            )
            projected.append((x, y, z))

        # Connections.
        for i in range(len(projected)):
            x1, y1, z1 = projected[i]
            if z1 < -0.35:
                continue

            for j in range(i + 1, len(projected)):
                x2, y2, z2 = projected[j]
                if z2 < -0.35:
                    continue

                d = math.hypot(x2 - x1, y2 - y1)

                if d < r * 0.22:
                    alpha = int(95 - d / (r * 0.22) * 65)
                    p.setPen(QPen(QColor(35, 190, 255, min(180, int(alpha * (0.75 + self.state_energy)))), 0.75))
                    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        for x, y, z in projected:
            if z > -0.25:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(90, 220, 255, 150))
                p.drawEllipse(QPointF(x, y), 1.7, 1.7)

    def _draw_hex_core(self, p, cx, cy, r):
        # Layered rotating computational polygons.
        for level in range(7):
            rr = r * (0.105 + level * 0.043) * (1.0 + 0.035 * self.state_energy * math.sin(self.phase * 2.0))
            count = 6 if level % 2 == 0 else 8
            rotation = (
                self.phase * (0.75 if level % 2 else -0.5)
                + level * 0.15
            )

            pts = []
            for i in range(count):
                a = math.tau * i / count + rotation
                pts.append(
                    QPointF(
                        cx + math.cos(a) * rr,
                        cy + math.sin(a) * rr,
                    )
                )

            p.setBrush(Qt.NoBrush)
            p.setPen(
                QPen(
                    QColor(55, 205, 255, 130 - level * 10),
                    1.15,
                )
            )

            for i in range(count):
                p.drawLine(pts[i], pts[(i + 1) % count])

        # Crosshair network.
        p.setPen(QPen(QColor(45, 210, 255, 100), 1))
        for a in range(0, 360, 45):
            rad = math.radians(a) + self.phase * 0.2
            p.drawLine(
                QPointF(
                    cx + math.cos(rad) * r * 0.06,
                    cy + math.sin(rad) * r * 0.06,
                ),
                QPointF(
                    cx + math.cos(rad) * r * 0.30,
                    cy + math.sin(rad) * r * 0.30,
                ),
            )

        core = QRadialGradient(QPointF(cx, cy), r * 0.18)
        core.setColorAt(0, QColor(185, 245, 255, min(255, int(190 + 50 * self.state_energy))))
        core.setColorAt(0.10, QColor(45, 220, 255, 210))
        core.setColorAt(0.38, QColor(0, 135, 245, 100))
        core.setColorAt(1, QColor(0, 40, 110, 0))

        p.setPen(Qt.NoPen)
        p.setBrush(core)
        p.drawEllipse(QPointF(cx, cy), r * 0.18, r * 0.18)

        pulse = r * (0.20 + 0.025 * (0.5 + 0.5 * math.sin(self.phase * 3.0))) * self.state_energy
        p.setBrush(QColor(20, 185, 255, 28))
        p.drawEllipse(QPointF(cx, cy), pulse, pulse)

        p.setBrush(QColor(185, 248, 255, 235))
        p.drawEllipse(QPointF(cx, cy), 3.5, 3.5)

    def _draw_scan(self, p, cx, cy, r):
        a = self.phase * 1.7
        x = cx + math.cos(a) * r * 1.08
        y = cy + math.sin(a) * r * 1.08

        p.setPen(QPen(QColor(60, 220, 255, 125), 1))
        p.drawLine(QPointF(cx, cy), QPointF(x, y))

        for offset in (-0.025, 0.025):
            x2 = cx + math.cos(a + offset) * r * 1.04
            y2 = cy + math.sin(a + offset) * r * 1.04
            p.setPen(QPen(QColor(20, 150, 255, 35), 5))
            p.drawLine(QPointF(cx, cy), QPointF(x2, y2))

    def _draw_axis(self, p, cx, cy, r):
        p.setPen(QPen(QColor(30, 165, 235, 32), 0.8))
        p.drawLine(
            QPointF(cx - r * 1.55, cy),
            QPointF(cx + r * 1.55, cy),
        )
        p.drawLine(
            QPointF(cx, cy - r * 1.55),
            QPointF(cx, cy + r * 1.55),
        )


class CommandBar(QFrame):
    submitted = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(56)

        self.setStyleSheet(
            """
            QFrame {
                background: rgba(1,7,15,235);
                border: 1px solid rgba(0,170,255,150);
                border-radius: 18px;
            }
            QLineEdit {
                background: transparent;
                border: none;
                color: #55d8ff;
                font-size: 14px;
            }
            QPushButton {
                background: transparent;
                border: none;
                color: #45ccff;
            }
            QPushButton:hover {
                color: #b9f3ff;
            }
            """
        )

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 4, 8, 4)

        mic = QPushButton("◉")
        mic.setFixedWidth(32)
        layout.addWidget(mic)

        self.edit = QLineEdit()
        self.edit.setPlaceholderText("Type a message...")
        self.edit.returnPressed.connect(self._submit)
        layout.addWidget(self.edit, 1)

        self.status = QPushButton("◉  STANDBY")
        self.status.setFixedWidth(160)
        layout.addWidget(self.status)

        send = QPushButton("➤")
        send.setFixedWidth(35)
        send.clicked.connect(self._submit)
        layout.addWidget(send)

    def _submit(self):
        text = self.edit.text().strip()
        if text:
            self.edit.clear()
            self.submitted.emit(text)

    def set_state(self, state):
        self.status.setText(f"◉  {state.upper()}")


class CinematicJarvisWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("JARVIS")
        self.setWindowFlag(Qt.FramelessWindowHint, True)
        self.setStyleSheet("QMainWindow { background:#010409; }")

        root = QWidget()
        root.setStyleSheet("background:#010409;")
        self.setCentralWidget(root)

        main = QVBoxLayout(root)
        main.setContentsMargins(26, 20, 26, 18)
        main.setSpacing(5)

        header = QHBoxLayout()

        title = QLabel("J A R V I S")
        title.setFont(QFont("DejaVu Sans", 18, QFont.Bold))
        title.setStyleSheet(
            "color:#28c5ff; letter-spacing:7px;"
        )
        header.addWidget(title)

        sub = QLabel("PERSONAL AI ASSISTANT")
        sub.setFont(QFont("DejaVu Sans", 7))
        sub.setStyleSheet(
            "color:rgba(45,180,245,175); letter-spacing:3px;"
        )
        header.addWidget(sub)
        header.addStretch()

        right = QLabel("VOICE  //  AI  //  CONTROL")
        right.setFont(QFont("DejaVu Sans", 8))
        right.setStyleSheet(
            "color:rgba(45,190,255,190); letter-spacing:3px;"
        )
        header.addWidget(right)

        main.addLayout(header)

        center = QFrame()
        center.setStyleSheet("background:transparent;")
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(0, 0, 0, 0)

        middle = QHBoxLayout()
        middle.setContentsMargins(12, 0, 12, 0)

        left = self._hud_panel(
            "SYSTEM",
            ["ANALYZING...", "PROCESSING...", "STANDBY..."],
        )
        middle.addWidget(left, 0, Qt.AlignVCenter)

        self.core = HoloCoreV2()
        middle.addWidget(self.core, 1)

        right_panel = self._hud_panel(
            "MODE",
            ["LISTEN", "THINK", "ACT"],
        )
        middle.addWidget(right_panel, 0, Qt.AlignVCenter)

        center_layout.addLayout(middle, 1)
        main.addWidget(center, 1)

        self.status = QLabel("●  STANDBY")
        self.status.setAlignment(Qt.AlignCenter)
        self.status.setFont(QFont("DejaVu Sans", 9, QFont.Bold))
        self.status.setStyleSheet(
            "color:#35caff; letter-spacing:4px;"
        )
        main.addWidget(self.status)

        self.command = CommandBar()
        main.addWidget(self.command)

        self.command.submitted.connect(self._submitted)

    def _hud_panel(self, title, lines):
        panel = QFrame()
        panel.setFixedWidth(145)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        title_label = QLabel(title)
        title_label.setFont(QFont("DejaVu Sans", 8, QFont.Bold))
        title_label.setStyleSheet(
            "color:#35caff; letter-spacing:3px;"
        )
        layout.addWidget(title_label)

        for line in lines:
            label = QLabel(line)
            label.setFont(QFont("DejaVu Sans", 7))
            label.setStyleSheet(
                "color:rgba(35,175,240,190); letter-spacing:2px;"
            )
            layout.addWidget(label)

        layout.addStretch()
        return panel

    def _submitted(self, text):
        # Visual prototype only: show THINKING and animate.
        self.set_state("THINKING")

    def set_state(self, state):
        self.status.setText(f"●  {state.upper()}")
        self.command.set_state(state)
        self.core.set_state(state)

    def showFullScreen(self):
        super().showFullScreen()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("JARVIS")

    window = CinematicJarvisWindow()
    window.showFullScreen()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
