"""Conteneur « carte » arrondi."""

from __future__ import annotations

from enum import IntEnum

from PySide6.QtCore import QEvent, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import QFrame

from arrera_qt._qt import AProperty, transparent
from arrera_qt.arrera_theme import Arrera_Theme


class AFrame(QFrame):
    class CardStyle(IntEnum):
        Filled = 0
        Elevated = 1
        Outlined = 2

    cardStyleChanged = Signal(object)
    cornerRadiusChanged = Signal(int)

    def __init__(self, parent=None):
        self._cardStyle = self.CardStyle.Filled
        self._cornerRadius = 16
        self._hasCustomRadius = False
        self._hasCustomBgCol = False
        self._bgCol = QColor()
        self._borderCol = QColor()
        super().__init__(parent)

        self.setFrameShape(QFrame.Shape.NoFrame)
        self._updateThemeColors()

    def _get_card_style(self) -> CardStyle:
        return self._cardStyle

    def setCardStyle(self, style: CardStyle) -> None:
        style = self.CardStyle(style)
        if self._cardStyle == style:
            return
        self._cardStyle = style
        self._updateThemeColors()
        self.update()
        self.cardStyleChanged.emit(self._cardStyle)

    def _get_corner_radius(self) -> int:
        return self._cornerRadius

    def setCornerRadius(self, radius: int) -> None:
        clamped = max(0, radius)
        self._hasCustomRadius = True
        if self._cornerRadius == clamped:
            return
        self._cornerRadius = clamped
        self.update()
        self.cornerRadiusChanged.emit(self._cornerRadius)

    def _get_background_color(self) -> QColor:
        return QColor(self._bgCol)

    def setBackgroundColor(self, col: QColor) -> None:
        """Couleur de fond imposée ; une couleur invalide rend la main au thème."""
        col = QColor(col)
        self._hasCustomBgCol = col.isValid()
        if self._hasCustomBgCol:
            self._bgCol = col
        self._updateThemeColors()
        self.update()

    def resetBackgroundColor(self) -> None:
        self._hasCustomBgCol = False
        self._updateThemeColors()
        self.update()

    cardStyle = AProperty(int, _get_card_style, setCardStyle, notify=cardStyleChanged)
    cornerRadius = AProperty(int, _get_corner_radius, setCornerRadius, notify=cornerRadiusChanged)
    backgroundColor = AProperty(QColor, _get_background_color, setBackgroundColor)

    def _updateThemeColors(self) -> None:
        window_col = self.palette().color(QPalette.ColorRole.Window)
        tokens = Arrera_Theme.currentTokens()

        if not self._hasCustomRadius:
            self._cornerRadius = tokens.radiusLarge

        match self._cardStyle:
            case self.CardStyle.Filled:
                background = (
                    tokens.surfaceElevated
                    if tokens.surfaceElevated != window_col
                    else tokens.surfaceContainer
                )
                self._borderCol = transparent()
            case self.CardStyle.Elevated:
                background = tokens.surfaceElevated
                self._borderCol = tokens.outlineVariant
            case self.CardStyle.Outlined:
                background = transparent()
                self._borderCol = tokens.outline

        if not self._hasCustomBgCol:
            self._bgCol = background

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self._updateThemeColors()
            self.update()

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            is_dark = self.palette().color(QPalette.ColorRole.Window).lightness() < 128
            radius = float(self._cornerRadius)
            card_rect = QRectF(self.rect())
            elevated = self._cardStyle == self.CardStyle.Elevated

            if elevated:
                # Ombre douce style GTK4 .card, sans QGraphicsEffect.
                card_rect.adjust(1.0, 0.5, -1.0, -2.5)

                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(0, 0, 0, 55 if is_dark else 14))
                painter.drawRoundedRect(card_rect.translated(0.0, 2.0), radius, radius)

                painter.setBrush(QColor(0, 0, 0, 75 if is_dark else 22))
                painter.drawRoundedRect(card_rect.translated(0.0, 1.0), radius, radius)

            if self._borderCol.alpha() > 0:
                if not elevated:
                    card_rect.adjust(0.5, 0.5, -0.5, -0.5)
                painter.setPen(QPen(self._borderCol, 1.0))
            else:
                painter.setPen(Qt.PenStyle.NoPen)

            painter.setBrush(self._bgCol)
            painter.drawRoundedRect(card_rect, radius, radius)
