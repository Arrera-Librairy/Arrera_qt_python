"""Barre de navigation verticale arrondie."""

from __future__ import annotations

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QFrame, QVBoxLayout

from arrera_qt.arrera_theme import Arrera_Theme


class AApplicationBar(QFrame):
    """Crée son propre QVBoxLayout : ajouter les boutons avec layout().addWidget()."""

    def __init__(self, parent=None):
        self._baseCol = QColor()
        self._radius = 16
        super().__init__(parent)

        self.setMinimumWidth(80)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 24, 12, 24)
        layout.setSpacing(16)

        self._updateThemeColors()

    def _updateThemeColors(self) -> None:
        tokens = Arrera_Theme.currentTokens()
        self._baseCol = tokens.surfaceContainer
        self._radius = tokens.radiusLarge

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self._updateThemeColors()
            self.update()

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setBrush(self._baseCol)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(self.rect(), self._radius, self._radius)
