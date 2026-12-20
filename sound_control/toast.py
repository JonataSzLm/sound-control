"""Aviso flutuante no canto inferior direito da tela."""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QHBoxLayout,
                               QLabel, QVBoxLayout, QWidget)

MARGIN = 16


class Toast(QWidget):
    def __init__(self) -> None:
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)

        card = QFrame(self)
        card.setObjectName("toastCard")
        card.setStyleSheet("""
            #toastCard { background:#171a21; border:1px solid #2c3140; border-radius:14px; }
            QLabel { background:transparent; }
            #icon { background:#3b2a12; color:#f59e0b; border-radius:18px;
                    font-size:18px; font-weight:700; }
            #title { color:#f4f5f8; font-size:14px; font-weight:600; }
            #msg { color:#9aa3b8; font-size:12px; }
        """)
        shadow = QGraphicsDropShadowEffect(card, blurRadius=28, xOffset=0, yOffset=6)
        shadow.setColor(Qt.black)
        card.setGraphicsEffect(shadow)

        icon = QLabel("!")
        icon.setObjectName("icon")
        icon.setAlignment(Qt.AlignCenter)
        icon.setFixedSize(36, 36)
        self.title = QLabel("Fale mais baixo")
        self.title.setObjectName("title")
        self.msg = QLabel()
        self.msg.setObjectName("msg")
        text = QVBoxLayout()
        text.setSpacing(2)
        text.addWidget(self.title)
        text.addWidget(self.msg)
        row = QHBoxLayout(card)
        row.setContentsMargins(16, 14, 20, 14)
        row.setSpacing(14)
        row.addWidget(icon)
        row.addLayout(text)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        outer.addWidget(card)
        self.setFixedWidth(340)

        self._fade = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade.setEasingCurve(QEasingCurve.OutCubic)
        self._timer = QTimer(self, singleShot=True)
        self._timer.timeout.connect(self._fade_out)
        self._fade.finished.connect(self._after_fade)
        self._closing = False

    def show_warning(self, title: str, message: str, seconds: int = 5) -> None:
        self.title.setText(title)
        self.msg.setText(message)
        self.msg.setWordWrap(True)
        self.adjustSize()
        screen = QGuiApplication.primaryScreen().availableGeometry()
        self.move(screen.right() - self.width() + 1,
                  screen.bottom() - self.height() + 1)
        self._closing = False
        self._fade.stop()
        self._fade.setDuration(220)
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        self.setWindowOpacity(0.0)
        self.show()
        self._fade.start()
        self._timer.start(seconds * 1000)

    def _fade_out(self) -> None:
        self._closing = True
        self._fade.stop()
        self._fade.setDuration(400)
        self._fade.setStartValue(self.windowOpacity())
        self._fade.setEndValue(0.0)
        self._fade.start()

    def _after_fade(self) -> None:
        if self._closing:
            self.hide()

    def mousePressEvent(self, event) -> None:  # clique fecha
        self._timer.stop()
        self._fade_out()
