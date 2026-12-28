// Génère les images de référence C++ comparées par tests/test_golden.py.
// Usage : golden <theme.json> <police.ttf> <dossier de sortie>
// Chaque scène DOIT avoir son équivalent, de même nom, dans tests/golden_scenes.py.
#include <QApplication>
#include <QCursor>
#include <QEnterEvent>
#include <QFileInfo>
#include <QFontDatabase>
#include <QMouseEvent>
#include <QPixmap>

#include <cstdio>
#include <functional>

#include "arrera_qt/aframe.h"
#include "arrera_qt/alabel.h"
#include "arrera_qt/alineedit.h"
#include "arrera_qt/apushbutton.h"
#include "arrera_qt/arrera_theme.h"
#include "arrera_qt/ascrollarea.h"
#include "arrera_qt/ascrollbar.h"

namespace {
QString outputDir;
QString schemeName;
int failures = 0;

using Setup = std::function<void()>;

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

void render(const QString &name, QWidget *widget, QSize size = QSize(), const Setup &state = {})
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
    if (!host.grab().toImage().save(path)) {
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
    }
    return failures ? 1 : 0;
}
