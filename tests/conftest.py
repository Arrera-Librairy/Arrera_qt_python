"""Fixtures communes : application unique et détection des erreurs silencieuses."""

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import qInstallMessageHandler
from PySide6.QtWidgets import QApplication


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
    assert not errors, f"Erreurs ou messages Qt inattendus : {errors}"
