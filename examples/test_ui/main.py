"""GUI de test : test_ui.ui et tous les widgets d'Arrera Qt (portage de test_ui.cpp).

    python examples/test_ui/main.py

Le fichier .ui est relu à chaque lancement : modifiez-le dans Qt Designer, enregistrez, relancez.
Le code utilise les widgets du .ui par leur nom (frame, lineEdit...) : ne les renommez pas.
"""

import sys
from pathlib import Path

import shiboken6
from PySide6.QtCore import QCoreApplication, QSignalBlocker, Qt
from PySide6.QtGui import QFont
from PySide6.QtUiTools import loadUiType
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QSizePolicy,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from arrera_qt import (
    ACheckBox,
    AFrame,
    ALabel,
    ALineEdit,
    ANavButton,
    AProgressBar,
    APushButton,
    ARadioButton,
    Arrera_Theme,
    AScrollArea,
    ASegmentedButton,
    ASettingRow,
    ASlider,
    ASwitch,
    ATabWidget,
    AToast,
)

Mode = Arrera_Theme.ThemeMode
Ui_test_ui, _ = loadUiType(str(Path(__file__).with_name("test_ui.ui")))


class TestUi(QMainWindow):
    __test__ = False  # n'est pas une classe de tests pytest

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_test_ui()
        self.ui.setupUi(self)
        self.ui.lineEdit.setPlaceholderText(self.tr("Rechercher dans Arrera Qt..."))
        self._setup_main_layout()
        self._setup_theme_controls()
        self._setup_buttons()
        self._setup_frames()
        self._setup_controls()
        self._setup_navigation_and_feedback()
        self._setup_settings_and_toasts()
        self._setup_tabs()

    def _setup_main_layout(self):
        ui = self.ui
        self.resize(1080, 760)
        self.setMinimumSize(840, 560)

        # Remplace le QVBoxLayout du .ui par une barre latérale et une zone défilante.
        old_layout = ui.centralwidget.layout()
        while old_layout.count():
            old_layout.takeAt(0)
        shiboken6.delete(old_layout)

        ui.verticalLayout_2.setSpacing(14)
        ui.frame_2.setFixedWidth(185)
        ui.frame_2.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

        scroll = AScrollArea(ui.centralwidget)
        scroll.setWidget(ui.frame)

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(12)
        right.addWidget(ui.lineEdit)
        right.addWidget(scroll, 1)
        right.addWidget(ui.pushButton)

        root = QHBoxLayout(ui.centralwidget)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(16)
        root.addWidget(ui.frame_2)
        root.addLayout(right, 1)

    def _setup_theme_controls(self):
        theme = Arrera_Theme.instance()
        themes, modes = self.ui.themeComboBox, self.ui.modeComboBox

        themes.addItems(Arrera_Theme.availableThemes())
        themes.setCurrentIndex(max(0, themes.findText(theme.currentTheme())))
        for label, mode in (
            (self.tr("Auto (Système)"), Mode.Auto),
            (self.tr("Clair"), Mode.Light),
            (self.tr("Sombre"), Mode.Dark),
        ):
            modes.addItem(label, int(mode))
        modes.setCurrentIndex(max(0, modes.findData(int(theme.themeMode()))))

        themes.currentTextChanged.connect(theme.setTheme)
        modes.currentIndexChanged.connect(self._on_mode_chosen)
        theme.themeChanged.connect(self._on_theme_changed)
        theme.themeModeChanged.connect(self._on_mode_changed)

    def _on_mode_chosen(self, index):
        if index >= 0:
            Arrera_Theme.instance().setThemeMode(Mode(self.ui.modeComboBox.itemData(index)))

    def _on_theme_changed(self, name):
        themes = self.ui.themeComboBox
        with QSignalBlocker(themes):
            themes.setCurrentIndex(max(0, themes.findText(name)))
        themes.update()

    def _on_mode_changed(self, mode):
        modes = self.ui.modeComboBox
        with QSignalBlocker(modes):
            modes.setCurrentIndex(max(0, modes.findData(int(mode))))
        with QSignalBlocker(self.segmented):
            self.segmented.setCurrentData(mode)

    def _setup_buttons(self):
        frame = self.ui.frame
        row = QHBoxLayout()
        row.setSpacing(10)
        for text, variant in (
            (self.tr("Secondary"), APushButton.Variant.Secondary),
            (self.tr("Outlined"), APushButton.Variant.Outlined),
            (self.tr("Flat"), APushButton.Variant.Flat),
            (self.tr("Toggle"), APushButton.Variant.Outlined),
            (self.tr("Destructive"), APushButton.Variant.Destructive),
            (self.tr("Disabled"), APushButton.Variant.Primary),
        ):
            button = APushButton(text, frame)
            button.setVariant(variant)
            row.addWidget(button)
        toggle = row.itemAt(3).widget()
        toggle.setCheckable(True)
        toggle.setChecked(True)
        row.itemAt(5).widget().setEnabled(False)
        row.addStretch()
        self.ui.verticalLayout_2.insertLayout(1, row)

    def _setup_frames(self):
        cards = QHBoxLayout()
        cards.setSpacing(12)
        for style in AFrame.CardStyle:
            card = AFrame(self.ui.frame)
            card.setCardStyle(style)
            card.setMinimumHeight(72)
            label = QLabel(f"AFrame {style.name}", card)
            font = QFont(label.font())
            font.setWeight(QFont.Weight.Medium)
            label.setFont(font)
            layout = QVBoxLayout(card)
            layout.setContentsMargins(16, 12, 16, 12)
            layout.addWidget(label)
            cards.addWidget(card)
        self.ui.verticalLayout_2.insertLayout(2, cards)

    def _setup_controls(self):
        frame = self.ui.frame
        name = ALineEdit(self.tr("Nom d'utilisateur"), frame)
        name.setClearButtonEnabled(True)
        password = ALineEdit(self.tr("Mot de passe"), frame)
        password.setEchoMode(QLineEdit.EchoMode.Password)

        inputs = QHBoxLayout()
        inputs.setSpacing(12)
        inputs.addWidget(name)
        inputs.addWidget(password)

        toggles = QHBoxLayout()
        toggles.setSpacing(16)
        for cls, text, checked in (
            (ASwitch, self.tr("Notifications"), False),
            (ASwitch, self.tr("Mode compact"), True),
            (ACheckBox, self.tr("Option A"), True),
            (ACheckBox, self.tr("Option B"), False),
            (ARadioButton, self.tr("Choix 1"), True),
            (ARadioButton, self.tr("Choix 2"), False),
        ):
            widget = cls(text, frame)
            widget.setChecked(checked)
            toggles.addWidget(widget)
        toggles.addStretch()

        self.ui.verticalLayout_2.insertLayout(3, inputs)
        self.ui.verticalLayout_2.insertLayout(4, toggles)

    def _setup_navigation_and_feedback(self):
        frame = self.ui.frame
        theme = Arrera_Theme.instance()

        # Mode Auto / Clair / Sombre, synchronisé avec modeComboBox
        self.segmented = ASegmentedButton(frame)
        self.segmented.addSegment(self.tr("Auto"), Mode.Auto)
        self.segmented.addSegment(self.tr("Clair"), Mode.Light)
        self.segmented.addSegment(self.tr("Sombre"), Mode.Dark)
        self.segmented.setCurrentData(theme.themeMode())
        self.segmented.currentIndexChanged.connect(self._on_segment_chosen)

        # Le curseur pilote la barre déterminée
        self.slider = ASlider(Qt.Orientation.Horizontal, frame)
        self.slider.setRange(0, 100)
        self.slider.setValue(45)
        self.progress = AProgressBar(frame)
        self.progress.setRange(0, 100)
        self.progress.setValue(45)
        self.progress.setTextVisible(True)
        self.slider.valueChanged.connect(self.progress.setValue)
        indeterminate = AProgressBar(frame)
        indeterminate.setRange(0, 0)
        progress_layout = QVBoxLayout()
        progress_layout.setSpacing(8)
        progress_layout.addWidget(self.progress)
        progress_layout.addWidget(indeterminate)

        scroll = AScrollArea(frame)
        scroll.setFixedHeight(74)
        scroll.setMinimumWidth(160)
        content = QWidget(scroll)
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(6, 4, 14, 4)
        content_layout.setSpacing(4)
        for number in range(1, 9):
            text = self.tr("Élément défilant %1").replace("%1", str(number))
            content_layout.addWidget(QLabel(text, content))
        scroll.setWidget(content)

        row = QHBoxLayout()
        row.setSpacing(14)
        row.addWidget(self.segmented)
        row.addWidget(self.slider, 1)
        row.addLayout(progress_layout, 1)
        row.addWidget(scroll)
        self.ui.verticalLayout_2.insertLayout(5, row)

        bar = self.ui.frame_2
        icons = QStyle.StandardPixmap
        for index, (icon, text) in enumerate(
            (
                (icons.SP_DirHomeIcon, self.tr("Accueil")),
                (icons.SP_DirIcon, self.tr("Projets")),
                (icons.SP_FileDialogDetailedView, self.tr("Paramètres")),
            )
        ):
            button = ANavButton(self.style().standardIcon(icon), text, bar)
            button.setChecked(index == 0)
            bar.layout().insertWidget(index, button)

    def _on_segment_chosen(self, _index):
        Arrera_Theme.instance().setThemeMode(self.segmented.currentData())

    def _setup_settings_and_toasts(self):
        frame, layout = self.ui.frame, self.ui.verticalLayout_2
        title = ALabel(
            self.tr("Arrera Qt — Galerie des composants"), ALabel.Typography.Title, frame
        )
        caption = ALabel(
            self.tr("Style hybride GTK4 (libadwaita) & Material 3 Expressive"),
            ALabel.Typography.Caption,
            frame,
        )
        layout.insertWidget(0, title)
        layout.insertWidget(1, caption)

        card = AFrame(frame)
        card.setCardStyle(AFrame.CardStyle.Elevated)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 4, 0, 4)
        card_layout.setSpacing(0)

        icons = QStyle.StandardPixmap
        self.save_row = ASettingRow(
            self.tr("Enregistrement automatique"),
            self.tr("Sauvegarde le thème actif dans QSettings"),
            card,
        )
        self.save_row.setIcon(self.style().standardIcon(icons.SP_DialogSaveButton))
        self.save_row.setActivatable(True)
        self.save_row.setShowDivider(True)
        save_switch = ASwitch(self.save_row)
        save_switch.setChecked(Arrera_Theme.instance().isPersistenceEnabled())
        save_switch.toggled.connect(self._on_persistence_toggled)
        self.save_row.setWidget(save_switch)

        toast_row = ASettingRow(
            self.tr("Tester la notification flottante"),
            self.tr("Affiche un AToast en bas de la fenêtre"),
            card,
        )
        toast_row.setIcon(self.style().standardIcon(icons.SP_MessageBoxInformation))
        self.toast_button = APushButton(self.tr("Afficher Toast"), toast_row)
        self.toast_button.setVariant(APushButton.Variant.Secondary)
        self.toast_button.clicked.connect(self._show_success_toast)
        toast_row.setWidget(self.toast_button)

        card_layout.addWidget(self.save_row)
        card_layout.addWidget(toast_row)
        layout.insertWidget(layout.count() - 1, card)

        self.ui.pushButton.setText(self.tr("Tester Toast Info"))
        self.ui.pushButton.clicked.connect(self._show_info_toast)

    def _on_persistence_toggled(self, enabled):
        Arrera_Theme.instance().setPersistenceEnabled(enabled)
        if enabled:
            text, type_ = self.tr("Persistance du thème activée"), AToast.Type.Success
        else:
            text, type_ = self.tr("Persistance désactivée"), AToast.Type.Info
        AToast.showToast(self, text, type_)

    def _show_success_toast(self):
        text = self.tr("Thème appliqué avec succès")
        toast = AToast.showToast(self, text, AToast.Type.Success, 4000)
        toast.setAction(self.tr("OK"))

    def _show_info_toast(self):
        AToast.showToast(self, self.tr("Action déclenchée depuis APushButton"), AToast.Type.Info)

    def _setup_tabs(self):
        tabs = self.ui.tabWidget
        self.ui.underlineSwitch.toggled.connect(self._on_underline_toggled)
        for title in (
            self.tr("Réseau"),
            self.tr("Sécurité"),
            self.tr("Extensions"),
            self.tr("Stockage"),
            self.tr("Journal"),
            self.tr("Avancé"),
        ):
            page = QWidget(tabs)
            layout = QVBoxLayout(page)
            layout.setContentsMargins(14, 12, 14, 12)
            text = self.tr("Contenu de l'onglet « %1 »").replace("%1", title)
            layout.addWidget(ALabel(text, ALabel.Typography.Body, page))
            tabs.addTab(page, title)

    def _on_underline_toggled(self, checked):
        styles = ATabWidget.TabStyle
        self.ui.tabWidget.setTabStyle(styles.Underline if checked else styles.Pill)


def main():
    app = QApplication(sys.argv)
    # Nom distinct du GUI de test C++ : chacun garde ses propres réglages.
    QCoreApplication.setOrganizationName("Arrera Softwares")
    QCoreApplication.setApplicationName("ArreraQtTestPython")

    theme = Arrera_Theme()
    theme.setTheme("default")
    theme.setPersistenceEnabled(True)

    window = TestUi()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
