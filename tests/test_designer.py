"""Plugin Qt Designer livré avec le module."""

import os
import re
from pathlib import Path

import pytest
import shiboken6
from PySide6.QtDesigner import QPyDesignerCustomWidgetCollection
from PySide6.QtUiTools import loadUiType
from PySide6.QtWidgets import QWidget

import arrera_qt
from arrera_qt import designer
from arrera_qt.designer import _plugin

CPP_DIR = Path(os.environ.get("ARRERA_QT_CPP_DIR", Path(__file__).parents[2] / "arrera_qt"))
CPP_PLUGIN = CPP_DIR / "designer" / "arrerawidgetcollection.cpp"
# Créés par le code, et non placés dans une fenêtre.
NOT_IN_DESIGNER = {
    "AChatBubble", "AScrollBar", "ATabBar", "AToast", "Arrera_Theme", "ArreraThemeTokens",
    "load_ui",
}  # fmt: skip

pytestmark = pytest.mark.usefixtures("qapp")


def load(tmp_path, entry, properties=""):
    """Charge un .ui contenant ce widget, comme le ferait une application."""
    xml = _plugin.dom_xml(entry).replace("</widget>", f"{properties}</widget>", 1)
    base = _plugin.widget_class(entry).staticMetaObject.superClass().className()
    path = tmp_path / "essai.ui"
    path.write_text(
        '<ui version="4.0"><class>F</class><widget class="QWidget" name="F">'
        f'<layout class="QVBoxLayout" name="l"><item>{xml}</item></layout></widget>'
        f"<customwidgets><customwidget><class>{entry.name}</class><extends>{base}</extends>"
        f"<header>{_plugin.header(entry)}</header></customwidget></customwidgets></ui>",
        encoding="utf-8",
    )
    ui_class, _base = loadUiType(str(path))
    window, ui = QWidget(), ui_class()
    ui.setupUi(window)
    return window, getattr(ui, entry.name[0].lower() + entry.name[1:])


@pytest.mark.parametrize("entry", _plugin.ENTRIES, ids=lambda entry: entry.name)
def test_dropped_widget_loads(tmp_path, entry):
    window, widget = load(tmp_path, entry)
    assert type(widget) is getattr(arrera_qt, entry.name)
    for name, value in entry.properties.items():
        assert widget.property(name) == value
    window.show()
    window.grab()
    shiboken6.delete(window)


@pytest.mark.parametrize(
    ("name", "prop"),
    [
        ("AFrame", "cardStyle"),
        ("APushButton", "variant"),
        ("ANavButton", "layoutStyle"),
        ("ALabel", "typography"),
        ("ATabWidget", "tabStyle"),
    ],
)
def test_style_is_saved_as_number(tmp_path, name, prop):
    """Designer voit un entier là où la bibliothèque a une énumération."""
    entry = next(entry for entry in _plugin.ENTRIES if entry.name == name)._replace(children="")
    xml = f'<property name="{prop}"><number>1</number></property>'
    window, widget = load(tmp_path, entry, xml)
    assert getattr(widget, prop)() == 1
    shiboken6.delete(window)


def test_chat_view_still_accepts_messages(tmp_path):
    entry = next(entry for entry in _plugin.ENTRIES if entry.name == "AChatView")
    window, view = load(tmp_path, entry)
    view.addMessage("Bonjour")
    assert view.messageCount() == 1
    shiboken6.delete(window)


def test_chat_view_preview():
    preview = _plugin.AChatView()
    assert preview.metaObject().className() == "AChatView"
    assert preview.metaObject().superClass().className() == "QWidget"
    preview.show()
    preview.grab()
    shiboken6.delete(preview)


def test_every_widget_is_listed():
    names = {entry.name for entry in _plugin.ENTRIES}
    assert names == set(arrera_qt.__all__) - NOT_IN_DESIGNER


@pytest.mark.skipif(not CPP_PLUGIN.is_file(), reason=f"plugin C++ absent de {CPP_DIR}")
def test_same_widgets_as_cpp_plugin():
    source = CPP_PLUGIN.read_text(encoding="utf-8")
    plugins = re.findall(r'makePlugin<(\w+)>\(\s*"\w+", "[^"]+",\s*"[^"]+", (true|false)', source)
    expected = {entry.name: str(entry.container).lower() for entry in _plugin.ENTRIES}
    assert dict(plugins) == expected


def test_register():
    _plugin.register()
    collection = QPyDesignerCustomWidgetCollection.instance()
    registered = {widget.name(): widget.includeFile() for widget in collection.customWidgets()}
    assert registered == {entry.name: _plugin.header(entry) for entry in _plugin.ENTRIES}


def test_command_adds_plugin_folder(monkeypatch):
    seen = []
    monkeypatch.setenv("PYSIDE_DESIGNER_PLUGINS", "/autre")
    monkeypatch.setattr(
        "PySide6.scripts.pyside_tool.designer",
        lambda: seen.append(os.environ["PYSIDE_DESIGNER_PLUGINS"]),
    )
    designer.main()
    folder, other = seen[0].split(os.pathsep)
    assert (Path(folder) / "register_arrera_qt.py").is_file()
    assert other == "/autre"
