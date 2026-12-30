"""Notification flottante, en bas de la fenêtre."""

from __future__ import annotations

from enum import IntEnum
from functools import partial

import shiboken6
from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPointF,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QPainter, QPalette, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)

from arrera_qt._qt import AProperty, match_overload, q_bound, with_alpha
from arrera_qt.arrera_theme import Arrera_Theme

# Toasts de showToast() sans parent : sans cette référence, Python les détruirait aussitôt.
_parentless_toasts: dict[int, AToast] = {}


def _forget_toast(key: int, *_args) -> None:
    _parentless_toasts.pop(key, None)


class ToastCloseButton(QAbstractButton):
    """Croix de fermeture. Interne à AToast."""

    def __init__(self, parent=None):
        self._hovered = False
        super().__init__(parent)
        self.setFixedSize(24, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setToolTip(self.tr("Fermer"))

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            text_col = self.palette().color(QPalette.ColorRole.WindowText)

            if self._hovered:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(with_alpha(text_col, 22))
                painter.drawEllipse(self.rect())

            icon_col = with_alpha(text_col, 225 if self._hovered else 155)
            painter.setPen(QPen(icon_col, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            m = 8.0
            width, height = self.width(), self.height()
            painter.drawLine(QPointF(m, m), QPointF(width - m, height - m))
            painter.drawLine(QPointF(width - m, m), QPointF(m, height - m))


class ToastBadge(QWidget):
    """Pastille de couleur selon le type. Interne à AToast."""

    def __init__(self, owner: AToast):
        super().__init__(owner)
        self.setFixedSize(10, 10)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            # Lue chez le parent : garder une référence vers lui créerait un cycle.
            painter.setBrush(self.parentWidget()._accentColor())
            painter.drawEllipse(self.rect())


class AToast(QWidget):
    """AToast(parent=None) ou AToast(message, type=Type.Info, parent=None).

    Le plus simple est AToast.showToast(). Un toast créé sans parent et sans showToast()
    doit être gardé dans une variable, sinon Python le détruit.
    """

    class Type(IntEnum):
        Info = 0
        Success = 1
        Warning = 2
        Danger = 3

    actionTriggered = Signal()
    dismissed = Signal()

    def __init__(self, *args, parent=None):
        values, parent = match_overload(args, parent, (), (str,), (str, self.Type))
        self._type = self.Type.Info
        self._durationMs = 3500
        self._dismissing = False
        self._layout = None
        self._badgeWidget = None
        self._messageLabel = None
        self._actionBtn = None
        self._closeBtn = None
        self._autoHideTimer = None
        self._opacityEffect = None
        self._fadeAnim = None
        super().__init__(parent)

        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)

        self._badgeWidget = ToastBadge(self)

        self._messageLabel = QLabel(self)
        font = QFont(self._messageLabel.font())
        font.setWeight(QFont.Weight.Medium)
        self._messageLabel.setFont(font)

        self._actionBtn = QPushButton(self)
        self._actionBtn.setFlat(True)
        self._actionBtn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._actionBtn.setVisible(False)
        font = QFont(self._actionBtn.font())
        font.setWeight(QFont.Weight.DemiBold)
        self._actionBtn.setFont(font)

        self._closeBtn = ToastCloseButton(self)

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(16, 10, 12, 10)
        self._layout.setSpacing(10)
        self._layout.addWidget(self._badgeWidget)
        self._layout.addWidget(self._messageLabel, 1)
        self._layout.addWidget(self._actionBtn)
        self._layout.addWidget(self._closeBtn)

        self._opacityEffect = QGraphicsOpacityEffect(self)
        self._opacityEffect.setOpacity(0.0)
        self.setGraphicsEffect(self._opacityEffect)

        self._fadeAnim = QPropertyAnimation(self._opacityEffect, b"opacity", self)
        self._fadeAnim.setDuration(180)
        self._fadeAnim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fadeAnim.finished.connect(self._onFadeFinished)

        self._autoHideTimer = QTimer(self)
        self._autoHideTimer.setSingleShot(True)
        self._autoHideTimer.timeout.connect(self.dismiss)

        self._closeBtn.clicked.connect(self.dismiss)
        self._actionBtn.clicked.connect(self._onActionClicked)

        if self.parentWidget() is not None:
            self.parentWidget().installEventFilter(self)

        self._updateThemeColors()
        self.hide()

        if values:
            self.setMessage(values[0])
        if len(values) == 2:
            self.setToastType(values[1])

    def _onFadeFinished(self) -> None:
        if not self._dismissing:
            return
        self.hide()
        self.dismissed.emit()
        if self.testAttribute(Qt.WidgetAttribute.WA_DeleteOnClose):
            self.deleteLater()

    def _onActionClicked(self) -> None:
        self.actionTriggered.emit()
        if shiboken6.isValid(self):  # l'action peut fermer la fenêtre, et le toast avec elle
            self.dismiss()

    @staticmethod
    def showToast(
        parent: QWidget | None, message: str, type: AToast.Type = Type.Info, durationMs: int = 3500
    ) -> AToast:
        """Affiche un toast dans la fenêtre de parent ; il se détruit une fois fermé."""
        host = parent.window() if parent is not None else None
        toast = AToast(message, type, host)
        toast.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        if host is None:
            _parentless_toasts[id(toast)] = toast
            toast.destroyed.connect(partial(_forget_toast, id(toast)))
        toast.setDuration(durationMs)
        toast.showAnimated()
        return toast

    def message(self) -> str:
        return self._messageLabel.text()

    def setMessage(self, message: str) -> None:
        self._messageLabel.setText(message)
        self._updateGeometryOnParent()

    def _get_toast_type(self) -> Type:
        return self._type

    def setToastType(self, type: AToast.Type) -> None:
        type = self.Type(type)
        if self._type == type:
            return
        self._type = type
        self._badgeWidget.update()
        self.update()

    toastType = AProperty(int, _get_toast_type, setToastType)

    def setAction(self, actionText: str) -> None:
        """Bouton d'action ; un texte vide le masque."""
        self._actionBtn.setText(actionText)
        self._actionBtn.setVisible(bool(actionText))
        self._updateGeometryOnParent()

    def clearAction(self) -> None:
        self.setAction("")

    def duration(self) -> int:
        return self._durationMs

    def setDuration(self, durationMs: int) -> None:
        """Durée d'affichage en millisecondes ; 0 : jusqu'à la fermeture manuelle."""
        self._durationMs = max(0, durationMs)

    def _accentColor(self) -> QColor:
        tokens = Arrera_Theme.currentTokens()
        match self._type:
            case self.Type.Success:
                return tokens.success
            case self.Type.Warning:
                return tokens.warning
            case self.Type.Danger:
                return tokens.danger
            case _:
                return self.palette().color(QPalette.ColorRole.Highlight)

    def _updateThemeColors(self) -> None:
        if self._closeBtn is None:  # construction en cours
            return
        app_palette = QApplication.palette()
        window_text = app_palette.color(QPalette.ColorRole.WindowText)
        highlight = app_palette.color(QPalette.ColorRole.Highlight)

        palette = QPalette(self._messageLabel.palette())
        palette.setColor(QPalette.ColorRole.WindowText, window_text)
        self._messageLabel.setPalette(palette)

        self._actionBtn.setStyleSheet(
            "QPushButton { background: transparent; border: none; "
            f"color: {highlight.name()}; padding: 2px 6px; }}"
            "QPushButton:hover { text-decoration: underline; }"
        )
        self._badgeWidget.update()
        self._closeBtn.update()

    def _updateGeometryOnParent(self) -> None:
        self.adjustSize()
        host = self.parentWidget()
        if host is None:
            return
        max_width = max(220, host.width() - 48)
        width = q_bound(220, self.sizeHint().width(), max_width)
        height = max(44, self.sizeHint().height())
        x = int((host.width() - width) / 2)
        y = max(16, host.height() - height - 24)
        self.setGeometry(x, y, width, height)

    def _fadeTo(self, opacity: float) -> None:
        self._fadeAnim.stop()
        self._fadeAnim.setStartValue(self._opacityEffect.opacity())
        self._fadeAnim.setEndValue(opacity)
        self._fadeAnim.start()

    def showAnimated(self) -> None:
        self._dismissing = False
        self._autoHideTimer.stop()
        self._updateThemeColors()
        self._updateGeometryOnParent()

        self.show()
        self.raise_()
        self._fadeTo(1.0)

        if self._durationMs > 0:
            self._autoHideTimer.start(self._durationMs)

    def dismiss(self) -> None:
        if self._dismissing or not self.isVisible():
            return
        self._dismissing = True
        self._autoHideTimer.stop()
        self._fadeTo(0.0)

    def eventFilter(self, watched, event):
        if (
            event.type() == QEvent.Type.Resize
            and watched == self.parentWidget()
            and self.isVisible()
        ):
            self._updateGeometryOnParent()
        return super().eventFilter(watched, event)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.Type.PaletteChange, QEvent.Type.ApplicationPaletteChange):
            self._updateThemeColors()
            self.update()

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            tokens = Arrera_Theme.currentTokens()
            is_dark = self.palette().color(QPalette.ColorRole.Window).lightness() < 128
            card = QRectF(self.rect()).adjusted(1.0, 0.5, -1.0, -2.5)
            radius = card.height() / 2.0

            # Ombre douce
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, 80 if is_dark else 24))
            painter.drawRoundedRect(card.translated(0.0, 2.0), radius, radius)

            # Pilule flottante
            painter.setBrush(tokens.surfaceElevated)
            painter.setPen(QPen(tokens.outline, 1.0))
            painter.drawRoundedRect(card, radius, radius)
