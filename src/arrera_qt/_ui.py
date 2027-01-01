"""Chargement des fichiers .ui, y compris dans une application compilée (propre au Python).

`loadUiType` de PySide6 lance l'outil `pyside6-uic`, introuvable dans une application PyInstaller.
`QUiLoader` lit le .ui sans outil extérieur.
"""

import os
from enum import IntEnum
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from xml.etree import ElementTree

from PySide6.QtCore import QBuffer, QByteArray, QDir, QObject
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import QWidget

# Balises qui créent un objet accessible par son nom. Un espaceur n'est pas un QObject.
_NAMED_TAGS = ("widget", "layout", "action", "actiongroup", "buttongroup")


def _custom_class(entry: ElementTree.Element) -> type[QWidget]:
    """Classe promue dans le .ui : celle d'Arrera Qt, sinon celle du module nommé par l'en-tête."""
    name = entry.findtext("class", "")
    arrera_qt = import_module("arrera_qt")
    if name in arrera_qt.__all__:
        return getattr(arrera_qt, name)
    module = entry.findtext("header", "").removesuffix(".h").replace("/", ".")
    return getattr(import_module(module), name)


def _enum_value(text: str) -> int | None:
    """Valeur de « APushButton::Variant::Outlined » ou « APushButton::Outlined », si elle existe."""
    if "::" not in text:
        return None
    class_name, *enum_name, member = text.split("::")
    arrera_qt = import_module("arrera_qt")
    if class_name not in arrera_qt.__all__:
        return None
    for name, enum in vars(getattr(arrera_qt, class_name)).items():
        if isinstance(enum, type) and issubclass(enum, IntEnum) and enum_name in ([], [name]):
            if member in enum.__members__:
                return enum[member].value
    return None


def _replace_enums(root: ElementTree.Element) -> None:
    """Le Designer C++ écrit le nom d'un style, mais nos propriétés Python attendent son numéro."""
    for element in root.iter("enum"):
        value = _enum_value(element.text or "")
        if value is not None:
            element.tag = "number"
            element.text = str(value)


def load_ui(ui_file: str | os.PathLike[str], parent: QWidget | None = None):
    """Crée la fenêtre décrite par un .ui. Renvoie (fenêtre, accès aux widgets par leur nom)."""
    path = Path(ui_file).resolve()
    root = ElementTree.parse(path).getroot()

    # Comme pyside6-uic : icones.qrc est attendu dans le module icones_rc.
    for include in root.iterfind("resources/include"):
        import_module(Path(include.get("location", "")).stem + "_rc")

    loader = QUiLoader()
    loader.setWorkingDirectory(QDir(str(path.parent)))
    for entry in root.iterfind("customwidgets/customwidget"):
        loader.registerCustomWidget(_custom_class(entry))
    _replace_enums(root)
    content = QBuffer()
    content.setData(QByteArray(ElementTree.tostring(root, encoding="utf-8")))
    content.open(QBuffer.OpenModeFlag.ReadOnly)
    window = loader.load(content, parent)
    if window is None:
        raise RuntimeError(f"Impossible de charger {path} : {loader.errorString()}")

    names = {element.get("name") for tag in _NAMED_TAGS for element in root.iter(tag)}
    widgets = {}
    for child in window.findChildren(QObject):
        if child.objectName() in names:
            widgets.setdefault(child.objectName(), child)
    return window, SimpleNamespace(**widgets)
