"""Fenêtre de chat factice pour essayer les premiers widgets portés.

Lancement : python examples/demo_chat.py
Aucun réseau ni réglage enregistré : les réponses sont simulées par un QTimer.
"""

import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QHBoxLayout,
    QMenu,
    QVBoxLayout,
    QWidget,
)

from arrera_qt import AFrame, ALabel, ALineEdit, APushButton, Arrera_Theme, AScrollArea

BUBBLE_TEXT_WIDTH = 420
THINKING_DELAY_MS = 500
WORD_INTERVAL_MS = 35

REPLIES = (
    "Bonjour ! Je suis une réponse simulée : mes mots arrivent un par un, comme avec un vrai "
    "assistant. Essaie de faire défiler la conversation ou de changer de thème en même temps.",
    "Bien reçu.",
    "Voici un texte plus long pour vérifier les retours à la ligne et le défilement automatique. "
    "La bulle s'agrandit au fur et à mesure et la fenêtre suit le dernier message. Si tu remontes "
    "dans la conversation, elle ne doit pas te ramener en bas toute seule.\n\n"
    "Les accents et les symboles passent aussi : é, è, ç, œ, €, «\xa0guillemets\xa0».",
)


class Bubble(QWidget):
    """Un message : à droite pour l'utilisateur, à gauche pour la réponse."""

    def __init__(self, author: str, text: str, from_user: bool, parent: QWidget | None = None):
        super().__init__(parent)
        self._card = AFrame()
        self._card.setCardStyle(AFrame.CardStyle.Filled if from_user else AFrame.CardStyle.Elevated)
        self._label = ALabel()
        self._label.setWordWrap(True)
        self._label.setTextFormat(Qt.TextFormat.PlainText)
        self._label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        card_layout = QVBoxLayout(self._card)
        card_layout.setContentsMargins(14, 10, 14, 12)
        card_layout.setSpacing(4)
        card_layout.addWidget(ALabel(author, ALabel.Typography.Caption))
        card_layout.addWidget(self._label)

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self._card)
        row.insertStretch(0 if from_user else 1)
        self.setText(text)

    def text(self) -> str:
        return self._label.text()

    def setText(self, text: str) -> None:
        metrics = self._label.fontMetrics()
        longest = max(metrics.horizontalAdvance(line) for line in text.split("\n"))
        self._label.setFixedWidth(min(BUBBLE_TEXT_WIDTH, longest + 4))
        self._label.setText(text)


class ChatWindow(QWidget):
    def __init__(self, theme: Arrera_Theme):
        super().__init__()
        self._theme = theme
        self._reply_index = 0
        self._pending_words: list[str] = []
        self._reply_bubble: Bubble | None = None
        self._follow = True

        self.setWindowTitle("Arrera Qt — démo de chat")
        self.resize(720, 760)

        self._reply_timer = QTimer(self)
        self._reply_timer.timeout.connect(self._write_next_word)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 20)
        layout.setSpacing(14)
        layout.addLayout(self._create_header())
        layout.addWidget(self._create_conversation(), 1)
        layout.addLayout(self._create_input())

        self.add_message("Écris un message, puis appuie sur Entrée.", from_user=False)
        self._input.setFocus()

    # --- Construction ---

    def _create_header(self) -> QVBoxLayout:
        self._fill_button = APushButton("Ajouter 50 messages")
        self._fill_button.setVariant(APushButton.Variant.Outlined)
        self._fill_button.clicked.connect(self._fill)
        self._clear_button = APushButton("Effacer")
        self._clear_button.setVariant(APushButton.Variant.Destructive)
        self._clear_button.clicked.connect(self.clear)

        title_row = QHBoxLayout()
        title_row.addWidget(ALabel("Démo de chat", ALabel.Typography.Title))
        title_row.addStretch()
        title_row.addWidget(self._fill_button)
        title_row.addWidget(self._clear_button)

        self._modes = QButtonGroup(self)
        mode_row = QHBoxLayout()
        mode_row.setSpacing(6)
        for name, mode in (
            ("Auto", Arrera_Theme.ThemeMode.Auto),
            ("Clair", Arrera_Theme.ThemeMode.Light),
            ("Sombre", Arrera_Theme.ThemeMode.Dark),
        ):
            button = APushButton(name)
            button.setVariant(APushButton.Variant.Flat)
            button.setCheckable(True)
            button.setChecked(mode == self._theme.themeMode())
            self._modes.addButton(button, int(mode))
            mode_row.addWidget(button)
        self._modes.idClicked.connect(self._theme.setThemeMode)

        # AComboBox arrive au lot 4 : en attendant, un bouton ouvre un menu.
        self._theme_menu = QMenu(self)
        group = QActionGroup(self)
        for name in Arrera_Theme.availableThemes():
            action = QAction(name, group, checkable=True)
            action.setChecked(name == self._theme.currentTheme())
            self._theme_menu.addAction(action)
        group.triggered.connect(self._change_theme)
        self._theme_button = APushButton()
        self._theme_button.setVariant(APushButton.Variant.Secondary)
        self._theme_button.setMenu(self._theme_menu)
        self._show_theme_name()

        mode_row.addStretch()
        mode_row.addWidget(self._theme_button)

        header = QVBoxLayout()
        header.setSpacing(10)
        header.addLayout(title_row)
        header.addLayout(mode_row)
        return header

    def _create_conversation(self) -> AScrollArea:
        content = QWidget()
        self._messages = QVBoxLayout(content)
        self._messages.setContentsMargins(0, 0, 12, 0)
        self._messages.setSpacing(10)
        self._messages.addStretch()

        self._scroll = AScrollArea()
        self._scroll.setWidget(content)
        content.setAutoFillBackground(False)
        bar = self._scroll.verticalScrollBar()
        bar.valueChanged.connect(self._update_follow)
        bar.rangeChanged.connect(self._scroll_to_end)
        return self._scroll

    def _create_input(self) -> QHBoxLayout:
        self._input = ALineEdit("Votre message")
        self._input.setClearButtonEnabled(True)
        self._input.returnPressed.connect(self.send)
        self._input.textEdited.connect(self._clear_error)
        self._send_button = APushButton("Envoyer")
        self._send_button.clicked.connect(self.send)

        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(self._input, 1)
        row.addWidget(self._send_button)
        return row

    # --- Thème ---

    def _change_theme(self, action: QAction) -> None:
        self._theme.setTheme(action.text())
        self._show_theme_name()

    def _show_theme_name(self) -> None:
        self._theme_button.setText(f"Thème : {self._theme.currentTheme()}")

    # --- Défilement : suit le dernier message, sauf si l'utilisateur est remonté ---

    def _update_follow(self, value: int) -> None:
        self._follow = value >= self._scroll.verticalScrollBar().maximum() - 4

    def _scroll_to_end(self, _minimum: int, maximum: int) -> None:
        if self._follow:
            self._scroll.verticalScrollBar().setValue(maximum)

    # --- Messages ---

    def message_count(self) -> int:
        return self._messages.count() - 1  # le premier élément est le ressort

    def add_message(self, text: str, from_user: bool) -> Bubble:
        bubble = Bubble("Vous" if from_user else "Arrera", text, from_user)
        self._messages.addWidget(bubble)
        return bubble

    def send(self) -> None:
        if self._reply_bubble is not None:
            return
        text = self._input.text().strip()
        if not text:
            self._input.setError(True)
            return

        self._follow = True
        self.add_message(text, from_user=True)
        self._input.clear()
        self._input.setFocus()
        self._send_button.setEnabled(False)

        self._pending_words = REPLIES[self._reply_index % len(REPLIES)].split(" ")
        self._reply_index += 1
        self._reply_bubble = self.add_message("…", from_user=False)
        self._reply_timer.start(THINKING_DELAY_MS)

    def _clear_error(self, _text: str) -> None:
        self._input.setError(False)

    def _write_next_word(self) -> None:
        self._reply_timer.setInterval(WORD_INTERVAL_MS)
        word = self._pending_words.pop(0)
        current = self._reply_bubble.text()
        self._reply_bubble.setText(word if current == "…" else f"{current} {word}")
        if not self._pending_words:
            self._end_reply()

    def _end_reply(self) -> None:
        self._reply_timer.stop()
        self._reply_bubble = None
        self._send_button.setEnabled(True)

    def _fill(self) -> None:
        self._follow = True
        for index in range(50):
            self.add_message(REPLIES[index % len(REPLIES)], from_user=index % 2 == 0)

    def clear(self) -> None:
        self._end_reply()
        self._follow = True
        while self._messages.count() > 1:
            self._messages.takeAt(1).widget().deleteLater()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Arrera Qt — démo")
    theme = Arrera_Theme()
    theme.setTheme("default")
    window = ChatWindow(theme)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
