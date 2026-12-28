"""Bouton radio animé."""

from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QRect,
    QSize,
    Qt,
    QVariantAnimation,
)
from PySide6.QtGui import QFontMetrics, QPainter, QPalette, QPen
from PySide6.QtWidgets import QRadioButton

from arrera_qt._qt import KEYBOARD_FOCUS_REASONS, blend_colors, match_overload, with_alpha
from arrera_qt.arrera_theme import Arrera_Theme

_OUTER_SIZE = 20
_HALO_SIZE = 30
_SPACING = 10


class ARadioButton(QRadioButton):
    """ARadioButton(parent=None) ou ARadioButton(text, parent=None)."""

    def __init__(self, *args, parent=None):
        values, parent = match_overload(args, parent, (), (str,))
        self._progress = 0.0
        self._hovered = False
        self._showFocusRing = False
        self._anim = None
        super().__init__(parent)

        self._updateCursor()

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(Arrera_Theme.currentTokens().animationDuration)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._onAnimationValue)
        self.toggled.connect(self._onToggled)

        if values:
            self.setText(values[0])

    def _onAnimationValue(self, value: float) -> None:
        self._progress = float(value)
        self.update()

    def _onToggled(self, checked: bool) -> None:
        self._animateProgress(1.0 if checked else 0.0)

    def _updateCursor(self) -> None:
        enabled = self.isEnabled()
        self.setCursor(Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)

    def _animateProgress(self, target: float) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._progress)
        self._anim.setEndValue(target)
        self._anim.start()

    def hitButton(self, pos: QPoint) -> bool:
        """Tout le rectangle est cliquable."""
        return self.rect().contains(pos)

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self._showFocusRing = event.reason() in KEYBOARD_FOCUS_REASONS
        self.update()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self._showFocusRing = False
        self.update()

    def changeEvent(self, event):
        super().changeEvent(event)
        match event.type():
            case QEvent.Type.PaletteChange:
                if self._anim is not None:
                    self._anim.setDuration(Arrera_Theme.currentTokens().animationDuration)
                self.update()
            case QEvent.Type.EnabledChange:
                self._updateCursor()
                self.update()
            case QEvent.Type.FontChange:
                self.updateGeometry()

    def sizeHint(self) -> QSize:
        width = height = _HALO_SIZE
        if self.text():
            metrics = QFontMetrics(self.font())
            width += _SPACING + metrics.horizontalAdvance(self.text())
            height = max(height, metrics.height() + 6)
        return QSize(width, height)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            window_text = self.palette().color(QPalette.ColorRole.WindowText)
            highlight = self.palette().color(QPalette.ColorRole.Highlight)
            enabled = self.isEnabled()
            progress = self._progress

            center = QPointF(_HALO_SIZE / 2.0, self.height() / 2.0)
            outer_radius = _OUTER_SIZE / 2.0

            # Halo au survol ou au clic
            if enabled and (self._hovered or self.isDown()):
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(
                    with_alpha(highlight, 42) if self.isDown() else with_alpha(window_text, 18)
                )
                painter.drawEllipse(center, _HALO_SIZE / 2.0, _HALO_SIZE / 2.0)

            # Anneau de focus clavier
            if self._showFocusRing and self.hasFocus() and enabled:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(with_alpha(highlight, 195), 2.0))
                painter.drawEllipse(center, outer_radius + 2.5, outer_radius + 2.5)

            # Cercle extérieur
            if not enabled:
                ring_col = with_alpha(window_text, 60)
            elif self._hovered and progress < 0.5:
                ring_col = with_alpha(window_text, 165)
            else:
                ring_col = blend_colors(Arrera_Theme.currentTokens().outline, highlight, progress)

            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(ring_col, 2.0))
            painter.drawEllipse(center, outer_radius - 1.0, outer_radius - 1.0)

            # Point central animé
            if progress > 0.05:
                dot_radius = 5.0 * progress
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(highlight if enabled else with_alpha(window_text, 75))
                painter.drawEllipse(center, dot_radius, dot_radius)

            # Texte
            if self.text():
                painter.setPen(window_text if enabled else with_alpha(window_text, 97))
                painter.setFont(self.font())
                text_left = _HALO_SIZE + _SPACING - 4
                painter.drawText(
                    QRect(text_left, 0, self.width() - text_left, self.height()),
                    Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                    self.text(),
                )
