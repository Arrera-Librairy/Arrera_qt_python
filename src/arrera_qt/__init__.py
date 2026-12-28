"""Arrera Qt pour Python : portage PySide6 de la bibliothèque C++ Arrera Qt."""

from arrera_qt.arrera_theme import Arrera_Theme, ArreraThemeTokens

__all__ = ["ArreraThemeTokens", "Arrera_Theme"]

# Version C++ portée ; un correctif propre au Python ajoute « .postN ».
__version__ = "1.1.2"
