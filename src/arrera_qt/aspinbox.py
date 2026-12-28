"""Champ numérique avec boutons moins et plus."""

from __future__ import annotations

from enum import Enum, auto

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import QAbstractButton, QAbstractSpinBox, QSpinBox

from arrera_qt._qt import AProperty, blend_colors, transparent, with_alpha
from arrera_qt.arrera_theme import Arrera_Theme

_BUTTON_SIZE = 28
_BUTTON_GAP = 4
_RIGHT_PADDING = 7


class StepperButton(QAbstractButton):
    """Bouton moins ou plus, à répétition automatique. Interne à ASpinBox."""

    class Kind(Enum):
        Minus = auto()
        Plus = auto()

    def __init__(self, kind: Kind, parent=None):
        self._kind = kind
        self._hovered = False
        super().__init__(parent)

        self.setFixedSize(_BUTTON_SIZE, _BUTTON_SIZE)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAutoRepeat(True)
        self.setAutoRepeatDelay(350)
        self.setAutoRepeatInterval(65)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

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
        if event.type() == QEvent.Type.EnabledChange:
            enabled = self.isEnabled()
            self.setCursor(
                Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor
            )
            self.update()

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            window_text = self.palette().color(QPalette.ColorRole.WindowText)

            if not self.isEnabled():
                bg_alpha, icon_alpha = 8, 75
            else:
                bg_alpha = 46 if self.isDown() else (30 if self._hovered else 18)
                icon_alpha = 235 if self._hovered else 190

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(with_alpha(window_text, bg_alpha))
            painter.drawRoundedRect(self.rect(), _BUTTON_SIZE / 2.0, _BUTTON_SIZE / 2.0)

            painter.setPen(
                QPen(
                    with_alpha(window_text, icon_alpha),
                    1.8,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                )
            )
            cx = self.width() / 2.0
            cy = self.height() / 2.0
            arm = 4.5
            painter.drawLine(QPointF(cx - arm, cy), QPointF(cx + arm, cy))
            if self._kind is self.Kind.Plus:
                painter.drawLine(QPointF(cx, cy - arm), QPointF(cx, cy + arm))


class ASpinBox(QSpinBox):
    cornerRadiusChanged = Signal(int)

    def __init__(self, parent=None):
        self._minusBtn = None
        self._plusBtn = None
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
        self.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        edit = self.lineEdit()
        edit.setFrame(False)
        edit.setAttribute(Qt.WidgetAttribute.WA_MacShowFocusRect, False)
        edit.installEventFilter(self)

        self._minusBtn = StepperButton(StepperButton.Kind.Minus, self)
        self._plusBtn = StepperButton(StepperButton.Kind.Plus, self)
        self._minusBtn.clicked.connect(self.stepDown)
        self._plusBtn.clicked.connect(self.stepUp)
        self.valueChanged.connect(self._onValueChanged)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(Arrera_Theme.currentTokens().animationDuration)
        self._anim.valueChanged.connect(self._onAnimationValue)

        self._updateThemeColors()
        self._currentCol = self._targetBackgroundColor()
        self._layoutStepperButtons()
        self._updateStepperStates()
        self._updateLineEditMargins()

    def _onAnimationValue(self, value: QColor) -> None:
        self._currentCol = QColor(value)
        self.update()

    def _onValueChanged(self, _value: int) -> None:
        self._updateStepperStates()

    def _get_corner_radius(self) -> int:
        return self._cornerRadius

    def setCornerRadius(self, radius: int) -> None:
        self._hasCustomRadius = True
        clamped = max(0, radius)
        if self._cornerRadius == clamped:
            return
        self._cornerRadius = clamped
        self.update()
        self.cornerRadiusChanged.emit(self._cornerRadius)

    cornerRadius = AProperty(int, _get_corner_radius, setCornerRadius, notify=cornerRadiusChanged)

    def _layoutStepperButtons(self) -> None:
        if self._minusBtn is None or self._plusBtn is None:
            return
        y = int((self.height() - _BUTTON_SIZE) / 2)
        plus_x = self.width() - _RIGHT_PADDING - _BUTTON_SIZE
        minus_x = plus_x - _BUTTON_GAP - _BUTTON_SIZE

        self._minusBtn.setGeometry(minus_x, y, _BUTTON_SIZE, _BUTTON_SIZE)
        self._plusBtn.setGeometry(plus_x, y, _BUTTON_SIZE, _BUTTON_SIZE)
        self._minusBtn.raise_()
        self._plusBtn.raise_()

    def _updateLineEditMargins(self) -> None:
        edit = self.lineEdit()
        if edit is None:
            return
        stepper_reserve = _RIGHT_PADDING + _BUTTON_SIZE * 2 + _BUTTON_GAP + 8
        edit_right_margin = max(0, self.width() - edit.geometry().right() - 1)
        extra_right = max(0, stepper_reserve - edit_right_margin)
        edit.setTextMargins(10, 0, extra_right, 0)

    def _updateStepperStates(self) -> None:
        if self._minusBtn is None or self._plusBtn is None:
            return
        editable = self.isEnabled() and not self.isReadOnly()
        wrapping, value = self.wrapping(), self.value()
        self._minusBtn.setEnabled(editable and (wrapping or value > self.minimum()))
        self._plusBtn.setEnabled(editable and (wrapping or value < self.maximum()))

    def _updateThemeColors(self) -> None:
        tokens = Arrera_Theme.currentTokens()
        own_palette = self.palette()
        text_col = own_palette.color(QPalette.ColorRole.Text)
        window_text = own_palette.color(QPalette.ColorRole.WindowText)

        if self._anim is not None:
            self._anim.setDuration(tokens.animationDuration)
        if not self._hasCustomRadius:
            self._cornerRadius = tokens.radiusMedium

        self._baseCol = tokens.surfaceContainer
        self._hoverCol = blend_colors(self._baseCol, window_text, 0.05)
        self._focusCol = tokens.surfaceElevated
        self._borderCol = tokens.outline

        edit = self.lineEdit()
        if edit is not None:
            # Fond transparent par la palette : une feuille de style sur ce champ interne
            # empêcherait Qt de transmettre les changements de thème à tout le QSpinBox.
            palette = QPalette(edit.palette())
            palette.setColor(QPalette.ColorRole.Base, transparent())
            for role, color in (
                (
                    QPalette.ColorRole.Text,
                    text_col if self.isEnabled() else with_alpha(text_col, 100),
                ),
                (QPalette.ColorRole.Highlight, own_palette.color(QPalette.ColorRole.Highlight)),
                (
                    QPalette.ColorRole.HighlightedText,
                    own_palette.color(QPalette.ColorRole.HighlightedText),
                ),
            ):
                palette.setColor(role, color)
            edit.setPalette(palette)

        for button in (self._minusBtn, self._plusBtn):
            if button is not None:
                button.update()

    def _editHasFocus(self) -> bool:
        edit = self.lineEdit()
        return edit is not None and edit.hasFocus()

    def _targetBackgroundColor(self) -> QColor:
        if not self.isEnabled():
            return with_alpha(self.palette().color(QPalette.ColorRole.WindowText), 20)
        if self.hasFocus() or self._editHasFocus():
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
        self._layoutStepperButtons()
        self._updateLineEditMargins()

    def showEvent(self, event):
        super().showEvent(event)
        self._layoutStepperButtons()
        self._updateStepperStates()
        self._updateLineEditMargins()

    def enterEvent(self, event):
        if self.isEnabled() and not self._editHasFocus():
            self._animateToCurrentState()
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self.isEnabled() and not self._editHasFocus():
            self._animateToCurrentState()
        super().leaveEvent(event)

    def changeEvent(self, event):
        super().changeEvent(event)
        match event.type():
            case QEvent.Type.PaletteChange:
                self._updateThemeColors()
                self._jumpToCurrentState()
            case QEvent.Type.EnabledChange | QEvent.Type.ReadOnlyChange:
                self._updateStepperStates()
                self._updateThemeColors()
                self._jumpToCurrentState()
            case QEvent.Type.FontChange:
                self.updateGeometry()
                self._updateLineEditMargins()

    def eventFilter(self, watched, event):
        if watched == self.lineEdit():
            if event.type() in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):
                self._animateToCurrentState()
            elif event.type() == QEvent.Type.Resize:
                self._updateLineEditMargins()
        return super().eventFilter(watched, event)

    def sizeHint(self) -> QSize:
        base = super().sizeHint()
        return QSize(max(140, base.width() + 56), max(42, base.height() + 10))

    def minimumSizeHint(self) -> QSize:
        return QSize(120, 42)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            palette = self.palette()
            radius = min(float(self._cornerRadius), self.height() / 2.0)

            painter.setBrush(self._currentCol)
            if not self.isEnabled():
                window_text = palette.color(QPalette.ColorRole.WindowText)
                painter.setPen(QPen(with_alpha(window_text, 28), 1.0))
            elif self.hasFocus() or self._editHasFocus():
                painter.setPen(QPen(palette.color(QPalette.ColorRole.Highlight), 2.0))
            else:
                painter.setPen(QPen(self._borderCol, 1.0))

            rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
            painter.drawRoundedRect(rect, radius, radius)
