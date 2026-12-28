"""Le GUI de test charge son .ui et fonctionne de bout en bout."""

import importlib.util
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from arrera_qt import (
    AApplicationBar,
    AComboBox,
    AFrame,
    ANavButton,
    APushButton,
    Arrera_Theme,
    ASearchBar,
    ASpinBox,
    ASwitch,
    ATabWidget,
    AToast,
)

MAIN = Path(__file__).parent.parent / "examples" / "test_ui" / "main.py"
Mode = Arrera_Theme.ThemeMode

# Défaut connu du C++ : AApplicationBar crée son layout, puis uic en ajoute un second.
SECOND_LAYOUT = (
    'QLayout: Attempting to add QLayout "" to AApplicationBar "frame_2", which already has a layout'
)


@pytest.fixture
def window(qapp, no_silent_errors):
    spec = importlib.util.spec_from_file_location("test_ui_main", MAIN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    theme = Arrera_Theme()
    theme.setTheme("default")
    window = module.TestUi()
    no_silent_errors.remove(SECOND_LAYOUT)
    window.show()
    QApplication.processEvents()
    return window


def test_ui_file_gives_arrera_widgets(window):
    ui = window.ui
    expected = {
        "frame": AFrame,
        "frame_2": AApplicationBar,
        "lineEdit": ASearchBar,
        "pushButton": APushButton,
        "themeComboBox": AComboBox,
        "modeComboBox": AComboBox,
        "spinBox": ASpinBox,
        "tabWidget": ATabWidget,
        "underlineSwitch": ASwitch,
    }
    assert {name: type(getattr(ui, name)) for name in expected} == expected
    assert len(ui.frame_2.findChildren(ANavButton)) == 3
    assert ui.tabWidget.count() == 9


def test_theme_and_mode_stay_synchronized(window):
    ui, theme = window.ui, Arrera_Theme.instance()
    window.segmented.setCurrentIndex(2)
    assert theme.themeMode() is Mode.Dark
    assert ui.modeComboBox.currentData() == Mode.Dark
    ui.modeComboBox.setCurrentIndex(1)
    assert theme.themeMode() is Mode.Light
    assert window.segmented.currentData() is Mode.Light
    other = next(name for name in Arrera_Theme.availableThemes() if name != "default")
    ui.themeComboBox.setCurrentText(other)
    assert theme.currentTheme() == other
    theme.setTheme("default")
    assert ui.themeComboBox.currentText() == "default"


def test_interactions(window):
    window.slider.setValue(80)
    assert window.progress.value() == 80
    window.ui.underlineSwitch.setChecked(True)
    assert window.ui.tabWidget.tabStyle() is ATabWidget.TabStyle.Underline
    window.save_row.widget().toggle()
    assert Arrera_Theme.instance().isPersistenceEnabled()
    window.toast_button.click()
    QTest.mouseClick(window.ui.pushButton, Qt.MouseButton.LeftButton)
    toasts = window.findChildren(AToast)
    assert [toast.toastType() for toast in toasts] == [
        AToast.Type.Success,
        AToast.Type.Success,
        AToast.Type.Info,
    ]
