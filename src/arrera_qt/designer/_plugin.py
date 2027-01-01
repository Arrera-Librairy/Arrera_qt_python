"""Widgets proposés dans Qt Designer. La liste suit le plugin C++ (dossier designer)."""

from __future__ import annotations

from typing import NamedTuple

from PySide6.QtCore import QSize, Qt
from PySide6.QtDesigner import QPyDesignerCustomWidgetCollection
from PySide6.QtWidgets import QSizePolicy, QWidget

import arrera_qt


class AChatView(QWidget):
    """Aperçu de la conversation, avec de faux messages.

    Le vrai AChatView hérite de QScrollArea : Designer lui ajouterait un contenu, enregistré dans
    le .ui, qui remplacerait la conversation.
    """

    def __init__(self, parent=None):
        self._view = None
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._view = arrera_qt.AChatView(self)
        self._view.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        sender = arrera_qt.AChatBubble.Sender
        self._view.addMessage("Bonjour, que puis-je faire ?", sender.Assistant)
        self._view.addMessage("Ouvre mon agenda", sender.User)
        self._view.addMessage("Votre agenda est ouvert.", sender.Assistant)

    def sizeHint(self) -> QSize:
        return QSize(360, 280)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._view.setGeometry(self.rect())


class Entry(NamedTuple):
    name: str
    tooltip: str
    properties: dict[str, str] = {}  # textes de départ
    container: bool = False
    children: str = ""


_TABS = "".join(
    f'<widget class="QWidget" name="{name}"><attribute name="title"><string>{title}</string>'
    "</attribute></widget>"
    for name, title in (("tab", "Onglet 1"), ("tab_2", "Onglet 2"))
)

ENTRIES = (
    Entry("AFrame", "Carte arrondie (Filled, Elevated, Outlined)", container=True),
    Entry("AApplicationBar", "Barre de navigation latérale", container=True),
    Entry("AScrollArea", "Zone de défilement avec barres fines", container=True),
    Entry("ATabWidget", "Conteneur à onglets animés", container=True, children=_TABS),
    Entry("APushButton", "Bouton pilule", {"text": "Bouton"}),
    Entry("ANavButton", "Bouton de navigation pour AApplicationBar", {"text": "Onglet"}),
    Entry("ASegmentedButton", "Sélecteur segmenté : ses choix s'ajoutent dans le code"),
    Entry("ASearchBar", "Barre de recherche", {"placeholderText": "Rechercher..."}),
    Entry("ALineEdit", "Champ de texte, avec mot de passe et erreur"),
    Entry("AComboBox", "Liste déroulante"),
    Entry("ASpinBox", "Sélecteur numérique avec boutons - et +"),
    Entry("ASwitch", "Interrupteur animé", {"text": "Option"}),
    Entry("ACheckBox", "Case à cocher animée", {"text": "Case à cocher"}),
    Entry("ARadioButton", "Bouton radio animé", {"text": "Choix"}),
    Entry("ASlider", "Curseur arrondi"),
    Entry("AProgressBar", "Barre de progression"),
    Entry("ALabel", "Texte avec variantes typographiques", {"text": "Texte"}),
    Entry("ASettingRow", "Ligne de réglage", {"title": "Paramètre"}),
    Entry("ACalendar", "Calendrier d'un mois, avec un point sous les jours signalés"),
    Entry("AChatView", "Conversation (Python seulement)"),
    Entry(
        "AChatInput", "Saisie de message (Python seulement)", {"placeholderText": "Votre message"}
    ),
)


def widget_class(entry: Entry) -> type[QWidget]:
    return AChatView if entry.name == "AChatView" else getattr(arrera_qt, entry.name)


def header(entry: Entry) -> str:
    """Même forme que dans le plugin C++ : un .ui s'ouvre avec l'un ou l'autre."""
    return f"arrera_qt/{entry.name.lower()}.h"


def dom_xml(entry: Entry) -> str:
    properties = "".join(
        f'<property name="{name}"><string>{value}</string></property>'
        for name, value in entry.properties.items()
    )
    object_name = entry.name[0].lower() + entry.name[1:]
    return (
        f'<widget class="{entry.name}" name="{object_name}">{properties}{entry.children}</widget>'
    )


def register() -> None:
    for entry in ENTRIES:
        QPyDesignerCustomWidgetCollection.registerCustomWidget(
            widget_class(entry),
            xml=dom_xml(entry),
            tool_tip=entry.tooltip,
            group="Arrera Qt",
            module=header(entry),
            container=entry.container,
        )
