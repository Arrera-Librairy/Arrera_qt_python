"""Scènes des images de référence, équivalentes à celles de tools/golden/main.cpp."""

from collections.abc import Callable, Iterator

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QEnterEvent, QIcon, QImage, QMouseEvent, QPixmap
from PySide6.QtWidgets import QAbstractButton, QApplication, QLineEdit, QWidget

from arrera_qt import AFrame, ALabel, ALineEdit, APushButton, AScrollArea, AScrollBar

Scene = tuple[str, QWidget, QSize | None, Callable[[], None] | None]


def hover(widget: QWidget) -> None:
    widget.setAttribute(Qt.WidgetAttribute.WA_UnderMouse)
    center = QRectF(widget.rect()).center()
    event = QEnterEvent(center, center, QPointF(widget.mapToGlobal(center)))
    QApplication.sendEvent(widget, event)


def press(widget: QWidget) -> None:
    hover(widget)
    center = QRectF(widget.rect()).center()
    event = QMouseEvent(
        QEvent.Type.MouseButtonPress,
        center,
        QPointF(widget.mapToGlobal(center)),
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(widget, event)


def render(widget: QWidget, size: QSize | None, state: Callable[[], None] | None) -> QImage:
    host = QWidget()
    host.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    widget.setParent(host)
    size = size or widget.sizeHint()
    widget.setGeometry(QRect(QPoint(6, 6), size))
    host.resize(size + QSize(12, 12))
    host.move(300, 300)  # loin du curseur, sinon tout serait survolé
    host.setFocus()
    host.show()
    host.activateWindow()
    QApplication.processEvents()
    if state:
        state()
    QApplication.processEvents()
    return host.grab().toImage()


def sample_icon() -> QIcon:
    pixmap = QPixmap(18, 18)
    pixmap.fill(QColor(200, 60, 20))
    return QIcon(pixmap)


def scroll_bars() -> Iterator[Scene]:
    vertical, horizontal = Qt.Orientation.Vertical, Qt.Orientation.Horizontal

    def bar(orientation, value, page=20):
        w = AScrollBar(orientation)
        w.setRange(0, 100)
        w.setPageStep(page)
        w.setValue(value)
        return w

    v, h = QSize(10, 120), QSize(120, 10)
    yield "scrollbar_vertical", bar(vertical, 30), v, None
    yield "scrollbar_horizontal", bar(horizontal, 30), h, None
    yield "scrollbar_end", bar(vertical, 100), v, None
    yield "scrollbar_min_handle", bar(vertical, 50, 1), v, None
    yield "scrollbar_tiny", bar(vertical, 50), QSize(10, 20), None
    w = bar(vertical, 50)
    yield "scrollbar_hover", w, v, lambda: hover(w)
    p = bar(horizontal, 50)
    yield "scrollbar_pressed", p, h, lambda: press(p)
    d = bar(vertical, 30)
    d.setEnabled(False)
    yield "scrollbar_disabled", d, v, None


def scroll_areas() -> Iterator[Scene]:
    area = AScrollArea()
    content = AFrame()
    content.setMinimumSize(300, 260)
    area.setWidget(content)
    yield "scrollarea", area, QSize(140, 110), lambda: area.verticalScrollBar().setValue(40)


def frames() -> Iterator[Scene]:
    size = QSize(90, 60)
    for style in AFrame.CardStyle:
        w = AFrame()
        w.setCardStyle(style)
        yield f"frame_{style.name.lower()}", w, size, None
        w = AFrame()
        w.setCardStyle(style)
        w.setCornerRadius(5)
        w.setBackgroundColor(QColor(30, 120, 200, 160))
        yield f"frame_{style.name.lower()}_custom", w, size, None


def labels() -> Iterator[Scene]:
    for typography in ALabel.Typography:
        yield f"label_{typography.name.lower()}", ALabel("Arrera Été", typography), None, None
    w = ALabel("Atténué")
    w.setMuted(True)
    yield "label_muted", w, None, None
    w = ALabel("Désactivé")
    w.setEnabled(False)
    yield "label_disabled", w, None, None


def buttons() -> Iterator[Scene]:
    for variant in APushButton.Variant:
        base = f"button_{variant.name.lower()}"

        def make(variant=variant):
            w = APushButton("Valider")
            w.setVariant(variant)
            return w

        yield base, make(), None, None
        w = make()
        yield f"{base}_hover", w, None, lambda w=w: hover(w)
        w = make()
        yield f"{base}_pressed", w, None, lambda w=w: press(w)
        w = make()
        yield f"{base}_focus", w, None, lambda w=w: w.setFocus(Qt.FocusReason.TabFocusReason)
        w = make()
        w.setEnabled(False)
        yield f"{base}_disabled", w, None, None
        w = make()
        w.setCheckable(True)
        w.setChecked(True)
        yield f"{base}_checked", w, None, None
        w = make()
        w.setBaseColor(QColor(20, 140, 90))
        yield f"{base}_base_color", w, None, None

    yield "button_icon_text", APushButton(sample_icon(), "Icône"), None, None
    yield "button_icon_only", APushButton(sample_icon(), ""), None, None
    w = APushButton(sample_icon(), "Icône")
    w.setEnabled(False)
    yield "button_icon_disabled", w, None, None
    w = APushButton("Rayon")
    w.setCornerRadius(7)
    yield "button_radius", w, QSize(121, 45), None
    yield "button_narrow", APushButton("Texte trop long"), QSize(60, 40), None


def line_edits() -> Iterator[Scene]:
    password = QLineEdit.EchoMode.Password

    def make(text="Bonjour"):
        w = ALineEdit("Votre nom")
        w.setText(text)
        return w

    def visible_action(w):
        return next(b for b in w.findChildren(QAbstractButton) if b.isVisible())

    yield "lineedit", make(), None, None
    yield "lineedit_placeholder", make(""), None, None
    w = make()
    yield "lineedit_hover", w, None, lambda w=w: hover(w)
    w = make()
    yield "lineedit_focus", w, None, lambda w=w: w.setFocus()
    w = make()
    w.setError(True)
    yield "lineedit_error", w, None, None
    w = make()
    w.setEnabled(False)
    yield "lineedit_disabled", w, None, None
    w = make("")
    w.setEnabled(False)
    yield "lineedit_disabled_placeholder", w, None, None
    w = make()
    w.setEchoMode(password)
    yield "lineedit_password", w, None, None
    w = make()
    w.setEchoMode(password)
    yield "lineedit_password_visible", w, None, lambda w=w: visible_action(w).click()
    w = make()
    w.setClearButtonEnabled(True)
    yield "lineedit_clear", w, None, None
    w = make()
    w.setClearButtonEnabled(True)
    yield "lineedit_clear_hover", w, None, lambda w=w: hover(visible_action(w))
    w = make()
    w.setClearButtonEnabled(True)
    w.setEchoMode(password)
    yield "lineedit_password_clear", w, QSize(200, 47), None
    w = make()
    w.setCornerRadius(30)
    yield "lineedit_radius", w, None, None
    w = make()
    w.setFocus()
    yield "lineedit_selection", w, None, lambda w=w: (w.setFocus(), w.selectAll())


def all_scenes() -> Iterator[Scene]:
    for group in (scroll_bars, scroll_areas, frames, labels, buttons, line_edits):
        yield from group()
