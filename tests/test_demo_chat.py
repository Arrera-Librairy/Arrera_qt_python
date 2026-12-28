"""La démo de chat fonctionne de bout en bout."""

import demo_chat
import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from arrera_qt import Arrera_Theme


@pytest.fixture
def window(qapp, monkeypatch):
    monkeypatch.setattr(demo_chat, "THINKING_DELAY_MS", 1)
    monkeypatch.setattr(demo_chat, "WORD_INTERVAL_MS", 1)
    window = demo_chat.ChatWindow(Arrera_Theme())
    window.show()
    window.activateWindow()
    QApplication.processEvents()
    return window


def wait_for_reply(window):
    for _ in range(500):
        if window._reply_bubble is None:
            break
        QTest.qWait(5)
    assert window._reply_bubble is None
    QApplication.processEvents()


def wait_for_layout(bar, previous_maximum):
    """La mise en page est différée, d'une durée variable selon la charge de la machine."""
    for _ in range(500):
        if bar.maximum() > previous_maximum:
            break
        QTest.qWait(5)
    assert bar.maximum() > previous_maximum


def test_send_and_reply(window):
    QTest.keyClicks(window._input, "Salut")
    QTest.keyClick(window._input, Qt.Key.Key_Return)
    assert window._input.text() == ""
    assert not window._send_button.isEnabled()
    reply = window._reply_bubble
    wait_for_reply(window)
    assert reply.text() == demo_chat.REPLIES[0]
    assert window.message_count() == 3
    assert window._send_button.isEnabled()


def test_empty_message_shows_error(window):
    window.send()
    assert window._input.hasError()
    assert window.message_count() == 1
    QTest.keyClicks(window._input, "a")
    assert not window._input.hasError()


def test_scroll_follows_unless_user_scrolled_up(window):
    bar = window._scroll.verticalScrollBar()
    QTest.mouseClick(window._fill_button, Qt.MouseButton.LeftButton)
    wait_for_layout(bar, 0)
    assert bar.value() == bar.maximum() > 0
    bar.setValue(100)
    previous_maximum = bar.maximum()
    window.add_message("nouveau", from_user=False)
    wait_for_layout(bar, previous_maximum)
    assert bar.value() == 100


def test_clear_during_reply(window):
    window._input.setText("Salut")
    window.send()
    window.clear()
    QTest.qWait(20)
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert window.message_count() == 0
    assert window._send_button.isEnabled()


def test_theme_controls(window):
    window._modes.button(Arrera_Theme.ThemeMode.Dark).click()
    assert window._theme.themeMode() is Arrera_Theme.ThemeMode.Dark
    for action in window._theme_menu.actions():
        action.trigger()
        assert window._theme.currentTheme() == action.text()
        assert action.text() in window._theme_button.text()
        assert not window.grab().isNull()
