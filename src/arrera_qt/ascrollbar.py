"""Barre de défilement fine, sans flèches."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QRectF, QSize, Qt
from PySide6.QtGui import QPainter, QPalette
from PySide6.QtWidgets import QScrollBar

from arrera_qt._qt import match_overload, q_bound, q_round, with_alpha

_BAR_BREADTH = 10


class AScrollBar(QScrollBar):
    """AScrollBar(parent=None) ou AScrollBar(orientation, parent=None)."""

    def __init__(self, *args, parent=None):
        values, parent = match_overload(args, parent, (), (Qt.Orientation,))
        self._hovered = False
        self._dragging = False
        self._dragStartValue = 0
        self._dragStartPos = QPoint()
        super().__init__(values[0] if values else Qt.Orientation.Vertical, parent)

        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)

    def _isVertical(self) -> bool:
        return self.orientation() == Qt.Orientation.Vertical

    def sizeHint(self) -> QSize:
        return QSize(_BAR_BREADTH, 100) if self._isVertical() else QSize(100, _BAR_BREADTH)

    def _handleRect(self) -> QRectF:
        span = self.maximum() - self.minimum()
        if span <= 0:
            return QRectF()

        vertical = self._isVertical()
        thickness = 6.0 if self._hovered or self._dragging else 4.0
        margin = 2.0

        groove_len = max(1.0, (self.height() if vertical else self.width()) - margin * 2.0)
        total_units = max(1.0, float(span + self.pageStep()))
        handle_len = q_bound(24.0, groove_len * (self.pageStep() / total_units), groove_len)
        ratio = (self.value() - self.minimum()) / span
        along = margin + (groove_len - handle_len) * ratio

        if vertical:
            return QRectF(self.width() - thickness - 2.0, along, thickness, handle_len)
        return QRectF(along, self.height() - thickness - 2.0, handle_len, thickness)

    def _freeLength(self, handle: QRectF) -> float:
        """Longueur que la poignée peut parcourir."""
        if self._isVertical():
            return max(1.0, self.height() - handle.height() - 4.0)
        return max(1.0, self.width() - handle.width() - 4.0)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return

        span = self.maximum() - self.minimum()
        if span <= 0:
            return

        handle = self._handleRect()
        position = event.position()
        if handle.adjusted(-4.0, -4.0, 4.0, 4.0).contains(position):
            self._dragging = True
            self._dragStartValue = self.value()
            self._dragStartPos = position.toPoint()
            self.setSliderDown(True)
            self.update()
        else:
            # Saut direct vers la position cliquée.
            if self._isVertical():
                offset = position.y() - 2.0 - handle.height() / 2.0
            else:
                offset = position.x() - 2.0 - handle.width() / 2.0
            ratio = q_bound(0.0, offset / self._freeLength(handle), 1.0)
            self.setValue(self.minimum() + q_round(ratio * span))
        event.accept()

    def mouseMoveEvent(self, event):
        if not self._dragging:
            super().mouseMoveEvent(event)
            return

        span = self.maximum() - self.minimum()
        if span <= 0:
            return

        delta = event.position().toPoint() - self._dragStartPos
        delta_px = delta.y() if self._isVertical() else delta.x()
        delta_value = q_round(delta_px / self._freeLength(self._handleRect()) * span)
        self.setValue(q_bound(self.minimum(), self._dragStartValue + delta_value, self.maximum()))
        event.accept()

    def mouseReleaseEvent(self, event):
        if self._dragging and event.button() == Qt.MouseButton.LeftButton:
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

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.Type.PaletteChange, QEvent.Type.EnabledChange):
            self.update()

    def paintEvent(self, event):
        handle = self._handleRect()
        if handle.isEmpty():
            return

        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            window_text = self.palette().color(QPalette.ColorRole.WindowText)
            alpha = 175 if self._dragging else (128 if self._hovered else 72)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(with_alpha(window_text, alpha))
            radius = min(handle.width(), handle.height()) / 2.0
            painter.drawRoundedRect(handle, radius, radius)
