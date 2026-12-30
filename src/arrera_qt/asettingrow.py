"""Ligne de réglage : icône, titre, sous-titre et widget à droite."""

from __future__ import annotations

import shiboken6
from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QFont, QIcon, QPainter, QPalette, QPen
from PySide6.QtWidgets import QAbstractButton, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from arrera_qt._qt import AProperty, match_overload, with_alpha
from arrera_qt.alabel import ALabel
from arrera_qt.arrera_theme import Arrera_Theme


class ASettingRow(QWidget):
    """ASettingRow(parent=None) ou ASettingRow(title, subtitle="", parent=None)."""

    activated = Signal()
    titleChanged = Signal(str)
    subtitleChanged = Signal(str)

    def __init__(self, *args, parent=None):
        values, parent = match_overload(args, parent, (), (str,), (str, str))
        self._mainLayout = None
        self._textLayout = None
        self._iconLabel = None
        self._titleLabel = None
        self._subtitleLabel = None
        self._trailingWidget = None
        self._icon = QIcon()
        self._activatable = False
        self._showDivider = False
        self._hovered = False
        self._pressed = False
        super().__init__(parent)

        self.setMinimumHeight(56)
        self.setMouseTracking(True)

        self._mainLayout = QHBoxLayout(self)
        self._mainLayout.setContentsMargins(16, 10, 16, 10)
        self._mainLayout.setSpacing(14)

        self._iconLabel = QLabel(self)
        self._iconLabel.setFixedSize(22, 22)
        self._iconLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._iconLabel.setVisible(False)

        self._titleLabel = ALabel(self)
        self._titleLabel.setTypography(ALabel.Typography.Body)
        title_font = QFont(self._titleLabel.font())
        title_font.setWeight(QFont.Weight.Medium)
        self._titleLabel.setFont(title_font)

        self._subtitleLabel = ALabel(self)
        self._subtitleLabel.setTypography(ALabel.Typography.Caption)
        self._subtitleLabel.setWordWrap(True)
        self._subtitleLabel.setVisible(False)

        self._textLayout = QVBoxLayout()
        self._textLayout.setContentsMargins(0, 0, 0, 0)
        self._textLayout.setSpacing(2)
        self._textLayout.addWidget(self._titleLabel)
        self._textLayout.addWidget(self._subtitleLabel)

        self._mainLayout.addWidget(self._iconLabel)
        self._mainLayout.addLayout(self._textLayout, 1)

        if values:
            self.setTitle(values[0])
        if len(values) == 2:
            self.setSubtitle(values[1])

    def _get_title(self) -> str:
        return self._titleLabel.text()

    def setTitle(self, title: str) -> None:
        if self._titleLabel.text() == title:
            return
        self._titleLabel.setText(title)
        self.titleChanged.emit(title)

    def _get_subtitle(self) -> str:
        return self._subtitleLabel.text()

    def setSubtitle(self, subtitle: str) -> None:
        if self._subtitleLabel.text() == subtitle:
            return
        self._subtitleLabel.setText(subtitle)
        self._subtitleLabel.setVisible(bool(subtitle))
        self.updateGeometry()
        self.subtitleChanged.emit(subtitle)

    def _get_icon(self) -> QIcon:
        return QIcon(self._icon)

    def setIcon(self, icon: QIcon) -> None:
        self._icon = QIcon(icon)
        self._iconLabel.setVisible(not self._icon.isNull())
        self._updateIconPixmap()

    def _updateIconPixmap(self) -> None:
        if self._iconLabel is None:  # construction en cours
            return
        if self._icon.isNull():
            self._iconLabel.clear()
            return
        mode = QIcon.Mode.Normal if self.isEnabled() else QIcon.Mode.Disabled
        self._iconLabel.setPixmap(self._icon.pixmap(20, 20, mode))

    def isActivatable(self) -> bool:
        return self._activatable

    def setActivatable(self, activatable: bool) -> None:
        if self._activatable == activatable:
            return
        self._activatable = activatable
        self._updateCursor()
        self.update()

    def _get_show_divider(self) -> bool:
        return self._showDivider

    def setShowDivider(self, show: bool) -> None:
        if self._showDivider == show:
            return
        self._showDivider = show
        self.update()

    title = AProperty(str, _get_title, setTitle, notify=titleChanged)
    subtitle = AProperty(str, _get_subtitle, setSubtitle, notify=subtitleChanged)
    icon = AProperty(QIcon, _get_icon, setIcon)
    activatable = AProperty(bool, isActivatable, setActivatable)
    showDivider = AProperty(bool, _get_show_divider, setShowDivider)

    def setWidget(self, widget: QWidget | None) -> None:
        """Place un widget à droite ; l'ancien est détruit."""
        if self._trailingWidget is widget:
            return
        if self._trailingWidget is not None:
            self._mainLayout.removeWidget(self._trailingWidget)
            self._trailingWidget.deleteLater()
        self._trailingWidget = widget
        if widget is not None:
            widget.setParent(self)
            self._mainLayout.addWidget(widget, 0, Qt.AlignmentFlag.AlignVCenter)
        self.updateGeometry()

    def widget(self) -> QWidget | None:
        return self._trailingWidget

    def _updateCursor(self) -> None:
        clickable = self._activatable and self.isEnabled()
        self.setCursor(
            Qt.CursorShape.PointingHandCursor if clickable else Qt.CursorShape.ArrowCursor
        )

    def _acceptsClick(self, event) -> bool:
        return (
            self._activatable and self.isEnabled() and event.button() == Qt.MouseButton.LeftButton
        )

    def enterEvent(self, event):
        self._hovered = True
        if self._activatable:
            self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self._pressed = False
        if self._activatable:
            self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if self._acceptsClick(event):
            self._pressed = True
            self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if self._acceptsClick(event):
            self._pressed = False
            self.update()
            if self.rect().contains(event.position().toPoint()):
                button = self._trailingWidget
                if (
                    isinstance(button, QAbstractButton)
                    and button.isEnabled()
                    and button.isCheckable()
                ):
                    button.toggle()
                    # Une fonction reliée à ces signaux peut supprimer la ligne.
                    if not shiboken6.isValid(self):
                        return
                self.activated.emit()
                if not shiboken6.isValid(self):
                    return
        super().mouseReleaseEvent(event)

    def changeEvent(self, event):
        super().changeEvent(event)
        match event.type():
            case QEvent.Type.EnabledChange:
                self._updateCursor()
                self._updateIconPixmap()
                self.update()
            case QEvent.Type.PaletteChange | QEvent.Type.ApplicationPaletteChange:
                self._updateIconPixmap()
                self.update()

    def sizeHint(self) -> QSize:
        base = super().sizeHint()
        return QSize(max(240, base.width()), max(56, base.height()))

    def minimumSizeHint(self) -> QSize:
        return QSize(180, 56)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            tokens = Arrera_Theme.currentTokens()

            if self._activatable and self.isEnabled() and (self._hovered or self._pressed):
                window_text = self.palette().color(QPalette.ColorRole.WindowText)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(with_alpha(window_text, 26 if self._pressed else 14))
                radius = float(tokens.radiusMedium)
                painter.drawRoundedRect(
                    QRectF(self.rect()).adjusted(2.0, 2.0, -2.0, -2.0), radius, radius
                )

            if self._showDivider:
                painter.setPen(QPen(tokens.outlineVariant, 1.0))
                y = self.height() - 0.5
                painter.drawLine(QPointF(16.0, y), QPointF(self.width() - 16.0, y))
