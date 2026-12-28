"""Affichage du Markdown dans AChatBubble."""

import random

import pytest
from PySide6.QtCore import QEvent, QPointF, QSize, Qt, QUrl
from PySide6.QtGui import (
    QColor,
    QDesktopServices,
    QMouseEvent,
    QPalette,
    QPixmap,
    QTextCursor,
    QTextDocument,
    QTextTable,
)
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QTextBrowser

from arrera_qt import AChatBubble, Arrera_Theme

pytestmark = pytest.mark.usefixtures("qapp")

Sender = AChatBubble.Sender

SAMPLE = """# Titre

Du **gras**, de l'*italique*, du `code` et un [lien](https://e.fr/page).

- un
  - deux
- [x] fait

> citation

```python
def f(x):

    return "une ligne de code assez longue pour devoir passer à la ligne dans la bulle"
```

| A | B |
|---|---|
| 1 | 2 |

---

Fin <b>html</b> ![photo](file:///etc/passwd)
"""


@pytest.fixture
def opened(monkeypatch):
    urls = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: urls.append(url.toString()))
    return urls


def make(text="", sender=Sender.Assistant, width=420):
    bubble = AChatBubble(text, sender)
    bubble.move(300, 300)
    bubble.resize(width, bubble.heightForWidth(width))
    bubble.show()
    QApplication.processEvents()
    return bubble


def edit(bubble):
    return bubble.findChild(QTextBrowser)


def shown(bubble):
    return edit(bubble).toPlainText()


def format_of(bubble, text):
    cursor = edit(bubble).document().find(text)
    assert not cursor.isNull(), text
    return cursor.charFormat()


def wait_until(condition):
    for _ in range(400):
        if condition():
            return
        QTest.qWait(5)
    pytest.fail("condition jamais atteinte")


def test_markdown_depends_on_sender_unless_chosen():
    bubble = make("**a**")
    assert bubble.isMarkdownEnabled() and shown(bubble) == "a" and bubble.text() == "**a**"
    bubble.setMessageSender(Sender.User)
    assert not bubble.isMarkdownEnabled() and shown(bubble) == "**a**"
    assert bubble.setProperty("markdownEnabled", True) and shown(bubble) == "a"
    bubble.setMessageSender(Sender.Assistant)
    bubble.setMarkdownEnabled(False)
    assert shown(bubble) == "**a**"
    assert not format_of(bubble, "a").font().bold()  # aucun reste de mise en forme


def test_markdown_elements():
    bubble = make(SAMPLE)
    normal = format_of(bubble, "Du ")
    assert format_of(bubble, "gras").font().bold()
    assert format_of(bubble, "italique").font().italic()
    assert format_of(bubble, "code").fontFixedPitch()
    assert format_of(bubble, "def f").fontFixedPitch()
    assert format_of(bubble, "lien").anchorHref() == "https://e.fr/page"
    assert format_of(bubble, "lien").foreground() == normal.foreground()
    assert "<b>html</b>" in shown(bubble)
    table = edit(bubble).document().find("1").currentTable()
    assert isinstance(table, QTextTable) and (table.rows(), table.columns()) == (2, 2)
    assert table.cellAt(0, 0).firstCursorPosition().block().text() == "A"


@pytest.mark.parametrize("width", [170, 420, 900])
def test_markdown_is_never_cut(width):
    bubble = make(SAMPLE.replace("| 1 |", "| " + "mot " * 20 + "|"), width=width)
    document = edit(bubble).document()
    assert document.size().height() <= edit(bubble).height()
    assert document.idealWidth() <= edit(bubble).width()


def test_images_are_links_and_nothing_is_loaded(tmp_path):
    path = tmp_path / "photo.png"
    pixmap = QPixmap(200, 200)
    pixmap.fill(QColor("red"))
    assert pixmap.save(str(path))
    url = QUrl.fromLocalFile(str(path))
    bubble = make(f"![photo]({url.toString()}) puis ![logo](https://e.fr/i.png)")
    assert shown(bubble) == "photo puis logo"
    assert format_of(bubble, "photo").anchorHref() == url.toString()
    assert bubble.height() < 60  # l'image de 200 px n'est pas affichée
    resource = edit(bubble).document().resource(QTextDocument.ResourceType.ImageResource, url)
    assert resource.size() == QSize(1, 1)  # le fichier n'a pas été lu


def click(bubble, text):
    cursor = edit(bubble).document().find(text)
    cursor.setPosition(cursor.selectionStart() + 1)
    point = edit(bubble).cursorRect(cursor).center()
    QTest.mouseClick(edit(bubble).viewport(), Qt.MouseButton.LeftButton, pos=point)


def test_links(opened):
    bubble = make("[site](https://e.fr) et [fichier](file:///etc/passwd) et [js](javascript:x)")
    clicked = []
    bubble.linkActivated.connect(clicked.append)
    for text in ("site", "fichier", "js"):
        click(bubble, text)
    assert clicked == ["https://e.fr", "file:///etc/passwd", "javascript:x"]
    assert opened == ["https://e.fr"]  # seuls les liens web et e-mail s'ouvrent
    bubble.setOpenExternalLinks(False)
    click(bubble, "site")
    assert len(clicked) == 4 and len(opened) == 1
    assert shown(bubble).startswith("site")  # le clic ne remplace pas le contenu


def test_link_hover_shows_real_address():
    bubble = make("[https://banque.fr](https://autre.fr/x)")
    viewport = edit(bubble).viewport()
    point = QPointF(20, 6)
    # Envoyé directement : une popup laissée ouverte par un autre test capterait la souris.
    event = QMouseEvent(
        QEvent.Type.MouseMove,
        point,
        viewport.mapToGlobal(point),
        Qt.MouseButton.NoButton,
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(viewport, event)
    assert viewport.toolTip() == "https://autre.fr/x"


def test_streaming_gives_same_result_as_whole_text():
    """La réponse coupée n'importe où : chaque état s'affiche sans erreur ni coupure."""
    bubble = make()
    for character in SAMPLE:
        bubble.appendText(character)
        document = edit(bubble).document()
        assert document.size().height() <= edit(bubble).height() + 0.5
    wait_until(lambda: not bubble._renderTimer.isActive())
    bubble.resize(420, bubble.heightForWidth(420))
    whole = make(SAMPLE)
    assert bubble.text() == SAMPLE
    assert shown(bubble) == shown(whole)
    assert bubble.size() == whole.size()
    assert bubble.grab().toImage() == whole.grab().toImage()


def test_slow_rendering_is_spaced_out_but_complete():
    bubble = make("début")
    bubble._renderMs = 20.0
    for index in range(50):
        bubble.appendText(f" {index}")
    assert shown(bubble) == "début" and bubble.text().endswith(" 49")
    wait_until(lambda: shown(bubble).endswith(" 49"))


def test_streaming_keeps_selection():
    bubble = make("Du **gras** ici")
    cursor = edit(bubble).textCursor()
    cursor.setPosition(3)
    cursor.setPosition(7, QTextCursor.MoveMode.KeepAnchor)
    edit(bubble).setTextCursor(cursor)
    bubble.appendText(" et *là*")
    wait_until(lambda: shown(bubble) == "Du gras ici et là")
    assert edit(bubble).textCursor().selectedText() == "gras"
    bubble.setText("x")  # texte plus court que la sélection
    assert shown(bubble) == "x"


def test_copy_is_plain_text():
    bubble = make("Du **gras**\n\n```\ncode\n```")
    edit(bubble).selectAll()
    data = edit(bubble).createMimeDataFromSelection()
    assert not data.hasHtml()
    assert data.text().split() == ["Du", "gras", "code"]


def test_markdown_follows_theme():
    theme = Arrera_Theme()
    names = Arrera_Theme.availableThemes()
    theme.setTheme(names[-1])
    existing = make(SAMPLE)
    for mode in (Arrera_Theme.ThemeMode.Light, Arrera_Theme.ThemeMode.Dark):
        theme.setThemeMode(mode)
        for name in names:
            theme.setTheme(name)
            QApplication.processEvents()
            assert existing.grab().toImage() == make(SAMPLE).grab().toImage(), (name, mode)
    highlight = existing.palette().color(QPalette.ColorRole.Highlight)
    assert format_of(existing, "lien").underlineColor() == highlight


def test_malformed_markdown_never_fails():
    pieces = [
        "```",
        "|",
        "|--|",
        "\n",
        "\n\n",
        "# ",
        "> ",
        "- ",
        "1. ",
        "**",
        "`",
        "[a](",
        "![",
        ")",
    ]
    pieces += ["mot", "    ", "---", "<b>", "\ufffc", "é", "- [ ] "]
    generator = random.Random(7)
    bubble = make()
    for _ in range(400):
        text = "".join(generator.choices(pieces, k=generator.randint(1, 25)))
        bubble.setText(text)
        assert bubble.text() == text
        document = edit(bubble).document()
        assert document.size().height() <= edit(bubble).height(), repr(text)
        assert document.idealWidth() <= edit(bubble).width() + 1, repr(text)
