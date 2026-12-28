"""Conversation défilante, qui suit le dernier message tant qu'on ne remonte pas."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout, QWidget

from arrera_qt.achatbubble import AChatBubble
from arrera_qt.ascrollarea import AScrollArea

_END_TOLERANCE = 4


class AChatView(AScrollArea):
    def __init__(self, parent=None):
        self._following = True
        super().__init__(parent)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        self._messages = QVBoxLayout(content)
        self._messages.setContentsMargins(0, 0, 12, 0)
        self._messages.setSpacing(10)
        self._messages.addStretch()
        self.setWidget(content)
        content.setAutoFillBackground(False)

        bar = self.verticalScrollBar()
        bar.valueChanged.connect(self._onValueChanged)
        bar.rangeChanged.connect(self._onRangeChanged)

    def addMessage(
        self,
        text: str,
        sender: AChatBubble.Sender = AChatBubble.Sender.Assistant,
        author: str = "",
    ) -> AChatBubble:
        """Ajoute un message et renvoie sa bulle, à compléter ensuite avec appendText().

        Un message User ramène toujours en bas ; une réponse n'interrompt pas la relecture.
        """
        bubble = AChatBubble(text, sender)
        if author:
            bubble.setAuthor(author)
        self._messages.addWidget(bubble)
        if bubble.messageSender() == AChatBubble.Sender.User:
            self.scrollToEnd()
        return bubble

    def messages(self) -> list[AChatBubble]:
        # Le premier élément du layout est le ressort qui pousse les messages vers le bas.
        return [self._messages.itemAt(i).widget() for i in range(1, self._messages.count())]

    def messageCount(self) -> int:
        return self._messages.count() - 1

    def clear(self) -> None:
        """Supprime tous les messages ; leurs bulles ne doivent plus être utilisées."""
        while self._messages.count() > 1:
            bubble = self._messages.takeAt(1).widget()
            bubble.hide()
            bubble.deleteLater()
        self._following = True

    def isFollowing(self) -> bool:
        """Vrai si la vue reste sur le dernier message quand la conversation grandit."""
        return self._following

    def scrollToEnd(self) -> None:
        self._following = True
        bar = self.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _onValueChanged(self, value: int) -> None:
        self._following = value >= self.verticalScrollBar().maximum() - _END_TOLERANCE

    def _onRangeChanged(self, _minimum: int, maximum: int) -> None:
        if self._following:
            self.verticalScrollBar().setValue(maximum)
