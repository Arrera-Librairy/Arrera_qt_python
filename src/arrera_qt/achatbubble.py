"""Message d'une conversation, dont le texte peut arriver au fur et à mesure."""

from __future__ import annotations

import math
from enum import IntEnum

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPalette, QTextCursor
from PySide6.QtWidgets import QFrame, QSizePolicy, QTextEdit, QWidget

from arrera_qt._qt import AProperty, blend_colors, match_overload, transparent, with_alpha
from arrera_qt.aframe import AFrame
from arrera_qt.alabel import ALabel
from arrera_qt.arrera_theme import Arrera_Theme

_PADDING_X = 14
_PADDING_TOP = 10
_PADDING_BOTTOM = 12  # l'ombre de la carte prend 2 px en bas
_AUTHOR_GAP = 4
_OPPOSITE_MARGIN = 40  # vide minimal du côté opposé, pour distinguer les deux interlocuteurs
_MIN_TEXT_WIDTH = 40


class _BubbleText(QTextEdit):
    """Texte sélectionnable, sans cadre ni défilement ; coupe aussi les mots trop longs."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setAcceptRichText(False)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)  # nécessaire pour copier au clavier
        self.document().setDocumentMargin(0)
        self.viewport().setAutoFillBackground(False)

    def setPlaceholderColor(self, color: QColor) -> None:
        # Seulement les rôles propres au widget : les autres doivent rester hérités du thème.
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Base, transparent())
        palette.setColor(QPalette.ColorRole.PlaceholderText, color)
        self.setPalette(palette)

    def measure(self, max_width: int) -> QSize:
        """Taille du texte s'il dispose d'au plus max_width pixels."""
        document = self.document()
        previous = document.textWidth()
        document.setTextWidth(max_width)
        placeholder_width = self.fontMetrics().horizontalAdvance(self.placeholderText())
        width = max(math.ceil(document.idealWidth()), placeholder_width) + 1
        width = min(width, max_width)
        document.setTextWidth(width)
        height = math.ceil(document.size().height())
        document.setTextWidth(previous)
        return QSize(width, height)

    def wheelEvent(self, event):
        event.ignore()  # la molette fait défiler la conversation


class AChatBubble(QWidget):
    """AChatBubble(parent=None), (text, parent=None) ou (text, sender, parent=None).

    La bulle se place à droite pour User et à gauche pour Assistant. Une bulle Assistant vide
    affiche « … » en attendant le premier appendText().
    """

    class Sender(IntEnum):
        User = 0
        Assistant = 1

    textChanged = Signal(str)

    def __init__(self, *args, parent=None):
        values, parent = match_overload(args, parent, (), (str,), (str, int))
        self._text = ""
        self._sender = self.Sender.Assistant
        self._maximumTextWidth = 520
        self._textSizes: dict[int, QSize] = {}
        self._card = None
        self._label = None
        self._edit = None
        super().__init__(parent)

        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

        self._card = AFrame(self)
        self._label = ALabel("", ALabel.Typography.Caption, self._card)
        self._label.setTextFormat(Qt.TextFormat.PlainText)
        self._label.hide()
        self._edit = _BubbleText(self._card)

        if len(values) == 2:
            self._sender = self.Sender(values[1])
        self._applySender()
        if values:
            self.setText(values[0])

    # --- Texte ---

    def _get_text(self) -> str:
        return self._text

    def setText(self, text: str) -> None:
        if self._text == text:
            return
        self._text = text
        self._edit.setPlainText(text)
        self._contentChanged()
        self.textChanged.emit(self._text)

    def appendText(self, text: str) -> None:
        """Ajoute un morceau à la fin, sans perdre la sélection en cours."""
        if not text:
            return
        self._text += text
        cursor = QTextCursor(self._edit.document())
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(text)
        self._contentChanged()
        self.textChanged.emit(self._text)

    # --- Présentation ---

    def _get_message_sender(self) -> Sender:
        return self._sender

    def setMessageSender(self, sender: Sender) -> None:
        sender = self.Sender(sender)
        if self._sender == sender:
            return
        self._sender = sender
        self._applySender()

    def _get_author(self) -> str:
        return self._label.text()

    def setAuthor(self, author: str) -> None:
        """Nom affiché au-dessus du texte ; vide, la ligne disparaît."""
        self._label.setText(author)
        self._label.setVisible(bool(author))
        self._contentChanged()

    def _get_maximum_text_width(self) -> int:
        return self._maximumTextWidth

    def setMaximumTextWidth(self, width: int) -> None:
        self._maximumTextWidth = max(_MIN_TEXT_WIDTH, width)
        self._contentChanged()

    text = AProperty(str, _get_text, setText, notify=textChanged)
    messageSender = AProperty(int, _get_message_sender, setMessageSender)
    author = AProperty(str, _get_author, setAuthor)
    maximumTextWidth = AProperty(int, _get_maximum_text_width, setMaximumTextWidth)

    def _applySender(self) -> None:
        from_user = self._sender == self.Sender.User
        style = AFrame.CardStyle.Filled if from_user else AFrame.CardStyle.Elevated
        self._card.setCardStyle(style)
        self._edit.setPlaceholderText("" if from_user else "…")
        self._applyColors()
        self._contentChanged()

    def _applyColors(self) -> None:
        text_col = self.palette().color(QPalette.ColorRole.Text)
        self._edit.setPlaceholderColor(with_alpha(text_col, 165))
        if self._sender == self.Sender.User:
            highlight = self.palette().color(QPalette.ColorRole.Highlight)
            surface = Arrera_Theme.currentTokens().surfaceElevated
            self._card.setBackgroundColor(blend_colors(surface, highlight, 0.22))
        else:
            self._card.resetBackgroundColor()

    # --- Géométrie : calculée à la main, car la largeur dépend du texte et la hauteur des deux ---

    def _contentChanged(self) -> None:
        self._textSizes.clear()
        if self._edit is None:
            return
        self._arrange()
        self.updateGeometry()

    def _authorSize(self) -> QSize:
        return self._label.sizeHint() if self._label.text() else QSize(0, 0)

    def _textSize(self, width: int) -> QSize:
        """Taille du texte pour une bulle de cette largeur."""
        available = width - _OPPOSITE_MARGIN - 2 * _PADDING_X
        limit = max(_MIN_TEXT_WIDTH, min(self._maximumTextWidth, available))
        # Le layout de la conversation interroge chaque bulle, pour plusieurs largeurs, à chaque
        # mot ajouté : sans mémoire, une longue conversation deviendrait saccadée.
        size = self._textSizes.get(limit)
        if size is None:
            if len(self._textSizes) >= 8:
                self._textSizes.clear()
            size = self._textSizes[limit] = self._edit.measure(limit)
        return size

    def _cardHeight(self, text_height: int) -> int:
        author = self._authorSize()
        author_height = author.height() + _AUTHOR_GAP if author.height() else 0
        return _PADDING_TOP + author_height + text_height + _PADDING_BOTTOM

    def _arrange(self) -> None:
        author = self._authorSize()
        text = self._textSize(self.width())
        inner = max(text.width(), min(author.width(), self.width() - 2 * _PADDING_X))
        card_width = inner + 2 * _PADDING_X
        x = self.width() - card_width if self._sender == self.Sender.User else 0
        self._card.setGeometry(x, 0, card_width, self._cardHeight(text.height()))

        y = _PADDING_TOP
        if author.height():
            self._label.setGeometry(_PADDING_X, y, inner, author.height())
            y += author.height() + _AUTHOR_GAP
        self._edit.setGeometry(_PADDING_X, y, text.width(), text.height())

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._cardHeight(self._textSize(width).height())

    def sizeHint(self) -> QSize:
        width = self._maximumTextWidth + 2 * _PADDING_X + _OPPOSITE_MARGIN
        return QSize(width, self.heightForWidth(width))

    def minimumSizeHint(self) -> QSize:
        width = _MIN_TEXT_WIDTH + 2 * _PADDING_X + _OPPOSITE_MARGIN
        return QSize(width, self._cardHeight(self._edit.fontMetrics().height()))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._arrange()

    def changeEvent(self, event):
        super().changeEvent(event)
        if self._edit is None:
            return
        match event.type():
            case QEvent.Type.PaletteChange:
                self._applyColors()
            case QEvent.Type.FontChange:
                self._contentChanged()
