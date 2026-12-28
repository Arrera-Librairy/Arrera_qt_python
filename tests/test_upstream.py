"""Le package reste aligné sur la version C++ figée dans upstream/cpp."""

import re
from pathlib import Path

import pytest

import arrera_qt

ROOT = Path(__file__).parent.parent
UPSTREAM = ROOT / "upstream" / "cpp"
THEMES = ROOT / "src" / "arrera_qt" / "theme"


@pytest.fixture(autouse=True)
def require_upstream():
    assert (UPSTREAM / "CMakeLists.txt").is_file(), "lancer : git submodule update --init"


def test_themes_are_identical():
    expected = {p.name: p.read_bytes() for p in (UPSTREAM / "theme").glob("*.json")}
    actual = {p.name: p.read_bytes() for p in THEMES.glob("*.json")}
    assert len(expected) == 11
    assert actual == expected


def test_example_ui_is_identical():
    copy = ROOT / "examples" / "test_ui" / "test_ui.ui"
    assert copy.read_bytes() == (UPSTREAM / "examples" / "test_ui.ui").read_bytes()


def test_version_matches_cpp():
    cmake = (UPSTREAM / "CMakeLists.txt").read_text(encoding="utf-8")
    cpp_version = re.search(r"project\(arrera_qt VERSION ([\d.]+)", cmake).group(1)
    assert re.fullmatch(rf"{re.escape(cpp_version)}(\.post\d+)?", arrera_qt.__version__)
