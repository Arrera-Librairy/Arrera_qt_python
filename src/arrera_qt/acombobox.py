"""Liste déroulante arrondie, avec popup aux couleurs du thème."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPointF, QRect, QRectF, QSize, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFontMetrics, QIcon, QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import QComboBox

from arrera_qt._qt import KEYBOARD_FOCUS_REASONS, AProperty, blend_colors, with_alpha
from arrera_qt.arrera_theme import Arrera_Theme


def _argb(color: QColor) -> str:
    return color.name(QColor.NameFormat.HexArgb)


class AComboBox(QComboBox):
    def __init__(self, parent=None):
        self._popupOpen = False
        self._showFocusRing = False
        self._hasCustomRadius = False
        self._cornerRadius = 12
        self._baseCol = QColor()
        self._hoverCol = QColor()
        self._openCol = QColor()
        self._borderCol = QColor()
        self._currentCol = QColor()
        self._anim = None
        super().__init__(parent)

        self.setMinimumHeight(40)
        self._updateCursor()

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(Arrera_Theme.currentTokens().animationDuration)
        self._anim.valueChanged.connect(self._onAnimationValue)

        self._updateThemeColors()
        self._currentCol = self._targetBackgroundColor()

    def _onAnimationValue(self, value: QColor) -> None:
        self._currentCol = QColor(value)
        self.update()

    def _updateCursor(self) -> None:
        enabled = self.isEnabled()
        self.setCursor(Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)

    def _get_corner_radius(self) -> int:
        return self._cornerRadius

    def setCornerRadius(self, radius: int) -> None:
        self._hasCustomRadius = True
        clamped = max(0, radius)
        if self._cornerRadius == clamped:
            return
        self._cornerRadius = clamped
        self.update()

    cornerRadius = AProperty(int, _get_corner_radius, setCornerRadius)

    def _updateThemeColors(self) -> None:
        tokens = Arrera_Theme.currentTokens()
        window_text = self.palette().color(QPalette.ColorRole.WindowText)

        if self._anim is not None:
            self._anim.setDuration(tokens.animationDuration)
        if not self._hasCustomRadius:
            self._cornerRadius = tokens.radiusMedium

        self._baseCol = tokens.surfaceContainer
        self._hoverCol = blend_colors(self._baseCol, window_text, 0.06)
        self._openCol = tokens.surfaceElevated
        self._borderCol = tokens.outline

        self._updatePopupStyle()

    def _updatePopupStyle(self) -> None:
        view = self.view()
        if view is None:
            return

        tokens = Arrera_Theme.currentTokens()
        palette = self.palette()
        text_col = palette.color(QPalette.ColorRole.Text)
        highlight = palette.color(QPalette.ColorRole.Highlight)
        highlighted_text = palette.color(QPalette.ColorRole.HighlightedText)
        hover_bg = with_alpha(palette.color(QPalette.ColorRole.WindowText), 20)

        view.setPalette(palette)
        view.setStyleSheet(
            "QAbstractItemView {"
            f"  background-color: {_argb(tokens.surfaceElevated)};"
            f"  color: {_argb(text_col)};"
            f"  border: 1px solid {_argb(tokens.outline)};"
            f"  border-radius: {tokens.radiusMedium}px;"
            "  padding: 4px;"
            "  outline: 0;"
            "}"
            "QAbstractItemView::item {"
            "  min-height: 28px;"
            "  padding: 4px 10px;"
            f"  border-radius: {tokens.radiusSmall}px;"
            "}"
            "QAbstractItemView::item:hover {"
            f"  background-color: {_argb(hover_bg)};"
            "}"
            "QAbstractItemView::item:selected {"
            f"  background-color: {_argb(highlight)};"
            f"  color: {_argb(highlighted_text)};"
            "}"
        )

    def _targetBackgroundColor(self) -> QColor:
        if not self.isEnabled():
            return with_alpha(self.palette().color(QPalette.ColorRole.WindowText), 20)
        if self._popupOpen:
            return self._openCol
        if self.underMouse():
            return self._hoverCol
        return self._baseCol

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

    def showPopup(self) -> None:
        self._popupOpen = True
        self._updatePopupStyle()
        self._animateToCurrentState()
        super().showPopup()

    def hidePopup(self) -> None:
        self._popupOpen = False
        self._animateToCurrentState()
        super().hidePopup()

    def enterEvent(self, event):
        if self.isEnabled():
            self._animateToCurrentState()
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self.isEnabled():
            self._animateToCurrentState()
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
                self._jumpToCurrentState()
            case QEvent.Type.EnabledChange:
                self._updateCursor()
                self._jumpToCurrentState()
            case QEvent.Type.FontChange:
                self.updateGeometry()

    def sizeHint(self) -> QSize:
        base = super().sizeHint()
        return QSize(max(120, base.width() + 18), max(40, base.height() + 10))

    def minimumSizeHint(self) -> QSize:
        return QSize(100, 40)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            palette = self.palette()
            window_text = palette.color(QPalette.ColorRole.WindowText)
            enabled = self.isEnabled()
            radius = min(float(self._cornerRadius), self.height() / 2.0)

            # 1. Fond et bordure
            painter.setBrush(self._currentCol)
            if not enabled:
                painter.setPen(QPen(with_alpha(window_text, 28), 1.0))
            elif self._popupOpen or (self._showFocusRing and self.hasFocus()):
                painter.setPen(QPen(palette.color(QPalette.ColorRole.Highlight), 2.0))
            else:
                painter.setPen(QPen(self._borderCol, 1.0))

            bg_rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
            painter.drawRoundedRect(bg_rect, radius, radius)

            # 2. Icône et texte de l'élément actif
            left_offset = 14
            index = self.currentIndex()
            icon = self.itemIcon(index) if index >= 0 else QIcon()
            if not icon.isNull():
                icon_size = self.iconSize()
                icon.paint(
                    painter,
                    left_offset,
                    int((self.height() - icon_size.height()) / 2),
                    icon_size.width(),
                    icon_size.height(),
                    Qt.AlignmentFlag.AlignCenter,
                    QIcon.Mode.Normal if enabled else QIcon.Mode.Disabled,
                )
                left_offset += icon_size.width() + 8

            chevron_zone_width = 34
            text_width = max(0, self.width() - left_offset - chevron_zone_width)
            text_rect = QRect(left_offset, 0, text_width, self.height())
            text_col = palette.color(QPalette.ColorRole.Text)
            painter.setPen(text_col if enabled else with_alpha(window_text, 97))
            painter.setFont(self.font())

            elided = QFontMetrics(self.font()).elidedText(
                self.currentText(), Qt.TextElideMode.ElideRight, text_width
            )
            painter.drawText(
                text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, elided
            )

            # 3. Chevron, vers le haut si le menu est ouvert
            painter.setPen(
                QPen(
                    with_alpha(window_text, 180 if enabled else 85),
                    1.8,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                    Qt.PenJoinStyle.RoundJoin,
                )
            )
            painter.setBrush(Qt.BrushStyle.NoBrush)

            cx = self.width() - 18.0
            cy = self.height() / 2.0
            direction = -1.0 if self._popupOpen else 1.0
            chevron = QPainterPath()
            chevron.moveTo(QPointF(cx - 4.5, cy - 2.0 * direction))
            chevron.lineTo(QPointF(cx, cy + 2.5 * direction))
            chevron.lineTo(QPointF(cx + 4.5, cy - 2.0 * direction))
            painter.drawPath(chevron)
