"""Comportement d'AChatBubble, AChatView et AChatInput."""

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QSize, Qt
from PySide6.QtGui import QColor, QCursor, QPalette, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractButton, QApplication, QTextEdit, QWidget

from arrera_qt import AChatBubble, AChatInput, AChatView, AFrame, Arrera_Theme

pytestmark = pytest.mark.usefixtures("qapp")

Sender = AChatBubble.Sender
Key = Qt.Key
Left = Qt.MouseButton.LeftButton
LONG = "Un texte assez long pour passer plusieurs fois à la ligne dans une bulle. " * 6


def record(signal):
    received = []
    signal.connect(lambda *args: received.append(args[0] if args else None))
    return received


def show(widget, size):
    widget.resize(size)
    widget.move(300, 300)
    widget.show()
    widget.activateWindow()
    QApplication.processEvents()
    return widget


def wait_until(condition):
    for _ in range(400):
        QApplication.processEvents()
        if condition():
            return
        QTest.qWait(5)
    pytest.fail("condition jamais atteinte")


def card(bubble):
    return bubble.findChild(AFrame)


def editor(widget):
    return widget.findChild(QTextEdit)


def contrast(a, b):
    def luminance(color):
        channels = [
            c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
            for c in (color.redF(), color.greenF(), color.blueF())
        ]
        return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]

    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


# --- AChatBubble ---


def test_bubble_constructors_and_properties():
    parent = QWidget()
    assert AChatBubble().text() == ""
    assert AChatBubble().messageSender() is Sender.Assistant
    bubble = AChatBubble("Salut", Sender.User, parent)
    assert (bubble.text(), bubble.messageSender(), bubble.parent()) == (
        "Salut",
        Sender.User,
        parent,
    )
    assert bubble.setProperty("text", "Autre") and bubble.property("text") == "Autre"
    assert bubble.setProperty("author", "Moi") and bubble.author() == "Moi"
    assert bubble.setProperty("maximumTextWidth", 1) and bubble.maximumTextWidth() == 40
    assert bubble.sender() is None  # QObject.sender() reste intact
    with pytest.raises(TypeError):
        AChatBubble(3)


def test_bubble_side():
    user = show(AChatBubble("Salut", Sender.User), QSize(400, 60))
    assert card(user).geometry().right() == user.width() - 1
    assert card(user).x() > 200
    user.setMessageSender(Sender.Assistant)
    assert card(user).x() == 0


def test_bubble_append_text():
    bubble = show(AChatBubble(), QSize(400, 60))
    changes = record(bubble.textChanged)
    bubble.setMarkdownEnabled(False)
    waiting = card(bubble).width()
    assert waiting > 28  # place réservée aux « … »
    bubble.appendText("Bon")
    bubble.appendText("jour\n<b>é</b>")
    bubble.appendText("")
    assert bubble.text() == editor(bubble).toPlainText() == "Bonjour\n<b>é</b>"
    assert changes == ["Bon", "Bonjour\n<b>é</b>"]
    assert card(bubble).width() > waiting


def test_bubble_append_keeps_selection():
    bubble = show(AChatBubble("Bonjour à tous"), QSize(400, 60))
    cursor = editor(bubble).textCursor()
    cursor.setPosition(7, QTextCursor.MoveMode.KeepAnchor)
    editor(bubble).setTextCursor(cursor)
    bubble.appendText(" et bienvenue")
    assert editor(bubble).textCursor().selectedText() == "Bonjour"


@pytest.mark.parametrize(
    "text", ["Court", LONG, "x" * 400, "a\n\nb\n", "https://e.fr/" + "a/" * 90]
)
@pytest.mark.parametrize("width", [150, 330, 900])
def test_bubble_shows_all_its_text(text, width):
    """Rien n'est coupé, même sans espace, et la bulle tient dans la largeur donnée."""
    bubble = AChatBubble(text)
    bubble.setAuthor("Arrera")
    show(bubble, QSize(width, bubble.heightForWidth(width)))
    edit = editor(bubble)
    assert edit.document().size().height() <= edit.height()
    assert edit.document().idealWidth() <= edit.width()
    assert card(bubble).width() <= width
    assert card(bubble).height() == bubble.height()


def test_bubble_colors_follow_theme_and_stay_readable():
    theme = Arrera_Theme()
    window = QWidget()
    bubbles = [AChatBubble("Texte", sender, window) for sender in Sender]
    show(window, QSize(400, 200))
    for name in Arrera_Theme.availableThemes():
        for mode in (Arrera_Theme.ThemeMode.Light, Arrera_Theme.ThemeMode.Dark):
            theme.setTheme(name)
            theme.setThemeMode(mode)
            QApplication.processEvents()
            for bubble in bubbles:
                fresh = AChatBubble("Texte", bubble.messageSender(), window)
                background = card(bubble).backgroundColor()
                assert background == card(fresh).backgroundColor()
                text = editor(bubble).palette().color(QPalette.ColorRole.Text)
                assert text == QApplication.palette().color(QPalette.ColorRole.Text)
                waiting = editor(bubble).palette().color(QPalette.ColorRole.PlaceholderText)
                assert waiting.rgb() == text.rgb() and waiting.alpha() == 165
                assert contrast(text, background) >= 4.5, (name, mode, bubble.messageSender())
                fresh.deleteLater()


# --- AChatView ---


@pytest.fixture
def view():
    return show(AChatView(), QSize(420, 300))


def fill(view, count=20):
    for index in range(count):
        view.addMessage(LONG, Sender(index % 2))
    wait_until(lambda: view.verticalScrollBar().maximum() > 0)
    QTest.qWait(20)


def test_view_messages(view):
    first = view.addMessage("Un", Sender.User, "Moi")
    second = view.addMessage("Deux")
    assert view.messages() == [first, second] and view.messageCount() == 2
    assert first.author() == "Moi" and second.messageSender() is Sender.Assistant
    view.clear()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert view.messages() == [] and view.messageCount() == 0
    assert view.findChildren(AChatBubble) == []


def test_view_deleted_bubble_is_forgotten(view):
    first, second = view.addMessage("Un"), view.addMessage("Deux")
    first.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert view.messages() == [second]


def test_view_follows_growing_reply(view):
    fill(view)
    bar = view.verticalScrollBar()
    assert view.isFollowing() and bar.value() == bar.maximum()
    reply = view.addMessage("")
    for _ in range(10):
        reply.appendText(LONG)
        QApplication.processEvents()
    QTest.qWait(20)
    assert bar.value() == bar.maximum()
    bottom = reply.mapTo(view.viewport(), reply.rect().bottomLeft()).y()
    assert bottom == view.viewport().height() - 1


def test_view_does_not_interrupt_reading(view):
    fill(view)
    bar = view.verticalScrollBar()
    bar.setValue(100)
    assert not view.isFollowing()
    previous = bar.maximum()
    reply = view.addMessage("")
    reply.appendText(LONG * 3)
    wait_until(lambda: bar.maximum() > previous)
    assert bar.value() == 100
    view.addMessage("Ma question", Sender.User)  # mais son propre message ramène en bas
    wait_until(lambda: bar.value() == bar.maximum())
    assert view.isFollowing()


def test_view_narrower_never_scrolls_sideways(view):
    fill(view, 4)
    for width in (700, 200, 420):
        view.resize(width, 300)
        QTest.qWait(20)
        assert view.widget().width() <= view.viewport().width()
        for bubble in view.messages():
            assert bubble.height() == bubble.heightForWidth(bubble.width())


def test_wheel_over_text_scrolls_view(view):
    fill(view)
    bar = view.verticalScrollBar()
    start = bar.value()
    target = editor(view.messages()[-1]).viewport()
    point = QPointF(target.mapTo(view, target.rect().center()))
    QTest.wheelEvent(view.windowHandle(), point, QPoint(0, 120))
    QApplication.processEvents()
    assert bar.value() < start


# --- AChatInput ---


@pytest.fixture
def chat_input():
    window = QWidget()
    widget = AChatInput(window)
    widget.setGeometry(10, 10, 320, widget.sizeHint().height())
    widget.test_window = window  # la fenêtre doit vivre aussi longtemps que le test
    show(window, QSize(340, 300))
    widget.setFocus()
    QApplication.processEvents()
    return widget


def button(chat_input):
    return chat_input.findChild(QAbstractButton)


def test_input_enter_sends_and_shift_enter_adds_line(chat_input):
    sent = record(chat_input.sendRequested)
    edit = editor(chat_input)
    assert edit.hasFocus()
    QTest.keyClicks(edit, "Salut")
    QTest.keyClick(edit, Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
    QTest.keyClicks(edit, "toi")
    assert chat_input.text() == "Salut\ntoi" and sent == []
    QTest.keyClick(edit, Key.Key_Return)
    assert sent == ["Salut\ntoi"] and chat_input.text() == ""
    chat_input.setText("  pavé  ")
    QTest.keyClick(edit, Key.Key_Enter, Qt.KeyboardModifier.KeypadModifier)
    assert sent == ["Salut\ntoi", "pavé"]


def test_input_button_and_blank_text(chat_input):
    sent = record(chat_input.sendRequested)
    assert not button(chat_input).isEnabled()
    chat_input.setText(" \n ")
    assert not button(chat_input).isEnabled()
    QTest.keyClick(editor(chat_input), Key.Key_Return)
    assert sent == [] and chat_input.text() == " \n "
    chat_input.setText("Salut")
    QTest.mouseClick(button(chat_input), Left)
    assert sent == ["Salut"]
    assert editor(chat_input).hasFocus()


def test_input_handler_can_restore_text(chat_input):
    chat_input.sendRequested.connect(chat_input.setText)
    chat_input.setText("refusé")
    QTest.keyClick(editor(chat_input), Key.Key_Return)
    assert chat_input.text() == "refusé"


def test_input_busy(chat_input):
    sent, stopped = record(chat_input.sendRequested), record(chat_input.stopRequested)
    busy = record(chat_input.busyChanged)
    assert button(chat_input).accessibleName() == "Envoyer"
    chat_input.setBusy(True)
    chat_input.setBusy(True)
    assert button(chat_input).accessibleName() == "Arrêter"
    QTest.keyClicks(editor(chat_input), "suite")
    QTest.keyClick(editor(chat_input), Key.Key_Return)
    assert sent == [] and chat_input.text() == "suite"  # on peut préparer le message suivant
    QTest.mouseClick(button(chat_input), Left)
    assert stopped == [None] and sent == []
    chat_input.setBusy(False)
    assert busy == [True, False]
    QTest.keyClick(editor(chat_input), Key.Key_Return)
    assert sent == ["suite"]


def test_input_grows_then_scrolls():
    window = QWidget()
    widget = AChatInput(window)
    show(window, QSize(340, 300))
    heights = []
    for lines in (1, 3, 6, 7, 40):
        widget.setText("\n".join("ligne" for _ in range(lines)))
        widget.resize(320, widget.sizeHint().height())
        QApplication.processEvents()
        heights.append(widget.sizeHint().height())
    assert heights[0] < heights[1] < heights[2]
    assert heights[2] == heights[3] == heights[4]
    assert editor(widget).verticalScrollBar().maximum() > 0
    widget.setProperty("maximumVisibleLines", 3)
    assert widget.sizeHint().height() == heights[1]
    widget.clear()
    assert widget.sizeHint().height() == heights[0]
    assert editor(widget).verticalScrollBar().maximum() == 0


def test_input_grows_when_text_wraps(chat_input):
    before = chat_input.sizeHint().height()
    chat_input.setText(LONG)
    QApplication.processEvents()
    assert chat_input.sizeHint().height() > before


def test_input_plain_text_only_and_tab_moves_focus(chat_input):
    assert not editor(chat_input).acceptRichText()
    chat_input.setText("a")
    QTest.keyClick(editor(chat_input), Key.Key_Tab)
    assert chat_input.text() == "a" and button(chat_input).hasFocus()


@pytest.mark.parametrize("enabled", [True, False])
def test_input_looks_new_after_theme_change(enabled):
    QCursor.setPos(0, 0)

    def make():
        window = QWidget()
        window.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        widget = AChatInput(window)
        widget.setPlaceholderText("Votre message")
        widget.setEnabled(enabled)
        widget.setGeometry(5, 5, 300, widget.sizeHint().height())
        window.setFocus()
        return show(window, QSize(310, 60))

    theme = Arrera_Theme()
    names = Arrera_Theme.availableThemes()
    theme.setTheme(names[-1])
    existing = make()
    for mode in (Arrera_Theme.ThemeMode.Light, Arrera_Theme.ThemeMode.Dark):
        theme.setThemeMode(mode)
        for name in names:
            theme.setTheme(name)
            QApplication.processEvents()
            assert existing.grab().toImage() == make().grab().toImage(), (name, mode)


def test_input_focus_ring(chat_input):
    edge = chat_input.grab().toImage().pixelColor(160, 1)
    assert edge == chat_input.palette().color(QPalette.ColorRole.Highlight)
    editor(chat_input).clearFocus()
    QApplication.processEvents()
    assert chat_input.grab().toImage().pixelColor(160, 1) != QColor(edge)
