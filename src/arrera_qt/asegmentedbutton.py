"""Sélecteur à segments, avec pilule active coulissante."""

from __future__ import annotations

from typing import Any, NamedTuple

import shiboken6
from PySide6.QtCore import (
    QAbstractAnimation,
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QVariantAnimation,
    Signal,
    Slot,
)
from PySide6.QtGui import QFont, QFontMetrics, QIcon, QPainter, QPalette, QPen, QPixmap
from PySide6.QtWidgets import QWidget

from arrera_qt._qt import KEYBOARD_FOCUS_REASONS, AProperty, q_bound, with_alpha
from arrera_qt.arrera_theme import Arrera_Theme

_PADDING = 3.0
_ICON_SIZE = 16


class _Segment(NamedTuple):
    icon: QIcon
    text: str
    data: Any


class ASegmentedButton(QWidget):
    currentIndexChanged = Signal(int)
    # Émis à chaque clic, même si le segment était déjà actif.
    segmentClicked = Signal(int)

    def __init__(self, parent=None):
        self._segments: list[_Segment] = []
        self._currentIndex = -1
        self._hoveredIndex = -1
        self._pressedIndex = -1
        self._showFocusRing = False
        self._indicatorX = 0.0
        self._indicatorW = 0.0
        self._startX = 0.0
        self._startW = 0.0
        self._targetX = 0.0
        self._targetW = 0.0
        self._anim = None
        super().__init__(parent)

        self.setMinimumHeight(40)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(Arrera_Theme.currentTokens().animationDuration)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._onAnimationValue)

    def _onAnimationValue(self, value: float) -> None:
        t = float(value)
        self._indicatorX = self._startX + (self._targetX - self._startX) * t
        self._indicatorW = self._startW + (self._targetW - self._startW) * t
        self.update()

    def addSegment(self, *args, data: Any = None) -> int:
        """addSegment(text, data=None) ou addSegment(icon, text, data=None) ; renvoie l'index."""
        match args:
            case (str() as text,):
                icon = QIcon()
            case (str() as text, value) if data is None:
                icon, data = QIcon(), value
            case (QIcon() | QPixmap() as image, str() as text):
                icon = QIcon(image)
            case (QIcon() | QPixmap() as image, str() as text, value) if data is None:
                icon, data = QIcon(image), value
            case _:
                received = ", ".join(type(arg).__name__ for arg in args)
                raise TypeError(f"arguments d'addSegment non pris en charge : ({received})")

        self._segments.append(_Segment(icon, text, data))
        if self._currentIndex < 0:
            self._currentIndex = 0
        self.updateGeometry()
        self._updateIndicatorImmediate()
        self.update()
        return len(self._segments) - 1

    def clear(self) -> None:
        self._segments.clear()
        self._currentIndex = -1
        self._hoveredIndex = -1
        self._pressedIndex = -1
        self.updateGeometry()
        self.update()

    def count(self) -> int:
        return len(self._segments)

    def _segment(self, index: int) -> _Segment | None:
        return self._segments[index] if 0 <= index < len(self._segments) else None

    def _get_current_index(self) -> int:
        return self._currentIndex

    def currentData(self) -> Any:
        return self.segmentData(self._currentIndex)

    def segmentText(self, index: int) -> str:
        segment = self._segment(index)
        return segment.text if segment else ""

    def segmentData(self, index: int) -> Any:
        segment = self._segment(index)
        return segment.data if segment else None

    def setCurrentData(self, data: Any) -> None:
        """Active le premier segment portant cette donnée ; sans effet s'il n'y en a pas."""
        for index, segment in enumerate(self._segments):
            if segment.data == data:
                self.setCurrentIndex(index)
                return

    @Slot(int)
    def setCurrentIndex(self, index: int) -> None:
        if self._segment(index) is None or index == self._currentIndex:
            return
        self._currentIndex = index
        self._animateIndicatorTo(index)
        self.currentIndexChanged.emit(self._currentIndex)

    currentIndex = AProperty(int, _get_current_index, setCurrentIndex, notify=currentIndexChanged)

    def _segmentRect(self, index: int) -> QRectF:
        if self._segment(index) is None:
            return QRectF()
        inner_width = max(0.0, self.width() - _PADDING * 2.0)
        width = inner_width / len(self._segments)
        return QRectF(_PADDING + index * width, _PADDING, width, self.height() - _PADDING * 2.0)

    def _segmentAt(self, pos: QPoint) -> int:
        if not self._segments or not self.rect().contains(pos):
            return -1
        width = max(1.0, (self.width() - _PADDING * 2.0) / len(self._segments))
        return q_bound(0, int((pos.x() - _PADDING) / width), len(self._segments) - 1)

    def _updateIndicatorImmediate(self) -> None:
        rect = self._segmentRect(self._currentIndex)
        self._indicatorX = rect.x()
        self._indicatorW = rect.width()

    def _animateIndicatorTo(self, index: int) -> None:
        target = self._segmentRect(index)
        if not self.isVisible() or self._indicatorW <= 0.0:
            self._indicatorX = target.x()
            self._indicatorW = target.width()
            self.update()
            return
        self._anim.stop()
        self._startX = self._indicatorX
        self._startW = self._indicatorW
        self._targetX = target.x()
        self._targetW = target.width()
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def mouseMoveEvent(self, event):
        if self.isEnabled():
            index = self._segmentAt(event.position().toPoint())
            if index != self._hoveredIndex:
                self._hoveredIndex = index
                self.update()
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        if self.isEnabled() and event.button() == Qt.MouseButton.LeftButton:
            self._pressedIndex = self._segmentAt(event.position().toPoint())
            self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if self.isEnabled() and event.button() == Qt.MouseButton.LeftButton:
            index = self._segmentAt(event.position().toPoint())
            if index >= 0 and index == self._pressedIndex:
                # Une fonction reliée à ces signaux peut supprimer le widget.
                self.setCurrentIndex(index)
                if not shiboken6.isValid(self):
                    return
                self.segmentClicked.emit(index)
                if not shiboken6.isValid(self):
                    return
            self._pressedIndex = -1
            self.update()
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event):
        self._hoveredIndex = -1
        self._pressedIndex = -1
        self.update()
        super().leaveEvent(event)

    def keyPressEvent(self, event):
        if self.isEnabled() and self._segments:
            if event.key() == Qt.Key.Key_Left:
                self.setCurrentIndex(max(0, self._currentIndex - 1))
                return
            if event.key() == Qt.Key.Key_Right:
                self.setCurrentIndex(min(len(self._segments) - 1, self._currentIndex + 1))
                return
        super().keyPressEvent(event)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self._showFocusRing = event.reason() in KEYBOARD_FOCUS_REASONS
        self.update()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self._showFocusRing = False
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._anim.state() != QAbstractAnimation.State.Running:
            self._updateIndicatorImmediate()

    def changeEvent(self, event):
        super().changeEvent(event)
        match event.type():
            case QEvent.Type.PaletteChange:
                if self._anim is not None:
                    self._anim.setDuration(Arrera_Theme.currentTokens().animationDuration)
                self.update()
            case QEvent.Type.EnabledChange:
                enabled = self.isEnabled()
                self.setCursor(
                    Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor
                )
                self.update()
            case QEvent.Type.FontChange:
                self.updateGeometry()

    def sizeHint(self) -> QSize:
        if not self._segments:
            return QSize(160, 40)

        metrics = QFontMetrics(self.font())
        max_width = 56
        for segment in self._segments:
            width = 24
            if not segment.icon.isNull():
                width += _ICON_SIZE + (6 if segment.text else 0)
            if segment.text:
                width += metrics.horizontalAdvance(segment.text)
            max_width = max(max_width, width)
        return QSize(max_width * len(self._segments) + 6, max(40, metrics.height() + 18))

    def minimumSizeHint(self) -> QSize:
        return QSize(max(100, len(self._segments) * 48), 40)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            tokens = Arrera_Theme.currentTokens()
            window_text = self.palette().color(QPalette.ColorRole.WindowText)
            highlight = self.palette().color(QPalette.ColorRole.Highlight)
            highlighted_text = self.palette().color(QPalette.ColorRole.HighlightedText)
            enabled = self.isEnabled()

            outer_rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
            outer_radius = outer_rect.height() / 2.0

            # 1. Fond conteneur en pilule
            painter.setBrush(tokens.surfaceContainer if enabled else with_alpha(window_text, 20))
            border_col = tokens.outlineVariant if enabled else with_alpha(window_text, 28)
            painter.setPen(QPen(border_col, 1.0))
            painter.drawRoundedRect(outer_rect, outer_radius, outer_radius)

            if self._showFocusRing and self.hasFocus() and enabled:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(with_alpha(highlight, 195), 2.0))
                painter.drawRoundedRect(
                    outer_rect.adjusted(0.5, 0.5, -0.5, -0.5), outer_radius, outer_radius
                )

            if not self._segments:
                return

            # 2. Séparateurs entre segments non sélectionnés
            painter.setPen(QPen(tokens.outlineVariant, 1.0))
            for index in range(1, len(self._segments)):
                if self._currentIndex in (index, index - 1):
                    continue
                rect = self._segmentRect(index)
                painter.drawLine(
                    QPointF(rect.left(), rect.top() + 8.0),
                    QPointF(rect.left(), rect.bottom() - 8.0),
                )

            # 3. Survol d'un segment inactif
            if self._hoveredIndex >= 0 and self._hoveredIndex != self._currentIndex and enabled:
                rect = self._segmentRect(self._hoveredIndex)
                pressed = self._pressedIndex == self._hoveredIndex
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(with_alpha(window_text, 32 if pressed else 18))
                painter.drawRoundedRect(rect, rect.height() / 2.0, rect.height() / 2.0)

            # 4. Pilule active coulissante
            if self._currentIndex >= 0 and self._indicatorW > 0.0:
                rect = QRectF(self._indicatorX, 3.0, self._indicatorW, self.height() - 6.0)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(highlight if enabled else with_alpha(window_text, 60))
                painter.drawRoundedRect(rect, rect.height() / 2.0, rect.height() / 2.0)

            # 5. Icônes et textes
            font = QFont(self.font())
            font.setWeight(QFont.Weight.Medium)
            painter.setFont(font)
            metrics = QFontMetrics(font)

            for index, segment in enumerate(self._segments):
                rect = self._segmentRect(index)
                if not enabled:
                    painter.setPen(with_alpha(window_text, 97))
                else:
                    painter.setPen(highlighted_text if index == self._currentIndex else window_text)

                has_icon = not segment.icon.isNull()
                spacing = 6 if has_icon and segment.text else 0
                text_width = metrics.horizontalAdvance(segment.text) if segment.text else 0
                total_width = (_ICON_SIZE if has_icon else 0) + spacing + text_width

                x = rect.center().x() - total_width / 2.0
                if has_icon:
                    segment.icon.paint(
                        painter,
                        int(x),
                        int(rect.center().y() - _ICON_SIZE / 2.0),
                        _ICON_SIZE,
                        _ICON_SIZE,
                        Qt.AlignmentFlag.AlignCenter,
                        QIcon.Mode.Normal if enabled else QIcon.Mode.Disabled,
                    )
                    x += _ICON_SIZE + spacing
                if segment.text:
                    painter.drawText(
                        QRectF(x, rect.top(), text_width + 4, rect.height()),
                        Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                        segment.text,
                    )
