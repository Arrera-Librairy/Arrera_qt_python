"""Curseur de réglage, horizontal ou vertical."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QPainter, QPalette, QPen
from PySide6.QtWidgets import QSlider

from arrera_qt._qt import (
    KEYBOARD_FOCUS_REASONS,
    match_overload,
    q_bound,
    q_round,
    with_alpha,
)
from arrera_qt.arrera_theme import Arrera_Theme

_BREADTH = 32
_TRACK_THICKNESS = 8.0
_THUMB_PADDING = 14.0


class ASlider(QSlider):
    """ASlider(parent=None) ou ASlider(orientation, parent=None) ; horizontal par défaut."""

    def __init__(self, *args, parent=None):
        values, parent = match_overload(args, parent, (), (Qt.Orientation,))
        self._hovered = False
        self._dragging = False
        self._showFocusRing = False
        super().__init__(values[0] if values else Qt.Orientation.Horizontal, parent)

        self._updateCursor()
        self.setMouseTracking(True)

    def _updateCursor(self) -> None:
        enabled = self.isEnabled()
        self.setCursor(Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)

    def _isHorizontal(self) -> bool:
        return self.orientation() == Qt.Orientation.Horizontal

    def _normalizedValue(self) -> float:
        span = self.maximum() - self.minimum()
        return (self.value() - self.minimum()) / span if span > 0 else 0.0

    def _valueFromMousePos(self, pos: QPoint) -> int:
        span = self.maximum() - self.minimum()
        if span <= 0:
            return self.minimum()

        if self._isHorizontal():
            usable = max(1.0, self.width() - _THUMB_PADDING * 2.0)
            ratio = (pos.x() - _THUMB_PADDING) / usable
        else:
            usable = max(1.0, self.height() - _THUMB_PADDING * 2.0)
            ratio = 1.0 - (pos.y() - _THUMB_PADDING) / usable
        if self.invertedAppearance():
            ratio = 1.0 - ratio
        return self.minimum() + q_round(q_bound(0.0, ratio, 1.0) * span)

    def _moveTo(self, event) -> None:
        # setValue() émet aussi sliderMoved, car le curseur est enfoncé.
        self.setValue(self._valueFromMousePos(event.position().toPoint()))

    def mousePressEvent(self, event):
        if self.isEnabled() and event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self.setSliderDown(True)
            self._moveTo(event)
            self.update()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.isEnabled() and self._dragging:
            self._moveTo(event)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._dragging:
            self._dragging = False
            self.setSliderDown(False)
            self.update()
            event.accept()
            return
        super().mouseReleaseEvent(event)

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
            case QEvent.Type.EnabledChange:
                self._updateCursor()
                self.update()
            case QEvent.Type.PaletteChange:
                self.update()

    def sizeHint(self) -> QSize:
        return QSize(180, _BREADTH) if self._isHorizontal() else QSize(_BREADTH, 180)

    def minimumSizeHint(self) -> QSize:
        return QSize(80, _BREADTH) if self._isHorizontal() else QSize(_BREADTH, 80)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            tokens = Arrera_Theme.currentTokens()
            window_text = self.palette().color(QPalette.ColorRole.WindowText)
            highlight = self.palette().color(QPalette.ColorRole.Highlight)
            highlighted_text = self.palette().color(QPalette.ColorRole.HighlightedText)
            enabled = self.isEnabled()
            inverted = self.invertedAppearance()

            ratio = self._normalizedValue()
            if inverted:
                ratio = 1.0 - ratio
            track_active = highlight if enabled else with_alpha(window_text, 85)
            track_radius = _TRACK_THICKNESS / 2.0

            # Géométrie de la piste, de sa partie active et du curseur
            if self._isHorizontal():
                cy = self.height() / 2.0
                length = max(1.0, self.width() - _THUMB_PADDING * 2.0)
                track = QRectF(_THUMB_PADDING, cy - track_radius, length, _TRACK_THICKNESS)
                thumb_x = _THUMB_PADDING + length * ratio
                thumb_center = QPointF(thumb_x, cy)
                if inverted:
                    active = QRectF(thumb_x, track.top(), track.right() - thumb_x, _TRACK_THICKNESS)
                else:
                    active = QRectF(
                        track.left(), track.top(), thumb_x - track.left(), _TRACK_THICKNESS
                    )
                active_length = active.width()
            else:
                cx = self.width() / 2.0
                length = max(1.0, self.height() - _THUMB_PADDING * 2.0)
                track = QRectF(cx - track_radius, _THUMB_PADDING, _TRACK_THICKNESS, length)
                thumb_y = _THUMB_PADDING + length * (1.0 - ratio)
                thumb_center = QPointF(cx, thumb_y)
                if inverted:
                    active = QRectF(
                        track.left(), track.top(), _TRACK_THICKNESS, thumb_y - track.top()
                    )
                else:
                    active = QRectF(
                        track.left(), thumb_y, _TRACK_THICKNESS, track.bottom() - thumb_y
                    )
                active_length = active.height()

            painter.setBrush(tokens.surfaceContainer if enabled else with_alpha(window_text, 24))
            border_col = tokens.outlineVariant if enabled else with_alpha(window_text, 30)
            painter.setPen(QPen(border_col, 1.0))
            painter.drawRoundedRect(track, track_radius, track_radius)

            if active_length > 1.0:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(track_active)
                painter.drawRoundedRect(active, track_radius, track_radius)

            # Halo au survol ou au glissement
            if enabled and (self._hovered or self._dragging):
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(with_alpha(highlight, 56 if self._dragging else 32))
                painter.drawEllipse(thumb_center, 15.0, 15.0)

            # Anneau de focus clavier
            if self._showFocusRing and self.hasFocus() and enabled:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(with_alpha(highlight, 200), 2.0))
                painter.drawEllipse(thumb_center, 12.5, 12.5)

            # Curseur
            thumb_radius = 10.5 if self._dragging else (9.5 if self._hovered else 8.5)
            painter.setPen(QPen(highlighted_text, 2.0))
            painter.setBrush(track_active)
            painter.drawEllipse(thumb_center, thumb_radius, thumb_radius)
