"""Comportement d'ACalendar. Son rendu est comparé au C++ dans test_golden.py."""

import datetime

import pytest
import shiboken6
from PySide6.QtCore import QDate, QLocale, QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from arrera_qt import ACalendar

pytestmark = pytest.mark.usefixtures("qapp")

LEFT = Qt.MouseButton.LeftButton
PREVIOUS, NEXT = QPoint(33, 32), QPoint(287, 32)


@pytest.fixture
def calendar():
    widget = ACalendar()
    widget.setSelectedDate(QDate(2026, 12, 30))
    widget.resize(320, 344)
    widget.move(300, 300)
    widget.show()
    QApplication.processEvents()
    return widget


def record(signal):
    received = []
    signal.connect(lambda *args: received.append(args))
    return received


def click_day(widget, day):
    QTest.mouseClick(widget, LEFT, pos=widget._dayRect(day).center().toPoint())


def test_starts_on_today():
    widget = ACalendar()
    today = QDate.currentDate()
    assert widget.selectedDate() == widget.property("selectedDate") == today
    assert widget.displayedMonth() == QDate(today.year(), today.month(), 1)
    assert widget.markedDates() == []


def test_click_selects_a_day(calendar):
    changed, selected = record(calendar.selectedDateChanged), record(calendar.dateSelected)
    months = record(calendar.monthChanged)
    click_day(calendar, 9)
    click_day(calendar, 9)
    day = QDate(2026, 12, 9)
    assert calendar.selectedDate() == day
    assert changed == [(day,)]
    assert selected == [(day,), (day,)]
    assert months == []


def test_ignored_clicks(calendar):
    selected = record(calendar.dateSelected)
    first, second = (calendar._dayRect(day).center().toPoint() for day in (9, 10))
    QTest.mousePress(calendar, LEFT, pos=first)
    QTest.mouseRelease(calendar, LEFT, pos=second)
    QTest.mouseClick(calendar, Qt.MouseButton.RightButton, pos=first)
    # Le 1er décembre 2026 est un mardi : la case du lundi est vide.
    empty = calendar._dayRect(1).center().toPoint() - QPoint(42, 0)
    QTest.mouseClick(calendar, LEFT, pos=empty)
    calendar.setEnabled(False)
    QTest.mouseClick(calendar.windowHandle(), LEFT, pos=first)
    assert selected == []


def test_arrows_change_month_only(calendar):
    months, selected = record(calendar.monthChanged), record(calendar.selectedDateChanged)
    QTest.mouseClick(calendar, LEFT, pos=NEXT)
    QTest.mouseClick(calendar, LEFT, pos=PREVIOUS)
    QTest.mouseClick(calendar, LEFT, pos=PREVIOUS)
    assert months == [(2027, 1), (2026, 12), (2026, 11)]
    assert calendar.displayedMonth() == QDate(2026, 11, 1)
    assert calendar.selectedDate() == QDate(2026, 12, 30)
    assert selected == []


def test_program_selection(calendar):
    changed, selected = record(calendar.selectedDateChanged), record(calendar.dateSelected)
    months = record(calendar.monthChanged)
    calendar.setSelectedDate(datetime.date(2027, 2, 14))
    calendar.setSelectedDate(QDate(2027, 2, 14))
    assert calendar.displayedMonth() == QDate(2027, 2, 1)
    calendar.setSelectedDate(QDate())
    assert calendar.selectedDate().isNull()
    assert calendar.displayedMonth() == QDate(2027, 2, 1)
    assert changed == [(QDate(2027, 2, 14),), (QDate(),)]
    assert months == [(2027, 2)]
    assert selected == []
    assert calendar.setProperty("selectedDate", QDate(2026, 1, 2))
    assert calendar.selectedDate() == QDate(2026, 1, 2)
    calendar.setDisplayedMonth(QDate())
    assert calendar.displayedMonth() == QDate(2026, 1, 1)


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        (Qt.Key.Key_Left, QDate(2026, 12, 29)),
        (Qt.Key.Key_Right, QDate(2026, 12, 31)),
        (Qt.Key.Key_Up, QDate(2026, 12, 23)),
        (Qt.Key.Key_Down, QDate(2027, 1, 6)),
        (Qt.Key.Key_PageUp, QDate(2026, 11, 30)),
        (Qt.Key.Key_PageDown, QDate(2027, 1, 30)),
        (Qt.Key.Key_Home, QDate(2026, 12, 1)),
        (Qt.Key.Key_End, QDate(2026, 12, 31)),
    ],
)
def test_keyboard(calendar, key, expected):
    selected = record(calendar.dateSelected)
    QTest.keyClick(calendar, key)
    assert calendar.selectedDate() == expected
    assert calendar.displayedMonth() == QDate(expected.year(), expected.month(), 1)
    assert selected == [(expected,)]


def test_keyboard_starts_in_displayed_month(calendar):
    calendar.showNextMonth()
    QTest.keyClick(calendar, Qt.Key.Key_Right)
    assert calendar.selectedDate() == QDate(2027, 1, 1)
    QTest.keyClick(calendar, Qt.Key.Key_Right)
    assert calendar.selectedDate() == QDate(2027, 1, 2)


def test_every_day_is_in_its_cell(calendar):
    for month in range(1, 13):
        calendar.setDisplayedMonth(QDate(2026, month, 1))
        for day in range(1, QDate(2026, month, 1).daysInMonth() + 1):
            rect = calendar._dayRect(day)
            assert calendar._targetAt(rect.center()) == day
            column = int((rect.center().x() - 12) / calendar._columnWidth())
            assert column == QDate(2026, month, day).dayOfWeek() - 1
            assert rect.bottom() <= calendar.height() - 12 + 1e-6


def test_hover(calendar):
    # Un test précédent a pu laisser la souris sur le jour visé : elle ne bougerait pas.
    QTest.mouseMove(calendar, QPoint(1, 1))
    QTest.mouseMove(calendar, calendar._dayRect(9).center().toPoint())
    assert calendar.cursor().shape() == Qt.CursorShape.PointingHandCursor
    QTest.mouseMove(calendar, QPoint(160, 64))
    assert calendar.cursor().shape() == Qt.CursorShape.ArrowCursor


def test_marked_dates(calendar):
    def image():
        return calendar.grab().toImage()

    before = image()
    dates = [QDate(2026, 12, 3), datetime.date(2026, 12, 30)]
    calendar.setMarkedDates(dates)
    assert calendar.markedDates() == [QDate(2026, 12, 3), QDate(2026, 12, 30)]
    assert image() != before
    calendar.setMarkedDates([QDate(2026, 11, 3)])  # un autre mois
    assert image() == before


def test_today_has_a_circle(calendar):
    """Les images de référence ne peuvent pas le montrer : il dépend de la date du test."""
    today = QDate.currentDate()
    calendar.setSelectedDate(QDate())
    calendar.setDisplayedMonth(today)

    def color(day):
        # À gauche du nombre, dans le rond.
        rect = calendar._dayRect(day)
        pos = rect.center() - rect.topLeft()
        point = rect.center().toPoint() - QPoint(int(min(pos.x(), pos.y())) - 5, 0)
        image = calendar.grab().toImage()
        return image.pixelColor(point * image.devicePixelRatio())

    other = 1 if today.day() > 1 else 2
    assert color(today.day()) != color(other)


def test_follows_locale(calendar):
    calendar.setLocale(QLocale(QLocale.Language.French))
    french = calendar.grab().toImage()
    calendar.setLocale(QLocale(QLocale.Language.English))
    assert calendar.grab().toImage() != french


@pytest.mark.parametrize("signal", ["selectedDateChanged", "dateSelected", "monthChanged"])
@pytest.mark.parametrize("use_keyboard", [True, False])
def test_deleted_by_its_own_signal(signal, use_keyboard):
    window = QWidget()
    calendar = ACalendar(window)
    calendar.setGeometry(0, 0, 320, 344)
    calendar.setSelectedDate(QDate(2026, 12, 30))
    window.show()
    getattr(calendar, signal).connect(lambda *_args: shiboken6.delete(window))
    if use_keyboard:
        QTest.keyPress(calendar, Qt.Key.Key_PageDown)
    else:
        pos = NEXT if signal == "monthChanged" else calendar._dayRect(9).center().toPoint()
        QTest.mouseClick(calendar, LEFT, pos=pos)
    assert not shiboken6.isValid(window)
