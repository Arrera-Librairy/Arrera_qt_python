"""Un widget peut être supprimé par la fonction reliée à son propre signal.

C'est le cas d'un bouton qui remplace ou ferme la fenêtre où il se trouve. QCheckBox (toggled) et
QLineEdit (returnPressed) ne le permettent pas dans Qt : utiliser alors deleteLater().
"""

import pytest
import shiboken6
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QWidget

from arrera_qt import (
    AChatInput,
    ACheckBox,
    ANavButton,
    APushButton,
    ARadioButton,
    ASegmentedButton,
    ASettingRow,
    ASwitch,
    AToast,
)

pytestmark = pytest.mark.usefixtures("qapp")

LEFT = Qt.MouseButton.LeftButton


@pytest.fixture
def window():
    window = QWidget()
    window.resize(400, 200)
    yield window
    if shiboken6.isValid(window):
        shiboken6.delete(window)


def show(window, widget):
    widget.setGeometry(10, 10, 300, 60)
    window.show()
    return lambda *_args: shiboken6.delete(window)


@pytest.mark.parametrize("cls", [APushButton, ANavButton, ASwitch, ACheckBox, ARadioButton])
@pytest.mark.parametrize("signal", ["clicked", "toggled", "pressed", "released"])
@pytest.mark.parametrize("key", [None, Qt.Key.Key_Space])
def test_button(window, cls, signal, key):
    if cls is ACheckBox and signal == "toggled":
        pytest.skip("QCheckBox lui-même plante dans ce cas")
    button = cls("Texte", window)
    button.setCheckable(True)
    getattr(button, signal).connect(show(window, button))
    if key is None:
        QTest.mousePress(button, LEFT, pos=QPoint(12, 30))
        if shiboken6.isValid(button):
            QTest.mouseRelease(button, LEFT, pos=QPoint(12, 30))
    else:
        QTest.keyPress(button, key)
        if shiboken6.isValid(button):
            QTest.keyRelease(button, key)
    assert not shiboken6.isValid(button)


@pytest.mark.parametrize("signal", ["currentIndexChanged", "segmentClicked"])
@pytest.mark.parametrize("use_keyboard", [False, True])
def test_segmented_button(window, signal, use_keyboard):
    if use_keyboard and signal == "segmentClicked":
        pytest.skip("signal réservé à la souris")
    segment = ASegmentedButton(window)
    segment.addSegment("Un")
    segment.addSegment("Deux")
    getattr(segment, signal).connect(show(window, segment))
    if use_keyboard:
        QTest.keyClick(segment, Qt.Key.Key_Right)
    else:
        QTest.mouseClick(segment, LEFT, pos=QPoint(250, 30))
    assert not shiboken6.isValid(segment)


@pytest.mark.parametrize("with_switch", [False, True])
def test_setting_row(window, with_switch):
    row = ASettingRow("Titre", parent=window)
    row.setActivatable(True)
    delete = show(window, row)
    if with_switch:
        switch = ASwitch(row)
        row.setWidget(switch)
        switch.toggled.connect(delete)
    else:
        row.activated.connect(delete)
    QTest.mouseClick(row, LEFT, pos=QPoint(12, 30))
    assert not shiboken6.isValid(row)


@pytest.mark.parametrize("use_keyboard", [False, True])
def test_chat_input_send(window, use_keyboard):
    chat = AChatInput(window)
    chat.setText("Bonjour")
    chat.sendRequested.connect(show(window, chat))
    if use_keyboard:
        QTest.keyClick(chat._editor, Qt.Key.Key_Return)
    else:
        QTest.mouseClick(chat._button, LEFT)
    assert not shiboken6.isValid(chat)


def test_toast_action(window):
    window.show()
    toast = AToast.showToast(window, "Message")
    toast.setAction("Annuler")
    toast.actionTriggered.connect(lambda: shiboken6.delete(window))
    QTest.mouseClick(toast._actionBtn, LEFT)
    assert not shiboken6.isValid(toast)
