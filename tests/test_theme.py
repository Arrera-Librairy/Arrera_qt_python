"""Arrera_Theme et ArreraThemeTokens."""

import gc
import json
import subprocess
import sys

import pytest
import shiboken6
from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QWidget

from arrera_qt import Arrera_Theme, ArreraThemeTokens, ATabWidget

Mode = Arrera_Theme.ThemeMode
Role = QPalette.ColorRole
Scheme = Qt.ColorScheme

pytestmark = pytest.mark.usefixtures("qapp")


@pytest.fixture
def theme():
    return Arrera_Theme()


@pytest.fixture
def write_theme(tmp_path):
    def write(content, name="perso.json"):
        path = tmp_path / name
        path.write_text(content if isinstance(content, str) else json.dumps(content), "utf-8")
        return str(path)

    return write


def record(signal):
    received = []
    signal.connect(received.append)
    return received


def snapshot(theme):
    return (
        theme.currentTheme(),
        theme.themeMode(),
        theme.lightTokens(),
        theme.darkTokens(),
        QApplication.palette().color(Role.Window),
    )


# --- Tokens ---


def test_tokens_defaults():
    tokens = ArreraThemeTokens()
    assert (tokens.radiusSmall, tokens.radiusMedium, tokens.radiusLarge) == (8, 12, 16)
    assert tokens.animationDuration == 140
    assert tokens.onSemantic == QColor("white")
    assert not tokens.outline.isValid()
    assert ArreraThemeTokens().outline is not tokens.outline


@pytest.mark.parametrize(
    ("window", "outline", "variant", "success", "warning", "danger"),
    [
        ("#ffffff", 50, 24, "#16A34A", "#D97706", "#D92D20"),
        ("#808080", 50, 24, "#16A34A", "#D97706", "#D92D20"),
        ("#7f7f7f", 64, 36, "#4ADE80", "#FBBF24", "#E5484D"),
    ],
)
def test_tokens_for_palette(window, outline, variant, success, warning, danger):
    palette = QPalette()
    for role, color in (
        (Role.Window, window),
        (Role.WindowText, "#010203"),
        (Role.AlternateBase, "#111111"),
        (Role.Base, "#222222"),
    ):
        palette.setColor(role, QColor(color))
    assert Arrera_Theme.tokensForPalette(palette) == ArreraThemeTokens(
        surfaceContainer=QColor("#111111"),
        surfaceElevated=QColor("#222222"),
        outline=QColor(1, 2, 3, outline),
        outlineVariant=QColor(1, 2, 3, variant),
        success=QColor(success),
        warning=QColor(warning),
        danger=QColor(danger),
    )


def test_current_tokens_without_instance_does_not_create_singleton():
    expected = Arrera_Theme.tokensForPalette(QApplication.palette())
    assert Arrera_Theme.currentTokens() == expected
    assert Arrera_Theme._instance is None


def test_current_tokens_is_a_copy(theme):
    copy = Arrera_Theme.currentTokens()
    assert copy == theme.tokens()
    copy.radiusSmall = 99
    copy.danger.setAlpha(0)
    assert theme.tokens().radiusSmall == 8
    assert theme.tokens().danger.alpha() == 255


# --- Singleton ---


def test_first_object_is_the_singleton(theme):
    second = Arrera_Theme()
    assert Arrera_Theme.instance() is theme
    shiboken6.delete(second)
    assert Arrera_Theme.instance() is theme


def test_instance_is_created_on_demand(qapp):
    created = Arrera_Theme.instance()
    assert created.parent() is qapp
    assert Arrera_Theme.instance() is created


def test_instance_survives_without_caller_reference():
    Arrera_Theme()
    gc.collect()
    assert shiboken6.isValid(Arrera_Theme._instance)
    assert Arrera_Theme.instance().currentTheme() == "default"


def test_singleton_is_reset_when_destroyed(theme):
    shiboken6.delete(theme)
    assert Arrera_Theme._instance is None
    assert shiboken6.isValid(Arrera_Theme.instance())


@pytest.mark.parametrize("creation", ["Arrera_Theme()", "Arrera_Theme.instance()"])
def test_clean_interpreter_exit(creation):
    code = (
        "from PySide6.QtWidgets import QApplication\n"
        "from arrera_qt import Arrera_Theme\n"
        f"app = QApplication([])\n{creation}\n"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert (result.returncode, result.stderr) == (0, "")


def test_constructor_applies_fusion_and_default_state(theme):
    assert QApplication.style().name() == "fusion"
    assert theme.currentTheme() == "default"
    assert theme.themeMode() is Mode.Auto
    assert not theme.isPersistenceEnabled()


# --- Chargement ---


def test_available_themes():
    assert Arrera_Theme.availableThemes() == [
        "default",
        "blanc",
        "blanc_gris",
        "bleu",
        "bleu_blanc",
        "bleu_violet",
        "gris",
        "jaune",
        "orange",
        "rose",
        "rouge",
    ]


def test_every_embedded_theme_loads(theme):
    changed = record(theme.themeChanged)
    names = Arrera_Theme.availableThemes()
    assert all(theme.setTheme(name) for name in names)
    assert changed == names
    assert theme.currentTheme() == names[-1]


def test_default_theme_overrides_tokens(theme):
    assert theme.setTheme("default")
    assert theme.lightTokens().outline == QColor("#CBD5E1")
    assert theme.darkTokens().outline == QColor("#334155")


def test_set_theme_from_path(theme, write_theme):
    path = write_theme({"light": {"Window": "#123456"}})
    theme.setThemeMode(Mode.Light)
    assert theme.setTheme(path)
    assert theme.currentTheme() == path
    assert QApplication.palette().color(Role.Window) == QColor("#123456")


def test_existing_path_without_json_suffix(theme, write_theme):
    path = write_theme({"light": {}}, name="sans_extension")
    assert theme.setTheme(path)


def test_cpp_resource_prefix_is_redirected(theme):
    path = ":/arrera_qt/theme/theme_bleu.json"
    assert theme.loadThemeFromJson(path)
    assert theme.currentTheme() == path
    assert theme.lightTokens().surfaceContainer == QColor("#E1E8F0")
    assert theme.setTheme(path)


@pytest.mark.parametrize("content", ["", "{pas du json", "[1, 2]", '"texte"', '{"light": {}} x'])
def test_invalid_json_changes_nothing(theme, write_theme, content):
    theme.setTheme("bleu")
    before = snapshot(theme)
    signals = [record(s) for s in (theme.themeChanged, theme.colorSchemeChanged)]
    path = write_theme(content)
    assert not theme.loadThemeFromJson(path)
    assert not theme.setTheme(path)
    assert snapshot(theme) == before
    assert signals == [[], []]


@pytest.mark.parametrize("name", ["inconnu", "", "/absent/theme.json", "../arrera_qt"])
def test_missing_theme_changes_nothing(theme, name):
    theme.setTheme("bleu")
    before = snapshot(theme)
    assert not theme.setTheme(name)
    assert snapshot(theme) == before


def test_null_character_in_name_only_triggers_the_qt_warning(theme, no_silent_errors):
    assert not theme.setTheme("a\0b")
    assert no_silent_errors == ["Broken filename passed to function"]
    no_silent_errors.clear()


def test_token_priority_and_missing_section(theme, write_theme):
    path = write_theme(
        {
            "tokens": {"success": "#111111", "danger": "#222222", "radiusSmall": 3},
            "light": {"Base": "#abcdef", "tokens": {"danger": "#333333"}},
        }
    )
    default_dark = Arrera_Theme.tokensForPalette(theme._darkPalette)
    assert theme.loadThemeFromJson(path)
    light = theme.lightTokens()
    assert light.surfaceElevated == QColor("#abcdef")
    assert light.success == QColor("#111111")
    assert light.danger == QColor("#333333")
    assert light.radiusSmall == 3
    # Comme en C++, les tokens racine ne s'appliquent qu'aux sections présentes.
    assert theme.darkTokens() == default_dark


def test_palettes_restart_from_defaults(theme, write_theme):
    theme.setThemeMode(Mode.Light)
    theme.loadThemeFromJson(write_theme({"light": {"Window": "#123456"}}))
    theme.loadThemeFromJson(write_theme({}, name="vide.json"))
    assert QApplication.palette().color(Role.Window) == QColor("#FFFFFF")


def test_invalid_entries_are_ignored(theme, write_theme):
    theme.setThemeMode(Mode.Light)
    path = write_theme(
        {
            "tokens": "texte",
            "light": {
                "Window": "pas une couleur",
                "Base": 12,
                "Inconnu": "#000000",
                "tokens": {"danger": "non", "warning": 5, "autre": 1},
            },
            "dark": [],
        }
    )
    assert theme.loadThemeFromJson(path)
    palette = QApplication.palette()
    assert palette.color(Role.Window) == palette.color(Role.Base) == QColor("#FFFFFF")
    assert theme.tokens().danger == QColor("#D92D20")
    assert theme.tokens().warning == QColor("#D97706")


@pytest.mark.parametrize(
    ("value", "expected"),
    [(20, 20), (20.0, 20), (0, 0), (-5, 0), (8.5, 0), (1e12, 0), (True, 8), ("4", 8), (None, 8)],
)
def test_integer_tokens(theme, write_theme, value, expected):
    assert theme.loadThemeFromJson(write_theme({"light": {"tokens": {"radiusSmall": value}}}))
    assert theme.lightTokens().radiusSmall == expected


# --- Mode et application ---


def test_theme_mode_signal_and_properties(theme):
    changed = record(theme.themeModeChanged)
    theme.setThemeMode(Mode.Dark)
    theme.setThemeMode(2)
    assert changed == [Mode.Dark]
    assert isinstance(changed[0], Mode)
    assert theme.property("themeMode") == Mode.Dark
    assert theme.setProperty("themeMode", 1)
    assert theme.themeMode() is Mode.Light
    assert theme.property("currentTheme") == theme.currentTheme() == "default"
    with pytest.raises(ValueError):
        theme.setThemeMode(7)


def test_apply_theme_updates_application_and_windows(theme):
    window = QWidget()
    child = QWidget(window)
    schemes = record(theme.colorSchemeChanged)
    theme.setThemeMode(Mode.Dark)
    assert theme.activeColorScheme() == Scheme.Dark
    for palette in (QApplication.palette(), window.palette(), child.palette()):
        assert palette.color(Role.Window) == QColor("#0E1116")
    assert theme.tokens() == theme.darkTokens()
    theme.setThemeMode(Mode.Light)
    assert child.palette().color(Role.Window) == QColor("#FFFFFF")
    assert theme.tokens() == theme.lightTokens()
    assert schemes == [Scheme.Dark, Scheme.Light]


def test_unknown_scheme_is_light(theme):
    theme.applyTheme(Scheme.Unknown)
    assert theme.tokens() == theme.lightTokens()


def test_system_scheme_is_followed_only_in_auto(theme):
    hints = QApplication.styleHints()
    hints.colorSchemeChanged.emit(Scheme.Dark)
    assert theme.tokens() == theme.darkTokens()
    theme.setThemeMode(Mode.Light)
    hints.colorSchemeChanged.emit(Scheme.Dark)
    assert theme.tokens() == theme.lightTokens()


@pytest.mark.parametrize(
    ("scheme", "frozen"),
    [(Scheme.Dark, Mode.Dark), (Scheme.Light, Mode.Light), (Scheme.Unknown, Mode.Light)],
)
def test_auto_tracking(theme, monkeypatch, scheme, frozen):
    monkeypatch.setattr(theme, "activeColorScheme", lambda: scheme)
    theme.setAutoSystemThemeTracking(False)
    assert theme.themeMode() is frozen
    theme.setAutoSystemThemeTracking(True)
    assert theme.themeMode() is Mode.Auto


# --- Persistance ---


def test_nothing_is_saved_by_default(theme):
    theme.setTheme("bleu")
    theme.setThemeMode(Mode.Dark)
    assert QSettings().allKeys() == []


def test_settings_format(theme):
    theme.setPersistenceEnabled(True)
    theme.setTheme("rose")
    theme.setThemeMode(Mode.Dark)
    settings = QSettings()
    assert settings.value("ArreraTheme/theme") == "rose"
    assert settings.value("ArreraTheme/mode", type=int) == 2


def test_restore_after_restart(theme):
    theme.setPersistenceEnabled(True, "Groupe")
    theme.setTheme("rose")
    theme.setThemeMode(Mode.Dark)
    shiboken6.delete(theme)

    restarted = Arrera_Theme()
    modes = record(restarted.themeModeChanged)
    restarted.setPersistenceEnabled(True, "Groupe")
    assert restarted.isPersistenceEnabled()
    assert restarted.currentTheme() == "rose"
    assert restarted.themeMode() is Mode.Dark
    assert restarted.tokens() == restarted.darkTokens()
    assert modes == [Mode.Dark]


def test_empty_group_keeps_previous(theme):
    theme.setPersistenceEnabled(True, "")
    theme.setTheme("bleu")
    assert QSettings().contains("ArreraTheme/theme")


@pytest.mark.parametrize(
    ("saved", "expected"), [("2", Mode.Dark), (9, Mode.Light), (-1, Mode.Light), ("x", Mode.Auto)]
)
def test_restored_mode_is_validated(theme, saved, expected):
    theme.setThemeMode(Mode.Light)
    QSettings().setValue("ArreraTheme/mode", saved)
    theme.setPersistenceEnabled(True)
    assert theme.themeMode() is expected


def test_restore_ignores_missing_theme_file(theme):
    QSettings().setValue("ArreraTheme/theme", "/absent/theme.json")
    QSettings().setValue("ArreraTheme/mode", 2)
    theme.setPersistenceEnabled(True)
    assert theme.currentTheme() == "default"
    assert theme.tokens() == theme.darkTokens()


def test_theme_created_after_widgets(qapp):
    """Changer de style prévient les widgets existants : les tokens doivent déjà être lisibles."""
    tabs = ATabWidget()
    tabs.addTab(QWidget(), "Onglet")
    tabs.show()
    theme = Arrera_Theme()
    theme.setTheme("bleu")
    tabs.grab()
    assert Arrera_Theme.currentTokens() == theme.tokens()
