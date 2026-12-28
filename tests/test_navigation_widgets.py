"""Comportement d'ANavButton, AApplicationBar, ASettingRow et ASegmentedButton."""

import pytest
import shiboken6
from PySide6.QtCore import QEvent, QPoint, QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPixmap
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from arrera_qt import (
    AApplicationBar,
    ANavButton,
    APushButton,
    Arrera_Theme,
    ASegmentedButton,
    ASettingRow,
    ASwitch,
)

pytestmark = pytest.mark.usefixtures("qapp")

Left = Qt.MouseButton.LeftButton
Right = Qt.MouseButton.RightButton
Key = Qt.Key
Reason = Qt.FocusReason
Cursor = Qt.CursorShape
Layout = ANavButton.LayoutStyle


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


def red_pixmap():
    pixmap = QPixmap(8, 8)
    pixmap.fill(QColor("red"))
    return pixmap


# --- ANavButton ---


def test_nav_constructors():
    parent = QWidget()
    for button in (
        ANavButton("Accueil", parent),
        ANavButton(QIcon(red_pixmap()), "Accueil", parent),
        ANavButton(red_pixmap(), "Accueil", parent=parent),
    ):
        assert (button.text(), button.parent()) == ("Accueil", parent)
        assert button.isCheckable()
        assert button.autoExclusive()
        assert button.iconSize() == QSize(20, 20)
    assert not ANavButton(red_pixmap(), "").icon().isNull()
    with pytest.raises(TypeError):
        ANavButton("a", "b")


def test_nav_buttons_are_exclusive():
    window = QWidget()
    layout = QVBoxLayout(window)
    first, second = ANavButton("a"), ANavButton("b")
    layout.addWidget(first)
    layout.addWidget(second)
    show(window)
    QTest.mouseClick(first, Left)
    second.setFocus()
    QTest.keyClick(second, Key.Key_Space)
    assert (first.isChecked(), second.isChecked()) == (False, True)
    wait_until(lambda: (first._checkedProgress, second._checkedProgress) == (0.0, 1.0))
    # Un clic sur le bouton actif ne le désactive pas.
    QTest.mouseClick(second, Left)
    assert second.isChecked()


def test_nav_size_hints():
    button = ANavButton("Bibliothèque")
    metrics = button.fontMetrics()
    width = metrics.horizontalAdvance("Bibliothèque")
    assert button.sizeHint() == QSize(width + 28, max(42, metrics.height() + 18))
    button.setIcon(red_pixmap())
    assert button.sizeHint().width() == width + 20 + 12 + 28
    button.setLayoutStyle(Layout.Vertical)
    assert button.sizeHint() == QSize(max(64, width + 16), max(56, 48 + metrics.height()))
    assert button.minimumSizeHint() == button.sizeHint()
    assert ANavButton().sizeHint().width() == 64


def test_nav_disabled():
    button = show(ANavButton("a"))
    assert button.cursor().shape() == Cursor.PointingHandCursor
    button.setEnabled(False)
    QTest.mouseClick(button, Left)
    assert not button.isChecked()
    assert button.cursor().shape() == Cursor.ArrowCursor


@pytest.mark.parametrize("cls", [ANavButton, ASegmentedButton])
def test_focus_ring_only_from_keyboard(cls):
    window = QWidget()
    window.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    widget = cls(window)
    window.setFocus()
    show(window, QSize(200, 80))
    for reason, ring in ((Reason.MouseFocusReason, False), (Reason.TabFocusReason, True)):
        widget.setFocus(reason)
        assert widget._showFocusRing is ring
        window.setFocus()
        assert not widget._showFocusRing


# --- AApplicationBar ---


def test_application_bar_layout():
    bar = AApplicationBar()
    layout = bar.layout()
    assert isinstance(layout, QVBoxLayout)
    margins = layout.contentsMargins()
    assert (margins.left(), margins.top(), margins.right(), margins.bottom()) == (12, 24, 12, 24)
    assert layout.spacing() == 16
    assert bar.minimumWidth() == 80
    button = ANavButton("a")
    layout.addWidget(button)
    assert button.parent() is bar


def test_application_bar_follows_theme():
    theme = Arrera_Theme()
    theme.setTheme("default")
    theme.setThemeMode(Arrera_Theme.ThemeMode.Light)
    bar = show(AApplicationBar(), QSize(80, 100))
    theme.setThemeMode(Arrera_Theme.ThemeMode.Dark)
    assert bar._baseCol == QColor("#12161F")


# --- ASettingRow ---


@pytest.fixture
def row():
    row = ASettingRow("Titre", "Sous-titre")
    row.setActivatable(True)
    return show(row, QSize(300, 60))


def test_row_constructors():
    parent = QWidget()
    for args, expected in ((("a",), ("a", "")), (("a", "b"), ("a", "b"))):
        row = ASettingRow(*args, parent)
        assert (row.title(), row.subtitle(), row.parent()) == (*expected, parent)
    with pytest.raises(TypeError):
        ASettingRow("a", 3)


def test_row_text_and_icon(row):
    assert row._titleLabel.font().weight() == QFont.Weight.Medium
    assert row._subtitleLabel.isVisible()
    row.setSubtitle("")
    assert not row._subtitleLabel.isVisible()
    assert not row._iconLabel.isVisible()
    row.setIcon(red_pixmap())
    assert row._iconLabel.isVisible()
    assert not row.icon().isNull()
    row.setIcon(QIcon())
    assert not row._iconLabel.isVisible()
    assert row._iconLabel.pixmap().isNull()


def test_row_click_toggles_its_switch(row):
    switch = ASwitch()
    row.setWidget(switch)
    order = []
    switch.toggled.connect(lambda checked: order.append(checked))
    row.activated.connect(lambda: order.append("activated"))
    QTest.mouseClick(row, Left, pos=QPoint(40, 30))
    assert order == [True, "activated"]
    # Un clic direct sur l'interrupteur ne passe pas par la ligne.
    QTest.mouseClick(switch, Left)
    assert order == [True, "activated", False]
    switch.setEnabled(False)
    QTest.mouseClick(row, Left, pos=QPoint(40, 30))
    assert order == [True, "activated", False, "activated"]


def test_row_click_ignored(row):
    activated = record(row.activated)
    push = APushButton("Ouvrir")
    clicked = record(push.clicked)
    row.setWidget(push)
    QTest.mouseClick(row, Right, pos=QPoint(40, 30))
    QTest.mousePress(row, Left, pos=QPoint(40, 30))
    QTest.mouseRelease(row, Left, pos=QPoint(40, 90))  # relâché hors de la ligne
    row.setActivatable(False)
    QTest.mouseClick(row, Left, pos=QPoint(40, 30))
    row.setActivatable(True)
    row.setEnabled(False)
    # Par la fenêtre, comme un vrai clic : QTest avertit si un widget désactivé le refuse.
    QTest.mouseClick(row.windowHandle(), Left, pos=QPoint(40, 30))
    assert activated == []
    row.setEnabled(True)
    QTest.mouseClick(row, Left, pos=QPoint(40, 30))
    assert activated == [None]
    assert clicked == []


def test_row_cursor(row):
    assert row.cursor().shape() == Cursor.PointingHandCursor
    row.setEnabled(False)
    assert row.cursor().shape() == Cursor.ArrowCursor
    row.setEnabled(True)
    row.setActivatable(False)
    assert row.cursor().shape() == Cursor.ArrowCursor


def test_row_replaces_widget(row):
    first, second = ASwitch(), ASwitch()
    assert row.widget() is None
    row.setWidget(first)
    row.setWidget(first)
    assert row.widget() is first
    assert first.parent() is row
    row.setWidget(second)
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert not shiboken6.isValid(first)
    assert row.widget() is second
    assert shiboken6.isValid(second)
    row.setWidget(None)
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert not shiboken6.isValid(second)
    assert row.widget() is None


def test_row_size_hints():
    assert ASettingRow().sizeHint() == QSize(240, 56)
    assert ASettingRow().minimumSizeHint() == QSize(180, 56)


# --- ASegmentedButton ---


@pytest.fixture
def segmented():
    widget = ASegmentedButton()
    for text, data in (("Jour", "d"), ("Semaine", "w"), ("Mois", "m")):
        widget.addSegment(text, data)
    return show(widget, QSize(306, 40))  # segments de 100 px


def click(widget, index, release_index=None):
    release_index = index if release_index is None else release_index
    QTest.mousePress(widget, Left, pos=QPoint(53 + 100 * index, 20))
    QTest.mouseRelease(widget, Left, pos=QPoint(53 + 100 * release_index, 20))


def test_segments_overloads():
    widget = ASegmentedButton()
    assert (widget.count(), widget.currentIndex(), widget.currentData()) == (0, -1, None)
    data = object()
    assert widget.addSegment("a") == 0
    assert widget.addSegment("b", "texte") == 1
    assert widget.addSegment(QIcon(red_pixmap()), "c") == 2
    assert widget.addSegment(red_pixmap(), "d", data) == 3
    assert widget.addSegment("e", data=5) == 4
    assert [widget.segmentText(i) for i in range(-1, 6)] == ["", "a", "b", "c", "d", "e", ""]
    assert [widget.segmentData(i) for i in range(-1, 6)] == [
        None,
        None,
        "texte",
        None,
        data,
        5,
        None,
    ]
    assert widget.currentIndex() == 0
    for args in ((), (3,), (QIcon(),), ("a", "b", "c")):
        with pytest.raises(TypeError):
            widget.addSegment(*args)
    assert widget.count() == 5


def test_segments_clicks(segmented):
    changed = record(segmented.currentIndexChanged)
    clicked = record(segmented.segmentClicked)
    click(segmented, 2)
    click(segmented, 2)
    assert (changed, clicked) == ([2], [2, 2])
    click(segmented, 0, release_index=1)
    assert (changed, clicked) == ([2], [2, 2])
    assert segmented.currentData() == "m"


def test_segments_keyboard(segmented):
    changed = record(segmented.currentIndexChanged)
    segmented.setFocus()
    for key in (Key.Key_Left, Key.Key_Right, Key.Key_Right, Key.Key_Right, Key.Key_Left):
        QTest.keyClick(segmented, key)
    assert changed == [1, 2, 1]


def test_segments_program_selection(segmented):
    changed = record(segmented.currentIndexChanged)
    segmented.setCurrentData("w")
    segmented.setCurrentData("absent")
    segmented.setCurrentIndex(42)
    segmented.setCurrentIndex(-1)
    assert segmented.setProperty("currentIndex", 2)
    assert segmented.property("currentIndex") == segmented.currentIndex() == 2
    assert changed == [1, 2]


def test_segments_indicator_slides(segmented):
    assert (segmented._indicatorX, segmented._indicatorW) == (3.0, 100.0)
    segmented.setCurrentIndex(2)
    assert segmented._indicatorX < 203.0
    wait_until(lambda: segmented._indicatorX == 203.0)
    segmented.resize(606, 40)
    assert (segmented._indicatorX, segmented._indicatorW) == (403.0, 200.0)


def test_segments_hover_and_disabled(segmented):
    QTest.mouseMove(segmented, QPoint(153, 20))
    assert segmented._hoveredIndex == 1
    segmented.setEnabled(False)
    click(segmented.windowHandle(), 1)
    assert segmented.currentIndex() == 0
    assert segmented.cursor().shape() == Cursor.ArrowCursor


def test_segments_clear(segmented):
    changed = record(segmented.currentIndexChanged)
    segmented.clear()
    QApplication.processEvents()
    assert (segmented.count(), segmented.currentIndex(), changed) == (0, -1, [])
    assert segmented.sizeHint() == QSize(160, 40)
    segmented.addSegment("seul")
    assert segmented.currentIndex() == 0


def test_segments_size_hints(segmented):
    assert segmented.minimumSizeHint() == QSize(144, 40)
    metrics = segmented.fontMetrics()
    widest = max(56, 24 + metrics.horizontalAdvance("Semaine"))
    assert segmented.sizeHint() == QSize(3 * widest + 6, max(40, metrics.height() + 18))
