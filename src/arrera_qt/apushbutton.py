"""Bouton pilule à cinq variantes."""

from __future__ import annotations

from enum import IntEnum

import shiboken6
from PySide6.QtCore import QEvent, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPalette, QPen, QPixmap
from PySide6.QtWidgets import QPushButton

from arrera_qt._qt import (
    KEYBOARD_FOCUS_REASONS,
    AProperty,
    blend_colors,
    match_overload,
    transparent,
    with_alpha,
)
from arrera_qt.arrera_theme import Arrera_Theme

_ACTIVATION_KEYS = (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter)


class APushButton(QPushButton):
    """APushButton(parent=None), (text, parent=None) ou (icon, text, parent=None)."""

    class Variant(IntEnum):
        Primary = 0
        Secondary = 1
        Outlined = 2
        Flat = 3
        Destructive = 4

    variantChanged = Signal(object)
    cornerRadiusChanged = Signal(int)

    def __init__(self, *args, parent=None):
        values, parent = match_overload(args, parent, (), (str,), (QIcon | QPixmap, str))
        self._variant = self.Variant.Primary
        self._cornerRadius = -1
        self._hasCustomBaseCol = False
        self._showFocusRing = False
        self._baseCol = QColor()
        self._hoverCol = QColor()
        self._pressedCol = QColor()
        self._currentCol = QColor()
        self._borderCol = QColor()
        self._textCol = QColor()
        self._anim = None
        super().__init__(parent)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(140)
        self._anim.valueChanged.connect(self._onAnimationValue)
        self.toggled.connect(self._onToggled)

        self.setMinimumHeight(40)
        self._updateCursor()
        self.setIconSize(QSize(18, 18))

        self._updateThemeColors()
        self._currentCol = self._targetBackgroundColor()

        if len(values) == 2:
            self.setIcon(QIcon(values[0]))
        if values:
            self.setText(values[-1])

    def _get_variant(self) -> Variant:
        return self._variant

    def setVariant(self, variant: Variant) -> None:
        variant = self.Variant(variant)
        if self._variant == variant:
            return
        self._variant = variant
        self._refreshColors()
        self.variantChanged.emit(self._variant)

    def _get_corner_radius(self) -> int:
        return self._cornerRadius

    def setCornerRadius(self, radius: int) -> None:
        """Rayon des coins ; une valeur négative donne une forme de pilule."""
        if self._cornerRadius == radius:
            return
        self._cornerRadius = radius
        self.update()
        self.cornerRadiusChanged.emit(self._cornerRadius)

    def _get_base_color(self) -> QColor:
        return QColor(self._baseCol)

    def setBaseColor(self, col: QColor) -> None:
        """Couleur de fond imposée, pour Primary, Destructive et l'état coché."""
        col = QColor(col)
        self._hasCustomBaseCol = col.isValid()
        if self._hasCustomBaseCol:
            self._baseCol = col
        self._refreshColors()

    def resetBaseColor(self) -> None:
        self._hasCustomBaseCol = False
        self._refreshColors()

    variant = AProperty(int, _get_variant, setVariant, notify=variantChanged)
    cornerRadius = AProperty(int, _get_corner_radius, setCornerRadius, notify=cornerRadiusChanged)
    baseColor = AProperty(QColor, _get_base_color, setBaseColor)

    def _refreshColors(self) -> None:
        self._updateThemeColors()
        self._currentCol = self._targetBackgroundColor()
        self.update()

    def _onAnimationValue(self, value: QColor) -> None:
        self._currentCol = QColor(value)
        self.update()

    def _onToggled(self, _checked: bool) -> None:
        self._updateThemeColors()
        self._animateToCurrentState()

    def _updateCursor(self) -> None:
        enabled = self.isEnabled()
        self.setCursor(Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)

    def _updateThemeColors(self) -> None:
        palette = self.palette()
        window_text = palette.color(QPalette.ColorRole.WindowText)
        highlight = palette.color(QPalette.ColorRole.Highlight)
        highlighted_text = palette.color(QPalette.ColorRole.HighlightedText)
        tokens = Arrera_Theme.currentTokens()
        is_dark = palette.color(QPalette.ColorRole.Window).lightness() < 128

        if self._anim is not None:
            self._anim.setDuration(tokens.animationDuration)

        self._borderCol = transparent()
        variant = self._variant
        destructive = variant == self.Variant.Destructive
        active_checked = self.isCheckable() and self.isChecked() and not destructive

        if active_checked or variant == self.Variant.Primary:
            if not self._hasCustomBaseCol:
                self._baseCol = highlight
            self._hoverCol = blend_colors(self._baseCol, highlighted_text, 0.12)
            self._pressedCol = blend_colors(self._baseCol, highlighted_text, 0.24)
            self._textCol = highlighted_text
        elif variant == self.Variant.Secondary:
            tint = blend_colors(window_text, highlight, 0.65)
            self._baseCol = with_alpha(tint, 46 if is_dark else 34)
            self._hoverCol = with_alpha(tint, 68 if is_dark else 52)
            self._pressedCol = with_alpha(tint, 92 if is_dark else 74)
            self._textCol = window_text
        elif variant == self.Variant.Outlined:
            self._baseCol = with_alpha(window_text, 0)
            self._hoverCol = with_alpha(window_text, 22 if is_dark else 16)
            self._pressedCol = with_alpha(window_text, 38 if is_dark else 30)
            self._borderCol = tokens.outline
            self._textCol = window_text
        elif variant == self.Variant.Flat:
            self._baseCol = with_alpha(window_text, 0)
            self._hoverCol = with_alpha(window_text, 24 if is_dark else 18)
            self._pressedCol = with_alpha(window_text, 42 if is_dark else 34)
            self._textCol = window_text
        else:  # Destructive
            if not self._hasCustomBaseCol:
                self._baseCol = tokens.danger
            self._hoverCol = blend_colors(self._baseCol, QColor(Qt.GlobalColor.white), 0.12)
            self._pressedCol = blend_colors(self._baseCol, QColor(Qt.GlobalColor.black), 0.18)
            self._textCol = tokens.onSemantic

    def _targetBackgroundColor(self) -> QColor:
        if not self.isEnabled():
            if self._variant in (self.Variant.Flat, self.Variant.Outlined):
                return transparent()
            return with_alpha(self.palette().color(QPalette.ColorRole.WindowText), 28)
        if self.isDown():
            return self._pressedCol
        if self.underMouse():
            return self._hoverCol
        return self._baseCol

    def _targetBorderColor(self) -> QColor:
        if self._variant != self.Variant.Outlined or (self.isCheckable() and self.isChecked()):
            return transparent()

        window_text = self.palette().color(QPalette.ColorRole.WindowText)
        if not self.isEnabled():
            return with_alpha(window_text, 30)
        if self.isDown():
            return self.palette().color(QPalette.ColorRole.Highlight)
        if self.underMouse():
            return with_alpha(window_text, 90)
        return self._borderCol

    def _targetTextColor(self) -> QColor:
        if not self.isEnabled():
            return with_alpha(self.palette().color(QPalette.ColorRole.WindowText), 97)
        return self._textCol

    def _animateToCurrentState(self) -> None:
        target = self._targetBackgroundColor()
        if self._anim is None or not self._currentCol.isValid():
            self._currentCol = target
            self.update()
            return
        self._anim.stop()
        self._anim.setStartValue(self._currentCol)
        self._anim.setEndValue(target)
        self._anim.start()

    def _jumpToCurrentState(self) -> None:
        """Atteint la couleur cible sans animation."""
        if self._anim is not None:
            self._anim.stop()
        self._currentCol = self._targetBackgroundColor()
        self.update()

    def changeEvent(self, event):
        super().changeEvent(event)
        match event.type():
            case QEvent.Type.PaletteChange:
                self._updateThemeColors()
                self._jumpToCurrentState()
            case QEvent.Type.EnabledChange:
                self._updateCursor()
                self._jumpToCurrentState()
            case QEvent.Type.FontChange:
                self.updateGeometry()
                self.update()

    def enterEvent(self, event):
        super().enterEvent(event)
        if self.isEnabled():
            self._animateToCurrentState()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        if self.isEnabled():
            self._animateToCurrentState()

    # Une fonction reliée au clic peut supprimer le bouton, par exemple en fermant sa fenêtre.

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        if shiboken6.isValid(self) and self.isEnabled():
            self._animateToCurrentState()

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if shiboken6.isValid(self) and self.isEnabled():
            self._animateToCurrentState()

    def keyPressEvent(self, event):
        super().keyPressEvent(event)
        if shiboken6.isValid(self) and self.isEnabled() and event.key() in _ACTIVATION_KEYS:
            self._animateToCurrentState()

    def keyReleaseEvent(self, event):
        super().keyReleaseEvent(event)
        if shiboken6.isValid(self) and self.isEnabled() and event.key() in _ACTIVATION_KEYS:
            self._animateToCurrentState()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self._showFocusRing = event.reason() in KEYBOARD_FOCUS_REASONS
        self.update()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self._showFocusRing = False
        self.update()

    def _labelFont(self) -> QFont:
        font = QFont(self.font())
        font.setWeight(QFont.Weight.Medium)
        return font

    def sizeHint(self) -> QSize:
        metrics = QFontMetrics(self._labelFont())
        text = self.text()
        has_icon = not self.icon().isNull()

        h_padding = 12 if has_icon and not text else 20
        spacing = 8 if has_icon and text else 0

        content_width = 0
        if has_icon:
            content_width += self.iconSize().width()
        if text:
            content_width += metrics.horizontalAdvance(text)

        width = max(self.minimumWidth(), content_width + spacing + h_padding * 2)
        content_height = max(self.iconSize().height() if has_icon else 0, metrics.height())
        return QSize(width, max(40, content_height + 16))

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            half_height = self.height() / 2.0
            radius = half_height
            if self._cornerRadius >= 0:
                radius = min(float(self._cornerRadius), half_height)

            # 1. Fond du bouton
            border_col = self._targetBorderColor()
            bg_rect = QRectF(self.rect())
            if border_col.alpha() > 0:
                bg_rect.adjust(0.5, 0.5, -0.5, -0.5)
                painter.setPen(QPen(border_col, 1.0))
            else:
                painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self._currentCol)
            painter.drawRoundedRect(bg_rect, radius, radius)

            # 2. Anneau de focus clavier discret
            if self._showFocusRing and self.hasFocus() and self.isEnabled():
                focus_rect = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
                focus_radius = max(0.0, radius - 1.5)
                highlight = self.palette().color(QPalette.ColorRole.Highlight)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(with_alpha(highlight, 200), 2.0))
                painter.drawRoundedRect(focus_rect, focus_radius, focus_radius)

            # 3. Icône et texte centrés
            painter.setPen(self._targetTextColor())
            painter.setFont(self._labelFont())

            icon = self.icon()
            text = self.text()
            icon_size = self.iconSize()
            spacing = 8
            text_width = painter.fontMetrics().horizontalAdvance(text) if text else 0

            total_width = text_width
            if not icon.isNull():
                total_width = icon_size.width() + (spacing + text_width if text else 0)

            x_start = int((self.width() - total_width) / 2)

            if not icon.isNull():
                icon_y = int((self.height() - icon_size.height()) / 2)
                mode = QIcon.Mode.Normal if self.isEnabled() else QIcon.Mode.Disabled
                icon.paint(
                    painter,
                    x_start,
                    icon_y,
                    icon_size.width(),
                    icon_size.height(),
                    Qt.AlignmentFlag.AlignCenter,
                    mode,
                )
                x_start += icon_size.width() + spacing

            if text:
                text_rect = self.rect()
                text_rect.setLeft(x_start)
                painter.drawText(
                    text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text
                )
