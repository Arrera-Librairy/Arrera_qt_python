"""Bouton de navigation à pilule animée, horizontal ou vertical."""

from __future__ import annotations

from enum import IntEnum

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QRect,
    QRectF,
    QSize,
    Qt,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPalette, QPen, QPixmap
from PySide6.QtWidgets import QAbstractButton

from arrera_qt._qt import (
    KEYBOARD_FOCUS_REASONS,
    AProperty,
    blend_colors,
    match_overload,
    with_alpha,
)
from arrera_qt.arrera_theme import Arrera_Theme


class ANavButton(QAbstractButton):
    """ANavButton(parent=None), (text, parent=None) ou (icon, text, parent=None)."""

    class LayoutStyle(IntEnum):
        Horizontal = 0
        Vertical = 1

    layoutStyleChanged = Signal(object)

    def __init__(self, *args, parent=None):
        values, parent = match_overload(args, parent, (), (str,), ((QIcon, QPixmap), str))
        self._layoutStyle = self.LayoutStyle.Horizontal
        self._checkedProgress = 0.0
        self._hovered = False
        self._showFocusRing = False
        self._anim = None
        super().__init__(parent)

        self.setCheckable(True)
        self.setAutoExclusive(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setIconSize(QSize(20, 20))
        self._updateCursor()

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(Arrera_Theme.currentTokens().animationDuration)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._onAnimationValue)
        self.toggled.connect(self._onToggled)

        if len(values) == 2:
            self.setIcon(values[0])
        if values:
            self.setText(values[-1])

    def _onAnimationValue(self, value: float) -> None:
        self._checkedProgress = float(value)
        self.update()

    def _onToggled(self, checked: bool) -> None:
        self._animateChecked(1.0 if checked else 0.0)

    def _updateCursor(self) -> None:
        enabled = self.isEnabled()
        self.setCursor(Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)

    def _get_layout_style(self) -> LayoutStyle:
        return self._layoutStyle

    def setLayoutStyle(self, style: LayoutStyle) -> None:
        style = self.LayoutStyle(style)
        if self._layoutStyle == style:
            return
        self._layoutStyle = style
        self.updateGeometry()
        self.update()
        self.layoutStyleChanged.emit(self._layoutStyle)

    layoutStyle = AProperty(int, _get_layout_style, setLayoutStyle, notify=layoutStyleChanged)

    def _animateChecked(self, target: float) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._checkedProgress)
        self._anim.setEndValue(target)
        self._anim.start()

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
        metrics = QFontMetrics(self.font())
        has_icon = not self.icon().isNull()
        text = self.text()
        text_width = metrics.horizontalAdvance(text) if text else 0

        if self._layoutStyle == self.LayoutStyle.Vertical:
            height = 12
            if has_icon:
                height += 32
            if text:
                height += (4 if has_icon else 0) + metrics.height()
            return QSize(max(64, text_width + 16), max(56, height))

        content_width = text_width
        if has_icon:
            content_width += self.iconSize().width() + (12 if text else 0)
        return QSize(max(64, content_width + 28), max(42, metrics.height() + 18))

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            font = QFont(self.font())
            font.setWeight(
                QFont.Weight.DemiBold if self._checkedProgress > 0.5 else QFont.Weight.Medium
            )
            painter.setFont(font)

            if self._layoutStyle == self.LayoutStyle.Vertical:
                self._paintVertical(painter)
            else:
                self._paintHorizontal(painter)

    def _paintIcon(self, painter: QPainter, x: int, y: int) -> None:
        size = self.iconSize()
        mode = QIcon.Mode.Normal if self.isEnabled() else QIcon.Mode.Disabled
        alignment = Qt.AlignmentFlag.AlignCenter
        self.icon().paint(painter, x, y, size.width(), size.height(), alignment, mode)

    def _paintVertical(self, painter: QPainter) -> None:
        """Style Navigation Rail Material 3 : pilule 56x32 centrée autour de l'icône."""
        window_text = self.palette().color(QPalette.ColorRole.WindowText)
        highlight = self.palette().color(QPalette.ColorRole.Highlight)
        enabled = self.isEnabled()
        progress = self._checkedProgress
        text = self.text()

        pill_w = 56.0
        pill_h = 32.0
        pill_x = (self.width() - pill_w) / 2.0
        pill_y = 6.0 if text else (self.height() - pill_h) / 2.0
        pill_rect = QRectF(pill_x, pill_y, pill_w, pill_h)
        pill_radius = pill_h / 2.0

        if progress > 0.01:
            # Expansion subtile de la pilule active
            inset = (1.0 - progress) * 10.0
            pill_col = QColor(highlight) if enabled else with_alpha(window_text, 50)
            pill_col.setAlphaF(pill_col.alphaF() * progress)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(pill_col)
            painter.drawRoundedRect(
                pill_rect.adjusted(inset, 0.0, -inset, 0.0), pill_radius, pill_radius
            )
        elif (self._hovered or self.isDown()) and enabled:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(with_alpha(window_text, 34 if self.isDown() else 20))
            painter.drawRoundedRect(pill_rect, pill_radius, pill_radius)

        if self._showFocusRing and self.hasFocus() and enabled:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(with_alpha(highlight, 195), 2.0))
            painter.drawRoundedRect(
                pill_rect.adjusted(-2.0, -2.0, 2.0, 2.0), pill_radius + 2.0, pill_radius + 2.0
            )

        if not self.icon().isNull():
            size = self.iconSize()
            icon_x = int((self.width() - size.width()) / 2)
            icon_y = int(pill_y + (pill_h - size.height()) / 2.0)
            self._paintIcon(painter, icon_x, icon_y)

        if text:
            painter.setPen(
                blend_colors(with_alpha(window_text, 195), window_text, progress)
                if enabled
                else with_alpha(window_text, 97)
            )
            top = int(pill_y + pill_h + 4)
            painter.drawText(
                QRect(4, top, self.width() - 8, self.height() - top),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                text,
            )

    def _paintHorizontal(self, painter: QPainter) -> None:
        """Style barre latérale GTK4 : pilule sur toute la largeur."""
        window_text = self.palette().color(QPalette.ColorRole.WindowText)
        highlight = self.palette().color(QPalette.ColorRole.Highlight)
        highlighted_text = self.palette().color(QPalette.ColorRole.HighlightedText)
        enabled = self.isEnabled()
        progress = self._checkedProgress
        text = self.text()

        radius = self.height() / 2.0
        bg_rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)

        if progress > 0.01:
            bg = QColor(highlight) if enabled else with_alpha(window_text, 50)
            if self._hovered and enabled:
                bg = blend_colors(bg, highlighted_text, 0.10)
            bg.setAlphaF(bg.alphaF() * progress)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bg)
            painter.drawRoundedRect(bg_rect, radius, radius)
        elif (self._hovered or self.isDown()) and enabled:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(with_alpha(window_text, 34 if self.isDown() else 20))
            painter.drawRoundedRect(bg_rect, radius, radius)

        if self._showFocusRing and self.hasFocus() and enabled:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(with_alpha(highlight, 195), 2.0))
            painter.drawRoundedRect(bg_rect.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)

        painter.setPen(
            blend_colors(window_text, highlighted_text, progress)
            if enabled
            else with_alpha(window_text, 97)
        )

        x = 14
        if not self.icon().isNull():
            size = self.iconSize()
            if not text:
                x = int((self.width() - size.width()) / 2)
            self._paintIcon(painter, x, int((self.height() - size.height()) / 2))
            x += size.width() + 12

        if text:
            painter.drawText(
                QRect(x, 0, max(0, self.width() - x - 14), self.height()),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                text,
            )
