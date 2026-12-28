"""Gestionnaire de thèmes : palettes claire et sombre, tokens de design, persistance."""

from __future__ import annotations

from dataclasses import dataclass, field, fields, replace
from enum import IntEnum
from importlib.resources import files

from PySide6.QtCore import (
    QFile,
    QFileInfo,
    QIODevice,
    QJsonDocument,
    QJsonParseError,
    QObject,
    QSettings,
    Qt,
    Signal,
    Slot,
)
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from arrera_qt._qt import AProperty, with_alpha

# Chemin des thèmes embarqués côté C++ (.qrc) ; redirigé ici vers le package.
_RESOURCE_PREFIX = ":/arrera_qt/theme/"

_INT_MIN, _INT_MAX = -(2**31), 2**31 - 1

_PALETTE_ROLES = {
    name: QPalette.ColorRole[name]
    for name in (
        "Window",
        "WindowText",
        "Base",
        "AlternateBase",
        "ToolTipBase",
        "ToolTipText",
        "Text",
        "Button",
        "ButtonText",
        "Highlight",
        "HighlightedText",
        "PlaceholderText",
        "Midlight",
        "Mid",
    )
}

_DEFAULT_DARK = {
    "Window": "#0E1116",
    "WindowText": "#E8EDF2",
    "Base": "#1E1E1E",
    "AlternateBase": "#12161F",
    "ToolTipBase": "#11151C",
    "ToolTipText": "#E8EDF2",
    "Text": "#E8EDF2",
    "Button": "#11151C",
    "ButtonText": "#E8EDF2",
    "Highlight": "#6D5EFC",
    "HighlightedText": "#0B0F14",
}

_DEFAULT_LIGHT = {
    "Window": "#FFFFFF",
    "WindowText": "#0E1726",
    "Base": "#FFFFFF",
    "AlternateBase": "#F6F7FB",
    "ToolTipBase": "#FFFFFF",
    "ToolTipText": "#0E1726",
    "Text": "#0E1726",
    "Button": "#FFFFFF",
    "ButtonText": "#0E1726",
    "Highlight": "#4F46E5",
    "HighlightedText": "#FFFFFF",
    "Midlight": "#EDF1F7",
    "Mid": "#E3E8F0",
}


@dataclass(slots=True)
class ArreraThemeTokens:
    """Couleurs et dimensions partagées par tous les widgets."""

    surfaceContainer: QColor = field(default_factory=QColor)
    surfaceElevated: QColor = field(default_factory=QColor)
    outline: QColor = field(default_factory=QColor)
    outlineVariant: QColor = field(default_factory=QColor)
    success: QColor = field(default_factory=QColor)
    warning: QColor = field(default_factory=QColor)
    danger: QColor = field(default_factory=QColor)
    onSemantic: QColor = field(default_factory=lambda: QColor(Qt.GlobalColor.white))

    radiusSmall: int = 8
    radiusMedium: int = 12
    radiusLarge: int = 16
    animationDuration: int = 140


_COLOR_TOKENS = tuple(f.name for f in fields(ArreraThemeTokens) if not isinstance(f.default, int))
_INT_TOKENS = tuple(f.name for f in fields(ArreraThemeTokens) if isinstance(f.default, int))


def _copy_tokens(tokens: ArreraThemeTokens) -> ArreraThemeTokens:
    """Copie par valeur, comme en C++ : les QColor sont mutables en Python."""
    return replace(tokens, **{name: QColor(getattr(tokens, name)) for name in _COLOR_TOKENS})


def _json_to_int(value: int | float) -> int:
    """QJsonValue::toInt : 0 si le nombre n'est pas un entier 32 bits."""
    return int(value) if value == int(value) and _INT_MIN <= value <= _INT_MAX else 0


class Arrera_Theme(QObject):
    """Applique un thème à toute l'application. La première instance devient le singleton."""

    class ThemeMode(IntEnum):
        Auto = 0
        Light = 1
        Dark = 2

    themeChanged = Signal(str)
    themeModeChanged = Signal(object)
    colorSchemeChanged = Signal(object)

    # Référence forte : le thème survit même si l'application ne garde pas l'objet.
    _instance: Arrera_Theme | None = None

    def __init__(self, parent: QObject | None = None):
        self._themeMode = self.ThemeMode.Auto
        self._currentThemeName = "default"
        self._persistenceEnabled = False
        self._settingsGroup = "ArreraTheme"
        # Lus par les widgets déjà créés dès le changement de style, avant applyTheme().
        self._activeTokens = self.tokensForPalette(QApplication.palette())
        super().__init__(parent)

        if Arrera_Theme._instance is None:
            Arrera_Theme._instance = self
            self.destroyed.connect(Arrera_Theme._forgetInstance)

        QApplication.setStyle("fusion")
        self._setupDefaultPalettes()
        QApplication.styleHints().colorSchemeChanged.connect(self.onSystemColorSchemeChanged)
        self.applyTheme(self.activeColorScheme())

    @staticmethod
    def _forgetInstance(_object: QObject | None = None) -> None:
        Arrera_Theme._instance = None

    # --- Accès statiques ---

    @staticmethod
    def instance() -> Arrera_Theme:
        """Renvoie le singleton, créé au besoin avec l'application pour parent."""
        if Arrera_Theme._instance is None:
            Arrera_Theme(QApplication.instance())
        return Arrera_Theme._instance

    @staticmethod
    def availableThemes() -> list[str]:
        """Noms des thèmes embarqués, « default » en premier."""
        names = sorted(
            entry.name.removeprefix("theme_").removesuffix(".json")
            for entry in (files("arrera_qt") / "theme").iterdir()
            if entry.name.startswith("theme_") and entry.name.endswith(".json")
        )
        return sorted(names, key=lambda name: name != "default")

    @staticmethod
    def tokensForPalette(palette: QPalette) -> ArreraThemeTokens:
        """Déduit les tokens d'une palette."""
        window_text = palette.color(QPalette.ColorRole.WindowText)
        is_dark = palette.color(QPalette.ColorRole.Window).lightness() < 128

        return ArreraThemeTokens(
            surfaceContainer=palette.color(QPalette.ColorRole.AlternateBase),
            surfaceElevated=palette.color(QPalette.ColorRole.Base),
            outline=with_alpha(window_text, 64 if is_dark else 50),
            outlineVariant=with_alpha(window_text, 36 if is_dark else 24),
            success=QColor("#4ADE80" if is_dark else "#16A34A"),
            warning=QColor("#FBBF24" if is_dark else "#D97706"),
            danger=QColor("#E5484D" if is_dark else "#D92D20"),
        )

    @staticmethod
    def currentTokens() -> ArreraThemeTokens:
        """Copie des tokens actifs ; ne crée pas le singleton s'il n'existe pas."""
        if Arrera_Theme._instance is not None:
            return _copy_tokens(Arrera_Theme._instance.tokens())
        return Arrera_Theme.tokensForPalette(QApplication.palette())

    # --- Tokens (à ne pas modifier : références internes, constantes en C++) ---

    def tokens(self) -> ArreraThemeTokens:
        return self._activeTokens

    def lightTokens(self) -> ArreraThemeTokens:
        return self._lightTokens

    def darkTokens(self) -> ArreraThemeTokens:
        return self._darkTokens

    # --- Chargement ---

    @Slot(str, result=bool)
    def setTheme(self, themeNameOrPath: str) -> bool:
        """Charge un thème embarqué (par son nom) ou un fichier JSON (par son chemin)."""
        if not self.loadThemeFromJson(self._resolveThemePath(themeNameOrPath)):
            return False

        self._currentThemeName = themeNameOrPath
        self._saveSettings()
        self.themeChanged.emit(self._currentThemeName)
        return True

    @staticmethod
    def _resolveThemePath(themeNameOrPath: str) -> str:
        if themeNameOrPath.lower().endswith(".json") or QFileInfo.exists(themeNameOrPath):
            return themeNameOrPath
        return f"{_RESOURCE_PREFIX}theme_{themeNameOrPath}.json"

    @staticmethod
    def _readThemeFile(filePath: str) -> bytes | None:
        if filePath.startswith(_RESOURCE_PREFIX):
            name = filePath.removeprefix(_RESOURCE_PREFIX)
            try:
                return (files("arrera_qt") / "theme" / name).read_bytes()
            except (OSError, ValueError):
                return None

        file = QFile(filePath)
        if not file.open(QIODevice.OpenModeFlag.ReadOnly | QIODevice.OpenModeFlag.Text):
            return None
        data = file.readAll().data()
        file.close()
        return data

    def loadThemeFromJson(self, filePath: str) -> bool:
        """Charge un JSON de thème ; renvoie False sans rien changer s'il est invalide."""
        data = self._readThemeFile(filePath)
        if data is None:
            return False

        error = QJsonParseError()
        document = QJsonDocument.fromJson(data, error)
        if error.error != QJsonParseError.ParseError.NoError or not document.isObject():
            return False

        self._setupDefaultPalettes()
        root = document.object()

        if isinstance(root.get("light"), dict):
            self._lightTokens = self._parseSection(root, root["light"], self._lightPalette)
        if isinstance(root.get("dark"), dict):
            self._darkTokens = self._parseSection(root, root["dark"], self._darkPalette)

        self._currentThemeName = filePath

        # Réapplique le mode actuel (Auto / Light / Dark) avec les nouvelles couleurs.
        self.applyTheme(self.activeColorScheme())
        return True

    def _parseSection(self, root: dict, section: dict, palette: QPalette) -> ArreraThemeTokens:
        """Complète la palette et renvoie ses tokens : palette, puis racine, puis section."""
        self._parsePaletteFromJson(section, palette)
        tokens = self.tokensForPalette(palette)
        for source in (root, section):
            if isinstance(source.get("tokens"), dict):
                self._parseTokensFromJson(source["tokens"], tokens)
        return tokens

    @staticmethod
    def _parsePaletteFromJson(section: dict, palette: QPalette) -> None:
        for key, role in _PALETTE_ROLES.items():
            value = section.get(key)
            if isinstance(value, str) and (color := QColor(value)).isValid():
                palette.setColor(role, color)

    @staticmethod
    def _parseTokensFromJson(section: dict, tokens: ArreraThemeTokens) -> None:
        for key in _COLOR_TOKENS:
            value = section.get(key)
            if isinstance(value, str) and (color := QColor(value)).isValid():
                setattr(tokens, key, color)

        for key in _INT_TOKENS:
            value = section.get(key)
            # Un booléen JSON n'est pas un nombre, alors que bool hérite de int en Python.
            if isinstance(value, int | float) and not isinstance(value, bool):
                setattr(tokens, key, max(0, _json_to_int(value)))

    # --- Application ---

    def applyTheme(self, scheme: Qt.ColorScheme) -> None:
        """Applique la palette du schéma ; tout ce qui n'est pas sombre est traité comme clair."""
        is_dark = scheme == Qt.ColorScheme.Dark
        palette = self._darkPalette if is_dark else self._lightPalette
        self._activeTokens = self._darkTokens if is_dark else self._lightTokens

        QApplication.setPalette(palette)
        for widget in QApplication.topLevelWidgets():
            widget.setPalette(palette)
        for widget in QApplication.allWidgets():
            widget.update()

        self.colorSchemeChanged.emit(scheme)

    @Slot(object)
    def setThemeMode(self, mode: ThemeMode) -> None:
        mode = self.ThemeMode(mode)
        if self._themeMode == mode:
            return

        self._themeMode = mode
        self.applyTheme(self.activeColorScheme())
        self._saveSettings()
        self.themeModeChanged.emit(self._themeMode)

    def _get_theme_mode(self) -> ThemeMode:
        return self._themeMode

    def _get_current_theme(self) -> str:
        return self._currentThemeName

    currentTheme = AProperty(str, _get_current_theme, notify=themeChanged)
    themeMode = AProperty(int, _get_theme_mode, setThemeMode, notify=themeModeChanged)

    def activeColorScheme(self) -> Qt.ColorScheme:
        """Schéma imposé par le mode, ou celui du système en mode Auto."""
        if self._themeMode == self.ThemeMode.Light:
            return Qt.ColorScheme.Light
        if self._themeMode == self.ThemeMode.Dark:
            return Qt.ColorScheme.Dark
        return QApplication.styleHints().colorScheme()

    def setAutoSystemThemeTracking(self, enable: bool) -> None:
        """Suit le système, ou fige le schéma actuellement affiché."""
        if enable:
            self.setThemeMode(self.ThemeMode.Auto)
        elif self.activeColorScheme() == Qt.ColorScheme.Dark:
            self.setThemeMode(self.ThemeMode.Dark)
        else:
            self.setThemeMode(self.ThemeMode.Light)

    @Slot(Qt.ColorScheme)
    def onSystemColorSchemeChanged(self, scheme: Qt.ColorScheme) -> None:
        if self._themeMode == self.ThemeMode.Auto:
            self.applyTheme(scheme)

    # --- Persistance (format commun avec la version C++) ---

    def setPersistenceEnabled(self, enable: bool, settingsGroup: str = "ArreraTheme") -> None:
        """Active la sauvegarde dans QSettings et restaure aussitôt le thème enregistré."""
        self._persistenceEnabled = enable
        if settingsGroup:
            self._settingsGroup = settingsGroup
        if enable:
            self.restoreSavedTheme()

    def isPersistenceEnabled(self) -> bool:
        return self._persistenceEnabled

    def restoreSavedTheme(self) -> None:
        settings = QSettings()
        settings.beginGroup(self._settingsGroup)
        if settings.contains("mode"):
            # Certains formats renvoient une chaîne : la conversion est faite par Qt.
            saved_mode = settings.value("mode", 0, type=int)
            if saved_mode in tuple(self.ThemeMode):
                self._themeMode = self.ThemeMode(saved_mode)
        saved_theme = settings.value("theme", "", type=str)
        settings.endGroup()

        if saved_theme and self.setTheme(saved_theme):
            self.themeModeChanged.emit(self._themeMode)
        else:
            self.applyTheme(self.activeColorScheme())

    def _saveSettings(self) -> None:
        if not self._persistenceEnabled:
            return

        settings = QSettings()
        settings.beginGroup(self._settingsGroup)
        settings.setValue("theme", self._currentThemeName)
        settings.setValue("mode", int(self._themeMode))
        settings.endGroup()

    # --- Palettes par défaut ---

    def _setupDefaultPalettes(self) -> None:
        self._darkPalette = QPalette()
        self._lightPalette = QPalette()
        self._parsePaletteFromJson(_DEFAULT_DARK, self._darkPalette)
        self._parsePaletteFromJson(_DEFAULT_LIGHT, self._lightPalette)
        self._lightPalette.setColor(QPalette.ColorRole.PlaceholderText, QColor(14, 23, 38, 140))

        self._darkTokens = self.tokensForPalette(self._darkPalette)
        self._lightTokens = self.tokensForPalette(self._lightPalette)
