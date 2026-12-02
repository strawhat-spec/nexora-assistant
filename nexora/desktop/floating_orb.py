from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QColor, QPainter, QPen, QRadialGradient, QAction
from PyQt6.QtWidgets import QWidget, QMenu


class FloatingOrb(QWidget):
    """Simple always-on-top voice-mode orb. Voice I/O is connected in a later phase."""

    def __init__(self, on_toggle, on_open_chat, on_end_voice):
        super().__init__()
        self.on_toggle = on_toggle
        self.on_open_chat = on_open_chat
        self.on_end_voice = on_end_voice
        self._drag_offset = None
        self._moved = False
        self._paused = False

        self.setObjectName("NexoraFloatingOrb")
        self.setFixedSize(82, 82)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setToolTip("Nexora Voice Mode · Click to pause/resume · Right-click for options")
        self.move(48, 120)
        self.hide()

    @property
    def paused(self):
        return self._paused

    def set_paused(self, paused: bool):
        self._paused = bool(paused)
        state = "Paused" if self._paused else "Active"
        self.setToolTip(
            f"Nexora Voice Mode · {state} · Click to {'resume' if self._paused else 'pause'} · Right-click for options"
        )
        self.update()

    def set_status(self, status: str):
        self._status = status
        if not self._paused:
            self.setToolTip("Nexora Voice Mode · " + status + " · Click to pause · Right-click for options")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        center = self.rect().center()
        cx, cy = float(center.x()), float(center.y())

        if self._paused:
            inner = QColor(205, 215, 226, 225)
            mid = QColor(145, 164, 184, 145)
            rim = QColor(240, 246, 252, 190)
        else:
            inner = QColor(255, 255, 255, 248)
            mid = QColor(190, 226, 250, 175)
            rim = QColor(248, 253, 255, 230)

        gradient = QRadialGradient(cx, cy, 34)
        gradient.setColorAt(0.0, inner)
        gradient.setColorAt(0.42, QColor(224, 242, 255, 215))
        gradient.setColorAt(0.76, mid)
        gradient.setColorAt(1.0, QColor(95, 157, 205, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(gradient)
        painter.drawEllipse(5, 5, 72, 72)

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(rim, 1.7))
        painter.drawEllipse(12, 12, 58, 58)

        # Minimal static double-ring identity. Premium motion is intentionally deferred.
        painter.save()
        painter.translate(center)
        painter.rotate(-25)
        painter.setPen(QPen(QColor(255, 255, 255, 225), 2.0))
        painter.drawEllipse(-30, -12, 60, 24)
        painter.rotate(55)
        painter.setPen(QPen(QColor(155, 205, 240, 190), 1.4))
        painter.drawEllipse(-31, -10, 62, 20)
        painter.restore()

        if self._paused:
            painter.setPen(QPen(QColor(92, 112, 132, 220), 2.6))
            painter.drawLine(int(cx - 5), int(cy - 7), int(cx - 5), int(cy + 7))
            painter.drawLine(int(cx + 5), int(cy - 7), int(cx + 5), int(cy + 7))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._moved = False
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            target = event.globalPosition().toPoint() - self._drag_offset
            if (target - self.pos()).manhattanLength() > 4:
                self._moved = True
            if self._moved:
                self.move(target)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if not self._moved:
                self.on_toggle()
            self._drag_offset = None
            event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.on_open_chat()
            event.accept()

    def _show_context_menu(self, global_pos: QPoint):
        menu = QMenu(self)
        open_action = QAction("Open conversation", self)
        toggle_text = "Resume voice mode" if self._paused else "Pause voice mode"
        toggle_action = QAction(toggle_text, self)
        end_action = QAction("End voice mode", self)
        open_action.triggered.connect(self.on_open_chat)
        toggle_action.triggered.connect(self.on_toggle)
        end_action.triggered.connect(self.on_end_voice)
        menu.addAction(open_action)
        menu.addAction(toggle_action)
        menu.addSeparator()
        menu.addAction(end_action)
        menu.exec(global_pos)

    def showEvent(self, event):
        super().showEvent(event)
        self.raise_()

