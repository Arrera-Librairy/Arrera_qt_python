"""load_ui donne les mêmes fenêtres que loadUiType, sans l'outil pyside6-uic."""

import gc
import sys
import types
from pathlib import Path
from xml.etree import ElementTree

import pytest
import shiboken6
from PySide6.QtUiTools import loadUiType
from PySide6.QtWidgets import QDialog, QLabel, QMainWindow, QWidget

import arrera_qt
from arrera_qt import APushButton, Arrera_Theme, load_ui
from arrera_qt.designer import _plugin

TEST_UI = Path(__file__).parent.parent / "examples" / "test_ui" / "test_ui.ui"

pytestmark = pytest.mark.usefixtures("qapp")


def write_ui(folder, content="", root="QWidget", extra=""):
    path = folder / "essai.ui"
    path.write_text(
        f'<ui version="4.0"><class>F</class><widget class="{root}" name="F">{content}</widget>'
        f"{extra}</ui>",
        encoding="utf-8",
    )
    return path


def custom(name, base, header):
    return (
        f"<customwidgets><customwidget><class>{name}</class><extends>{base}</extends>"
        f"<header>{header}</header></customwidget></customwidgets>"
    )


def with_uic(path):
    ui_class, base = loadUiType(str(path))
    window, ui = base(), ui_class()
    ui.setupUi(window)
    return window, ui


def image(window):
    window.show()
    return window.grab().toImage()


def test_same_window_as_uic(tmp_path):
    Arrera_Theme().setTheme("default")
    # Sans la disposition de la barre, que les deux méthodes traitent différemment (test suivant).
    tree = ElementTree.parse(TEST_UI)
    bar = tree.find(".//widget[@name='frame_2']")
    bar.remove(bar.find("layout"))
    path = tmp_path / "test_ui.ui"
    tree.write(path, encoding="utf-8")

    window, ui = load_ui(path)
    expected_window, expected = with_uic(path)
    assert type(window) is type(expected_window) is QMainWindow
    names = {name for name in vars(expected) if "pacer" not in name}
    assert names <= vars(ui).keys()
    for name in names:
        assert type(getattr(ui, name)) is type(getattr(expected, name)), name
    assert image(window) == image(expected_window)
    shiboken6.delete(window)
    shiboken6.delete(expected_window)


def test_application_bar_keeps_its_ui_layout():
    """uic avertit et ignore cette disposition ; load_ui la place dans celle de la barre."""
    window, ui = load_ui(TEST_UI)
    bar_layout = ui.frame_2.layout()
    assert bar_layout.itemAt(bar_layout.count() - 1).layout() is ui.verticalLayout_3
    shiboken6.delete(window)


@pytest.mark.parametrize("entry", _plugin.ENTRIES, ids=lambda entry: entry.name)
def test_every_arrera_widget(tmp_path, entry):
    xml = _plugin.dom_xml(entry)
    base = _plugin.widget_class(entry).staticMetaObject.superClass().className()
    path = write_ui(
        tmp_path,
        f'<layout class="QVBoxLayout" name="l"><item>{xml}</item></layout>',
        extra=custom(entry.name, base, _plugin.header(entry)),
    )
    window, ui = load_ui(path)
    widget = getattr(ui, entry.name[0].lower() + entry.name[1:])
    assert type(widget) is getattr(arrera_qt, entry.name)
    for name, value in entry.properties.items():
        assert widget.property(name) == value
    image(window)
    shiboken6.delete(window)


def test_widgets_stay_usable(tmp_path):
    path = write_ui(
        tmp_path,
        '<widget class="APushButton" name="ok"/>',
        root="QDialog",
        extra=custom("APushButton", "QPushButton", "arrera_qt/apushbutton.h"),
    )
    parent = QWidget()
    window, ui = load_ui(str(path), parent)
    assert type(window) is QDialog
    assert window.parent() is parent
    clicks = []
    ui.ok.clicked.connect(lambda: clicks.append(True))
    del ui
    gc.collect()
    button = window.findChild(APushButton, "ok")
    button.click()
    assert clicks == [True]
    shiboken6.delete(parent)


def test_custom_widget_of_the_application(tmp_path, monkeypatch):
    class Horloge(QLabel):
        pass

    module = types.ModuleType("mes_widgets")
    module.Horloge = Horloge
    monkeypatch.setitem(sys.modules, "mes_widgets", module)
    path = write_ui(
        tmp_path,
        '<widget class="Horloge" name="horloge"/>',
        extra=custom("Horloge", "QLabel", "mes_widgets.h"),
    )
    _window, ui = load_ui(path)
    assert type(ui.horloge) is Horloge


def test_resources_module_is_imported(tmp_path, monkeypatch):
    (tmp_path / "essai_images_rc.py").write_text("charge = True\n")
    monkeypatch.syspath_prepend(tmp_path)
    include = '<resources><include location="../asset/{}.qrc"/></resources>'
    load_ui(write_ui(tmp_path, extra=include.format("essai_images")))
    assert sys.modules.pop("essai_images_rc").charge
    with pytest.raises(ModuleNotFoundError, match="absentes_rc"):
        load_ui(write_ui(tmp_path, extra=include.format("absentes")))


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_ui(tmp_path / "absent.ui")
