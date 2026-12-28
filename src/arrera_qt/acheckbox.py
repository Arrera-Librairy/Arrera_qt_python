"""Case à cocher animée, à deux ou trois états."""

from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    QSize,
    Qt,
    QVariantAnimation,
)
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import QCheckBox

from arrera_qt._qt import (
    KEYBOARD_FOCUS_REASONS,
    blend_colors,
    match_overload,
    transparent,
    with_alpha,
)
from arrera_qt.arrera_theme import Arrera_Theme

_BOX_SIZE = 20
_HALO_SIZE = 30
_SPACING = 10


class ACheckBox(QCheckBox):
    """ACheckBox(parent=None) ou ACheckBox(text, parent=None)."""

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
        self.checkStateChanged.connect(self._onCheckStateChanged)

        if values:
            self.setText(values[0])

    def _onAnimationValue(self, value: float) -> None:
        self._progress = float(value)
        self.update()

    def _onCheckStateChanged(self, state: Qt.CheckState) -> None:
        self._animateProgress(0.0 if state == Qt.CheckState.Unchecked else 1.0)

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

            palette = self.palette()
            window_text = palette.color(QPalette.ColorRole.WindowText)
            highlight = palette.color(QPalette.ColorRole.Highlight)
            enabled = self.isEnabled()
            progress = self._progress

            box_x = (_HALO_SIZE - _BOX_SIZE) / 2.0
            box_y = (self.height() - _BOX_SIZE) / 2.0
            box_rect = QRectF(box_x, box_y, _BOX_SIZE, _BOX_SIZE)
            box_radius = 6.0

            # Halo au survol ou au clic
            if enabled and (self._hovered or self.isDown()):
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(
                    with_alpha(highlight, 42) if self.isDown() else with_alpha(window_text, 18)
                )
                halo_y = (self.height() - _HALO_SIZE) / 2.0
                painter.drawEllipse(QRectF(0.0, halo_y, _HALO_SIZE, _HALO_SIZE))

            # Anneau de focus clavier
            if self._showFocusRing and self.hasFocus() and enabled:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(with_alpha(highlight, 195), 2.0))
                painter.drawRoundedRect(
                    box_rect.adjusted(-2.0, -2.0, 2.0, 2.0), box_radius + 2.0, box_radius + 2.0
                )

            # Boîte
            if not enabled:
                fill_col = with_alpha(window_text, 70) if progress > 0.5 else transparent()
                border_col = with_alpha(window_text, 55)
            else:
                fill_col = blend_colors(transparent(), highlight, progress)
                if self._hovered and progress < 0.5:
                    border_col = with_alpha(window_text, 165)
                else:
                    outline = Arrera_Theme.currentTokens().outline
                    border_col = blend_colors(outline, highlight, progress)

            painter.setBrush(fill_col)
            painter.setPen(QPen(border_col, 1.8))
            painter.drawRoundedRect(box_rect.adjusted(0.9, 0.9, -0.9, -0.9), box_radius, box_radius)

            # Coche, ou tiret pour l'état partiel
            if progress > 0.05:
                role = QPalette.ColorRole.HighlightedText if enabled else QPalette.ColorRole.Window
                check_col = QColor(palette.color(role))
                check_col.setAlphaF(check_col.alphaF() * progress)
                painter.setPen(
                    QPen(
                        check_col,
                        2.1,
                        Qt.PenStyle.SolidLine,
                        Qt.PenCapStyle.RoundCap,
                        Qt.PenJoinStyle.RoundJoin,
                    )
                )
                painter.setBrush(Qt.BrushStyle.NoBrush)

                if self.checkState() == Qt.CheckState.PartiallyChecked:
                    cy = box_y + _BOX_SIZE / 2.0
                    painter.drawLine(QPointF(box_x + 5.0, cy), QPointF(box_x + _BOX_SIZE - 5.0, cy))
                else:
                    tick = QPainterPath()
                    tick.moveTo(box_x + 4.8, box_y + 10.2)
                    tick.lineTo(box_x + 8.5, box_y + 13.8)
                    tick.lineTo(box_x + 15.2, box_y + 6.4)
                    painter.drawPath(tick)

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
