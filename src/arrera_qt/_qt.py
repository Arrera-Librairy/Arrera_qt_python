"""Primitives internes partagées. Ne pas exporter."""
from __future__ import annotations

import math

from PySide6.QtCore import Property, Qt
from PySide6.QtGui import QColor


class AProperty(Property):
    """Q_PROPERTY dont le nom reste appelable : w.cornerRadius() ET w.property("cornerRadius")."""

    def __init__(self, type_, fget, fset=None, **kwargs):
        super().__init__(type_, fget, fset, **kwargs)
        self._py_getter = fget

    def __get__(self, obj, owner=None):
        if obj is None:
            return self
        return self._py_getter.__get__(obj, owner)


def q_round(value: float) -> int:
    """qRound : demi vers l'extérieur (round() de Python arrondit au pair)."""
    return int(math.floor(value + 0.5)) if value >= 0 else -int(math.floor(-value + 0.5))


def q_bound(low, value, high):
    return max(low, min(value, high))


def with_alpha(color: QColor, alpha: int) -> QColor:
    result = QColor(color)
    result.setAlpha(q_bound(0, alpha, 255))
    return result


def transparent() -> QColor:
    return QColor(Qt.GlobalColor.transparent)


def blend_colors(base: QColor, overlay: QColor, ratio: float) -> QColor:
    r = q_bound(0.0, ratio, 1.0)
    inv = 1.0 - r
    return QColor.fromRgbF(
        base.redF() * inv + overlay.redF() * r,
        base.greenF() * inv + overlay.greenF() * r,
        base.blueF() * inv + overlay.blueF() * r,
        base.alphaF() * inv + overlay.alphaF() * r,
    )


KEYBOARD_FOCUS_REASONS = frozenset({
    Qt.FocusReason.TabFocusReason,
    Qt.FocusReason.BacktabFocusReason,
    Qt.FocusReason.ShortcutFocusReason,
})
