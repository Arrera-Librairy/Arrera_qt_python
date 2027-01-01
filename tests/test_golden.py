"""Rendu identique au C++, pixel par pixel (images créées par tools/golden)."""

import os
import sys
from pathlib import Path

import pytest
from golden_scenes import all_scenes, render
from PySide6.QtGui import QCursor, QFont, QFontDatabase, QImage
from PySide6.QtWidgets import QApplication

from arrera_qt import Arrera_Theme

TESTS = Path(__file__).parent
GOLDEN = TESTS / "golden"
REFERENCES = GOLDEN / sys.platform

pytestmark = [
    pytest.mark.skipif(not REFERENCES.is_dir(), reason=f"pas de références pour {sys.platform}"),
    # Le lissage du texte dépend de la version du système qui a créé les images.
    pytest.mark.skipif("CI" in os.environ, reason="références créées sur une autre machine"),
]


@pytest.fixture
def golden_app(qapp):
    previous_font, previous_flash = QApplication.font(), QApplication.cursorFlashTime()
    font_id = QFontDatabase.addApplicationFont(str(TESTS / "fonts" / "JetBrainsMono-Regular.ttf"))
    assert font_id >= 0
    font = QFont(QFontDatabase.applicationFontFamilies(font_id)[0])
    font.setPixelSize(14)
    font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    QApplication.setFont(font)
    QApplication.setCursorFlashTime(0)
    QCursor.setPos(0, 0)
    yield
    QApplication.setFont(previous_font)
    QApplication.setCursorFlashTime(previous_flash)
    QFontDatabase.removeApplicationFont(font_id)


def rgba_bytes(image: QImage) -> bytes:
    # Garder l'image convertie dans une variable : constBits() ne la maintient pas en vie.
    converted = image.convertToFormat(QImage.Format.Format_RGBA8888)
    return bytes(converted.constBits())


def difference(actual: QImage, expected: QImage) -> str | None:
    """Décrit l'écart entre deux images, ou None si elles sont identiques."""
    if expected.isNull():
        return "référence absente ou illisible"
    if actual.size() != expected.size():
        return f"taille {actual.size().toTuple()} au lieu de {expected.size().toTuple()}"
    a, b = rgba_bytes(actual), rgba_bytes(expected)
    if a == b:
        return None
    deltas = [abs(x - y) for x, y in zip(a, b, strict=True)]
    pixels = sum(any(deltas[i : i + 4]) for i in range(0, len(deltas), 4))
    return f"{pixels} pixels différents, écart maximal {max(deltas)}"


def test_difference_detects_changes():
    image = QImage(4, 4, QImage.Format.Format_RGBA8888)
    image.fill(0)
    other = image.copy()
    other.setPixel(1, 1, 0xFF000001)
    assert difference(image, image.copy()) is None
    assert difference(image, other)
    assert difference(image, QImage())
    assert difference(image, image.copy(0, 0, 2, 2))


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize(
    ("scene", "states"),
    [
        ("button_primary", ["hover", "pressed", "focus", "disabled", "base_color"]),
        ("button_secondary", ["hover", "pressed", "focus", "disabled", "checked"]),
        ("button_outlined", ["hover", "pressed", "focus", "disabled", "checked"]),
        ("button_flat", ["hover", "pressed", "focus", "disabled", "checked"]),
        ("button_destructive", ["hover", "pressed", "focus", "disabled", "base_color"]),
        ("lineedit", ["hover", "focus", "error", "disabled", "clear", "clear_hover", "password"]),
        ("switch_off", ["hover", "pressed", "focus", "disabled"]),
        ("switch_on", ["hover", "pressed", "focus", "disabled"]),
        ("checkbox_off", ["hover", "pressed", "focus", "disabled"]),
        ("checkbox_on", ["hover", "pressed", "focus", "disabled"]),
        ("radio_off", ["hover", "pressed", "focus", "disabled"]),
        ("radio_on", ["hover", "pressed", "focus", "disabled"]),
        ("combobox", ["hover", "focus", "disabled", "open", "popup", "icon"]),
        ("searchbar", ["hover", "focus", "disabled", "clear_hover", "clear_pressed", "bare"]),
        ("spinbox", ["min", "max", "hover", "focus", "disabled", "minus_hover", "plus_pressed"]),
        ("nav_horizontal_off", ["hover", "pressed", "focus", "disabled"]),
        ("nav_horizontal_on", ["hover", "focus", "disabled"]),
        ("nav_vertical_off", ["hover", "pressed", "focus", "disabled"]),
        ("nav_vertical_on", ["focus", "disabled"]),
        ("settingrow", ["hover", "pressed"]),
        ("slider_horizontal", ["min", "max", "inverted", "hover", "pressed", "focus", "disabled"]),
        ("slider_vertical", ["min", "max", "inverted", "hover", "pressed", "focus", "disabled"]),
        ("tabs_pill", ["hover", "disabled", "icons", "closable", "south", "animated", "changed"]),
        ("tabs_pill_overflow", ["end"]),
        (
            "tabs_underline",
            ["hover", "disabled", "icons", "closable", "south", "animated", "changed"],
        ),
        ("tabs_underline_overflow", ["end"]),
        ("segmented", ["hover", "pressed", "focus", "disabled", "changed", "animated"]),
        (
            "calendar",
            ["no_selection", "hover", "pressed", "button_hover", "focus", "disabled"],
        ),
    ],
)
def test_references_show_distinct_states(scene, states, scheme):
    """Garde-fou : des scènes ratées des deux côtés seraient « identiques »."""
    names = [scene, *(f"{scene}_{state}" for state in states)]
    images = [(REFERENCES / f"{name}_{scheme}.png").read_bytes() for name in names]
    assert len(set(images)) == len(names)


@pytest.mark.parametrize("mode", ["Light", "Dark"])
def test_rendering_matches_cpp(golden_app, mode, tmp_path):
    theme = Arrera_Theme()
    assert theme.loadThemeFromJson(str(GOLDEN / "theme_golden.json"))
    theme.setThemeMode(Arrera_Theme.ThemeMode[mode])

    problems, names = {}, set()
    for name, widget, size, state in all_scenes():
        file_name = f"{name}_{mode.lower()}.png"
        names.add(file_name)
        image = render(widget, size, state)
        if problem := difference(image, QImage(str(REFERENCES / file_name))):
            image.save(str(tmp_path / file_name))
            problems[name] = problem
    assert not problems, f"rendus Python dans {tmp_path} : {problems}"
    # Aucune scène C++ oubliée côté Python.
    assert names == {p.name for p in REFERENCES.glob(f"*_{mode.lower()}.png")}
