"""Comportement d'ASlider, AProgressBar, AToast, ATabBar et ATabWidget."""

import gc

import pytest
import shiboken6
from PySide6.QtCore import QAbstractAnimation, QEvent, QPoint, QPointF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QPalette, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QTabWidget, QWidget

from arrera_qt import AProgressBar, Arrera_Theme, ASlider, ATabBar, ATabWidget, AToast, atoast

pytestmark = pytest.mark.usefixtures("qapp")

Left = Qt.MouseButton.LeftButton
Right = Qt.MouseButton.RightButton
Key = Qt.Key
Horizontal = Qt.Orientation.Horizontal
Vertical = Qt.Orientation.Vertical
Running = QAbstractAnimation.State.Running
Type = AToast.Type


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


def delete_pending():
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


# --- ASlider ---


def test_slider_constructors():
    parent = QWidget()
    assert ASlider().orientation() == Horizontal
    slider = ASlider(Vertical, parent)
    assert (slider.orientation(), slider.parent()) == (Vertical, parent)
    assert (slider.sizeHint(), slider.minimumSizeHint()) == (QSize(32, 180), QSize(32, 80))
    slider = ASlider()
    assert (slider.sizeHint(), slider.minimumSizeHint()) == (QSize(180, 32), QSize(80, 32))


@pytest.mark.parametrize(
    ("orientation", "inverted", "start", "end"),
    [
        (Horizontal, False, QPoint(14, 16), QPoint(114, 16)),
        (Horizontal, True, QPoint(114, 16), QPoint(14, 16)),
        (Vertical, False, QPoint(16, 114), QPoint(16, 14)),
        (Vertical, True, QPoint(16, 14), QPoint(16, 114)),
    ],
)
def test_slider_mouse(orientation, inverted, start, end):
    slider = ASlider(orientation)
    slider.setRange(0, 100)
    slider.setInvertedAppearance(inverted)
    show(slider, QSize(128, 32) if orientation == Horizontal else QSize(32, 128))
    moved = record(slider.sliderMoved)
    middle = (start + end) / 2

    QTest.mousePress(slider, Left, pos=middle)
    assert slider.isSliderDown()
    QTest.mouseMove(slider, end)
    QTest.mouseMove(slider, start)
    QTest.mouseMove(slider, start * 3 - end * 2)  # très au-delà du bord
    QTest.mouseRelease(slider, Left, pos=start)
    # Double émission à chaque changement, comme en C++ (voir PORTING.md).
    assert moved == [50, 50, 100, 100, 0, 0, 0]
    assert (slider.value(), slider.isSliderDown()) == (0, False)


def test_slider_keyboard_and_disabled():
    slider = show(ASlider())
    slider.setFocus()
    QTest.keyClick(slider, Key.Key_Right)
    assert slider.value() == 1
    slider.setEnabled(False)
    QTest.mouseClick(slider.windowHandle(), Left, pos=QPoint(90, 16))
    assert slider.value() == 1
    assert slider.cursor().shape() == Qt.CursorShape.ArrowCursor


def test_slider_empty_range():
    slider = ASlider()
    slider.setRange(5, 5)
    show(slider)
    QTest.mouseClick(slider, Left, pos=QPoint(90, 16))
    assert slider.value() == 5


# --- AProgressBar ---


def test_progress_animates_when_visible():
    bar = AProgressBar()
    bar.setValue(40)
    assert bar._animatedRatio == 0.4
    show(bar)
    bar.setValue(80)
    assert bar._animatedRatio < 0.8
    wait_until(lambda: bar._animatedRatio == 0.8)


def test_progress_sizes():
    bar = AProgressBar()
    assert not bar.isTextVisible()
    assert (bar.sizeHint(), bar.minimumSizeHint()) == (QSize(200, 8), QSize(60, 8))
    bar.setTextVisible(True)
    assert bar.sizeHint() == QSize(200, max(22, bar.fontMetrics().height() + 8))
    assert bar.minimumSizeHint() == QSize(60, 22)


def test_progress_indeterminate_runs_only_when_useful():
    bar = AProgressBar()
    bar.setRange(0, 0)
    anim = bar._indeterminateAnim
    assert anim.state() != Running
    show(bar)
    assert anim.state() == Running
    bar.setEnabled(False)
    assert anim.state() != Running
    bar.setEnabled(True)
    assert anim.state() == Running
    bar.hide()
    assert anim.state() != Running
    bar.show()
    bar.setRange(0, 10)
    wait_until(lambda: anim.state() != Running)


# --- AToast ---


@pytest.fixture
def host():
    return show(QWidget(), QSize(500, 300))


def test_toast_constructors(host):
    toast = AToast("Bonjour", Type.Danger, host)
    assert (toast.message(), toast.toastType(), toast.parent()) == ("Bonjour", 3, host)
    assert toast.property("toastType") == 3
    assert toast.setProperty("toastType", 1)
    assert toast.toastType() is Type.Success
    assert AToast("Bonjour", host).toastType() is Type.Info
    assert not toast.isVisible()
    assert toast.duration() == 3500
    toast.setDuration(-5)
    assert toast.duration() == 0
    with pytest.raises(TypeError):
        AToast("a", "b")


def test_toast_geometry_follows_parent(host):
    toast = AToast.showToast(host, "Bonjour")
    assert toast.parent() is host

    def expected():
        x = (host.width() - toast.width()) // 2
        return QPoint(x, host.height() - toast.height() - 24)

    assert toast.width() >= 220
    assert toast.height() >= 44
    assert toast.pos() == expected()
    host.resize(700, 400)
    QApplication.processEvents()
    assert toast.pos() == expected()
    host.resize(700, 40)
    QApplication.processEvents()
    assert toast.y() == 16


def test_toast_uses_the_window_of_its_parent(host):
    child = QWidget(host)
    assert AToast.showToast(child, "Bonjour").parent() is host


def test_toast_hides_by_itself(host):
    toast = AToast.showToast(host, "Bonjour", Type.Info, 30)
    dismissed = record(toast.dismissed)
    wait_until(lambda: dismissed)
    delete_pending()
    assert dismissed == [None]
    assert not shiboken6.isValid(toast)


def test_toast_without_duration_stays(host):
    toast = AToast.showToast(host, "Bonjour", durationMs=0)
    wait_until(lambda: toast._opacityEffect.opacity() == 1.0)
    assert not toast._autoHideTimer.isActive()
    assert toast.isVisible()


def test_toast_action_then_dismiss(host):
    toast = AToast.showToast(host, "Supprimé", Type.Warning)
    order = []
    toast.actionTriggered.connect(lambda: order.append("action"))
    toast.dismissed.connect(lambda: order.append("fermé"))
    assert not toast._actionBtn.isVisible()
    toast.setAction("Annuler")
    assert toast._actionBtn.isVisible()
    QTest.mouseClick(toast._actionBtn, Left)
    toast.dismiss()  # déjà en cours : sans effet
    wait_until(lambda: len(order) == 2)
    assert order == ["action", "fermé"]


def test_toast_close_button_and_clear_action(host):
    toast = AToast("Bonjour", Type.Info, host)
    dismissed = record(toast.dismissed)
    toast.dismiss()  # pas encore affiché : sans effet
    toast.setAction("Annuler")
    toast.clearAction()
    toast.showAnimated()
    assert not toast._actionBtn.isVisible()
    QTest.mouseClick(toast._closeBtn, Left)
    wait_until(lambda: dismissed)
    delete_pending()
    # Créé sans showToast() : réutilisable.
    assert shiboken6.isValid(toast)
    toast.showAnimated()
    assert toast.isVisible()


def test_toast_shown_again_while_closing(host):
    toast = AToast("Bonjour", Type.Info, host)
    dismissed = record(toast.dismissed)
    toast.showAnimated()
    toast.dismiss()
    toast.showAnimated()
    wait_until(lambda: toast._opacityEffect.opacity() == 1.0)
    assert (toast.isVisible(), dismissed) == (True, [])


def test_parentless_toast_survives_without_reference():
    dismissed = record(AToast.showToast(None, "Bonjour", durationMs=30).dismissed)
    gc.collect()
    assert len(atoast._parentless_toasts) == 1
    wait_until(lambda: dismissed)
    delete_pending()
    assert atoast._parentless_toasts == {}


def test_toast_destroyed_with_its_window():
    host = show(QWidget(), QSize(400, 200))
    toast = AToast.showToast(host, "Bonjour", durationMs=20)
    shiboken6.delete(host)
    assert not shiboken6.isValid(toast)
    QTest.qWait(60)


def test_toast_follows_theme(host):
    theme = Arrera_Theme()
    theme.setTheme("default")
    theme.setThemeMode(Arrera_Theme.ThemeMode.Light)
    toast = AToast.showToast(host, "Bonjour")
    theme.setThemeMode(Arrera_Theme.ThemeMode.Dark)
    QApplication.processEvents()
    color = toast._messageLabel.palette().color(QPalette.ColorRole.WindowText)
    assert color == QColor("#E8EDF2")
    assert "color: #6d5efc;" in toast._actionBtn.styleSheet()


# --- ATabBar et ATabWidget ---


@pytest.fixture
def tabs():
    tabs = ATabWidget()
    for number in range(1, 9):
        tabs.addTab(QWidget(), f"Onglet {number}")
    return show(tabs, QSize(300, 150))


def wheel(widget, delta):
    center = QPointF(widget.rect().center())
    event = QWheelEvent(
        center,
        QPointF(widget.mapToGlobal(center)),
        QPoint(),
        QPoint(0, delta),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(widget, event)


def test_tab_bar_setup(tabs):
    bar = tabs.tabBar()
    assert isinstance(bar, ATabBar)
    assert ATabWidget.TabStyle is ATabBar.TabStyle
    assert [style.name for style in ATabBar.TabStyle] == ["Pill", "Underline"]
    assert bar.sizeHint().height() == 36
    assert bar.preferredTotalWidth() == sum(bar.tabRect(i).width() for i in range(8))
    tabs.setTabStyle(ATabWidget.TabStyle.Underline)
    assert bar.tabStyle() is ATabBar.TabStyle.Underline


def test_tab_click_and_indicator(tabs):
    changed = record(tabs.currentChanged)
    bar = tabs.tabBar()
    QTest.mouseClick(bar, Left, pos=bar.tabRect(1).center())
    assert (changed, tabs.currentIndex()) == ([1], 1)
    wait_until(lambda: bar._animProgress == 1.0)
    bar.repaint()
    rect = bar.tabRect(1)
    assert bar._indicator == (rect.x(), rect.width())


def test_tab_wheel_scrolls_without_changing_tab(tabs):
    bar = tabs.tabBar()
    changed = record(tabs.currentChanged)
    start = bar.tabRect(0).x()
    wheel(bar, -120)
    assert bar.tabRect(0).x() < start
    wheel(bar, 120)
    assert bar.tabRect(0).x() == start
    assert changed == []


def test_tab_hover_ignores_scroll_buttons(tabs):
    bar = tabs.tabBar()
    QTest.mouseMove(bar, bar.tabRect(1).center())
    assert bar._hoveredIndex == 1
    QTest.mouseMove(bar, QPoint(bar._visibleTabsRightEdge() + 1, 10))
    assert bar._hoveredIndex == -1


def test_overflow_button_visibility(tabs):
    button = tabs._overflowBtn
    assert button.isVisible()
    tabs.setOverflowMenuEnabled(False)
    assert not button.isVisible()
    tabs.setOverflowMenuEnabled(True)
    assert button.isVisible()
    tabs.resize(1200, 150)
    assert not button.isVisible()
    tabs.resize(300, 150)
    assert button.isVisible()
    while tabs.count() > 1:
        tabs.removeTab(1)
    assert not button.isVisible()


def test_overflow_menu(tabs):
    tabs.setTabEnabled(2, False)
    seen = {}

    def choose():
        menu = QApplication.activePopupWidget()
        actions = menu.actions()
        seen["texts"] = [action.text() for action in actions]
        seen["checked"] = [i for i, action in enumerate(actions) if action.isChecked()]
        seen["disabled"] = [i for i, action in enumerate(actions) if not action.isEnabled()]
        seen["menu"] = menu
        menu.setActiveAction(actions[5])
        QTest.keyClick(menu, Key.Key_Return)

    QTimer.singleShot(0, choose)
    QTest.mouseClick(tabs._overflowBtn, Left)
    assert seen["texts"] == [f"Onglet {number}" for number in range(1, 9)]
    assert (seen["checked"], seen["disabled"]) == ([0], [2])
    assert tabs.currentIndex() == 5
    delete_pending()
    assert not shiboken6.isValid(seen["menu"])


def test_tab_positions_and_closable(tabs):
    closed = record(tabs.tabCloseRequested)
    width = tabs.tabBar().tabSizeHint(0).width()
    tabs.setTabsClosable(True)
    assert tabs.tabBar().tabSizeHint(0).width() == width + 18
    tabs.setTabPosition(QTabWidget.TabPosition.South)
    QApplication.processEvents()
    assert tabs.tabBar()._isSouth()
    assert tabs.tabBar().y() > tabs.currentWidget().y()
    assert closed == []


def test_tab_widget_disabled(tabs):
    tabs.setEnabled(False)
    bar = tabs.tabBar()
    assert bar.cursor().shape() == Qt.CursorShape.ArrowCursor
    tabs.setEnabled(True)
    assert bar.cursor().shape() == Qt.CursorShape.PointingHandCursor
