"""Calendrier d'un mois, avec un point sous les jours signalés."""

from __future__ import annotations

import datetime
from collections.abc import Iterable

import shiboken6
from PySide6.QtCore import QDate, QEvent, QLocale, QPointF, QRectF, QSize, Qt, Signal, Slot
from PySide6.QtGui import QFont, QFontMetrics, QPainter, QPalette, QPen
from PySide6.QtWidgets import QWidget

from arrera_qt._qt import KEYBOARD_FOCUS_REASONS, AProperty, with_alpha
from arrera_qt.arrera_theme import Arrera_Theme

_COLUMNS = 7
_MARGIN = 12.0
_HEADER_HEIGHT = 40.0
_WEEKDAYS_HEIGHT = 28.0
_GRID_TOP = _MARGIN + _HEADER_HEIGHT + _WEEKDAYS_HEIGHT
_BUTTON_SIZE = 34.0
_MAX_DAY_SIZE = 56.0
_DOT_SIZE = 5.0

# Élément sous la souris : un jour (1 à 31) ou l'une de ces valeurs.
_NO_TARGET, _PREVIOUS_BUTTON, _NEXT_BUTTON = 0, -1, -2


def _first_of_month(date: QDate) -> QDate:
    return QDate(date.year(), date.month(), 1)


class ACalendar(QWidget):
    """Les dates peuvent être données en QDate ou en datetime.date ; elles sont rendues en QDate."""

    selectedDateChanged = Signal(QDate)
    # Choix de l'utilisateur, même si le jour était déjà choisi.
    dateSelected = Signal(QDate)
    monthChanged = Signal(int, int)

    def __init__(self, parent=None):
        self._selectedDate = QDate.currentDate()
        self._month = _first_of_month(self._selectedDate)
        self._markedDates: list[QDate] = []
        self._hovered = _NO_TARGET
        self._pressed = _NO_TARGET
        self._showFocusRing = False
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def _get_selected_date(self) -> QDate:
        """Date nulle si aucun jour n'est choisi."""
        return QDate(self._selectedDate)

    def displayedMonth(self) -> QDate:
        """Premier jour du mois affiché."""
        return QDate(self._month)

    def markedDates(self) -> list[QDate]:
        return [QDate(date) for date in self._markedDates]

    def setMarkedDates(self, dates: Iterable[QDate | datetime.date]) -> None:
        """Jours signalés par un point."""
        self._markedDates = [QDate(date) for date in dates]
        self.update()

    @Slot(QDate)
    def setSelectedDate(self, date: QDate | datetime.date) -> None:
        """Choisit ce jour et affiche son mois. Une date nulle retire le choix."""
        date = QDate(date)
        changed = date != self._selectedDate
        self._selectedDate = date
        self.update()

        # Une fonction reliée à ces signaux peut supprimer le widget.
        self.setDisplayedMonth(date)
        if changed and shiboken6.isValid(self):
            self.selectedDateChanged.emit(QDate(date))

    selectedDate = AProperty(QDate, _get_selected_date, setSelectedDate, notify=selectedDateChanged)

    @Slot(QDate)
    def setDisplayedMonth(self, date: QDate | datetime.date) -> None:
        date = QDate(date)
        if not date.isValid() or _first_of_month(date) == self._month:
            return
        self._month = _first_of_month(date)
        if self._hovered > 0:
            self._setHovered(_NO_TARGET)
        self.update()
        self.monthChanged.emit(self._month.year(), self._month.month())

    @Slot()
    def showPreviousMonth(self) -> None:
        self.setDisplayedMonth(self._month.addMonths(-1))

    @Slot()
    def showNextMonth(self) -> None:
        self.setDisplayedMonth(self._month.addMonths(1))

    def _selectByUser(self, date: QDate) -> None:
        self.setSelectedDate(date)
        if shiboken6.isValid(self):
            self.dateSelected.emit(QDate(date))

    def _columnWidth(self) -> float:
        return (self.width() - _MARGIN * 2.0) / _COLUMNS

    def _firstColumn(self) -> int:
        return self._month.dayOfWeek() - 1  # la semaine commence le lundi

    def _buttonCenter(self, target: int) -> QPointF:
        offset = _MARGIN + self._columnWidth() / 2.0
        x = offset if target == _PREVIOUS_BUTTON else self.width() - offset
        return QPointF(x, _MARGIN + _HEADER_HEIGHT / 2.0)

    def _dayRect(self, day: int) -> QRectF:
        row, column = divmod(self._firstColumn() + day - 1, _COLUMNS)
        rows = (self._firstColumn() + self._month.daysInMonth() + _COLUMNS - 1) // _COLUMNS
        width = self._columnWidth()
        height = (self.height() - _GRID_TOP - _MARGIN) / rows
        return QRectF(_MARGIN + column * width, _GRID_TOP + row * height, width, height)

    def _targetAt(self, pos: QPointF) -> int:
        for button in (_PREVIOUS_BUTTON, _NEXT_BUTTON):
            delta = pos - self._buttonCenter(button)
            if max(abs(delta.x()), abs(delta.y())) <= _BUTTON_SIZE / 2.0:
                return button
        for day in range(1, self._month.daysInMonth() + 1):
            if self._dayRect(day).contains(pos):
                return day
        return _NO_TARGET

    def _setHovered(self, target: int) -> None:
        if target == self._hovered:
            return
        self._hovered = target
        if target == _NO_TARGET:
            self.unsetCursor()
        else:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update()

    def mouseMoveEvent(self, event):
        if self.isEnabled():
            self._setHovered(self._targetAt(event.position()))
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        self._pressed = self._targetAt(event.position())
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            super().mouseReleaseEvent(event)
            return
        target = self._targetAt(event.position())
        clicked = target != _NO_TARGET and target == self._pressed
        self._pressed = _NO_TARGET
        self.update()
        if not clicked:
            return
        # Rien après ces appels : une fonction reliée peut supprimer le widget.
        if target == _PREVIOUS_BUTTON:
            self.showPreviousMonth()
        elif target == _NEXT_BUTTON:
            self.showNextMonth()
        else:
            self._selectByUser(self._month.addDays(target - 1))

    def leaveEvent(self, event):
        self._setHovered(_NO_TARGET)
        super().leaveEvent(event)

    def keyPressEvent(self, event):
        # Sans jour choisi dans le mois affiché, la première touche choisit le premier du mois.
        selected, month = self._selectedDate, self._month
        visible = selected.isValid() and _first_of_month(selected) == month
        date = selected if visible else month
        keys = Qt.Key
        steps = {
            keys.Key_Left: -1,
            keys.Key_Right: 1,
            keys.Key_Up: -_COLUMNS,
            keys.Key_Down: _COLUMNS,
        }
        match event.key():
            case key if key in steps:
                date = date.addDays(steps[key]) if visible else date
            case keys.Key_PageUp:
                date = date.addMonths(-1)
            case keys.Key_PageDown:
                date = date.addMonths(1)
            case keys.Key_Home:
                date = month
            case keys.Key_End:
                date = month.addDays(month.daysInMonth() - 1)
            case _:
                super().keyPressEvent(event)
                return
        self._selectByUser(date)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self._showFocusRing = event.reason() in KEYBOARD_FOCUS_REASONS
        self.update()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self._showFocusRing = False
        self.update()

    def changeEvent(self, event):
        super().changeEvent(event)
        match event.type():
            case QEvent.Type.EnabledChange:
                self._pressed = _NO_TARGET
                self._setHovered(_NO_TARGET)
                self.update()
            case QEvent.Type.PaletteChange | QEvent.Type.FontChange | QEvent.Type.LocaleChange:
                self.update()

    def sizeHint(self) -> QSize:
        return QSize(320, 344)

    def minimumSizeHint(self) -> QSize:
        return QSize(248, 284)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            tokens = Arrera_Theme.currentTokens()
            window_text = self.palette().color(QPalette.ColorRole.WindowText)
            highlight = self.palette().color(QPalette.ColorRole.Highlight)
            highlighted_text = self.palette().color(QPalette.ColorRole.HighlightedText)
            enabled = self.isEnabled()
            text_color = window_text if enabled else with_alpha(window_text, 97)
            accent = highlight if enabled else with_alpha(window_text, 60)
            no_pen, no_brush = Qt.PenStyle.NoPen, Qt.BrushStyle.NoBrush
            center_flag = Qt.AlignmentFlag.AlignCenter

            def overlay(target):
                return with_alpha(window_text, 32 if self._pressed == target else 18)

            # 1. Carte
            card = QRectF(self.rect())
            radius = tokens.radiusLarge
            painter.setPen(no_pen)
            painter.setBrush(tokens.surfaceContainer)
            painter.drawRoundedRect(card, radius, radius)
            if self._showFocusRing and self.hasFocus() and enabled:
                painter.setBrush(no_brush)
                painter.setPen(QPen(with_alpha(highlight, 195), 2.0))
                painter.drawRoundedRect(
                    card.adjusted(1.0, 1.0, -1.0, -1.0), radius - 1.0, radius - 1.0
                )

            # 2. Flèches
            for button in (_PREVIOUS_BUTTON, _NEXT_BUTTON):
                center = self._buttonCenter(button)
                if self._hovered == button:
                    painter.setPen(no_pen)
                    painter.setBrush(overlay(button))
                    painter.drawEllipse(center, _BUTTON_SIZE / 2.0, _BUTTON_SIZE / 2.0)
                dx = 2.5 if button == _PREVIOUS_BUTTON else -2.5
                painter.setBrush(no_brush)
                painter.setPen(
                    QPen(
                        text_color,
                        2.0,
                        Qt.PenStyle.SolidLine,
                        Qt.PenCapStyle.RoundCap,
                        Qt.PenJoinStyle.RoundJoin,
                    )
                )
                painter.drawPolyline(
                    [
                        center + QPointF(dx, -5.0),
                        center + QPointF(-dx, 0.0),
                        center + QPointF(dx, 5),
                    ]
                )

            # 3. Mois et année
            title_font = QFont(self.font())
            title_font.setWeight(QFont.Weight.Bold)
            painter.setFont(title_font)
            painter.setPen(text_color)
            name = self.locale().standaloneMonthName(self._month.month())
            title = f"{name[:1].upper()}{name[1:]} {self._month.year()}"
            left = self._buttonCenter(_PREVIOUS_BUTTON).x() + _BUTTON_SIZE / 2.0
            title_rect = QRectF(left, _MARGIN, self.width() - left * 2.0, _HEADER_HEIGHT)
            title = QFontMetrics(title_font).elidedText(
                title, Qt.TextElideMode.ElideRight, int(title_rect.width())
            )
            painter.drawText(title_rect, center_flag, title)

            # 4. Initiales des jours
            painter.setFont(self.font())
            painter.setPen(with_alpha(window_text, 165 if enabled else 97))
            width = self._columnWidth()
            for column in range(_COLUMNS):
                cell = QRectF(
                    _MARGIN + column * width, _MARGIN + _HEADER_HEIGHT, width, _WEEKDAYS_HEIGHT
                )
                name = self.locale().standaloneDayName(column + 1, QLocale.FormatType.NarrowFormat)
                painter.drawText(cell, center_flag, name.upper())

            # 5. Jours
            day_font = QFont(self.font())
            day_font.setWeight(QFont.Weight.DemiBold)
            painter.setFont(day_font)
            today = QDate.currentDate()
            for day in range(1, self._month.daysInMonth() + 1):
                date = self._month.addDays(day - 1)
                cell = self._dayRect(day)
                radius = min(_MAX_DAY_SIZE, min(cell.width(), cell.height()) - 2.0) / 2.0
                selected = date == self._selectedDate
                on_accent = selected and enabled

                painter.setPen(no_pen)
                if selected:
                    painter.setBrush(accent)
                    painter.drawEllipse(cell.center(), radius, radius)
                elif date == today:
                    painter.setBrush(with_alpha(accent, 40))
                    painter.drawEllipse(cell.center(), radius, radius)
                if self._hovered == day and not selected:
                    painter.setBrush(overlay(day))
                    painter.drawEllipse(cell.center(), radius, radius)
                if date in self._markedDates:
                    painter.setBrush(highlighted_text if on_accent else accent)
                    dot = cell.center() + QPointF(0.0, radius * 0.72)
                    painter.drawEllipse(dot, _DOT_SIZE / 2.0, _DOT_SIZE / 2.0)
                painter.setPen(highlighted_text if on_accent else text_color)
                painter.drawText(cell, center_flag, str(day))
