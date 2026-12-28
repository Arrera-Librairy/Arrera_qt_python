"""Fenêtre de chat factice, construite avec AChatView et AChatInput.

Lancement : python examples/demo_chat.py
Aucun réseau ni réglage enregistré : les réponses sont simulées par un QTimer.
"""

import sys

from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QHBoxLayout,
    QMenu,
    QVBoxLayout,
    QWidget,
)

from arrera_qt import AChatBubble, AChatInput, AChatView, ALabel, APushButton, Arrera_Theme

Sender = AChatBubble.Sender

THINKING_DELAY_MS = 500
WORD_INTERVAL_MS = 35

REPLIES = (
    "Bonjour ! Je suis une réponse simulée : mes mots arrivent un par un, comme avec un vrai "
    "assistant. Essaie de faire défiler la conversation ou de changer de thème en même temps.",
    """## Une réponse en Markdown

Du **gras**, de l'*italique*, du `code` et un [lien](https://github.com/Arrera-Librairy/Arrera_qt).

1. Une liste numérotée
2. avec deux éléments
   - et un sous-élément

```python
def bonjour(nom):
    if nom:
        print(f"Bonjour {nom} !")
```

| Widget | Rôle |
|---|---|
| AChatView | La conversation |
| AChatInput | La saisie |

> Une citation pour finir.
""",
    "Voici un texte plus long pour vérifier les retours à la ligne et le défilement automatique. "
    "La bulle s'agrandit au fur et à mesure et la fenêtre suit le dernier message. Si tu remontes "
    "dans la conversation, elle ne doit pas te ramener en bas toute seule.\n\n"
    "Les accents et les symboles passent aussi : é, è, ç, œ, €, «\xa0guillemets\xa0».",
)


class ChatWindow(QWidget):
    def __init__(self, theme: Arrera_Theme):
        super().__init__()
        self._theme = theme
        self._reply_index = 0
        self._pending_words: list[str] = []
        self._reply_bubble: AChatBubble | None = None

        self.setWindowTitle("Arrera Qt — démo de chat")
        self.resize(720, 760)

        self._reply_timer = QTimer(self)
        self._reply_timer.timeout.connect(self._write_next_word)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 20)
        layout.setSpacing(14)
        layout.addLayout(self._create_header())
        self._view = AChatView()
        layout.addWidget(self._view, 1)
        self._input = AChatInput()
        self._input.setPlaceholderText("Votre message")
        self._input.sendRequested.connect(self.send)
        self._input.stopRequested.connect(self._end_reply)
        layout.addWidget(self._input)

        self.add_message("Écris un message, puis appuie sur Entrée.", Sender.Assistant)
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

    # --- Thème ---

    def _change_theme(self, action: QAction) -> None:
        self._theme.setTheme(action.text())
        self._show_theme_name()

    def _show_theme_name(self) -> None:
        self._theme_button.setText(f"Thème : {self._theme.currentTheme()}")

    # --- Messages ---

    def add_message(self, text: str, sender: Sender) -> AChatBubble:
        return self._view.addMessage(text, sender, "Vous" if sender == Sender.User else "Arrera")

    def send(self, text: str) -> None:
        self.add_message(text, Sender.User)
        self._input.setBusy(True)
        self._pending_words = REPLIES[self._reply_index % len(REPLIES)].split(" ")
        self._reply_index += 1
        self._reply_bubble = self.add_message("", Sender.Assistant)
        self._reply_timer.start(THINKING_DELAY_MS)

    def _write_next_word(self) -> None:
        self._reply_timer.setInterval(WORD_INTERVAL_MS)
        separator = " " if self._reply_bubble.text() else ""
        self._reply_bubble.appendText(separator + self._pending_words.pop(0))
        if not self._pending_words:
            self._end_reply()

    def _end_reply(self) -> None:
        self._reply_timer.stop()
        if self._reply_bubble is not None and not self._reply_bubble.text():
            self._reply_bubble.setText("Réponse arrêtée.")
        self._reply_bubble = None
        self._input.setBusy(False)

    def _fill(self) -> None:
        for index in range(50):
            sender = Sender.User if index % 2 == 0 else Sender.Assistant
            self.add_message(REPLIES[index % len(REPLIES)], sender)
        self._view.scrollToEnd()

    def clear(self) -> None:
        self._end_reply()
        self._view.clear()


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
