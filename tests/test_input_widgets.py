"""Comportement d'ASwitch, ACheckBox, ARadioButton, AComboBox, ASearchBar et ASpinBox."""

import pytest
from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPalette, QPixmap
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit, QVBoxLayout, QWidget

from arrera_qt import (
    ACheckBox,
    AComboBox,
    ARadioButton,
    Arrera_Theme,
    ASearchBar,
    ASpinBox,
    ASwitch,
)

pytestmark = pytest.mark.usefixtures("qapp")

Left = Qt.MouseButton.LeftButton
Key = Qt.Key
Check = Qt.CheckState
Reason = Qt.FocusReason
TOGGLES = [ASwitch, ACheckBox, ARadioButton]


def record(signal):
    received = []
    signal.connect(lambda *args: received.append(args[0] if args else None))
    return received


def show(widget, size=None):
    widget.resize(size or widget.sizeHint())
    widget.move(300, 300)  # loin du curseur, qui survolerait le widget
    widget.show()
    widget.activateWindow()
    QApplication.processEvents()
    return widget


def wait_until(condition):
    for _ in range(200):
        if condition():
            return
        QTest.qWait(10)
    pytest.fail("condition jamais atteinte")


def red_icon():
    pixmap = QPixmap(8, 8)
    pixmap.fill(QColor("red"))
    return QIcon(pixmap)


# --- ASwitch, ACheckBox, ARadioButton ---


@pytest.mark.parametrize("cls", TOGGLES)
def test_toggle_constructors(cls):
    parent = QWidget()
    assert cls().text() == ""
    for widget in (cls("Texte", parent), cls("Texte", parent=parent)):
        assert (widget.text(), widget.parent()) == ("Texte", parent)
    with pytest.raises(TypeError):
        cls(3)


@pytest.mark.parametrize("cls", TOGGLES)
def test_toggle_mouse_and_animation(cls):
    widget = show(cls("Option"), QSize(300, 40))
    toggled = record(widget.toggled)
    # Tout le rectangle réagit, même loin du texte.
    QTest.mouseClick(widget, Left, pos=QPoint(290, 5))
    assert widget.isChecked()
    assert toggled == [True]
    assert widget._progress < 1.0
    wait_until(lambda: widget._progress == 1.0)


@pytest.mark.parametrize("cls", TOGGLES)
def test_toggle_keyboard_and_disabled(cls):
    widget = show(cls("Option"))
    widget.setFocus()
    QTest.keyClick(widget, Key.Key_Space)
    assert widget.isChecked()
    widget = show(cls("Option"))
    assert widget.cursor().shape() == Qt.CursorShape.PointingHandCursor
    widget.setEnabled(False)
    QTest.mouseClick(widget, Left)
    assert not widget.isChecked()
    assert widget.cursor().shape() == Qt.CursorShape.ArrowCursor


@pytest.mark.parametrize("cls", [*TOGGLES, AComboBox])
def test_focus_ring_only_from_keyboard(cls):
    window = QWidget()
    window.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    widget = cls(window)
    window.setFocus()
    show(window, QSize(200, 80))
    for reason, ring in ((Reason.MouseFocusReason, False), (Reason.BacktabFocusReason, True)):
        widget.setFocus(reason)
        assert widget._showFocusRing is ring
        window.setFocus()
        assert not widget._showFocusRing


def test_toggle_size_hints():
    assert ASwitch().sizeHint() == QSize(54, 32)
    assert ACheckBox().sizeHint() == ARadioButton().sizeHint() == QSize(30, 30)
    for cls in TOGGLES:
        widget = cls("Texte")
        text_width = widget.fontMetrics().horizontalAdvance("Texte")
        assert widget.sizeHint().width() == cls().sizeHint().width() + 10 + text_width
        assert widget.minimumSizeHint() == widget.sizeHint()


def test_switch_active_color():
    switch = ASwitch()
    highlight = switch.palette().color(QPalette.ColorRole.Highlight)
    assert switch.activeColor() == switch.property("activeColor") == highlight
    assert switch.setProperty("activeColor", QColor("red"))
    assert switch.activeColor() == QColor("red")
    switch.setActiveColor(QColor())
    assert switch.activeColor() == highlight
    switch.setActiveColor(QColor("red"))
    switch.resetActiveColor()
    assert switch.activeColor() == highlight


def test_check_box_three_states():
    box = show(ACheckBox("Option"))
    box.setTristate(True)
    states = record(box.checkStateChanged)
    for _ in range(3):
        QTest.mouseClick(box, Left)
    assert states == [Check.PartiallyChecked, Check.Checked, Check.Unchecked]
    box.setCheckState(Check.PartiallyChecked)
    wait_until(lambda: box._progress == 1.0)
    box.setCheckState(Check.Unchecked)
    wait_until(lambda: box._progress == 0.0)


def test_radio_buttons_are_exclusive():
    window = QWidget()
    layout = QVBoxLayout(window)
    first, second = ARadioButton("a"), ARadioButton("b")
    layout.addWidget(first)
    layout.addWidget(second)
    show(window)
    QTest.mouseClick(first, Left)
    QTest.mouseClick(second, Left)
    assert (first.isChecked(), second.isChecked()) == (False, True)
    wait_until(lambda: (first._progress, second._progress) == (0.0, 1.0))


# --- AComboBox ---


@pytest.fixture
def combo():
    combo = AComboBox()
    combo.addItems(["un", "deux", "trois"])
    return show(combo)


def test_combo_popup(combo):
    chosen = record(combo.currentIndexChanged)
    QTest.mouseClick(combo, Left)
    assert combo._popupOpen
    assert combo.view().isVisible()
    QTest.keyClick(combo.view(), Key.Key_Down)
    QTest.keyClick(combo.view(), Key.Key_Return)
    wait_until(lambda: not combo.view().isVisible())
    assert not combo._popupOpen
    assert chosen == [1]
    assert combo.currentText() == "deux"


def test_combo_keyboard(combo):
    combo.setFocus()
    QTest.keyClick(combo, Key.Key_Down)
    assert combo.currentIndex() == 1
    combo.setEnabled(False)
    assert combo.cursor().shape() == Qt.CursorShape.ArrowCursor


def test_combo_popup_follows_theme(combo):
    theme = Arrera_Theme()
    theme.setTheme("default")
    theme.setThemeMode(Arrera_Theme.ThemeMode.Dark)
    assert "background-color: #ff6d5efc;" in combo.view().styleSheet()
    assert combo._currentCol == QColor("#12161F")
    combo.showPopup()
    image = combo.view().window().grab().toImage()
    assert image.pixelColor(image.width() // 2, 3) == QColor("#1E1E1E")


def test_combo_popup_has_no_square_corners(combo):
    combo.showPopup()
    image = combo.view().window().grab().toImage()
    right, bottom = image.width() - 1, image.height() - 1
    for x, y in ((0, 0), (right, 0), (0, bottom), (right, bottom)):
        assert image.pixelColor(x, y).alpha() == 0


def test_combo_popup_separator_is_not_selectable(combo):
    combo.insertSeparator(1)
    combo.showPopup()
    view = combo.view()
    heights = [view.visualRect(combo.model().index(row, 0)).height() for row in range(4)]
    assert heights[1] == 9 and min(heights[0], heights[2]) >= 28
    QTest.keyClick(view, Key.Key_Down)
    QTest.keyClick(view, Key.Key_Return)
    assert combo.currentText() == "deux"


def test_combo_radius_and_sizes():
    combo = AComboBox()
    assert combo.cornerRadius() == combo.property("cornerRadius") == 12
    assert combo.setProperty("cornerRadius", -5)
    assert combo.cornerRadius() == 0
    assert combo.minimumSizeHint() == QSize(100, 40)
    assert combo.sizeHint().width() >= 120
    assert combo.sizeHint().height() >= 40


# --- ASearchBar ---


@pytest.fixture
def search():
    return show(ASearchBar())


def test_search_bar_is_not_a_line_edit(search):
    assert not isinstance(search, QLineEdit)
    assert isinstance(search.lineEdit(), QLineEdit)
    assert search.focusProxy() is search.lineEdit()


def test_search_bar_typing_and_return(search):
    signals = {
        name: record(getattr(search, name))
        for name in ("textChanged", "textEdited", "returnPressed", "searchRequested", "cleared")
    }
    search.setFocus()
    QTest.keyClicks(search.lineEdit(), "ab")
    QTest.keyClick(search.lineEdit(), Key.Key_Return)
    assert signals == {
        "textChanged": ["a", "ab"],
        "textEdited": ["a", "ab"],
        "returnPressed": [None],
        "searchRequested": ["ab"],
        "cleared": [],
    }


def test_search_bar_clear(search):
    cleared = record(search.cleared)
    search.clear()
    assert cleared == []
    assert not search._clearBtn.isVisible()
    search.setText("abc")
    assert search._clearBtn.isVisible()
    QTest.mouseClick(search._clearBtn, Left)
    assert search.text() == ""
    assert cleared == [None]
    assert search.lineEdit().hasFocus()
    assert not search._clearBtn.isVisible()


def test_search_bar_clear_button_options(search):
    search.setText("abc")
    search.setClearButtonEnabled(False)
    assert not search._clearBtn.isVisible()
    search.setClearButtonEnabled(True)
    assert search._clearBtn.isVisible()
    search.setEnabled(False)
    assert not search._clearBtn.isVisible()


def test_search_bar_click_focuses_and_changes_color(search):
    QTest.mouseClick(search, Left, pos=QPoint(4, 24))
    assert search.lineEdit().hasFocus()
    wait_until(lambda: search._currentCol.rgba() == search._focusCol.rgba())
    search.selectAll()
    search.lineEdit().clearFocus()
    wait_until(lambda: search._currentCol.rgba() == search._baseCol.rgba())


def test_search_bar_icon_and_placeholder(search):
    assert search.searchIcon().isNull()
    search.setSearchIcon(red_icon())
    assert not search.searchIcon().isNull()
    assert search._layout.contentsMargins().left() == 16
    search.setSearchIconVisible(False)
    assert not search._searchIconWidget.isVisible()
    assert search._layout.contentsMargins().left() == 20
    assert search.setProperty("placeholderText", "Chercher")
    assert search.placeholderText() == search.lineEdit().placeholderText() == "Chercher"


def test_search_bar_background():
    search = ASearchBar()
    automatic = search.backgroundColor()
    search.setBackgroundColor(QColor("red"))
    assert search.backgroundColor() == search.property("backgroundColor") == QColor("red")
    search.resetBackgroundColor()
    assert search.backgroundColor() == automatic


def test_search_bar_sizes_and_font():
    search = ASearchBar()
    assert search.minimumSizeHint() == QSize(140, 48)
    assert search.sizeHint().width() == 260
    font = search.font()
    font.setPointSizeF(20.0)
    search.setFont(font)
    assert search.lineEdit().font().pointSizeF() == 21.0


# --- ASpinBox ---


@pytest.fixture
def spin():
    spin = ASpinBox()
    spin.setRange(0, 3)
    return show(spin)


def test_spin_box_buttons(spin):
    changed = record(spin.valueChanged)
    assert not spin._minusBtn.isEnabled()
    for _ in range(3):
        QTest.mouseClick(spin._plusBtn, Left)
    assert changed == [1, 2, 3]
    assert not spin._plusBtn.isEnabled()
    QTest.mouseClick(spin._minusBtn, Left)
    assert spin.value() == 2
    assert spin._plusBtn.isEnabled()


def test_spin_box_auto_repeat(spin):
    button = spin._plusBtn
    assert button.autoRepeat()
    assert (button.autoRepeatDelay(), button.autoRepeatInterval()) == (350, 65)
    spin.setMaximum(1000)
    QTest.mousePress(button, Left)
    wait_until(lambda: spin.value() >= 2)
    QTest.mouseRelease(button, Left)


def test_spin_box_wrapping_and_read_only(spin):
    spin.setWrapping(True)
    spin.setValue(3)
    QTest.mouseClick(spin._plusBtn, Left)
    assert spin.value() == 0
    spin.setReadOnly(True)
    assert not spin._plusBtn.isEnabled()
    spin.setReadOnly(False)
    assert spin._plusBtn.isEnabled()
    spin.setEnabled(False)
    assert not spin._minusBtn.isEnabled()


def test_spin_box_keyboard_and_layout(spin):
    spin.setFocus()
    QTest.keyClick(spin, Key.Key_Up)
    assert spin.value() == 1
    spin.resize(200, 50)
    assert spin._plusBtn.geometry().getRect() == (165, 11, 28, 28)
    assert spin._minusBtn.geometry().getRect() == (133, 11, 28, 28)
    assert spin.lineEdit().textMargins().left() == 10
    # Le texte ne passe jamais sous les boutons.
    edit = spin.lineEdit()
    assert edit.geometry().right() - edit.textMargins().right() < spin._minusBtn.x()


def test_spin_box_radius_and_sizes():
    spin = ASpinBox()
    spin.setCornerRadius(-3)
    assert spin.cornerRadius() == 0
    assert spin.minimumSizeHint() == QSize(120, 42)
    assert spin.sizeHint().width() >= 140


# --- Thème ---


def test_search_bar_inner_field_follows_theme():
    theme = Arrera_Theme()
    theme.setTheme("default")
    theme.setThemeMode(Arrera_Theme.ThemeMode.Light)
    window = QWidget()
    search = ASearchBar(window)
    show(window, QSize(300, 80))
    search.lineEdit().clearFocus()
    theme.setThemeMode(Arrera_Theme.ThemeMode.Dark)
    text = search.lineEdit().palette().color(QPalette.ColorRole.Text)
    assert text == QColor("#E8EDF2")
    assert search._currentCol == QColor("#12161F")
