"""Interrupteur ON/OFF animé."""

from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPointF,
    QRect,
    QRectF,
    QSize,
    Qt,
    QVariantAnimation,
)
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPalette, QPen
from PySide6.QtWidgets import QAbstractButton

from arrera_qt._qt import (
    KEYBOARD_FOCUS_REASONS,
    AProperty,
    blend_colors,
    match_overload,
    with_alpha,
)
from arrera_qt.arrera_theme import Arrera_Theme

_TRACK_WIDTH = 50
_TRACK_HEIGHT = 28
_SPACING = 10


class ASwitch(QAbstractButton):
    """ASwitch(parent=None) ou ASwitch(text, parent=None)."""

    def __init__(self, *args, parent=None):
        values, parent = match_overload(args, parent, (), (str,))
        self._progress = 0.0
        self._hovered = False
        self._showFocusRing = False
        self._hasCustomActiveCol = False
        self._customActiveCol = QColor()
        self._anim = None
        super().__init__(parent)

        self.setCheckable(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._updateCursor()

        self._anim = QVariantAnimation(self)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._onAnimationValue)
        self.toggled.connect(self._onToggled)

        self._updateThemeColors()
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

    def _get_active_color(self) -> QColor:
        if self._hasCustomActiveCol:
            return QColor(self._customActiveCol)
        return self.palette().color(QPalette.ColorRole.Highlight)

    def setActiveColor(self, col: QColor) -> None:
        """Couleur de l'état actif ; une couleur invalide rend la main au thème."""
        col = QColor(col)
        self._hasCustomActiveCol = col.isValid()
        if self._hasCustomActiveCol:
            self._customActiveCol = col
        self.update()

    def resetActiveColor(self) -> None:
        self._hasCustomActiveCol = False
        self.update()

    activeColor = AProperty(QColor, _get_active_color, setActiveColor)

    def _updateThemeColors(self) -> None:
        if self._anim is not None:
            self._anim.setDuration(Arrera_Theme.currentTokens().animationDuration)

    def _animateProgress(self, target: float) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._progress)
        self._anim.setEndValue(target)
        self._anim.start()

    def nextCheckState(self) -> None:
        self.setChecked(not self.isChecked())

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
                self._updateThemeColors()
                self.update()
            case QEvent.Type.EnabledChange:
                self._updateCursor()
                self.update()
            case QEvent.Type.FontChange:
                self.updateGeometry()

    def sizeHint(self) -> QSize:
        width = _TRACK_WIDTH + 4
        height = _TRACK_HEIGHT + 4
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

            tokens = Arrera_Theme.currentTokens()
            window_text = self.palette().color(QPalette.ColorRole.WindowText)
            highlight = self._get_active_color()
            highlighted_text = self.palette().color(QPalette.ColorRole.HighlightedText)
            enabled = self.isEnabled()
            hovered = self._hovered and enabled
            progress = self._progress

            track_x = 2.0
            track_y = (self.height() - _TRACK_HEIGHT) / 2.0
            track_rect = QRectF(track_x, track_y, _TRACK_WIDTH, _TRACK_HEIGHT)
            track_radius = _TRACK_HEIGHT / 2.0

            # Anneau de focus clavier
            if self._showFocusRing and self.hasFocus() and enabled:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(with_alpha(highlight, 190), 2.0))
                painter.drawRoundedRect(
                    track_rect.adjusted(-2.0, -2.0, 2.0, 2.0),
                    track_radius + 2.0,
                    track_radius + 2.0,
                )

            # Couleurs de la piste et de la bordure
            off_track = tokens.surfaceContainer
            on_track = highlight
            if hovered:
                off_track = blend_colors(off_track, window_text, 0.06)
                on_track = blend_colors(on_track, highlighted_text, 0.10)

            if enabled:
                track_col = blend_colors(off_track, on_track, progress)
                border_col = blend_colors(tokens.outline, on_track, progress)
            else:
                track_col = with_alpha(window_text, 24)
                border_col = with_alpha(window_text, 40)

            painter.setBrush(track_col)
            painter.setPen(QPen(border_col, 1.5))
            painter.drawRoundedRect(
                track_rect.adjusted(0.75, 0.75, -0.75, -0.75), track_radius, track_radius
            )

            # Curseur animé : 16 px éteint, 22 px allumé, +2 px au clic
            thumb_diameter = 16.0 + 6.0 * progress
            if self.isDown() and enabled:
                thumb_diameter += 2.0
            elif hovered and progress < 0.5:
                thumb_diameter += 1.5

            off_center_x = track_x + track_radius
            on_center_x = track_x + _TRACK_WIDTH - track_radius
            center = QPointF(
                off_center_x + (on_center_x - off_center_x) * progress, track_y + track_radius
            )

            thumb_col = blend_colors(with_alpha(window_text, 165), highlighted_text, progress)
            if not enabled:
                thumb_col = with_alpha(window_text, 95)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(thumb_col)
            painter.drawEllipse(center, thumb_diameter / 2.0, thumb_diameter / 2.0)

            # Texte optionnel à droite
            if self.text():
                painter.setPen(window_text if enabled else with_alpha(window_text, 97))
                painter.setFont(self.font())
                text_left = int(track_x + _TRACK_WIDTH + _SPACING)
                painter.drawText(
                    QRect(text_left, 0, self.width() - text_left, self.height()),
                    Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                    self.text(),
                )
