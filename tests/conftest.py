"""Fixtures communes : application unique et détection des erreurs silencieuses."""

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# Simple avis de lenteur, émis ou non selon la machine (police par défaut absente sur macOS).
os.environ.setdefault("QT_LOGGING_RULES", "qt.qpa.fonts.warning=false")

import pytest
import shiboken6
from PySide6.QtCore import QCoreApplication, QSettings, qInstallMessageHandler
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication

from arrera_qt import Arrera_Theme

# Limites de l'affichage « offscreen » (taille minimale d'une fenêtre, ouverture d'une popup).
OFFSCREEN_NOTICES = {
    f"This plugin does not support {feature}"
    for feature in ("propagateSizeHints()", "raise()", "grabbing the keyboard")
}


@pytest.fixture(scope="session")
def qapp():
    yield QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def no_silent_errors(monkeypatch):
    """Échoue si une surcharge Qt lève une exception ou si Qt affiche un message.

    Un test qui attend un message le retire de la liste fournie par la fixture.
    """
    errors: list[str] = []
    monkeypatch.setattr(sys, "excepthook", lambda _t, exc, _tb: errors.append(repr(exc)))
    monkeypatch.setattr(sys, "unraisablehook", lambda info: errors.append(repr(info.exc_value)))
    previous = qInstallMessageHandler(lambda _type, _context, message: errors.append(message))
    yield errors
    qInstallMessageHandler(previous)
    errors[:] = [e for e in errors if e not in OFFSCREEN_NOTICES]
    assert not errors, f"Erreurs ou messages Qt inattendus : {errors}"


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path):
    """Redirige QSettings vers un dossier temporaire, jamais vers les réglages réels."""
    QCoreApplication.setOrganizationName("ArreraTests")
    QCoreApplication.setApplicationName("ArreraTests")
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    for scope in (QSettings.Scope.UserScope, QSettings.Scope.SystemScope):
        QSettings.setPath(QSettings.Format.IniFormat, scope, str(tmp_path))
    assert QSettings().fileName().startswith(str(tmp_path))


@pytest.fixture(autouse=True)
def fresh_theme():
    """Supprime le singleton du thème après chaque test."""
    yield
    if Arrera_Theme._instance is not None:
        shiboken6.delete(Arrera_Theme._instance)
    assert Arrera_Theme._instance is None
    if QApplication.instance() is not None:
        QApplication.setPalette(QPalette())
