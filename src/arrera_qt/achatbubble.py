"""Message d'une conversation, dont le texte peut arriver au fur et à mesure."""

from __future__ import annotations

import math
import time
from enum import IntEnum

from PySide6.QtCore import QEvent, QMimeData, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QImage, QPalette, QTextCursor
from PySide6.QtWidgets import QFrame, QSizePolicy, QTextBrowser, QWidget

from arrera_qt._markdown import render_markdown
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
_WEB_SCHEMES = ("http", "https", "mailto")
# Pendant une longue réponse, le Markdown est relu en entier à chaque affichage : au-delà de cette
# durée, on espace les affichages pour y passer au plus un quart du temps.
_FAST_RENDER_MS = 6.0


class _BubbleText(QTextBrowser):
    """Texte sélectionnable, sans cadre ni défilement ; coupe aussi les mots trop longs."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setOpenLinks(False)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            | Qt.TextInteractionFlag.LinksAccessibleByMouse
        )
        self.highlighted.connect(self._onLinkHovered)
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

    def _onLinkHovered(self, url: QUrl) -> None:
        # Le texte d'un lien peut annoncer une autre adresse que la vraie.
        self.viewport().setToolTip(url.toString())

    def loadResource(self, _type, _url):
        # Une réponse ne doit pas faire lire de fichier. Il faut renvoyer une vraie image : sans
        # résultat, QTextDocument lirait lui-même le fichier local.
        image = QImage(1, 1, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        return image

    def createMimeDataFromSelection(self) -> QMimeData:
        # Texte seul : les couleurs du thème n'ont rien à faire dans un autre document.
        data = QMimeData()
        data.setText(self.textCursor().selection().toPlainText())
        return data

    def wheelEvent(self, event):
        event.ignore()  # la molette fait défiler la conversation


class AChatBubble(QWidget):
    """AChatBubble(parent=None), (text, parent=None) ou (text, sender, parent=None).

    La bulle se place à droite pour User et à gauche pour Assistant. Une bulle Assistant vide
    affiche « … » en attendant le premier appendText().

    Le Markdown est mis en forme chez Assistant et laissé tel quel chez User, sauf choix contraire
    avec setMarkdownEnabled(). text() renvoie toujours le texte d'origine.
    """

    class Sender(IntEnum):
        User = 0
        Assistant = 1

    textChanged = Signal(str)
    linkActivated = Signal(str)

    def __init__(self, *args, parent=None):
        values, parent = match_overload(args, parent, (), (str,), (str, int))
        self._text = ""
        self._sender = self.Sender.Assistant
        self._maximumTextWidth = 520
        self._markdownEnabled: bool | None = None  # None : selon l'interlocuteur
        self._openExternalLinks = True
        self._renderMs = 0.0
        self._renderTimer = None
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
        self._edit.anchorClicked.connect(self._onLinkClicked)
        self._renderTimer = QTimer(self)
        self._renderTimer.setSingleShot(True)
        self._renderTimer.timeout.connect(self._render)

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
        self._render()
        self.textChanged.emit(self._text)

    def appendText(self, text: str) -> None:
        """Ajoute un morceau à la fin, sans perdre la sélection en cours."""
        if not text:
            return
        self._text += text
        if not self.isMarkdownEnabled():
            cursor = QTextCursor(self._edit.document())
            cursor.movePosition(QTextCursor.MoveOperation.End)
            cursor.insertText(text)
            self._contentChanged()
        elif self._renderMs <= _FAST_RENDER_MS:
            self._render()
        elif not self._renderTimer.isActive():
            self._renderTimer.start(int(3 * self._renderMs))
        self.textChanged.emit(self._text)

    def _render(self) -> None:
        """Affiche le texte complet, en gardant la sélection en cours."""
        self._renderTimer.stop()
        start = time.perf_counter()
        document = self._edit.document()
        selection = self._edit.textCursor()
        anchor, position = selection.anchor(), selection.position()

        if self.isMarkdownEnabled():
            palette = self.palette()
            render_markdown(
                document,
                self._text,
                palette.color(QPalette.ColorRole.Text),
                palette.color(QPalette.ColorRole.Highlight),
            )
        else:
            document.setPlainText(self._text)

        end = document.characterCount() - 1
        cursor = self._edit.textCursor()
        cursor.setPosition(min(anchor, end))
        cursor.setPosition(min(position, end), QTextCursor.MoveMode.KeepAnchor)
        self._edit.setTextCursor(cursor)
        self._contentChanged()
        self._renderMs = (time.perf_counter() - start) * 1000.0

    def isMarkdownEnabled(self) -> bool:
        if self._markdownEnabled is None:
            return self._sender == self.Sender.Assistant
        return self._markdownEnabled

    def setMarkdownEnabled(self, enabled: bool) -> None:
        self._markdownEnabled = enabled
        self._render()

    # --- Liens ---

    def openExternalLinks(self) -> bool:
        return self._openExternalLinks

    def setOpenExternalLinks(self, enabled: bool) -> None:
        """Si vrai, un clic ouvre les liens web et e-mail. linkActivated est toujours émis."""
        self._openExternalLinks = enabled

    def _onLinkClicked(self, url: QUrl) -> None:
        self.linkActivated.emit(url.toString())
        if self._openExternalLinks and url.scheme().lower() in _WEB_SCHEMES:
            QDesktopServices.openUrl(url)

    # --- Présentation ---

    def _get_message_sender(self) -> Sender:
        return self._sender

    def setMessageSender(self, sender: Sender) -> None:
        sender = self.Sender(sender)
        if self._sender == sender:
            return
        self._sender = sender
        self._applySender()
        self._render()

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
    markdownEnabled = AProperty(bool, isMarkdownEnabled, setMarkdownEnabled)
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
                if self.isMarkdownEnabled():
                    self._render()  # les couleurs du thème sont inscrites dans le document
            case QEvent.Type.FontChange:
                self._contentChanged()
