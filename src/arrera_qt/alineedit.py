"""Champ de saisie avec bouton effacer, mot de passe et état d'erreur."""

from __future__ import annotations

from enum import Enum, auto

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import QAbstractButton, QApplication, QLineEdit

from arrera_qt._qt import AProperty, blend_colors, match_overload, transparent, with_alpha
from arrera_qt.arrera_theme import Arrera_Theme

_ACTION_BTN_SIZE = 24
_ACTION_GAP = 4
_RIGHT_PADDING = 10

_PASSWORD_MODES = (QLineEdit.EchoMode.Password, QLineEdit.EchoMode.PasswordEchoOnEdit)


class InlineActionButton(QAbstractButton):
    """Croix d'effacement ou œil, dessinés dans le champ. Interne à ALineEdit."""

    class Kind(Enum):
        Clear = auto()
        PasswordEye = auto()

    def __init__(self, kind: Kind, parent=None):
        self._kind = kind
        self._hovered = False
        super().__init__(parent)

        self.setFixedSize(_ACTION_BTN_SIZE, _ACTION_BTN_SIZE)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        if kind is self.Kind.Clear:
            self.setToolTip(self.tr("Effacer"))
        else:
            self.setCheckable(True)
            self.setToolTip(self.tr("Afficher / masquer"))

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
            text_col = QApplication.palette().color(QPalette.ColorRole.WindowText)

            if self.isDown() or self._hovered:
                painter.setBrush(with_alpha(text_col, 40 if self.isDown() else 22))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(self.rect())

            icon_col = with_alpha(text_col, 220 if self._hovered else 155)
            painter.setPen(
                QPen(
                    icon_col,
                    1.6,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                    Qt.PenJoinStyle.RoundJoin,
                )
            )
            painter.setBrush(Qt.BrushStyle.NoBrush)

            width, height = self.width(), self.height()
            if self._kind is self.Kind.Clear:
                m = 8.0
                painter.drawLine(QPointF(m, m), QPointF(width - m, height - m))
                painter.drawLine(QPointF(width - m, m), QPointF(m, height - m))
                return

            cx, cy = width / 2.0, height / 2.0
            eye = QPainterPath()
            eye.moveTo(cx - 7.5, cy)
            eye.quadTo(cx, cy - 5.5, cx + 7.5, cy)
            eye.quadTo(cx, cy + 5.5, cx - 7.5, cy)
            painter.drawPath(eye)

            painter.setBrush(icon_col)
            painter.drawEllipse(QPointF(cx, cy), 2.1, 2.1)

            if self.isChecked():
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawLine(QPointF(cx - 6.5, cy + 5.5), QPointF(cx + 6.5, cy - 5.5))


class ALineEdit(QLineEdit):
    """ALineEdit(parent=None) ou ALineEdit(placeholder, parent=None)."""

    errorChanged = Signal(bool)

    def __init__(self, *args, parent=None):
        values, parent = match_overload(args, parent, (), (str,))
        self._clearBtn = None
        self._eyeBtn = None
        self._requestedEchoMode = QLineEdit.EchoMode.Normal
        self._passwordVisible = False
        self._clearButtonEnabled = False
        self._passwordToggleEnabled = True
        self._hasError = False
        self._hasCustomRadius = False
        self._cornerRadius = 12
        self._baseCol = QColor()
        self._hoverCol = QColor()
        self._focusCol = QColor()
        self._borderCol = QColor()
        self._currentCol = QColor()
        self._anim = None
        super().__init__(parent)

        self.setMinimumHeight(42)
        self.setFrame(False)
        self.setAutoFillBackground(False)
        self.setAttribute(Qt.WidgetAttribute.WA_MacShowFocusRect, False)
        super().setClearButtonEnabled(False)

        self._clearBtn = InlineActionButton(InlineActionButton.Kind.Clear, self)
        self._clearBtn.setVisible(False)
        self._eyeBtn = InlineActionButton(InlineActionButton.Kind.PasswordEye, self)
        self._eyeBtn.setVisible(False)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(Arrera_Theme.currentTokens().animationDuration)
        self._anim.valueChanged.connect(self._onAnimationValue)

        self.textChanged.connect(self._onTextChanged)
        self._clearBtn.clicked.connect(self._onClearClicked)
        self._eyeBtn.toggled.connect(self._onEyeToggled)

        self._updateThemeColors()
        self._currentCol = self._targetBackgroundColor()
        self._updateActionButtons()
        if values:
            self.setPlaceholderText(values[0])

    def _onAnimationValue(self, value: QColor) -> None:
        self._currentCol = QColor(value)
        self.update()

    def _onTextChanged(self, _text: str) -> None:
        self._updateActionButtons()

    def _onClearClicked(self, _checked: bool) -> None:
        self.clear()
        self.setFocus()

    def _onEyeToggled(self, visible: bool) -> None:
        self._passwordVisible = visible
        self._applyEchoMode()

    def _applyEchoMode(self) -> None:
        super().setEchoMode(
            QLineEdit.EchoMode.Normal if self._passwordVisible else self._requestedEchoMode
        )

    def echoMode(self) -> QLineEdit.EchoMode:
        """Mode demandé, même quand l'œil affiche temporairement le mot de passe."""
        return self._requestedEchoMode

    def setEchoMode(self, mode: QLineEdit.EchoMode) -> None:
        self._requestedEchoMode = mode
        if mode not in _PASSWORD_MODES:
            self._passwordVisible = False
            if self._eyeBtn is not None:
                self._eyeBtn.setChecked(False)
        self._applyEchoMode()
        self._updateActionButtons()

    def isClearButtonEnabled(self) -> bool:
        return self._clearButtonEnabled

    def setClearButtonEnabled(self, enable: bool) -> None:
        if self._clearButtonEnabled == enable:
            return
        self._clearButtonEnabled = enable
        self._updateActionButtons()

    def isPasswordToggleEnabled(self) -> bool:
        return self._passwordToggleEnabled

    def setPasswordToggleEnabled(self, enable: bool) -> None:
        if self._passwordToggleEnabled == enable:
            return
        self._passwordToggleEnabled = enable
        if not enable and self._passwordVisible:
            self._passwordVisible = False
            if self._eyeBtn is not None:
                self._eyeBtn.setChecked(False)
            super().setEchoMode(self._requestedEchoMode)
        self._updateActionButtons()

    def hasError(self) -> bool:
        return self._hasError

    def setError(self, error: bool) -> None:
        if self._hasError == error:
            return
        self._hasError = error
        self.update()
        self.errorChanged.emit(self._hasError)

    def _get_corner_radius(self) -> int:
        return self._cornerRadius

    def setCornerRadius(self, radius: int) -> None:
        self._hasCustomRadius = True
        clamped = max(0, radius)
        if self._cornerRadius == clamped:
            return
        self._cornerRadius = clamped
        self.update()

    clearButtonEnabled = AProperty(bool, isClearButtonEnabled, setClearButtonEnabled)
    passwordToggleEnabled = AProperty(bool, isPasswordToggleEnabled, setPasswordToggleEnabled)
    error = AProperty(bool, hasError, setError, notify=errorChanged)
    cornerRadius = AProperty(int, _get_corner_radius, setCornerRadius)

    # PySide6 ne peut pas redéclarer « clearButtonEnabled », déjà définie par QLineEdit :
    # sans ces deux méthodes, on activerait le bouton natif de Qt au lieu de la croix Arrera.
    def property(self, name: str):
        if name == "clearButtonEnabled":
            return self._clearButtonEnabled
        return super().property(name)

    def setProperty(self, name: str, value) -> bool:
        if name == "clearButtonEnabled":
            self.setClearButtonEnabled(bool(value))
            return True
        return super().setProperty(name, value)

    def lineEdit(self) -> QLineEdit:
        return self

    def _updateActionButtons(self) -> None:
        if self._clearBtn is None or self._eyeBtn is None:
            return

        enabled = self.isEnabled()
        is_password = self._requestedEchoMode in _PASSWORD_MODES
        self._eyeBtn.setVisible(self._passwordToggleEnabled and is_password and enabled)
        self._clearBtn.setVisible(
            self._clearButtonEnabled and bool(self.text()) and not self.isReadOnly() and enabled
        )
        self._layoutActionButtons()

    def _layoutActionButtons(self) -> None:
        if self._clearBtn is None or self._eyeBtn is None:
            return

        y = int((self.height() - _ACTION_BTN_SIZE) / 2)
        right_edge = self.width() - _RIGHT_PADDING
        any_visible = False

        for button in (self._eyeBtn, self._clearBtn):
            if button.isVisible():
                any_visible = True
                right_edge -= _ACTION_BTN_SIZE
                button.setGeometry(right_edge, y, _ACTION_BTN_SIZE, _ACTION_BTN_SIZE)
                button.raise_()
                right_edge -= _ACTION_GAP

        right_margin = self.width() - right_edge + 4 if any_visible else 12
        self.setTextMargins(12, 0, right_margin, 0)

    def _updateThemeColors(self) -> None:
        tokens = Arrera_Theme.currentTokens()
        app_palette = QApplication.palette()
        text_col = app_palette.color(QPalette.ColorRole.Text)
        window_text = app_palette.color(QPalette.ColorRole.WindowText)
        enabled = self.isEnabled()

        if self._anim is not None:
            self._anim.setDuration(tokens.animationDuration)
        if not self._hasCustomRadius:
            self._cornerRadius = tokens.radiusMedium

        self._baseCol = tokens.surfaceContainer
        self._hoverCol = blend_colors(self._baseCol, window_text, 0.05)
        self._focusCol = tokens.surfaceElevated
        self._borderCol = tokens.outline

        palette = QPalette(app_palette)
        for role, color in (
            (QPalette.ColorRole.Base, transparent()),
            (QPalette.ColorRole.Text, text_col if enabled else with_alpha(text_col, 100)),
            (QPalette.ColorRole.PlaceholderText, with_alpha(text_col, 128 if enabled else 80)),
            (QPalette.ColorRole.Highlight, app_palette.color(QPalette.ColorRole.Highlight)),
            (
                QPalette.ColorRole.HighlightedText,
                app_palette.color(QPalette.ColorRole.HighlightedText),
            ),
        ):
            palette.setColor(role, color)
        # La comparaison évite une récursion par PaletteChange.
        if palette != self.palette():
            self.setPalette(palette)

        for button in (self._clearBtn, self._eyeBtn):
            if button is not None:
                button.update()

    def _targetBackgroundColor(self) -> QColor:
        if not self.isEnabled():
            return with_alpha(QApplication.palette().color(QPalette.ColorRole.WindowText), 20)
        if self.hasFocus():
            return self._focusCol
        if self.underMouse():
            return self._hoverCol
        return self._baseCol

    def _animateToCurrentState(self) -> None:
        if self._anim is None:
            return
        target = self._targetBackgroundColor()
        if not self._currentCol.isValid():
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

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._layoutActionButtons()

    def showEvent(self, event):
        super().showEvent(event)
        # Synchronise si QLineEdit.setEchoMode a été appelé directement.
        actual_mode = super().echoMode()
        if not self._passwordVisible and actual_mode != self._requestedEchoMode:
            self._requestedEchoMode = actual_mode
            self._updateActionButtons()
        self._layoutActionButtons()

    def changeEvent(self, event):
        super().changeEvent(event)
        match event.type():
            case QEvent.Type.ApplicationPaletteChange | QEvent.Type.PaletteChange:
                self._updateThemeColors()
                self._jumpToCurrentState()
            case QEvent.Type.EnabledChange | QEvent.Type.ReadOnlyChange:
                self._updateActionButtons()
                self._updateThemeColors()
                self._jumpToCurrentState()
            case QEvent.Type.FontChange:
                self.updateGeometry()

    def enterEvent(self, event):
        if self.isEnabled() and not self.hasFocus():
            self._animateToCurrentState()
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self.isEnabled() and not self.hasFocus():
            self._animateToCurrentState()
        super().leaveEvent(event)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self._animateToCurrentState()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self._animateToCurrentState()

    def sizeHint(self) -> QSize:
        return QSize(220, max(42, QFontMetrics(self.font()).height() + 18))

    def minimumSizeHint(self) -> QSize:
        return QSize(110, 42)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            app_palette = QApplication.palette()
            radius = min(float(self._cornerRadius), self.height() / 2.0)

            if not self.isEnabled():
                window_text = app_palette.color(QPalette.ColorRole.WindowText)
                pen = QPen(with_alpha(window_text, 28), 1.0)
            elif self._hasError:
                pen = QPen(Arrera_Theme.currentTokens().danger, 2.0)
            elif self.hasFocus():
                pen = QPen(app_palette.color(QPalette.ColorRole.Highlight), 2.0)
            else:
                pen = QPen(self._borderCol, 1.0)

            painter.setBrush(self._currentCol)
            painter.setPen(pen)
            rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
            painter.drawRoundedRect(rect, radius, radius)

        super().paintEvent(event)
