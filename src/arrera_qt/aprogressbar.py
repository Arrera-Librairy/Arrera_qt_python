"""Barre de progression animée, indéterminée si minimum = maximum = 0."""

from __future__ import annotations

from PySide6.QtCore import (
    QAbstractAnimation,
    QEasingCurve,
    QEvent,
    QRectF,
    QSize,
    Qt,
    QVariantAnimation,
)
from PySide6.QtGui import QFont, QFontMetrics, QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import QProgressBar

from arrera_qt._qt import q_bound, with_alpha
from arrera_qt.arrera_theme import Arrera_Theme


class AProgressBar(QProgressBar):
    def __init__(self, parent=None):
        self._animatedRatio = 0.0
        self._indeterminatePos = 0.0
        self._valueAnim = None
        self._indeterminateAnim = None
        super().__init__(parent)
        self.setTextVisible(False)

        self._valueAnim = QVariantAnimation(self)
        self._valueAnim.setDuration(Arrera_Theme.currentTokens().animationDuration)
        self._valueAnim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._valueAnim.valueChanged.connect(self._onValueAnimation)

        self._indeterminateAnim = QVariantAnimation(self)
        self._indeterminateAnim.setDuration(1400)
        self._indeterminateAnim.setStartValue(0.0)
        self._indeterminateAnim.setEndValue(1.0)
        self._indeterminateAnim.setLoopCount(-1)
        self._indeterminateAnim.setEasingCurve(QEasingCurve.Type.InOutSine)
        self._indeterminateAnim.valueChanged.connect(self._onIndeterminateAnimation)

        self.valueChanged.connect(self._onValueChanged)

    def _onValueAnimation(self, value: float) -> None:
        self._animatedRatio = float(value)
        self.update()

    def _onIndeterminateAnimation(self, value: float) -> None:
        self._indeterminatePos = float(value)
        self.update()

    def _onValueChanged(self, _value: int) -> None:
        if self._isIndeterminate():
            return
        target = self._currentTargetRatio()
        if not self.isVisible():
            self._animatedRatio = target
            self.update()
            return
        self._valueAnim.stop()
        self._valueAnim.setStartValue(self._animatedRatio)
        self._valueAnim.setEndValue(target)
        self._valueAnim.start()

    def _isIndeterminate(self) -> bool:
        return self.minimum() == 0 and self.maximum() == 0

    def _currentTargetRatio(self) -> float:
        span = self.maximum() - self.minimum()
        if span <= 0:
            return 0.0
        return q_bound(0.0, (self.value() - self.minimum()) / span, 1.0)

    def _syncIndeterminateAnimation(self) -> None:
        """L'animation ne tourne que si la barre est indéterminée, visible et activée."""
        if self._indeterminateAnim is None:
            return
        should_run = self._isIndeterminate() and self.isVisible() and self.isEnabled()
        running = self._indeterminateAnim.state() == QAbstractAnimation.State.Running
        if should_run and not running:
            self._indeterminateAnim.start()
        elif running and not should_run:
            self._indeterminateAnim.stop()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._isIndeterminate():
            self._animatedRatio = self._currentTargetRatio()
        self._syncIndeterminateAnimation()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._syncIndeterminateAnimation()

    def changeEvent(self, event):
        super().changeEvent(event)
        match event.type():
            case QEvent.Type.PaletteChange:
                if self._valueAnim is not None:
                    self._valueAnim.setDuration(Arrera_Theme.currentTokens().animationDuration)
                self.update()
            case QEvent.Type.EnabledChange:
                self._syncIndeterminateAnimation()
                self.update()

    def sizeHint(self) -> QSize:
        if self.isTextVisible():
            return QSize(200, max(22, QFontMetrics(self.font()).height() + 8))
        return QSize(200, 8)

    def minimumSizeHint(self) -> QSize:
        return QSize(60, 22 if self.isTextVisible() else 8)

    def _paintClipped(self, painter: QPainter, rect: QRectF, track: QRectF, radius: float) -> None:
        """Dessine la partie active sans déborder de la piste."""
        enabled = self.isEnabled()
        window_text = self.palette().color(QPalette.ColorRole.WindowText)
        highlight = self.palette().color(QPalette.ColorRole.Highlight)

        painter.save()
        clip = QPainterPath()
        clip.addRoundedRect(track, radius, radius)
        painter.setClipPath(clip)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(highlight if enabled else with_alpha(window_text, 80))
        painter.drawRoundedRect(rect, radius, radius)
        painter.restore()

    def paintEvent(self, event):
        # setRange() ne prévient pas les sous-classes : l'état est donc revu ici.
        self._syncIndeterminateAnimation()

        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            tokens = Arrera_Theme.currentTokens()
            window_text = self.palette().color(QPalette.ColorRole.WindowText)
            enabled = self.isEnabled()
            text_visible = self.isTextVisible()

            bar_height = min(float(self.height()), 24.0 if text_visible else 10.0)
            bar_y = (self.height() - bar_height) / 2.0
            track = QRectF(0.5, bar_y + 0.5, self.width() - 1.0, bar_height - 1.0)
            radius = track.height() / 2.0

            painter.setBrush(tokens.surfaceContainer if enabled else with_alpha(window_text, 24))
            painter.setPen(QPen(tokens.outlineVariant, 1.0))
            painter.drawRoundedRect(track, radius, radius)

            if self._isIndeterminate():
                width = max(28.0, track.width() * 0.34)
                travel = track.width() + width
                x = track.left() - width + travel * self._indeterminatePos
                rect = QRectF(x, track.top(), width, track.height())
                self._paintClipped(painter, rect, track, radius)
                return

            width = track.width() * self._animatedRatio
            if width > 1.0:
                x = track.right() - width if self.invertedAppearance() else track.left()
                rect = QRectF(x, track.top(), width, track.height())
                self._paintClipped(painter, rect, track, radius)

            if text_visible:
                font = QFont(self.font())
                font.setWeight(QFont.Weight.DemiBold)
                painter.setFont(font)
                if not enabled:
                    painter.setPen(with_alpha(window_text, 97))
                elif self._animatedRatio > 0.55:
                    painter.setPen(self.palette().color(QPalette.ColorRole.HighlightedText))
                else:
                    painter.setPen(window_text)
                painter.drawText(track, Qt.AlignmentFlag.AlignCenter, self.text())
