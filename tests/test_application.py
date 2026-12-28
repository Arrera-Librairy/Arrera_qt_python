"""Qt démarre dans l'environnement de test."""

from PySide6.QtWidgets import QWidget


def test_widget_can_be_rendered(qapp):
    widget = QWidget()
    widget.resize(20, 10)
    assert not widget.grab().isNull()
