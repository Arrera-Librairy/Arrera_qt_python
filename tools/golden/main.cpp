// Génère les images de référence C++ comparées par tests/test_golden.py.
// Usage : golden <theme.json> <police.ttf> <dossier de sortie>
// Chaque scène DOIT avoir son équivalent, de même nom, dans tests/golden_scenes.py.
#include <QApplication>
#include <QAbstractItemView>
#include <QCursor>
#include <QEnterEvent>
#include <QFileInfo>
#include <QFontDatabase>
#include <QLabel>
#include <QMenu>
#include <QMouseEvent>
#include <QTimer>
#include <QPixmap>

#include <cstdio>
#include <functional>

#include "arrera_qt/aapplicationbar.h"
#include "arrera_qt/acalendar.h"
#include "arrera_qt/acheckbox.h"
#include "arrera_qt/acombobox.h"
#include "arrera_qt/aframe.h"
#include "arrera_qt/alabel.h"
#include "arrera_qt/alineedit.h"
#include "arrera_qt/anavbutton.h"
#include "arrera_qt/aprogressbar.h"
#include "arrera_qt/apushbutton.h"
#include "arrera_qt/aradiobutton.h"
#include "arrera_qt/arrera_theme.h"
#include "arrera_qt/ascrollarea.h"
#include "arrera_qt/ascrollbar.h"
#include "arrera_qt/asearchbar.h"
#include "arrera_qt/asegmentedbutton.h"
#include "arrera_qt/asettingrow.h"
#include "arrera_qt/aslider.h"
#include "arrera_qt/aspinbox.h"
#include "arrera_qt/aswitch.h"
#include "arrera_qt/atabwidget.h"
#include "arrera_qt/atoast.h"

namespace {
QString outputDir;
QString schemeName;
int failures = 0;

using Setup = std::function<void()>;
using Target = std::function<QWidget *()>;

void hover(QWidget *w)
{
    w->setAttribute(Qt::WA_UnderMouse);
    const QPointF c = QRectF(w->rect()).center();
    QEnterEvent event(c, c, w->mapToGlobal(c));
    QApplication::sendEvent(w, &event);
}

void press(QWidget *w)
{
    hover(w);
    const QPointF c = QRectF(w->rect()).center();
    QMouseEvent event(QEvent::MouseButtonPress, c, w->mapToGlobal(c),
                      Qt::LeftButton, Qt::LeftButton, Qt::NoModifier);
    QApplication::sendEvent(w, &event);
}

void render(const QString &name, QWidget *widget, QSize size = QSize(), const Setup &state = {},
            const Target &target = {})
{
    QWidget host;
    host.setFocusPolicy(Qt::StrongFocus);
    widget->setParent(&host);
    if (!size.isValid()) {
        size = widget->sizeHint();
    }
    widget->setGeometry(QRect(QPoint(6, 6), size));
    host.resize(size + QSize(12, 12));
    host.move(300, 300); // loin du curseur, sinon tout serait survolé
    host.setFocus();
    host.show();
    host.activateWindow();
    QApplication::processEvents();
    if (state) {
        state();
    }
    QApplication::processEvents();
    const QString path = QStringLiteral("%1/%2_%3.png").arg(outputDir, name, schemeName);
    QWidget *grabbed = target ? target() : &host;
    if (!grabbed->grab().toImage().save(path)) {
        std::fprintf(stderr, "echec : %s\n", qPrintable(path));
        ++failures;
    }
}

QAbstractButton *visibleAction(QWidget *w)
{
    for (auto *button : w->findChildren<QAbstractButton *>()) {
        if (button->isVisible()) {
            return button;
        }
    }
    qFatal("aucun bouton visible");
}

QIcon sampleIcon()
{
    QPixmap pixmap(18, 18);
    pixmap.fill(QColor(200, 60, 20));
    return QIcon(pixmap);
}

void scrollBars()
{
    auto bar = [](Qt::Orientation orientation, int value, int page = 20) {
        auto *w = new AScrollBar(orientation);
        w->setRange(0, 100);
        w->setPageStep(page);
        w->setValue(value);
        return w;
    };
    const QSize v(10, 120), h(120, 10);
    render("scrollbar_vertical", bar(Qt::Vertical, 30), v);
    render("scrollbar_horizontal", bar(Qt::Horizontal, 30), h);
    render("scrollbar_end", bar(Qt::Vertical, 100), v);
    render("scrollbar_min_handle", bar(Qt::Vertical, 50, 1), v);
    render("scrollbar_tiny", bar(Qt::Vertical, 50), QSize(10, 20));
    auto *w = bar(Qt::Vertical, 50);
    render("scrollbar_hover", w, v, [w] { hover(w); });
    w = bar(Qt::Horizontal, 50);
    render("scrollbar_pressed", w, h, [w] { press(w); });
    w = bar(Qt::Vertical, 30);
    w->setEnabled(false);
    render("scrollbar_disabled", w, v);
}

void scrollAreas()
{
    auto *area = new AScrollArea;
    auto *content = new AFrame;
    content->setMinimumSize(300, 260);
    area->setWidget(content);
    render("scrollarea", area, QSize(140, 110), [area] { area->verticalScrollBar()->setValue(40); });
}

void frames()
{
    const QSize size(90, 60);
    const char *names[] = {"filled", "elevated", "outlined"};
    for (int i = 0; i < 3; ++i) {
        auto *w = new AFrame;
        w->setCardStyle(AFrame::CardStyle(i));
        render(QStringLiteral("frame_%1").arg(names[i]), w, size);
        w = new AFrame;
        w->setCardStyle(AFrame::CardStyle(i));
        w->setCornerRadius(5);
        w->setBackgroundColor(QColor(30, 120, 200, 160));
        render(QStringLiteral("frame_%1_custom").arg(names[i]), w, size);
    }
}

void labels()
{
    const char *names[] = {"title", "subtitle", "body", "caption"};
    for (int i = 0; i < 4; ++i) {
        render(QStringLiteral("label_%1").arg(names[i]),
               new ALabel(QStringLiteral("Arrera Été"), ALabel::Typography(i)));
    }
    auto *w = new ALabel(QStringLiteral("Atténué"));
    w->setMuted(true);
    render("label_muted", w);
    w = new ALabel(QStringLiteral("Désactivé"));
    w->setEnabled(false);
    render("label_disabled", w);
}

void buttons()
{
    const char *names[] = {"primary", "secondary", "outlined", "flat", "destructive"};
    for (int i = 0; i < 5; ++i) {
        const QString base = QStringLiteral("button_%1").arg(names[i]);
        auto make = [i] {
            auto *w = new APushButton(QStringLiteral("Valider"));
            w->setVariant(APushButton::Variant(i));
            return w;
        };
        render(base, make());
        auto *w = make();
        render(base + "_hover", w, {}, [w] { hover(w); });
        w = make();
        render(base + "_pressed", w, {}, [w] { press(w); });
        w = make();
        render(base + "_focus", w, {}, [w] { w->setFocus(Qt::TabFocusReason); });
        w = make();
        w->setEnabled(false);
        render(base + "_disabled", w);
        w = make();
        w->setCheckable(true);
        w->setChecked(true);
        render(base + "_checked", w);
        w = make();
        w->setBaseColor(QColor(20, 140, 90));
        render(base + "_base_color", w);
    }
    render("button_icon_text", new APushButton(sampleIcon(), QStringLiteral("Icône")));
    render("button_icon_only", new APushButton(sampleIcon(), QString()));
    auto *w = new APushButton(sampleIcon(), QStringLiteral("Icône"));
    w->setEnabled(false);
    render("button_icon_disabled", w);
    w = new APushButton(QStringLiteral("Rayon"));
    w->setCornerRadius(7);
    render("button_radius", w, QSize(121, 45));
    render("button_narrow", new APushButton(QStringLiteral("Texte trop long")), QSize(60, 40));
}

void lineEdits()
{
    auto make = [](const QString &text = QStringLiteral("Bonjour")) {
        auto *w = new ALineEdit(QStringLiteral("Votre nom"));
        w->setText(text);
        return w;
    };
    render("lineedit", make());
    render("lineedit_placeholder", make(QString()));
    auto *w = make();
    render("lineedit_hover", w, {}, [w] { hover(w); });
    w = make();
    render("lineedit_focus", w, {}, [w] { w->setFocus(); });
    w = make();
    w->setError(true);
    render("lineedit_error", w);
    w = make();
    w->setEnabled(false);
    render("lineedit_disabled", w);
    w = make(QString());
    w->setEnabled(false);
    render("lineedit_disabled_placeholder", w);
    w = make();
    w->setEchoMode(QLineEdit::Password);
    render("lineedit_password", w);
    w = make();
    w->setEchoMode(QLineEdit::Password);
    render("lineedit_password_visible", w, {},
           [w] { visibleAction(w)->click(); });
    w = make();
    w->setClearButtonEnabled(true);
    render("lineedit_clear", w);
    w = make();
    w->setClearButtonEnabled(true);
    render("lineedit_clear_hover", w, {},
           [w] { hover(visibleAction(w)); });
    w = make();
    w->setClearButtonEnabled(true);
    w->setEchoMode(QLineEdit::Password);
    render("lineedit_password_clear", w, QSize(200, 47));
    w = make();
    w->setCornerRadius(30);
    render("lineedit_radius", w);
    w = make();
    w->setFocus();
    render("lineedit_selection", w, {}, [w] { w->setFocus(); w->selectAll(); });
}

// États communs aux interrupteurs, cases et boutons radio.
template <typename T>
void toggles(const QString &base)
{
    auto make = [](bool checked) {
        auto *w = new T(QStringLiteral("Option"));
        w->setChecked(checked);
        return w;
    };
    for (const bool checked : {false, true}) {
        const QString name = base + (checked ? "_on" : "_off");
        render(name, make(checked));
        auto *w = make(checked);
        render(name + "_hover", w, {}, [w] { hover(w); });
        w = make(checked);
        render(name + "_pressed", w, {}, [w] { press(w); });
        w = make(checked);
        render(name + "_focus", w, {}, [w] { w->setFocus(Qt::TabFocusReason); });
        w = make(checked);
        w->setEnabled(false);
        render(name + "_disabled", w);
    }
    auto *w = new T;
    w->setChecked(true);
    render(base + "_no_text", w);
    render(base + "_tall", make(true), QSize(130, 51));
}

void switchesAndBoxes()
{
    toggles<ASwitch>("switch");
    toggles<ACheckBox>("checkbox");
    toggles<ARadioButton>("radio");

    auto *s = new ASwitch(QStringLiteral("Couleur"));
    s->setActiveColor(QColor(20, 140, 90));
    s->setChecked(true);
    render("switch_active_color", s);
    for (const bool enabled : {true, false}) {
        auto *w = new ACheckBox(QStringLiteral("Partiel"));
        w->setTristate(true);
        w->setCheckState(Qt::PartiallyChecked);
        w->setEnabled(enabled);
        render(enabled ? "checkbox_partial" : "checkbox_partial_disabled", w);
    }
}

void comboBoxes()
{
    auto make = [] {
        auto *w = new AComboBox;
        w->addItems({QStringLiteral("Premier"), QStringLiteral("Deuxième choix"), QStringLiteral("Trois")});
        return w;
    };
    render("combobox", make());
    render("combobox_empty", new AComboBox);
    auto *w = make();
    render("combobox_hover", w, {}, [w] { hover(w); });
    w = make();
    render("combobox_focus", w, {}, [w] { w->setFocus(Qt::TabFocusReason); });
    w = make();
    w->setEnabled(false);
    render("combobox_disabled", w);
    w = make();
    w->setCornerRadius(3);
    w->setCurrentIndex(1);
    render("combobox_radius_elided", w, QSize(110, 47));
    for (const bool enabled : {true, false}) {
        w = new AComboBox;
        w->addItem(sampleIcon(), QStringLiteral("Icône"));
        w->setEnabled(enabled);
        render(enabled ? "combobox_icon" : "combobox_icon_disabled", w);
    }
    w = make();
    render("combobox_open", w, {}, [w] { w->showPopup(); });
    w = make();
    w->setCurrentIndex(1);
    render("combobox_popup", w, {}, [w] { w->showPopup(); }, [w] { return w->view()->window(); });
    w = make();
    w->insertSeparator(1);
    w->setItemIcon(0, sampleIcon());
    render("combobox_popup_separator", w, {}, [w] { w->showPopup(); }, [w] { return w->view()->window(); });
    w = new AComboBox;
    for (int i = 0; i < 40; ++i) {
        w->addItem(QStringLiteral("Élément %1").arg(i));
    }
    w->setCurrentIndex(20);
    render("combobox_popup_long", w, {}, [w] { w->showPopup(); }, [w] { return w->view()->window(); });
}

void searchBars()
{
    auto make = [](const QString &text = QStringLiteral("Bonjour")) {
        auto *w = new ASearchBar;
        w->setPlaceholderText(QStringLiteral("Rechercher"));
        w->setText(text);
        return w;
    };
    render("searchbar", make());
    render("searchbar_placeholder", make(QString()));
    auto *w = make();
    render("searchbar_hover", w, {}, [w] { hover(w); });
    w = make();
    render("searchbar_focus", w, {}, [w] { w->setFocus(); });
    w = make();
    w->setEnabled(false);
    render("searchbar_disabled", w);
    w = make(QString());
    w->setEnabled(false);
    render("searchbar_disabled_placeholder", w);
    w = make();
    render("searchbar_clear_hover", w, {}, [w] { hover(visibleAction(w)); });
    w = make();
    render("searchbar_clear_pressed", w, {}, [w] { press(visibleAction(w)); });
    w = make(QString());
    render("searchbar_text_after_show", w, {}, [w] { w->setText(QStringLiteral("Bonjour")); });
    w = make();
    w->setClearButtonEnabled(false);
    w->setSearchIconVisible(false);
    render("searchbar_bare", w);
    for (const bool enabled : {true, false}) {
        w = make();
        w->setSearchIcon(sampleIcon());
        w->setEnabled(enabled);
        render(enabled ? "searchbar_icon" : "searchbar_icon_disabled", w);
    }
    w = make();
    w->setBackgroundColor(QColor(20, 140, 90, 120));
    render("searchbar_background", w, QSize(200, 60));
}

void spinBoxes()
{
    auto make = [](int value = 42) {
        auto *w = new ASpinBox;
        w->setRange(0, 100);
        w->setValue(value);
        return w;
    };
    auto button = [](QWidget *w, int index) { return w->findChildren<QAbstractButton *>().at(index); };
    render("spinbox", make());
    render("spinbox_min", make(0));
    render("spinbox_max", make(100));
    auto *w = make();
    render("spinbox_hover", w, {}, [w] { hover(w); });
    w = make();
    render("spinbox_focus", w, {}, [w] { w->setFocus(); });
    w = make();
    w->setEnabled(false);
    render("spinbox_disabled", w);
    w = make();
    w->setReadOnly(true);
    render("spinbox_readonly", w);
    w = make();
    render("spinbox_minus_hover", w, {}, [=] { hover(button(w, 0)); });
    w = make();
    render("spinbox_plus_pressed", w, {}, [=] { press(button(w, 1)); });
    w = make();
    w->setCornerRadius(30);
    w->setPrefix(QStringLiteral("~ "));
    w->setSuffix(QStringLiteral(" px"));
    render("spinbox_radius_affixes", w, QSize(190, 51));
}

// Relance l'animation interne à 30 % de son parcours, si longue qu'elle paraît figée.
// Pas de pause() : certains widgets n'interpolent que si l'animation tourne.
void freezeAnimation(QWidget *w)
{
    auto *anim = w->findChild<QVariantAnimation *>();
    anim->stop();
    anim->setDuration(1000000000);
    anim->start();
    anim->setCurrentTime(300000000);
}

void moveMouse(QWidget *w, QPointF pos)
{
    QMouseEvent event(QEvent::MouseMove, pos, w->mapToGlobal(pos), Qt::NoButton, Qt::NoButton, Qt::NoModifier);
    QApplication::sendEvent(w, &event);
}

void navButtons()
{
    for (const auto style : {ANavButton::LayoutStyle::Horizontal, ANavButton::LayoutStyle::Vertical}) {
        auto make = [style](bool checked = false, const QString &text = QStringLiteral("Accueil")) {
            auto *w = new ANavButton(sampleIcon(), text);
            w->setLayoutStyle(style);
            w->setChecked(checked);
            return w;
        };
        const QString base = style == ANavButton::LayoutStyle::Vertical ? "nav_vertical" : "nav_horizontal";
        for (const bool checked : {false, true}) {
            const QString name = base + (checked ? "_on" : "_off");
            render(name, make(checked));
            auto *w = make(checked);
            render(name + "_hover", w, {}, [w] { hover(w); });
            w = make(checked);
            render(name + "_pressed", w, {}, [w] { press(w); });
            w = make(checked);
            render(name + "_focus", w, {}, [w] { w->setFocus(Qt::TabFocusReason); });
            w = make(checked);
            w->setEnabled(false);
            render(name + "_disabled", w);
        }
        auto *w = make();
        render(base + "_animated", w, {}, [w] { w->setChecked(true); freezeAnimation(w); });
        render(base + "_icon_only", make(true, QString()));
        render(base + "_stretched", make(true), QSize(151, 71));
        w = new ANavButton(QStringLiteral("Texte"));
        w->setLayoutStyle(style);
        render(base + "_text_only", w);
    }
}

void applicationBars()
{
    render("appbar", new AApplicationBar, QSize(80, 120));
    auto *w = new AApplicationBar;
    for (const QString &text : {QStringLiteral("Un"), QStringLiteral("Deux")}) {
        auto *button = new ANavButton(sampleIcon(), text);
        button->setLayoutStyle(ANavButton::LayoutStyle::Vertical);
        button->setChecked(text == QStringLiteral("Un"));
        w->layout()->addWidget(button);
    }
    render("appbar_buttons", w);
}

void settingRows()
{
    auto make = [](const QString &subtitle = QStringLiteral("Description courte")) {
        return new ASettingRow(QStringLiteral("Réglage"), subtitle);
    };
    render("settingrow", make());
    render("settingrow_title_only", make(QString()));
    for (const bool enabled : {true, false}) {
        auto *w = make();
        w->setIcon(sampleIcon());
        w->setShowDivider(true);
        w->setActivatable(true);
        auto *toggle = new ASwitch;
        toggle->setChecked(true);
        w->setWidget(toggle);
        w->setEnabled(enabled);
        render(enabled ? "settingrow_full" : "settingrow_full_disabled", w, QSize(300, 71));
    }
    auto *w = make();
    render("settingrow_inert_hover", w, {}, [w] { hover(w); });
    w = make();
    w->setActivatable(true);
    render("settingrow_hover", w, {}, [w] { hover(w); });
    w = make();
    w->setActivatable(true);
    render("settingrow_pressed", w, {}, [w] { press(w); });
    render("settingrow_wrapped", make(QStringLiteral("Une description assez longue pour passer à la ligne")),
           QSize(240, 90));
}

void segmentedButtons()
{
    auto make = [](int current = 0) {
        auto *w = new ASegmentedButton;
        for (const QString &text : {QStringLiteral("Jour"), QStringLiteral("Semaine"), QStringLiteral("Mois"), QStringLiteral("An")}) {
            w->addSegment(text);
        }
        w->setCurrentIndex(current);
        return w;
    };
    auto over = [](ASegmentedButton *w, int index) {
        return QPointF(3.0 + (index + 0.5) * (w->width() - 6.0) / w->count(), w->height() / 2.0);
    };
    render("segmented", make());
    render("segmented_empty", new ASegmentedButton);
    render("segmented_last", make(3), QSize(301, 47));
    auto *w = make();
    render("segmented_hover", w, {}, [=] { moveMouse(w, over(w, 2)); });
    w = make(1);
    render("segmented_hover_active", w, {}, [=] { moveMouse(w, over(w, 1)); });
    w = make();
    render("segmented_pressed", w, {}, [=] {
        const QPointF pos = over(w, 2);
        moveMouse(w, pos);
        QMouseEvent event(QEvent::MouseButtonPress, pos, w->mapToGlobal(pos), Qt::LeftButton, Qt::LeftButton, Qt::NoModifier);
        QApplication::sendEvent(w, &event);
    });
    w = make();
    render("segmented_focus", w, {}, [w] { w->setFocus(Qt::TabFocusReason); });
    w = make(1);
    w->setEnabled(false);
    render("segmented_disabled", w);
    w = make();
    render("segmented_animated", w, {}, [w] { w->setCurrentIndex(2); freezeAnimation(w); });
    w = make();
    render("segmented_changed", w, {}, [w] { w->setCurrentIndex(3); });
    for (const bool enabled : {true, false}) {
        w = new ASegmentedButton;
        w->addSegment(sampleIcon(), QStringLiteral("Icône"));
        w->addSegment(sampleIcon(), QString());
        w->setEnabled(enabled);
        render(enabled ? "segmented_icons" : "segmented_icons_disabled", w);
    }
}

void calendars()
{
    // Dates passées : le rond du jour actuel dépendrait de la date du test.
    auto make = [](const QDate &date = QDate(2025, 12, 30)) {
        auto *w = new ACalendar;
        w->setLocale(QLocale(QLocale::French, QLocale::France));
        w->setSelectedDate(date);
        w->setMarkedDates({QDate(2025, 12, 3), QDate(2025, 12, 9), QDate(2025, 12, 30), QDate(2026, 1, 1)});
        return w;
    };
    auto send = [](QWidget *w, QEvent::Type type, const QPointF &pos) {
        const Qt::MouseButton button = type == QEvent::MouseMove ? Qt::NoButton : Qt::LeftButton;
        QMouseEvent event(type, pos, w->mapToGlobal(pos), button, button, Qt::NoModifier);
        QApplication::sendEvent(w, &event);
    };
    const QPointF next(277.0, 32.0);
    const QPointF middle(160.0, 200.0);
    render("calendar", make());
    render("calendar_large", make(), QSize(560, 620));
    render("calendar_small", make(), QSize(248, 284));
    render("calendar_four_weeks", make(QDate(2021, 2, 1)));
    render("calendar_six_weeks", make(QDate(2025, 3, 31)));
    auto *w = make();
    w->setSelectedDate(QDate());
    render("calendar_no_selection", w);
    w = make();
    render("calendar_hover", w, {}, [=] { send(w, QEvent::MouseMove, middle); });
    w = make();
    render("calendar_pressed", w, {}, [=] {
        send(w, QEvent::MouseMove, middle);
        send(w, QEvent::MouseButtonPress, middle);
    });
    w = make();
    render("calendar_button_hover", w, {}, [=] { send(w, QEvent::MouseMove, next); });
    w = make();
    render("calendar_focus", w, {}, [w] { w->setFocus(Qt::TabFocusReason); });
    w = make();
    w->setEnabled(false);
    render("calendar_disabled", w);
}

void sliders()
{
    for (const Qt::Orientation orientation : {Qt::Horizontal, Qt::Vertical}) {
        auto make = [orientation](int value = 30, bool inverted = false) {
            auto *w = new ASlider(orientation);
            w->setRange(0, 100);
            w->setValue(value);
            w->setInvertedAppearance(inverted);
            return w;
        };
        const QString base = orientation == Qt::Horizontal ? "slider_horizontal" : "slider_vertical";
        render(base, make());
        render(base + "_min", make(0));
        render(base + "_max", make(100));
        render(base + "_inverted", make(30, true));
        auto *w = make();
        render(base + "_hover", w, {}, [w] { hover(w); });
        w = make();
        render(base + "_pressed", w, {}, [w] { press(w); });
        w = make();
        render(base + "_focus", w, {}, [w] { w->setFocus(Qt::TabFocusReason); });
        w = make();
        w->setEnabled(false);
        render(base + "_disabled", w);
    }
}

void progressBars()
{
    auto make = [](int value, bool text = false) {
        auto *w = new AProgressBar;
        w->setValue(value);
        w->setTextVisible(text);
        return w;
    };
    // Comme freezeAnimation, pour l'animation de l'état indéterminé.
    auto freezeLoop = [](AProgressBar *w) {
        auto *anim = w->findChildren<QVariantAnimation *>().at(1);
        anim->setDuration(1000000000);
        anim->setCurrentTime(300000000);
    };
    for (const int value : {0, 1, 30, 100}) {
        render(QStringLiteral("progress_%1").arg(value), make(value));
    }
    render("progress_text_30", make(30, true));
    render("progress_text_70", make(70, true));
    for (const bool text : {false, true}) {
        auto *w = make(60, text);
        w->setEnabled(false);
        render(text ? "progress_text_disabled" : "progress_disabled", w);
    }
    auto *w = make(30);
    w->setInvertedAppearance(true);
    render("progress_inverted", w, QSize(151, 21));
    w = make(10);
    render("progress_animated", w, {}, [w] { w->setValue(90); freezeAnimation(w); });
    for (const bool enabled : {true, false}) {
        w = make(0);
        w->setRange(0, 0);
        w->setEnabled(enabled);
        render(enabled ? "progress_indeterminate" : "progress_indeterminate_disabled", w, {},
               enabled ? Setup([=] { freezeLoop(w); }) : Setup());
    }
}

void toasts()
{
    const QSize size(420, 90);
    auto show = [](AToast *w) {
        w->showAnimated();
        auto *anim = w->findChild<QPropertyAnimation *>();
        anim->setCurrentTime(anim->duration());
    };
    const QStringList names{"info", "success", "warning", "danger"};
    for (int i = 0; i < names.size(); ++i) {
        auto *w = new AToast(QStringLiteral("Fichier enregistré"), AToast::Type(i));
        render("toast_" + names[i], w, size, [=] { show(w); });
    }
    auto *w = new AToast(QStringLiteral("Message supprimé"));
    w->setAction(QStringLiteral("Annuler"));
    render("toast_action", w, size, [=] { show(w); });
    w = new AToast(QStringLiteral("Fichier enregistré"));
    render("toast_close_hover", w, size, [=] {
        show(w);
        hover(w->findChildren<QAbstractButton *>().at(1));
    });
    w = new AToast(QStringLiteral("Un message bien trop long pour cette petite fenêtre"));
    render("toast_narrow", w, QSize(240, 90), [=] { show(w); });
    w = new AToast(QStringLiteral("Fichier enregistré"));
    render("toast_fading", w, size, [=] { w->showAnimated(); freezeAnimation(w); });
}

void tabs()
{
    const QSize size(360, 130);
    for (const auto style : {ATabWidget::TabStyle::Pill, ATabWidget::TabStyle::Underline}) {
        auto make = [style](int count = 3) {
            auto *w = new ATabWidget;
            w->setTabStyle(style);
            const QStringList names{QStringLiteral("Accueil"), QStringLiteral("Réglages"), QStringLiteral("Aide"),
                                    QStringLiteral("Historique"), QStringLiteral("Favoris"), QStringLiteral("Compte")};
            for (int i = 0; i < count; ++i) {
                w->addTab(new QWidget, names[i]);
            }
            return w;
        };
        auto over = [](ATabWidget *w, int index) {
            moveMouse(w->tabBar(), QRectF(w->tabBar()->tabRect(index)).center());
        };
        const QString base = style == ATabWidget::TabStyle::Pill ? "tabs_pill" : "tabs_underline";
        render(base, make(), size);
        auto *w = make();
        render(base + "_hover", w, size, [=] { over(w, 1); });
        w = make();
        w->setEnabled(false);
        render(base + "_disabled", w, size);
        w = make();
        w->setTabEnabled(1, false);
        w->setTabIcon(0, sampleIcon());
        w->setTabIcon(2, sampleIcon());
        w->setTabText(2, QString());
        render(base + "_icons", w, size);
        w = make();
        w->setTabsClosable(true);
        render(base + "_closable", w, size);
        w = make();
        w->setTabPosition(QTabWidget::South);
        render(base + "_south", w, size, [=] { over(w, 2); });
        w = make();
        render(base + "_animated", w, size, [w] { w->setCurrentIndex(2); freezeAnimation(w->tabBar()); });
        w = make();
        render(base + "_changed", w, size, [w] { w->setCurrentIndex(2); });
        render(base + "_overflow", make(6), size);
        w = make(6);
        render(base + "_overflow_end", w, size, [w] { w->setCurrentIndex(5); });
        w = make(6);
        w->setOverflowMenuEnabled(false);
        render(base + "_no_menu", w, size);
    }
    auto make = [] {
        auto *w = new ATabWidget;
        for (int i = 0; i < 6; ++i) {
            w->addTab(new QWidget, QStringLiteral("Onglet %1").arg(i + 1));
        }
        return w;
    };
    auto overflow = [](QWidget *w) {
        for (auto *b : w->findChildren<QToolButton *>(Qt::FindDirectChildrenOnly)) {
            return b;
        }
        return static_cast<QToolButton *>(nullptr);
    };
    auto *w = make();
    w->setCardPane(false);
    render("tabs_no_pane", w, size);
    w = make();
    w->setCornerRadius(3);
    render("tabs_radius", w, size);
    w = make();
    render("tabs_menu_button_hover", w, size, [=] { hover(overflow(w)); });
    w = make();
    render("tabs_menu_button_pressed", w, size, [=] { hover(overflow(w)); overflow(w)->setDown(true); });
    w = make();
    w->setTabEnabled(2, false);
    auto *copy = new QLabel; // copie du menu, fermé avant la capture
    render("tabs_menu", w, size, [=] {
        QTimer::singleShot(0, [=] {
            QWidget *menu = QApplication::activePopupWidget();
            copy->setPixmap(menu->grab());
            copy->adjustSize();
            menu->close();
        });
        overflow(w)->click();
    }, [copy] { return copy; });
    delete copy;
    render("tabs_empty", new ATabWidget, size);
}
} // namespace

int main(int argc, char *argv[])
{
    QApplication app(argc, argv);
    if (argc != 4) {
        std::fprintf(stderr, "usage : golden <theme.json> <police.ttf> <sortie>\n");
        return 2;
    }
    // Sur macOS, un chemin relatif est refusé.
    const QFileInfo fontFile(QString::fromLocal8Bit(argv[2]));
    const int fontId = QFontDatabase::addApplicationFont(fontFile.absoluteFilePath());
    if (fontId < 0) {
        std::fprintf(stderr, "police illisible\n");
        return 2;
    }
    QFont font(QFontDatabase::applicationFontFamilies(fontId).first());
    font.setPixelSize(14);
    font.setHintingPreference(QFont::PreferNoHinting);
    QApplication::setFont(font);
    QApplication::setCursorFlashTime(0);
    QCursor::setPos(0, 0);
    outputDir = QString::fromLocal8Bit(argv[3]);

    Arrera_Theme theme;
    if (!theme.loadThemeFromJson(QString::fromLocal8Bit(argv[1]))) {
        std::fprintf(stderr, "theme illisible\n");
        return 2;
    }
    for (const auto mode : {Arrera_Theme::ThemeMode::Light, Arrera_Theme::ThemeMode::Dark}) {
        theme.setThemeMode(mode);
        schemeName = (mode == Arrera_Theme::ThemeMode::Light) ? "light" : "dark";
        scrollBars();
        scrollAreas();
        frames();
        labels();
        buttons();
        lineEdits();
        switchesAndBoxes();
        comboBoxes();
        searchBars();
        spinBoxes();
        navButtons();
        applicationBars();
        settingRows();
        segmentedButtons();
        calendars();
        sliders();
        progressBars();
        toasts();
        tabs();
    }
    return failures ? 1 : 0;
}
