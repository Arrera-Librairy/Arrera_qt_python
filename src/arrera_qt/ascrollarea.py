"""Zone de défilement transparente avec barres fines."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QScrollArea

from arrera_qt.ascrollbar import AScrollBar


class AScrollArea(QScrollArea):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setVerticalScrollBar(AScrollBar(Qt.Orientation.Vertical, self))
        self.setHorizontalScrollBar(AScrollBar(Qt.Orientation.Horizontal, self))
        self.viewport().setAutoFillBackground(False)
