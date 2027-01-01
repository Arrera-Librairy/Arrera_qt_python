# Arrera Qt pour Python

Widgets PySide6 pour les applications **Arrera Softwares**, au style inspiré de GTK4 (libadwaita) et de
Material 3 Expressive, avec thèmes clairs et sombres changeables à chaud.

C'est la version Python de la bibliothèque C++ [Arrera Qt](https://github.com/Arrera-Librairy/Arrera_qt)
1.1.6 : les mêmes widgets et la même API, avec trois widgets de chat en plus.

**Documentation complète : [docs.md](docs.md)**

## Installation

Il faut Python 3.14 ou 3.15 et, sur Mac, macOS 14 au minimum. PySide6 s'installe tout seul.

```bash
python -m pip install "arrera-qt @ git+https://github.com/Arrera-Librairy/Arrera_qt_python.git@v1.1.6.post1"
```

Dans un `requirements.txt` :

```text
arrera-qt @ git+https://github.com/Arrera-Librairy/Arrera_qt_python.git@v1.1.6.post1
```

## Démarrage rapide

```python
import sys

from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from arrera_qt import ALabel, APushButton, Arrera_Theme, AToast


def main():
    app = QApplication(sys.argv)
    app.setOrganizationName("Arrera Softwares")
    app.setApplicationName("MonApp")

    theme = Arrera_Theme()  # à créer après QApplication
    theme.setTheme("bleu")
    theme.setPersistenceEnabled(True)  # facultatif : retient le choix de l'utilisateur

    window = QWidget()
    layout = QVBoxLayout(window)
    layout.addWidget(ALabel("Bienvenue", ALabel.Typography.Title))
    button = APushButton("Continuer")
    button.clicked.connect(
        lambda: AToast.showToast(window, "Action validée !", AToast.Type.Success)
    )
    layout.addWidget(button)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
```

## Widgets

| Catégorie | Widget | Rôle |
|---|---|---|
| **Conteneurs** | [`AFrame`](docs.md#aframe) | Carte arrondie |
| | [`AApplicationBar`](docs.md#aapplicationbar) | Barre latérale de navigation |
| | [`AScrollArea`, `AScrollBar`](docs.md#ascrollarea-et-ascrollbar) | Zone et barres de défilement fines |
| | [`ATabWidget`, `ATabBar`](docs.md#atabwidget) | Onglets animés |
| **Boutons** | [`APushButton`](docs.md#apushbutton) | Bouton pilule, 5 variantes |
| | [`ANavButton`](docs.md#anavbutton) | Bouton de navigation |
| | [`ASegmentedButton`](docs.md#asegmentedbutton) | Sélecteur segmenté |
| **Saisie** | [`ASearchBar`](docs.md#asearchbar) | Barre de recherche |
| | [`ALineEdit`](docs.md#alineedit) | Champ de texte, mot de passe, erreur |
| | [`AComboBox`](docs.md#acombobox) | Liste déroulante |
| | [`ASpinBox`](docs.md#aspinbox) | Nombre avec boutons − et + |
| | [`ASwitch`](docs.md#aswitch) | Interrupteur |
| | [`ACheckBox`](docs.md#acheckbox), [`ARadioButton`](docs.md#aradiobutton) | Case à cocher, bouton radio |
| **Affichage** | [`ASlider`](docs.md#aslider) | Curseur |
| | [`AProgressBar`](docs.md#aprogressbar) | Progression |
| | [`ALabel`](docs.md#alabel) | Texte typographié |
| | [`ASettingRow`](docs.md#asettingrow) | Ligne de réglage |
| | [`ACalendar`](docs.md#acalendar) | Calendrier d'un mois |
| | [`AToast`](docs.md#atoast) | Notification flottante |
| **Chat** (Python seulement) | [`AChatView`](docs.md#achatview) | Conversation défilante |
| | [`AChatBubble`](docs.md#achatbubble) | Message, avec Markdown |
| | [`AChatInput`](docs.md#achatinput) | Saisie avec envoi et arrêt |

## Qt Designer

Le module contient un plugin pour Qt Designer. Pour glisser-déposer les widgets Arrera Qt :

```bash
arrera-qt-designer interface.ui
```

Pour ouvrir ensuite le fichier dans votre application, même compilée avec PyInstaller :

```python
from arrera_qt import load_ui

window, ui = load_ui("interface.ui")
window.show()
```

Voir [docs.md](docs.md#9-qt-designer).

## Exemples

À lancer depuis une copie du dépôt :

- `python examples/test_ui/main.py` : tous les widgets du C++, à partir de `test_ui.ui`. Le fichier est
  relu à chaque lancement : modifiez-le dans Qt Designer, enregistrez, relancez.
- `python examples/demo_chat.py` : les widgets de chat, avec des réponses simulées.

## Développement

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest
```

Si le dépôt C++ est présent à côté de celui-ci, dans un dossier `arrera_qt`, les tests vérifient aussi
que les thèmes, le `.ui` et le numéro de version sont identiques. Les écarts avec le C++ et les défauts
connus sont listés dans [PORTING.md](PORTING.md).
