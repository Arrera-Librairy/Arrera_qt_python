"""Primitives internes de _qt.py."""

import pytest
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QColor

from arrera_qt._qt import AProperty, blend_colors, q_bound, q_round, transparent, with_alpha


@pytest.mark.parametrize(
    ("value", "expected"), [(0.5, 1), (1.5, 2), (2.5, 3), (-0.5, -1), (0.4, 0), (-1.4, -1)]
)
def test_q_round(value, expected):
    assert q_round(value) == expected


def test_q_bound():
    assert [q_bound(0, v, 10) for v in (-1, 5, 11)] == [0, 5, 10]


def test_with_alpha_leaves_input_unchanged():
    color = QColor(1, 2, 3)
    assert with_alpha(color, 40).getRgb() == (1, 2, 3, 40)
    assert with_alpha(color, 999).alpha() == 255
    assert color.alpha() == 255


def test_transparent():
    assert transparent().alpha() == 0


def test_blend_colors():
    black, white = QColor(0, 0, 0), QColor(255, 255, 255)
    assert blend_colors(black, white, 0.0) == black
    assert blend_colors(black, white, 2.0) == white
    assert blend_colors(black, white, 0.5).red() in (127, 128)


class _Sample(QObject):
    radiusChanged = Signal(int)

    def __init__(self):
        self._radius = 4
        super().__init__()

    def _get_radius(self):
        return self._radius

    def setRadius(self, radius):
        if radius != self._radius:
            self._radius = radius
            self.radiusChanged.emit(radius)

    radius = AProperty(int, _get_radius, setRadius, notify=radiusChanged)


def test_aproperty_is_callable_and_a_qt_property():
    sample = _Sample()
    received = []
    sample.radiusChanged.connect(received.append)
    assert sample.radius() == sample.property("radius") == 4
    assert sample.setProperty("radius", 9)
    assert sample.radius() == 9
    sample.setRadius(9)
    assert received == [9]
