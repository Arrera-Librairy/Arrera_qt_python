"""Saisie d'un message sur plusieurs lignes, avec bouton Envoyer ou Arrêter."""

from __future__ import annotations

import math

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QHBoxLayout,
    QSizePolicy,
    QTextEdit,
    QWidget,
)

from arrera_qt._qt import AProperty, blend_colors, transparent, with_alpha
from arrera_qt.arrera_theme import Arrera_Theme
from arrera_qt.ascrollbar import AScrollBar

_BUTTON_SIZE = 32
_DEFAULT_VISIBLE_LINES = 6


class _SendButton(QAbstractButton):
    """Bouton rond : flèche pour envoyer, carré pour arrêter."""

    def __init__(self, parent: QWidget):
        self._stop = False
        super().__init__(parent)
        self.setFixedSize(_BUTTON_SIZE, _BUTTON_SIZE)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)  # un clic laisse le curseur dans le texte
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def setStop(self, stop: bool) -> None:
        self._stop = stop
        self.update()

    def paintEvent(self, event):
        palette = self.palette()
        window_text = palette.color(QPalette.ColorRole.WindowText)
        background = palette.color(QPalette.ColorRole.Highlight)
        foreground = palette.color(QPalette.ColorRole.HighlightedText)
        if not self.isEnabled():
            background, foreground = with_alpha(window_text, 28), with_alpha(window_text, 97)
        elif self.isDown():
            background = blend_colors(background, window_text, 0.2)
        elif self.underMouse():
            background = blend_colors(background, window_text, 0.1)

        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(background)
            circle = QRectF(self.rect())
            if self.hasFocus():
                painter.setPen(QPen(window_text, 2.0))
                circle.adjust(1.0, 1.0, -1.0, -1.0)
            painter.drawEllipse(circle)

            center = circle.center()
            if self._stop:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(foreground)
                painter.drawRoundedRect(
                    QRectF(center.x() - 5.0, center.y() - 5.0, 10.0, 10.0), 2.0, 2.0
                )
                return
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(
                QPen(
                    foreground,
                    2.0,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                    Qt.PenJoinStyle.RoundJoin,
                )
            )
            arrow = QPainterPath()
            arrow.moveTo(center + QPointF(0.0, 6.0))
            arrow.lineTo(center + QPointF(0.0, -6.0))
            arrow.moveTo(center + QPointF(-5.0, -1.0))
            arrow.lineTo(center + QPointF(0.0, -6.0))
            arrow.lineTo(center + QPointF(5.0, -1.0))
            painter.drawPath(arrow)


class _Editor(QTextEdit):
    submitted = Signal()

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAcceptRichText(False)
        self.setTabChangesFocus(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setVerticalScrollBar(AScrollBar(Qt.Orientation.Vertical, self))
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.document().setDocumentMargin(0)
        self.viewport().setAutoFillBackground(False)

    def keyPressEvent(self, event):
        enter = event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
        if enter and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            event.accept()
            if not event.isAutoRepeat():
                self.submitted.emit()
            return
        super().keyPressEvent(event)


class AChatInput(QWidget):
    """Entrée envoie le message, Maj+Entrée va à la ligne.

    Pendant une réponse, setBusy(True) remplace l'envoi par un bouton Arrêter ; on peut continuer
    à écrire le message suivant.
    """

    sendRequested = Signal(str)
    stopRequested = Signal()
    textChanged = Signal()
    busyChanged = Signal(bool)

    def __init__(self, parent=None):
        self._busy = False
        self._maximumVisibleLines = _DEFAULT_VISIBLE_LINES
        self._editor = None
        self._button = None
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self._editor = _Editor(self)
        self._editor.installEventFilter(self)
        self._button = _SendButton(self)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 6, 6, 6)
        layout.setSpacing(8)
        layout.addWidget(self._editor, 1, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self._button, 0, Qt.AlignmentFlag.AlignBottom)
        self.setFocusProxy(self._editor)

        self._editor.submitted.connect(self._submit)
        self._editor.textChanged.connect(self._onTextChanged)
        self._editor.document().documentLayout().documentSizeChanged.connect(self._updateHeight)
        self._button.clicked.connect(self._onButtonClicked)

        self._updateThemeColors()
        self._updateButton()
        self._updateHeight()

    # --- Texte ---

    def _get_text(self) -> str:
        return self._editor.toPlainText()

    def setText(self, text: str) -> None:
        self._editor.setPlainText(text)
        cursor = self._editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self._editor.setTextCursor(cursor)

    def clear(self) -> None:
        self._editor.clear()

    def _get_placeholder_text(self) -> str:
        return self._editor.placeholderText()

    def setPlaceholderText(self, text: str) -> None:
        self._editor.setPlaceholderText(text)

    # --- État ---

    def isBusy(self) -> bool:
        return self._busy

    def setBusy(self, busy: bool) -> None:
        if self._busy == busy:
            return
        self._busy = busy
        self._updateButton()
        self.busyChanged.emit(self._busy)

    def _get_maximum_visible_lines(self) -> int:
        return self._maximumVisibleLines

    def setMaximumVisibleLines(self, lines: int) -> None:
        """Hauteur maximale, en lignes ; au-delà, le texte défile."""
        self._maximumVisibleLines = max(1, lines)
        self._updateHeight()

    text = AProperty(str, _get_text, setText, notify=textChanged)
    placeholderText = AProperty(str, _get_placeholder_text, setPlaceholderText)
    busy = AProperty(bool, isBusy, setBusy, notify=busyChanged)
    maximumVisibleLines = AProperty(int, _get_maximum_visible_lines, setMaximumVisibleLines)

    def _submit(self) -> None:
        text = self._editor.toPlainText().strip()
        if self._busy or not text:
            return
        # Vidé avant le signal : le code appelé peut ainsi remettre un texte s'il refuse l'envoi.
        self.clear()
        self.sendRequested.emit(text)

    def _onButtonClicked(self, _checked: bool) -> None:
        if self._busy:
            self.stopRequested.emit()
        else:
            self._submit()

    def _onTextChanged(self) -> None:
        self._updateButton()
        self.textChanged.emit()

    def _updateButton(self) -> None:
        self._button.setStop(self._busy)
        self._button.setEnabled(self._busy or bool(self._editor.toPlainText().strip()))
        name = self.tr("Arrêter") if self._busy else self.tr("Envoyer")
        self._button.setAccessibleName(name)
        self._button.setToolTip(name)

    def _updateHeight(self, _size=None) -> None:
        line_height = self._editor.fontMetrics().lineSpacing()
        text_height = math.ceil(self._editor.document().size().height())
        maximum = line_height * self._maximumVisibleLines
        scrolls = text_height > maximum + 1
        self._editor.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
            if scrolls
            else Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self._editor.setFixedHeight(maximum if scrolls else max(line_height, text_height))

    # --- Apparence ---

    def _updateThemeColors(self) -> None:
        # Seulement les rôles propres au widget : les autres doivent rester hérités du thème.
        text_col = self.palette().color(QPalette.ColorRole.Text)
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Base, transparent())
        palette.setColor(
            QPalette.ColorRole.PlaceholderText,
            with_alpha(text_col, 128 if self.isEnabled() else 80),
        )
        if not self.isEnabled():
            palette.setColor(QPalette.ColorRole.Text, with_alpha(text_col, 100))
        self._editor.setPalette(palette)

    def eventFilter(self, watched, event) -> bool:
        if event.type() in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):
            self.update()
        return super().eventFilter(watched, event)

    def changeEvent(self, event):
        super().changeEvent(event)
        if self._button is None:
            return
        match event.type():
            case QEvent.Type.PaletteChange | QEvent.Type.EnabledChange:
                self._updateThemeColors()
                self.update()
            case QEvent.Type.FontChange:
                self._updateHeight()

    def sizeHint(self) -> QSize:
        return QSize(320, super().sizeHint().height())

    def minimumSizeHint(self) -> QSize:
        return QSize(140, super().minimumSizeHint().height())

    def mousePressEvent(self, event):
        self._editor.setFocus(Qt.FocusReason.MouseFocusReason)  # clic dans la marge
        super().mousePressEvent(event)

    def paintEvent(self, event):
        tokens = Arrera_Theme.currentTokens()
        palette = self.palette()
        window_text = palette.color(QPalette.ColorRole.WindowText)

        background = tokens.surfaceContainer
        pen = QPen(tokens.outline, 1.0)
        if not self.isEnabled():
            background = with_alpha(window_text, 20)
            pen = QPen(with_alpha(window_text, 28), 1.0)
        elif self._editor.hasFocus():
            background = tokens.surfaceElevated
            pen = QPen(palette.color(QPalette.ColorRole.Highlight), 2.0)
        elif self.underMouse():
            background = blend_colors(background, window_text, 0.05)

        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(pen)
            painter.setBrush(background)
            rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
            painter.drawRoundedRect(rect, tokens.radiusLarge, tokens.radiusLarge)
