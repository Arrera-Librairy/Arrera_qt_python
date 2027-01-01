"""Scènes des images de référence, équivalentes à celles de tools/golden/main.cpp."""

from collections.abc import Callable, Iterator

from PySide6.QtCore import (
    QDate,
    QEvent,
    QLocale,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
)
from PySide6.QtGui import QColor, QEnterEvent, QIcon, QImage, QMouseEvent, QPixmap
from PySide6.QtWidgets import QAbstractButton, QApplication, QLabel, QLineEdit, QToolButton, QWidget

from arrera_qt import (
    AApplicationBar,
    ACalendar,
    ACheckBox,
    AComboBox,
    AFrame,
    ALabel,
    ALineEdit,
    ANavButton,
    AProgressBar,
    APushButton,
    ARadioButton,
    AScrollArea,
    AScrollBar,
    ASearchBar,
    ASegmentedButton,
    ASettingRow,
    ASlider,
    ASpinBox,
    ASwitch,
    ATabWidget,
    AToast,
)

# (nom, widget, taille ou sizeHint, mise en état). Si la mise en état renvoie un QWidget,
# c'est lui qui est capturé, au lieu de la fenêtre hôte.
Scene = tuple[str, QWidget, QSize | None, Callable[[], object] | None]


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


def render(widget: QWidget, size: QSize | None, state: Callable[[], object] | None) -> QImage:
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
    target = state() if state else None
    QApplication.processEvents()
    return (target if isinstance(target, QWidget) else host).grab().toImage()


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


def visible_action(widget: QWidget) -> QAbstractButton:
    return next(b for b in widget.findChildren(QAbstractButton) if b.isVisible())


def toggles(cls, base: str) -> Iterator[Scene]:
    def make(checked):
        w = cls("Option")
        w.setChecked(checked)
        return w

    for checked in (False, True):
        name = f"{base}_{'on' if checked else 'off'}"
        yield name, make(checked), None, None
        w = make(checked)
        yield f"{name}_hover", w, None, lambda w=w: hover(w)
        w = make(checked)
        yield f"{name}_pressed", w, None, lambda w=w: press(w)
        w = make(checked)
        yield f"{name}_focus", w, None, lambda w=w: w.setFocus(Qt.FocusReason.TabFocusReason)
        w = make(checked)
        w.setEnabled(False)
        yield f"{name}_disabled", w, None, None
    w = cls()
    w.setChecked(True)
    yield f"{base}_no_text", w, None, None
    yield f"{base}_tall", make(True), QSize(130, 51), None


def switches_and_boxes() -> Iterator[Scene]:
    yield from toggles(ASwitch, "switch")
    yield from toggles(ACheckBox, "checkbox")
    yield from toggles(ARadioButton, "radio")

    s = ASwitch("Couleur")
    s.setActiveColor(QColor(20, 140, 90))
    s.setChecked(True)
    yield "switch_active_color", s, None, None
    for enabled in (True, False):
        w = ACheckBox("Partiel")
        w.setTristate(True)
        w.setCheckState(Qt.CheckState.PartiallyChecked)
        w.setEnabled(enabled)
        yield f"checkbox_partial{'' if enabled else '_disabled'}", w, None, None


def combo_boxes() -> Iterator[Scene]:
    def make():
        w = AComboBox()
        w.addItems(["Premier", "Deuxième choix", "Trois"])
        return w

    def open_popup(w):
        w.showPopup()
        return w.view().window()

    yield "combobox", make(), None, None
    yield "combobox_empty", AComboBox(), None, None
    w = make()
    yield "combobox_hover", w, None, lambda w=w: hover(w)
    w = make()
    yield "combobox_focus", w, None, lambda w=w: w.setFocus(Qt.FocusReason.TabFocusReason)
    w = make()
    w.setEnabled(False)
    yield "combobox_disabled", w, None, None
    w = make()
    w.setCornerRadius(3)
    w.setCurrentIndex(1)
    yield "combobox_radius_elided", w, QSize(110, 47), None
    for enabled in (True, False):
        w = AComboBox()
        w.addItem(sample_icon(), "Icône")
        w.setEnabled(enabled)
        yield f"combobox_icon{'' if enabled else '_disabled'}", w, None, None
    w = make()
    yield "combobox_open", w, None, lambda w=w: w.showPopup()
    w = make()
    w.setCurrentIndex(1)
    yield "combobox_popup", w, None, lambda w=w: open_popup(w)
    w = make()
    w.insertSeparator(1)
    w.setItemIcon(0, sample_icon())
    yield "combobox_popup_separator", w, None, lambda w=w: open_popup(w)
    w = AComboBox()
    w.addItems([f"Élément {i}" for i in range(40)])
    w.setCurrentIndex(20)
    yield "combobox_popup_long", w, None, lambda w=w: open_popup(w)


def search_bars() -> Iterator[Scene]:
    def make(text="Bonjour"):
        w = ASearchBar()
        w.setPlaceholderText("Rechercher")
        w.setText(text)
        return w

    yield "searchbar", make(), None, None
    yield "searchbar_placeholder", make(""), None, None
    w = make()
    yield "searchbar_hover", w, None, lambda w=w: hover(w)
    w = make()
    yield "searchbar_focus", w, None, lambda w=w: w.setFocus()
    w = make()
    w.setEnabled(False)
    yield "searchbar_disabled", w, None, None
    w = make("")
    w.setEnabled(False)
    yield "searchbar_disabled_placeholder", w, None, None
    w = make()
    yield "searchbar_clear_hover", w, None, lambda w=w: hover(visible_action(w))
    w = make()
    yield "searchbar_clear_pressed", w, None, lambda w=w: press(visible_action(w))
    w = make("")
    yield "searchbar_text_after_show", w, None, lambda w=w: w.setText("Bonjour")
    w = make()
    w.setClearButtonEnabled(False)
    w.setSearchIconVisible(False)
    yield "searchbar_bare", w, None, None
    for enabled in (True, False):
        w = make()
        w.setSearchIcon(sample_icon())
        w.setEnabled(enabled)
        yield f"searchbar_icon{'' if enabled else '_disabled'}", w, None, None
    w = make()
    w.setBackgroundColor(QColor(20, 140, 90, 120))
    yield "searchbar_background", w, QSize(200, 60), None


def spin_boxes() -> Iterator[Scene]:
    def make(value=42):
        w = ASpinBox()
        w.setRange(0, 100)
        w.setValue(value)
        return w

    def button(w, index):
        return w.findChildren(QAbstractButton)[index]

    yield "spinbox", make(), None, None
    yield "spinbox_min", make(0), None, None
    yield "spinbox_max", make(100), None, None
    w = make()
    yield "spinbox_hover", w, None, lambda w=w: hover(w)
    w = make()
    yield "spinbox_focus", w, None, lambda w=w: w.setFocus()
    w = make()
    w.setEnabled(False)
    yield "spinbox_disabled", w, None, None
    w = make()
    w.setReadOnly(True)
    yield "spinbox_readonly", w, None, None
    w = make()
    yield "spinbox_minus_hover", w, None, lambda w=w: hover(button(w, 0))
    w = make()
    yield "spinbox_plus_pressed", w, None, lambda w=w: press(button(w, 1))
    w = make()
    w.setCornerRadius(30)
    w.setPrefix("~ ")
    w.setSuffix(" px")
    yield "spinbox_radius_affixes", w, QSize(190, 51), None


def freeze_animation(widget: QWidget) -> None:
    """Relance l'animation interne à 30 % de son parcours, si longue qu'elle paraît figée.

    Pas de pause() : certains widgets n'interpolent que si l'animation tourne.
    """
    anim = widget.findChild(QVariantAnimation)
    anim.stop()
    anim.setDuration(1_000_000_000)
    anim.start()
    anim.setCurrentTime(300_000_000)


def send_mouse(widget: QWidget, kind: QEvent.Type, pos: QPointF) -> None:
    pressed = kind == QEvent.Type.MouseButtonPress
    button = Qt.MouseButton.LeftButton if pressed else Qt.MouseButton.NoButton
    event = QMouseEvent(
        kind,
        pos,
        QPointF(widget.mapToGlobal(pos)),
        button,
        button,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(widget, event)


def nav_buttons() -> Iterator[Scene]:
    def animate(w):
        w.setChecked(True)
        freeze_animation(w)

    for style in ANavButton.LayoutStyle:

        def make(checked=False, text="Accueil", style=style):
            w = ANavButton(sample_icon(), text)
            w.setLayoutStyle(style)
            w.setChecked(checked)
            return w

        base = f"nav_{style.name.lower()}"
        for checked in (False, True):
            name = f"{base}_{'on' if checked else 'off'}"
            yield name, make(checked), None, None
            w = make(checked)
            yield f"{name}_hover", w, None, lambda w=w: hover(w)
            w = make(checked)
            yield f"{name}_pressed", w, None, lambda w=w: press(w)
            w = make(checked)
            yield f"{name}_focus", w, None, lambda w=w: w.setFocus(Qt.FocusReason.TabFocusReason)
            w = make(checked)
            w.setEnabled(False)
            yield f"{name}_disabled", w, None, None
        w = make()
        yield f"{base}_animated", w, None, lambda w=w: animate(w)
        yield f"{base}_icon_only", make(True, ""), None, None
        yield f"{base}_stretched", make(True), QSize(151, 71), None
        w = ANavButton("Texte")
        w.setLayoutStyle(style)
        yield f"{base}_text_only", w, None, None


def application_bars() -> Iterator[Scene]:
    yield "appbar", AApplicationBar(), QSize(80, 120), None
    w = AApplicationBar()
    for text in ("Un", "Deux"):
        button = ANavButton(sample_icon(), text)
        button.setLayoutStyle(ANavButton.LayoutStyle.Vertical)
        button.setChecked(text == "Un")
        w.layout().addWidget(button)
    yield "appbar_buttons", w, None, None


def setting_rows() -> Iterator[Scene]:
    def make(subtitle="Description courte"):
        return ASettingRow("Réglage", subtitle)

    yield "settingrow", make(), None, None
    yield "settingrow_title_only", make(""), None, None
    for enabled in (True, False):
        w = make()
        w.setIcon(sample_icon())
        w.setShowDivider(True)
        w.setActivatable(True)
        toggle = ASwitch()
        toggle.setChecked(True)
        w.setWidget(toggle)
        w.setEnabled(enabled)
        yield f"settingrow_full{'' if enabled else '_disabled'}", w, QSize(300, 71), None
    w = make()
    yield "settingrow_inert_hover", w, None, lambda w=w: hover(w)
    w = make()
    w.setActivatable(True)
    yield "settingrow_hover", w, None, lambda w=w: hover(w)
    w = make()
    w.setActivatable(True)
    yield "settingrow_pressed", w, None, lambda w=w: press(w)
    w = make("Une description assez longue pour passer à la ligne")
    yield "settingrow_wrapped", w, QSize(240, 90), None


def segmented_buttons() -> Iterator[Scene]:
    def make(current=0):
        w = ASegmentedButton()
        for text in ("Jour", "Semaine", "Mois", "An"):
            w.addSegment(text)
        w.setCurrentIndex(current)
        return w

    def mouse(w, index, *kinds):
        x = 3.0 + (index + 0.5) * (w.width() - 6.0) / w.count()
        for kind in kinds:
            send_mouse(w, kind, QPointF(x, w.height() / 2.0))

    def animate(w):
        w.setCurrentIndex(2)
        freeze_animation(w)

    move, down = QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress
    yield "segmented", make(), None, None
    yield "segmented_empty", ASegmentedButton(), None, None
    yield "segmented_last", make(3), QSize(301, 47), None
    w = make()
    yield "segmented_hover", w, None, lambda w=w: mouse(w, 2, move)
    w = make(1)
    yield "segmented_hover_active", w, None, lambda w=w: mouse(w, 1, move)
    w = make()
    yield "segmented_pressed", w, None, lambda w=w: mouse(w, 2, move, down)
    w = make()
    yield "segmented_focus", w, None, lambda w=w: w.setFocus(Qt.FocusReason.TabFocusReason)
    w = make(1)
    w.setEnabled(False)
    yield "segmented_disabled", w, None, None
    w = make()
    yield "segmented_animated", w, None, lambda w=w: animate(w)
    w = make()
    yield "segmented_changed", w, None, lambda w=w: w.setCurrentIndex(3)
    for enabled in (True, False):
        w = ASegmentedButton()
        w.addSegment(sample_icon(), "Icône")
        w.addSegment(sample_icon(), "")
        w.setEnabled(enabled)
        yield f"segmented_icons{'' if enabled else '_disabled'}", w, None, None


def calendars() -> Iterator[Scene]:
    # Dates passées : le rond du jour actuel dépendrait de la date du test.
    def make(date=None):
        w = ACalendar()
        w.setLocale(QLocale(QLocale.Language.French, QLocale.Country.France))
        w.setSelectedDate(date or QDate(2025, 12, 30))
        w.setMarkedDates(
            [QDate(2025, 12, 3), QDate(2025, 12, 9), QDate(2025, 12, 30), QDate(2026, 1, 1)]
        )
        return w

    def mouse(w, pos, *kinds):
        for kind in kinds:
            send_mouse(w, kind, pos)

    move, down = QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress
    next_button, middle = QPointF(277.0, 32.0), QPointF(160.0, 200.0)
    yield "calendar", make(), None, None
    yield "calendar_large", make(), QSize(560, 620), None
    yield "calendar_small", make(), QSize(248, 284), None
    yield "calendar_four_weeks", make(QDate(2021, 2, 1)), None, None
    yield "calendar_six_weeks", make(QDate(2025, 3, 31)), None, None
    w = make()
    w.setSelectedDate(QDate())
    yield "calendar_no_selection", w, None, None
    w = make()
    yield "calendar_hover", w, None, lambda w=w: mouse(w, middle, move)
    w = make()
    yield "calendar_pressed", w, None, lambda w=w: mouse(w, middle, move, down)
    w = make()
    yield "calendar_button_hover", w, None, lambda w=w: mouse(w, next_button, move)
    w = make()
    yield "calendar_focus", w, None, lambda w=w: w.setFocus(Qt.FocusReason.TabFocusReason)
    w = make()
    w.setEnabled(False)
    yield "calendar_disabled", w, None, None


def sliders() -> Iterator[Scene]:
    for orientation in (Qt.Orientation.Horizontal, Qt.Orientation.Vertical):

        def make(value=30, inverted=False, orientation=orientation):
            w = ASlider(orientation)
            w.setRange(0, 100)
            w.setValue(value)
            w.setInvertedAppearance(inverted)
            return w

        base = f"slider_{orientation.name.lower()}"
        yield base, make(), None, None
        yield f"{base}_min", make(0), None, None
        yield f"{base}_max", make(100), None, None
        yield f"{base}_inverted", make(30, True), None, None
        w = make()
        yield f"{base}_hover", w, None, lambda w=w: hover(w)
        w = make()
        yield f"{base}_pressed", w, None, lambda w=w: press(w)
        w = make()
        yield f"{base}_focus", w, None, lambda w=w: w.setFocus(Qt.FocusReason.TabFocusReason)
        w = make()
        w.setEnabled(False)
        yield f"{base}_disabled", w, None, None


def progress_bars() -> Iterator[Scene]:
    def make(value, text=False):
        w = AProgressBar()
        w.setValue(value)
        w.setTextVisible(text)
        return w

    def freeze_loop(w):
        """Comme freeze_animation, pour l'animation de l'état indéterminé."""
        anim = w.findChildren(QVariantAnimation)[1]
        anim.setDuration(1_000_000_000)
        anim.setCurrentTime(300_000_000)

    def animate(w):
        w.setValue(90)
        freeze_animation(w)

    for value in (0, 1, 30, 100):
        yield f"progress_{value}", make(value), None, None
    yield "progress_text_30", make(30, True), None, None
    yield "progress_text_70", make(70, True), None, None
    for text in (False, True):
        w = make(60, text)
        w.setEnabled(False)
        yield f"progress_{'text_' if text else ''}disabled", w, None, None
    w = make(30)
    w.setInvertedAppearance(True)
    yield "progress_inverted", w, QSize(151, 21), None
    w = make(10)
    yield "progress_animated", w, None, lambda w=w: animate(w)
    for enabled in (True, False):
        w = make(0)
        w.setRange(0, 0)
        w.setEnabled(enabled)
        state = (lambda w=w: freeze_loop(w)) if enabled else None
        yield f"progress_indeterminate{'' if enabled else '_disabled'}", w, None, state


def toasts() -> Iterator[Scene]:
    size = QSize(420, 90)

    def show(w):
        w.showAnimated()
        anim = w.findChild(QPropertyAnimation)
        anim.setCurrentTime(anim.duration())

    def show_close_hover(w):
        show(w)
        hover(w.findChildren(QAbstractButton)[1])

    def show_fading(w):
        w.showAnimated()
        freeze_animation(w)

    for type_ in AToast.Type:
        w = AToast("Fichier enregistré", type_)
        yield f"toast_{type_.name.lower()}", w, size, lambda w=w: show(w)
    w = AToast("Message supprimé")
    w.setAction("Annuler")
    yield "toast_action", w, size, lambda w=w: show(w)
    w = AToast("Fichier enregistré")
    yield "toast_close_hover", w, size, lambda w=w: show_close_hover(w)
    w = AToast("Un message bien trop long pour cette petite fenêtre")
    yield "toast_narrow", w, QSize(240, 90), lambda w=w: show(w)
    w = AToast("Fichier enregistré")
    yield "toast_fading", w, size, lambda w=w: show_fading(w)


def tabs() -> Iterator[Scene]:
    size = QSize(360, 130)

    def over(w, index):
        center = QRectF(w.tabBar().tabRect(index)).center()
        send_mouse(w.tabBar(), QEvent.Type.MouseMove, center)

    def animate(w):
        w.setCurrentIndex(2)
        freeze_animation(w.tabBar())

    for style in ATabWidget.TabStyle:

        def make(count=3, style=style):
            w = ATabWidget()
            w.setTabStyle(style)
            names = ["Accueil", "Réglages", "Aide", "Historique", "Favoris", "Compte"]
            for name in names[:count]:
                w.addTab(QWidget(), name)
            return w

        base = f"tabs_{style.name.lower()}"
        yield base, make(), size, None
        w = make()
        yield f"{base}_hover", w, size, lambda w=w: over(w, 1)
        w = make()
        w.setEnabled(False)
        yield f"{base}_disabled", w, size, None
        w = make()
        w.setTabEnabled(1, False)
        w.setTabIcon(0, sample_icon())
        w.setTabIcon(2, sample_icon())
        w.setTabText(2, "")
        yield f"{base}_icons", w, size, None
        w = make()
        w.setTabsClosable(True)
        yield f"{base}_closable", w, size, None
        w = make()
        w.setTabPosition(ATabWidget.TabPosition.South)
        yield f"{base}_south", w, size, lambda w=w: over(w, 2)
        w = make()
        yield f"{base}_animated", w, size, lambda w=w: animate(w)
        w = make()
        yield f"{base}_changed", w, size, lambda w=w: w.setCurrentIndex(2)
        yield f"{base}_overflow", make(6), size, None
        w = make(6)
        yield f"{base}_overflow_end", w, size, lambda w=w: w.setCurrentIndex(5)
        w = make(6)
        w.setOverflowMenuEnabled(False)
        yield f"{base}_no_menu", w, size, None

    def make_numbered():
        w = ATabWidget()
        for number in range(1, 7):
            w.addTab(QWidget(), f"Onglet {number}")
        return w

    def overflow(w):
        options = Qt.FindChildOption.FindDirectChildrenOnly
        return w.findChildren(QToolButton, options=options)[0]

    def press_menu_button(w):
        hover(overflow(w))
        overflow(w).setDown(True)

    def open_menu(w):
        copy = QLabel()  # copie du menu, fermé avant la capture

        def copy_menu():
            menu = QApplication.activePopupWidget()
            copy.setPixmap(menu.grab())
            copy.adjustSize()
            menu.close()

        QTimer.singleShot(0, copy_menu)
        overflow(w).click()
        return copy

    w = make_numbered()
    w.setCardPane(False)
    yield "tabs_no_pane", w, size, None
    w = make_numbered()
    w.setCornerRadius(3)
    yield "tabs_radius", w, size, None
    w = make_numbered()
    yield "tabs_menu_button_hover", w, size, lambda w=w: hover(overflow(w))
    w = make_numbered()
    yield "tabs_menu_button_pressed", w, size, lambda w=w: press_menu_button(w)
    w = make_numbered()
    w.setTabEnabled(2, False)
    yield "tabs_menu", w, size, lambda w=w: open_menu(w)
    yield "tabs_empty", ATabWidget(), size, None


def all_scenes() -> Iterator[Scene]:
    for group in (
        scroll_bars,
        scroll_areas,
        frames,
        labels,
        buttons,
        line_edits,
        switches_and_boxes,
        combo_boxes,
        search_bars,
        spin_boxes,
        nav_buttons,
        application_bars,
        setting_rows,
        segmented_buttons,
        calendars,
        sliders,
        progress_bars,
        toasts,
        tabs,
    ):
        yield from group()
