"""Texte typographié qui suit le thème."""

from __future__ import annotations

from enum import IntEnum

from PySide6.QtCore import QEvent, Signal
from PySide6.QtGui import QFont, QPalette
from PySide6.QtWidgets import QApplication, QLabel

from arrera_qt._qt import AProperty, match_overload, q_round


class ALabel(QLabel):
    """ALabel(parent=None), ALabel(text, parent=None) ou ALabel(text, typography, parent=None)."""

    class Typography(IntEnum):
        Title = 0
        Subtitle = 1
        Body = 2
        Caption = 3

    typographyChanged = Signal(object)
    mutedChanged = Signal(bool)

    def __init__(self, *args, parent=None):
        values, parent = match_overload(args, parent, (), (str,), (str, int))
        self._typography = self.Typography.Body
        self._muted = False
        self._hasExplicitMuted = False
        base = QApplication.font()
        self._basePointSize = base.pointSizeF()
        self._basePixelSize = base.pixelSize()
        super().__init__(parent)

        self._applyTypography()
        self._applyTextColor()
        if values:
            self.setText(values[0])
        if len(values) == 2:
            self.setTypography(values[1])

    def _get_typography(self) -> Typography:
        return self._typography

    def setTypography(self, typography: Typography) -> None:
        typography = self.Typography(typography)
        if self._typography == typography:
            return
        self._typography = typography
        if not self._hasExplicitMuted:
            self._muted = self._typography == self.Typography.Caption
        self._applyTypography()
        self._applyTextColor()
        self.typographyChanged.emit(self._typography)

    def isMuted(self) -> bool:
        return self._muted

    def setMuted(self, muted: bool) -> None:
        self._hasExplicitMuted = True
        if self._muted == muted:
            return
        self._muted = muted
        self._applyTextColor()
        self.mutedChanged.emit(self._muted)

    typography = AProperty(int, _get_typography, setTypography, notify=typographyChanged)
    muted = AProperty(bool, isMuted, setMuted, notify=mutedChanged)

    def _applyTypography(self) -> None:
        match self._typography:
            case self.Typography.Title:
                delta_pt, min_pt, weight = 5.0, 16, QFont.Weight.Bold
            case self.Typography.Subtitle:
                delta_pt, min_pt, weight = 2.0, 13, QFont.Weight.DemiBold
            case self.Typography.Body:
                delta_pt, min_pt, weight = 0.0, 10, QFont.Weight.Normal
            case self.Typography.Caption:
                delta_pt, min_pt, weight = -1.5, 10, QFont.Weight.Normal

        font = QFont(self.font())
        font.setWeight(weight)
        if self._basePointSize > 0.0:
            font.setPointSizeF(max(float(min_pt), self._basePointSize + delta_pt))
        elif self._basePixelSize > 0:
            font.setPixelSize(max(11, self._basePixelSize + q_round(delta_pt * 1.33)))

        self.setFont(font)
        self.updateGeometry()

    def _applyTextColor(self) -> None:
        color = QApplication.palette().color(QPalette.ColorRole.WindowText)
        if not self.isEnabled():
            color.setAlpha(97)
        elif self._muted:
            color.setAlpha(165)
        else:
            color.setAlpha(255)

        # Ne fixer que WindowText : une palette entièrement figée ne recevrait plus
        # les changements de thème propagés par la fenêtre parente.
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.WindowText, color)
        self.setPalette(palette)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (
            QEvent.Type.ApplicationPaletteChange,
            QEvent.Type.PaletteChange,
            QEvent.Type.ParentChange,
            QEvent.Type.EnabledChange,
        ):
            self._applyTextColor()
