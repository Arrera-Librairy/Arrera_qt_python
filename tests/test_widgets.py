"""API commune à tous les widgets, et comportement de ceux du lot 2."""

import gc
import weakref

import pytest
import shiboken6
from PySide6.QtCore import QEvent, QPoint, QSize, Qt
from PySide6.QtGui import QColor, QCursor, QIcon, QPalette, QPixmap
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFrame, QLineEdit, QWidget

import arrera_qt
from arrera_qt import (
    AApplicationBar,
    ACalendar,
    ACheckBox,
    AComboBox,
    AFrame,
    ALabel,
    ALineEdit,
    ANavButton,
    AProgressBar,
    APushButton,
    ARadioButton,
    Arrera_Theme,
    AScrollArea,
    AScrollBar,
    ASearchBar,
    ASegmentedButton,
    ASettingRow,
    ASlider,
    ASpinBox,
    ASwitch,
    ATabBar,
    ATabWidget,
    AToast,
)

pytestmark = pytest.mark.usefixtures("qapp")

Left = Qt.MouseButton.LeftButton
Echo = QLineEdit.EchoMode
WIDGETS = [
    AScrollBar,
    AScrollArea,
    AFrame,
    ALabel,
    APushButton,
    ALineEdit,
    ASwitch,
    ACheckBox,
    ARadioButton,
    AComboBox,
    ASearchBar,
    ASpinBox,
    ANavButton,
    AApplicationBar,
    ASettingRow,
    ASegmentedButton,
    ACalendar,
    ASlider,
    AProgressBar,
    ATabBar,
    ATabWidget,
    AToast,
]


def record(signal):
    received = []
    signal.connect(received.append)
    return received


def show(widget, size=None):
    if size:
        widget.resize(size)
    widget.move(300, 300)  # loin du curseur, qui survolerait le widget
    widget.show()
    widget.activateWindow()
    QApplication.processEvents()
    return widget


# --- API publique ---

API = {
    AScrollBar: "sizeHint",
    AScrollArea: "verticalScrollBar horizontalScrollBar",
    AFrame: "cardStyle setCardStyle cornerRadius setCornerRadius backgroundColor "
    "setBackgroundColor resetBackgroundColor cardStyleChanged cornerRadiusChanged",
    ALabel: "typography setTypography isMuted setMuted typographyChanged mutedChanged",
    APushButton: "variant setVariant cornerRadius setCornerRadius baseColor setBaseColor "
    "resetBaseColor sizeHint minimumSizeHint variantChanged cornerRadiusChanged",
    ALineEdit: "echoMode setEchoMode isClearButtonEnabled setClearButtonEnabled "
    "isPasswordToggleEnabled setPasswordToggleEnabled hasError setError cornerRadius "
    "setCornerRadius lineEdit sizeHint minimumSizeHint errorChanged",
    ASwitch: "activeColor setActiveColor resetActiveColor sizeHint minimumSizeHint",
    ACheckBox: "sizeHint minimumSizeHint",
    ARadioButton: "sizeHint minimumSizeHint",
    AComboBox: "cornerRadius setCornerRadius showPopup hidePopup sizeHint minimumSizeHint",
    ASearchBar: "text setText placeholderText setPlaceholderText isClearButtonEnabled "
    "setClearButtonEnabled isSearchIconVisible setSearchIconVisible searchIcon setSearchIcon "
    "backgroundColor setBackgroundColor resetBackgroundColor lineEdit sizeHint minimumSizeHint "
    "clear selectAll textChanged textEdited returnPressed searchRequested cleared",
    ASpinBox: "cornerRadius setCornerRadius sizeHint minimumSizeHint cornerRadiusChanged",
    ANavButton: "layoutStyle setLayoutStyle sizeHint minimumSizeHint layoutStyleChanged",
    AApplicationBar: "layout",
    ASettingRow: "title setTitle subtitle setSubtitle icon setIcon isActivatable setActivatable "
    "showDivider setShowDivider setWidget widget sizeHint minimumSizeHint activated "
    "titleChanged subtitleChanged",
    ASegmentedButton: "addSegment clear count currentIndex currentData segmentText segmentData "
    "setCurrentData setCurrentIndex sizeHint minimumSizeHint currentIndexChanged segmentClicked",
    ACalendar: "selectedDate setSelectedDate displayedMonth setDisplayedMonth markedDates "
    "setMarkedDates showPreviousMonth showNextMonth sizeHint minimumSizeHint "
    "selectedDateChanged dateSelected monthChanged",
    ASlider: "sizeHint minimumSizeHint",
    AProgressBar: "sizeHint minimumSizeHint",
    ATabBar: "tabStyle setTabStyle preferredTotalWidth sizeHint layoutChanged",
    ATabWidget: "tabStyle setTabStyle isCardPane setCardPane cornerRadius setCornerRadius "
    "isOverflowMenuEnabled setOverflowMenuEnabled tabStyleChanged cardPaneChanged "
    "cornerRadiusChanged",
    AToast: "showToast message setMessage toastType setToastType setAction clearAction duration "
    "setDuration showAnimated dismiss actionTriggered dismissed",
}


@pytest.mark.parametrize("cls", WIDGETS)
def test_public_api(cls):
    assert getattr(arrera_qt, cls.__name__) is cls
    module = "atabwidget" if cls is ATabBar else cls.__name__.lower()
    assert cls.__module__ == f"arrera_qt.{module}"
    widget = cls()
    for name in API[cls].split():
        member = getattr(widget, name)
        assert callable(member) or hasattr(member, "emit"), name


def test_enum_values():
    assert [s.name for s in AFrame.CardStyle] == ["Filled", "Elevated", "Outlined"]
    assert [t.name for t in ALabel.Typography] == ["Title", "Subtitle", "Body", "Caption"]
    assert [v.name for v in APushButton.Variant] == [
        "Primary",
        "Secondary",
        "Outlined",
        "Flat",
        "Destructive",
    ]
    for enum in (AFrame.CardStyle, ALabel.Typography, APushButton.Variant):
        assert [int(member) for member in enum] == list(range(len(enum)))


@pytest.mark.parametrize("cls", WIDGETS)
def test_parent_forms(cls):
    parent = QWidget()
    assert cls().parent() is None
    assert cls(None).parent() is None
    assert cls(parent).parent() is parent
    assert cls(parent=parent).parent() is parent


def test_overloaded_constructors():
    parent = QWidget()
    pixmap = QPixmap(4, 4)
    pixmap.fill(QColor("red"))

    for button in (
        APushButton("Ok", parent),
        APushButton("Ok", parent=parent),
        APushButton(QIcon(pixmap), "Ok", parent),
        APushButton(pixmap, "Ok", parent),
    ):
        assert (button.text(), button.parent()) == ("Ok", parent)
    assert not APushButton(QIcon(pixmap), "Ok").icon().isNull()

    assert ALabel("a", parent).parent() is parent
    label = ALabel("a", ALabel.Typography.Title, parent)
    assert (label.text(), label.typography(), label.parent()) == ("a", 0, parent)

    edit = ALineEdit("indice", parent)
    assert (edit.placeholderText(), edit.text(), edit.parent()) == ("indice", "", parent)

    assert AScrollBar().orientation() == Qt.Orientation.Vertical
    bar = AScrollBar(Qt.Orientation.Horizontal, parent)
    assert (bar.orientation(), bar.parent()) == (Qt.Orientation.Horizontal, parent)


@pytest.mark.parametrize(
    ("cls", "args"),
    [
        (APushButton, (3,)),
        (APushButton, ("a", "b")),
        (APushButton, ("a", None, None)),
        (ALabel, ("a", "b")),
        (ALineEdit, (QColor(),)),
        (AScrollBar, ("vertical",)),
    ],
)
def test_wrong_constructor_arguments(cls, args):
    with pytest.raises(TypeError):
        cls(*args)


def test_parent_given_twice():
    with pytest.raises(TypeError):
        APushButton("a", QWidget(), parent=QWidget())


@pytest.mark.parametrize(
    ("cls", "name", "setter", "default", "value"),
    [
        (AFrame, "cardStyle", "setCardStyle", 0, 2),
        (AFrame, "cornerRadius", "setCornerRadius", 16, 5),
        (ALabel, "typography", "setTypography", 2, 0),
        (APushButton, "variant", "setVariant", 0, 4),
        (APushButton, "cornerRadius", "setCornerRadius", -1, 9),
        (ASpinBox, "cornerRadius", "setCornerRadius", 12, 5),
        (ASearchBar, "text", "setText", "", "abc"),
        (ANavButton, "layoutStyle", "setLayoutStyle", 0, 1),
        (ASettingRow, "title", "setTitle", "", "abc"),
        (ASettingRow, "subtitle", "setSubtitle", "", "abc"),
        (ATabWidget, "tabStyle", "setTabStyle", 0, 1),
        (ATabWidget, "cornerRadius", "setCornerRadius", 16, 5),
    ],
)
def test_notified_property(cls, name, setter, default, value):
    widget = cls()
    changed = record(getattr(widget, f"{name}Changed"))
    assert getattr(widget, name)() == widget.property(name) == default
    getattr(widget, setter)(value)
    getattr(widget, setter)(value)
    assert getattr(widget, name)() == widget.property(name) == value
    assert changed == [value]
    assert type(changed[0]) is type(getattr(widget, name)())
    assert widget.setProperty(name, default)
    assert getattr(widget, name)() == default


@pytest.mark.parametrize(
    ("cls", "name", "getter", "setter", "default"),
    [
        (ALabel, "muted", "isMuted", "setMuted", False),
        (ALineEdit, "error", "hasError", "setError", False),
        (ALineEdit, "clearButtonEnabled", "isClearButtonEnabled", "setClearButtonEnabled", False),
        (
            ALineEdit,
            "passwordToggleEnabled",
            "isPasswordToggleEnabled",
            "setPasswordToggleEnabled",
            True,
        ),
        (ASearchBar, "clearButtonEnabled", "isClearButtonEnabled", "setClearButtonEnabled", True),
        (ASearchBar, "searchIconVisible", "isSearchIconVisible", "setSearchIconVisible", True),
        (ASettingRow, "activatable", "isActivatable", "setActivatable", False),
        (ASettingRow, "showDivider", "showDivider", "setShowDivider", False),
        (ATabWidget, "cardPane", "isCardPane", "setCardPane", True),
        (
            ATabWidget,
            "overflowMenuEnabled",
            "isOverflowMenuEnabled",
            "setOverflowMenuEnabled",
            True,
        ),
    ],
)
def test_boolean_property(cls, name, getter, setter, default):
    widget = cls()
    signal = getattr(widget, f"{name}Changed", None)
    changed = record(signal) if signal else None
    assert getattr(widget, getter)() is widget.property(name) is default
    getattr(widget, setter)(not default)
    getattr(widget, setter)(not default)
    assert getattr(widget, getter)() is widget.property(name) is (not default)
    if changed is not None:
        assert changed == [not default]
    assert widget.setProperty(name, default)
    assert getattr(widget, getter)() is default


def test_invalid_enum_value_is_rejected():
    for call in (
        AFrame().setCardStyle,
        ALabel().setTypography,
        APushButton().setVariant,
        ANavButton().setLayoutStyle,
        ATabBar().setTabStyle,
        ATabWidget().setTabStyle,
        AToast().setToastType,
    ):
        with pytest.raises(ValueError):
            call(42)


# --- Thème et durée de vie ---


@pytest.mark.parametrize("cls", WIDGETS)
def test_live_theme_change(cls):
    theme = Arrera_Theme()
    theme.setThemeMode(Arrera_Theme.ThemeMode.Light)
    window = QWidget()
    widget = cls(window)
    show(window, QSize(200, 100))
    theme.setThemeMode(Arrera_Theme.ThemeMode.Dark)
    QApplication.processEvents()
    assert widget.palette().color(QPalette.ColorRole.WindowText) == QColor("#E8EDF2")
    window.grab()


@pytest.mark.parametrize("cls", WIDGETS)
@pytest.mark.parametrize("enabled", [True, False])
def test_existing_widget_looks_new_after_theme_change(cls, enabled):
    """Après chaque changement, un widget déjà affiché est identique à un widget neuf."""
    # Un autre test a pu laisser le curseur là où la fenêtre s'ouvre : elle serait survolée.
    QCursor.setPos(0, 0)

    def make():
        window = QWidget()
        window.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        widget = cls(window)
        widget.setGeometry(5, 5, 190, 90)
        widget.setEnabled(enabled)
        window.setFocus()
        return show(window, QSize(200, 100))

    theme = Arrera_Theme()
    names = Arrera_Theme.availableThemes()
    theme.setTheme(names[-1])
    existing = make()
    for mode in (Arrera_Theme.ThemeMode.Light, Arrera_Theme.ThemeMode.Dark):
        theme.setThemeMode(mode)
        for name in names:
            theme.setTheme(name)
            QApplication.processEvents()
            fresh = make()
            assert existing.grab().toImage() == fresh.grab().toImage(), (name, mode)


def test_theme_change_updates_colors():
    theme = Arrera_Theme()
    theme.setTheme("default")
    theme.setThemeMode(Arrera_Theme.ThemeMode.Light)
    window = QWidget()
    frame, button = AFrame(window), APushButton(window)
    show(window)
    theme.setThemeMode(Arrera_Theme.ThemeMode.Dark)
    assert frame.backgroundColor() == QColor("#1E1E1E")
    assert button.baseColor() == button._currentCol == QColor("#6D5EFC")


@pytest.mark.parametrize("cls", WIDGETS)
def test_no_leak(cls):
    references = []
    for _ in range(200):
        widget = cls()
        references.append(weakref.ref(widget))
        del widget
    gc.collect()
    assert not any(ref() for ref in references)


@pytest.mark.parametrize("cls", WIDGETS)
def test_no_leak_after_use(cls):
    window = QWidget()
    widget = cls(window)
    show(window)
    widget.setEnabled(False)
    widget.setEnabled(True)
    window.grab()
    reference = weakref.ref(widget)
    del widget
    shiboken6.delete(window)
    gc.collect()
    assert reference() is None


# --- AScrollBar et AScrollArea ---


@pytest.fixture
def scroll_bar():
    bar = AScrollBar()
    bar.setRange(0, 100)
    bar.setPageStep(20)
    return show(bar, QSize(10, 124))


def test_scroll_bar_size_hint():
    assert AScrollBar().sizeHint() == QSize(10, 100)
    assert AScrollBar(Qt.Orientation.Horizontal).sizeHint() == QSize(100, 10)


def test_scroll_bar_handle(scroll_bar):
    assert scroll_bar._handleRect().getRect() == (4.0, 2.0, 4.0, 24.0)
    scroll_bar.setValue(100)
    assert scroll_bar._handleRect().bottom() == 122.0
    scroll_bar.setRange(0, 0)
    assert scroll_bar._handleRect().isEmpty()


def test_scroll_bar_click_jumps(scroll_bar):
    QTest.mouseClick(scroll_bar, Left, pos=QPoint(5, 62))
    assert scroll_bar.value() == 50
    QTest.mouseClick(scroll_bar, Left, pos=QPoint(5, 123))
    assert scroll_bar.value() == 100


def test_scroll_bar_drag(scroll_bar):
    QTest.mousePress(scroll_bar, Left, pos=QPoint(5, 10))
    assert scroll_bar.isSliderDown()
    assert scroll_bar.value() == 0
    QTest.mouseMove(scroll_bar, QPoint(5, 58))
    assert scroll_bar.value() == 50
    QTest.mouseMove(scroll_bar, QPoint(5, 500))
    assert scroll_bar.value() == 100
    QTest.mouseRelease(scroll_bar, Left, pos=QPoint(5, 100))
    assert not scroll_bar.isSliderDown()


def test_scroll_area():
    area = AScrollArea()
    assert isinstance(area.verticalScrollBar(), AScrollBar)
    assert isinstance(area.horizontalScrollBar(), AScrollBar)
    assert area.horizontalScrollBar().orientation() == Qt.Orientation.Horizontal
    assert area.widgetResizable()
    assert area.frameShape() == QFrame.Shape.NoFrame
    gc.collect()
    assert isinstance(area.verticalScrollBar(), AScrollBar)


# --- AFrame ---


def test_frame_custom_radius_is_kept_even_when_unchanged():
    frame = AFrame()
    changed = record(frame.cornerRadiusChanged)
    frame.setCornerRadius(16)
    assert changed == []
    assert frame._hasCustomRadius
    frame.setCornerRadius(-4)
    assert changed == [0]


def test_frame_background():
    frame = AFrame()
    automatic = frame.backgroundColor()
    frame.setBackgroundColor(QColor("red"))
    frame.setCardStyle(AFrame.CardStyle.Outlined)
    assert frame.backgroundColor() == frame.property("backgroundColor") == QColor("red")
    frame.backgroundColor().setAlpha(0)
    assert frame.backgroundColor() == QColor("red")
    frame.setBackgroundColor(QColor())
    assert frame.backgroundColor().alpha() == 0
    frame.setCardStyle(AFrame.CardStyle.Filled)
    frame.setBackgroundColor(QColor("red"))
    frame.resetBackgroundColor()
    assert frame.backgroundColor() == automatic


# --- ALabel ---


def test_label_caption_is_muted_unless_explicit():
    label = ALabel()
    muted = record(label.mutedChanged)
    label.setTypography(ALabel.Typography.Caption)
    assert label.isMuted()
    label.setTypography(ALabel.Typography.Body)
    assert not label.isMuted()
    assert muted == []
    label.setMuted(False)
    label.setTypography(ALabel.Typography.Caption)
    assert not label.isMuted()


def test_label_text_color():
    label = ALabel("a")

    def alpha():
        return label.palette().color(label.foregroundRole()).alpha()

    assert alpha() == 255
    label.setMuted(True)
    assert alpha() == 165
    label.setEnabled(False)
    assert alpha() == 97


def test_label_font_scales_from_application_font(qapp):
    previous = QApplication.font()
    font = QApplication.font()
    font.setPointSizeF(12.0)
    QApplication.setFont(font)
    sizes = [ALabel("a", t).font().pointSizeF() for t in ALabel.Typography]
    QApplication.setFont(previous)
    assert sizes == [17.0, 14.0, 12.0, 10.5]


# --- APushButton ---


def test_button_mouse_and_keyboard():
    button = show(APushButton("Ok"))
    clicks = []
    button.clicked.connect(lambda: clicks.append(1))
    QTest.mouseClick(button, Left)
    QTest.keyClick(button, Qt.Key.Key_Space)
    assert len(clicks) == 2
    button.setEnabled(False)
    QTest.mouseClick(button, Left)
    assert len(clicks) == 2
    assert button.cursor().shape() == Qt.CursorShape.ArrowCursor
    button.setEnabled(True)
    assert button.cursor().shape() == Qt.CursorShape.PointingHandCursor


def test_button_press_animates_to_pressed_color():
    button = show(APushButton("Ok"))
    QTest.mousePress(button, Left)
    assert button._anim.endValue() == button._pressedCol
    for _ in range(200):
        if button._currentCol.rgba() == button._pressedCol.rgba():
            break
        QTest.qWait(10)
    assert button._currentCol.rgba() == button._pressedCol.rgba()
    QTest.mouseRelease(button, Left)
    assert button._anim.endValue() != button._pressedCol


def test_button_focus_ring_only_from_keyboard():
    window = QWidget()
    window.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    button = APushButton("Ok", window)
    window.setFocus()
    show(window)
    for reason, ring in (
        (Qt.FocusReason.MouseFocusReason, False),
        (Qt.FocusReason.TabFocusReason, True),
        (Qt.FocusReason.ShortcutFocusReason, True),
    ):
        button.setFocus(reason)
        assert button._showFocusRing is ring
        window.setFocus()
        assert not button._showFocusRing


def test_button_base_color():
    button = APushButton()
    automatic = button.baseColor()
    button.setBaseColor(QColor("red"))
    assert button.baseColor() == button.property("baseColor") == QColor("red")
    button.resetBaseColor()
    assert button.baseColor() == automatic


def test_button_size_hint():
    pixmap = QPixmap(4, 4)
    pixmap.fill(QColor("red"))
    assert APushButton().sizeHint() == QSize(40, 40)
    assert APushButton(pixmap, "").sizeHint() == QSize(42, 40)
    button = APushButton("Texte")
    width = button.sizeHint().width()
    button.setIcon(QIcon(pixmap))
    assert button.sizeHint().width() == width + 26
    assert button.minimumSizeHint() == button.sizeHint()


# --- ALineEdit ---


def actions(edit):
    return edit._clearBtn, edit._eyeBtn


def test_line_edit_password_eye():
    edit = show(ALineEdit())
    _, eye = actions(edit)
    assert not eye.isVisible()
    edit.setEchoMode(Echo.Password)
    assert eye.isVisible()
    QTest.mouseClick(eye, Left)
    # Le mode demandé reste Password, alors que Qt affiche le texte.
    assert edit.echoMode() == Echo.Password
    assert QLineEdit.echoMode(edit) == Echo.Normal
    edit.setPasswordToggleEnabled(False)
    assert QLineEdit.echoMode(edit) == Echo.Password
    assert not eye.isVisible()
    edit.setPasswordToggleEnabled(True)
    QTest.mouseClick(eye, Left)
    edit.setEchoMode(Echo.Normal)
    assert not eye.isChecked()
    assert not eye.isVisible()


def test_line_edit_syncs_mode_set_through_the_base_class():
    edit = ALineEdit()
    QLineEdit.setEchoMode(edit, Echo.Password)
    show(edit)
    assert edit.echoMode() == Echo.Password
    assert actions(edit)[1].isVisible()


def test_line_edit_clear_button():
    edit = show(ALineEdit())
    clear, _ = actions(edit)
    edit.setClearButtonEnabled(True)
    assert not QLineEdit.isClearButtonEnabled(edit)
    assert not clear.isVisible()
    margin = edit.textMargins().right()
    QTest.keyClicks(edit, "abc")
    assert clear.isVisible()
    assert (margin, edit.textMargins().right()) == (12, 42)
    edit.setReadOnly(True)
    assert not clear.isVisible()
    edit.setReadOnly(False)
    QTest.mouseClick(clear, Left)
    assert edit.text() == ""
    assert edit.hasFocus()
    assert not clear.isVisible()


def test_line_edit_disabled_hides_actions():
    edit = show(ALineEdit())
    edit.setText("abc")
    edit.setClearButtonEnabled(True)
    edit.setEchoMode(Echo.Password)
    assert all(button.isVisible() for button in actions(edit))
    edit.setEnabled(False)
    assert not any(button.isVisible() for button in actions(edit))


def test_line_edit_sizes_radius_and_self():
    edit = ALineEdit()
    assert edit.lineEdit() is edit
    assert edit.minimumSizeHint() == QSize(110, 42)
    assert edit.sizeHint().width() == 220
    assert edit.sizeHint().height() >= 42
    assert edit.cornerRadius() == 12
    assert edit.setProperty("cornerRadius", 5)
    assert edit.cornerRadius() == edit.property("cornerRadius") == 5
    edit.setCornerRadius(-1)
    assert edit.cornerRadius() == 0


def test_line_edit_palette_change_does_not_recurse():
    edit = show(ALineEdit())
    calls = []
    original = edit._updateThemeColors
    edit._updateThemeColors = lambda: (calls.append(1), original())
    Arrera_Theme.instance().setThemeMode(Arrera_Theme.ThemeMode.Dark)
    QApplication.sendEvent(edit, QEvent(QEvent.Type.PaletteChange))
    assert 0 < len(calls) < 10
