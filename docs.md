# Documentation — Arrera Qt pour Python

## Sommaire

1. [Installation](#1-installation)
2. [Bon à savoir](#2-bon-à-savoir)
3. [Thèmes](#3-thèmes) : [`Arrera_Theme`](#arrera_theme), [`ArreraThemeTokens`](#arrerathemetokens), [thème personnalisé](#thème-personnalisé)
4. [Conteneurs](#4-conteneurs) : [`AFrame`](#aframe), [`AApplicationBar`](#aapplicationbar), [`AScrollArea` et `AScrollBar`](#ascrollarea-et-ascrollbar), [`ATabWidget`](#atabwidget)
5. [Boutons et navigation](#5-boutons-et-navigation) : [`APushButton`](#apushbutton), [`ANavButton`](#anavbutton), [`ASegmentedButton`](#asegmentedbutton)
6. [Saisie](#6-saisie) : [`ASearchBar`](#asearchbar), [`ALineEdit`](#alineedit), [`AComboBox`](#acombobox), [`ASpinBox`](#aspinbox), [`ASwitch`](#aswitch), [`ACheckBox`](#acheckbox), [`ARadioButton`](#aradiobutton)
7. [Affichage](#7-affichage) : [`ASlider`](#aslider), [`AProgressBar`](#aprogressbar), [`ALabel`](#alabel), [`ASettingRow`](#asettingrow), [`ACalendar`](#acalendar), [`AToast`](#atoast)
8. [Chat](#8-chat) : [exemple complet](#exemple-complet), [`AChatView`](#achatview), [`AChatBubble`](#achatbubble), [`AChatInput`](#achatinput)
9. [Qt Designer](#9-qt-designer) : [`load_ui`](#load_ui)

---

## 1. Installation

```bash
python -m pip install "arrera-qt @ git+https://github.com/Arrera-Librairy/Arrera_qt_python.git@v1.1.6.post1"
```

Il faut Python 3.14 ou 3.15 et, sur Mac, macOS 14 au minimum. Pour changer de version, remplacez le tag
à la fin de l'adresse. Un exemple d'application minimale se trouve dans le [README](README.md#démarrage-rapide).

---

## 2. Bon à savoir

- **Import :** tout s'importe depuis `arrera_qt`, par exemple `from arrera_qt import AFrame, ALabel`.
- **Propriétés :** on les lit avec des parenthèses et on les change avec `set…` : `frame.cornerRadius()`,
  `frame.setCornerRadius(18)`. `property()` et `setProperty()` de Qt fonctionnent aussi.
- **Énumérations :** elles sont dans leur classe, comme `AFrame.CardStyle.Elevated`.
- **API de Qt :** chaque widget garde les méthodes et signaux de la classe Qt dont il hérite.
- **Parent :** c'est toujours le dernier argument, facultatif : `APushButton("OK", parent)` ou
  `APushButton("OK", parent=parent)`.
- **Threads :** aucun widget n'est utilisable hors du thread principal. Faites tout travail long dans un
  `QThread` et renvoyez le résultat par un signal.

Dans les exemples ci-dessous, `parent` est un `QWidget` de votre application.

---

## 3. Thèmes

### `Arrera_Theme`

**Hérite de :** `QObject`

Applique le thème à toute l'application. Créez-en un seul, après `QApplication` et avant les fenêtres.
Les widgets déjà affichés suivent chaque changement immédiatement.

Thèmes intégrés : `default`, `blanc`, `blanc_gris`, `bleu`, `bleu_blanc`, `bleu_violet`, `gris`, `jaune`,
`orange`, `rose`, `rouge`.

```python
from arrera_qt import Arrera_Theme

theme = Arrera_Theme.instance()
theme.setTheme("bleu")
theme.setThemeMode(Arrera_Theme.ThemeMode.Dark)
```

| Méthode | Rôle |
|---|---|
| `Arrera_Theme.instance()` | L'instance unique, créée au besoin |
| `Arrera_Theme.availableThemes()` | Les noms des thèmes intégrés |
| `Arrera_Theme.currentTokens()` | Les couleurs et dimensions actives |
| `setTheme(nom_ou_chemin)` | Charge un thème intégré ou un fichier JSON ; renvoie `False` en cas d'échec |
| `loadThemeFromJson(chemin)` | Charge un fichier JSON |
| `currentTheme()` | Le nom ou le chemin du thème actif |
| `setThemeMode(mode)`, `themeMode()` | `ThemeMode.Auto` (suit le système), `Light` ou `Dark` |
| `activeColorScheme()` | Le mode réellement affiché (`Qt.ColorScheme`) |
| `setPersistenceEnabled(actif, groupe="ArreraTheme")` | Enregistre le thème et le mode dans `QSettings`, et les restaure |
| `restoreSavedTheme()` | Restaure le choix enregistré |

**Signaux :** `themeChanged(str)`, `themeModeChanged(ThemeMode)`, `colorSchemeChanged(Qt.ColorScheme)`

Avec `setPersistenceEnabled(True)`, définissez d'abord `setOrganizationName()` et `setApplicationName()`
sur l'application : `QSettings` s'en sert pour savoir où enregistrer.

### `ArreraThemeTokens`

Utile pour dessiner vos propres widgets aux couleurs du thème.

| Champ | Type | Rôle |
|---|---|---|
| `surfaceContainer` | `QColor` | Fond des barres et des champs |
| `surfaceElevated` | `QColor` | Fond des cartes surélevées et des menus |
| `outline`, `outlineVariant` | `QColor` | Bordure normale, bordure discrète |
| `success`, `warning`, `danger` | `QColor` | Couleurs de sens |
| `onSemantic` | `QColor` | Texte posé sur une couleur de sens |
| `radiusSmall`, `radiusMedium`, `radiusLarge` | `int` | Arrondis, 8, 12 et 16 px par défaut |
| `animationDuration` | `int` | Durée des animations, 140 ms par défaut |

```python
from arrera_qt import Arrera_Theme

couleur_erreur = Arrera_Theme.currentTokens().danger
```

### Thème personnalisé

```json
{
  "tokens": { "radiusMedium": 12, "animationDuration": 140 },
  "light": {
    "Window": "#FFFFFF",
    "WindowText": "#0E1726",
    "Base": "#FFFFFF",
    "AlternateBase": "#F6F7FB",
    "Text": "#0E1726",
    "Button": "#FFFFFF",
    "ButtonText": "#0E1726",
    "Highlight": "#4F46E5",
    "HighlightedText": "#FFFFFF",
    "tokens": { "outline": "#CBD5E1", "danger": "#D92D20" }
  },
  "dark": {
    "Window": "#0E1116",
    "WindowText": "#E8EDF2",
    "Base": "#1E1E1E",
    "AlternateBase": "#12161F",
    "Text": "#E8EDF2",
    "Button": "#11151C",
    "ButtonText": "#E8EDF2",
    "Highlight": "#6D5EFC",
    "HighlightedText": "#0B0F14"
  }
}
```

Les sections `tokens` sont facultatives : les valeurs absentes sont déduites des autres couleurs.
Chargez le fichier avec `theme.setTheme("/chemin/mon_theme.json")`.

---

## 4. Conteneurs

### `AFrame`

**Hérite de :** `QFrame`

Carte aux coins arrondis.

- **`CardStyle` :** `Filled` (par défaut, sans contour), `Elevated` (liseré et ombre), `Outlined` (contour seul)
- **Propriétés :** `cardStyle`, `cornerRadius`, `backgroundColor` (et `resetBackgroundColor()`)
- **Signaux :** `cardStyleChanged(CardStyle)`, `cornerRadiusChanged(int)`

```python
from PySide6.QtWidgets import QVBoxLayout

from arrera_qt import AFrame, ALabel

card = AFrame(parent)
card.setCardStyle(AFrame.CardStyle.Elevated)
layout = QVBoxLayout(card)
layout.addWidget(ALabel("Contenu de la carte"))
```

### `AApplicationBar`

**Hérite de :** `QFrame`

Barre latérale arrondie. Elle a déjà un `QVBoxLayout` : ajoutez-y vos boutons avec `layout()`.

```python
from PySide6.QtGui import QIcon

from arrera_qt import AApplicationBar, ANavButton

bar = AApplicationBar(parent)
bar.layout().addWidget(ANavButton(QIcon("accueil.svg"), "Accueil", bar))
bar.layout().addWidget(ANavButton(QIcon("reglages.svg"), "Réglages", bar))
bar.layout().addStretch()
```

### `AScrollArea` et `AScrollBar`

**Héritent de :** `QScrollArea`, `QScrollBar`

`AScrollArea` est une zone de défilement transparente, sans bordure, avec des barres fines.
`AScrollBar` s'utilise aussi seule, sur n'importe quelle vue de Qt.

```python
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QListWidget, QWidget

from arrera_qt import AScrollArea, AScrollBar

area = AScrollArea(parent)
area.setWidget(QWidget())

liste = QListWidget(parent)
liste.setVerticalScrollBar(AScrollBar(Qt.Orientation.Vertical, liste))
```

### `ATabWidget`

**Hérite de :** `QTabWidget`

Onglets animés. Sa barre est une `ATabBar`, qui peut aussi servir seule.

- **`ATabBar.TabStyle` :** `Pill` (par défaut), `Underline`
- **Propriétés :** `tabStyle`, `cardPane` (carte sous les onglets, vrai par défaut), `overflowMenuEnabled`
  (menu ▾ quand les onglets débordent, vrai par défaut), `cornerRadius`
- **Signaux :** `tabStyleChanged(TabStyle)`, `cardPaneChanged(bool)`, `cornerRadiusChanged(int)`

```python
from PySide6.QtWidgets import QWidget

from arrera_qt import ATabBar, ATabWidget

tabs = ATabWidget(parent)
tabs.setTabStyle(ATabBar.TabStyle.Underline)
tabs.addTab(QWidget(), "Général")
tabs.addTab(QWidget(), "Avancé")
```

---

## 5. Boutons et navigation

### `APushButton`

**Hérite de :** `QPushButton`

**Constructeurs :** `APushButton()`, `APushButton(texte)`, `APushButton(icone, texte)`

- **`Variant` :** `Primary` (par défaut), `Secondary`, `Outlined`, `Flat`, `Destructive`
- **Propriétés :** `variant`, `cornerRadius` (`-1` par défaut : pilule), `baseColor` (et `resetBaseColor()`)
- **Signaux :** `variantChanged(Variant)`, `cornerRadiusChanged(int)`

```python
from arrera_qt import APushButton

delete = APushButton("Supprimer", parent)
delete.setVariant(APushButton.Variant.Destructive)
delete.clicked.connect(lambda: print("supprimé"))
```

### `ANavButton`

**Hérite de :** `QAbstractButton`

Bouton de navigation pour [`AApplicationBar`](#aapplicationbar). Un seul est actif à la fois parmi ceux
qui ont le même parent.

- **`LayoutStyle` :** `Horizontal` (par défaut, icône et texte côte à côte), `Vertical` (texte sous l'icône)
- **Propriété :** `layoutStyle`
- **Signal :** `layoutStyleChanged(LayoutStyle)`

```python
from PySide6.QtGui import QIcon

from arrera_qt import ANavButton

home = ANavButton(QIcon("accueil.svg"), "Accueil", parent)
home.setLayoutStyle(ANavButton.LayoutStyle.Vertical)
home.setChecked(True)
```

### `ASegmentedButton`

**Hérite de :** `QWidget`

Choix unique parmi quelques options, utilisable aussi avec les flèches du clavier.

- **Méthodes :** `addSegment(texte, data=None)`, `addSegment(icone, texte, data=None)`, `clear()`, `count()`,
  `currentIndex()`, `setCurrentIndex(i)`, `currentData()`, `setCurrentData(valeur)`, `segmentText(i)`,
  `segmentData(i)`
- **Signaux :** `currentIndexChanged(int)`, `segmentClicked(int)`

```python
from arrera_qt import Arrera_Theme, ASegmentedButton

modes = ASegmentedButton(parent)
modes.addSegment("Auto", data=Arrera_Theme.ThemeMode.Auto)
modes.addSegment("Clair", data=Arrera_Theme.ThemeMode.Light)
modes.addSegment("Sombre", data=Arrera_Theme.ThemeMode.Dark)
modes.currentIndexChanged.connect(
    lambda _index: Arrera_Theme.instance().setThemeMode(modes.currentData())
)
```

---

## 6. Saisie

### `ASearchBar`

**Hérite de :** `QWidget`

- **Propriétés :** `text`, `placeholderText`, `clearButtonEnabled` (vrai par défaut), `searchIconVisible`
  (vrai par défaut), `searchIcon`, `backgroundColor` (et `resetBackgroundColor()`)
- **Méthodes :** `clear()`, `selectAll()`, `lineEdit()` (le champ interne)
- **Signaux :** `textChanged(str)`, `textEdited(str)`, `returnPressed()`, `searchRequested(str)`, `cleared()`

```python
from arrera_qt import ASearchBar

search = ASearchBar(parent)
search.setPlaceholderText("Rechercher un fichier…")
search.searchRequested.connect(lambda texte: print(texte))
```

### `ALineEdit`

**Hérite de :** `QLineEdit`

**Constructeurs :** `ALineEdit()`, `ALineEdit(indication)` — le texte donné est l'indication grisée, pas le
contenu du champ.

- **Propriétés :** `clearButtonEnabled` (faux par défaut), `passwordToggleEnabled` (bouton œil, vrai par
  défaut), `error` (bordure rouge ; se lit avec `hasError()` ou `error()`), `cornerRadius`
- **Signal :** `errorChanged(bool)`

```python
from arrera_qt import ALineEdit

password = ALineEdit("Mot de passe", parent)
password.setEchoMode(ALineEdit.EchoMode.Password)
password.setError(True)
```

### `AComboBox`

**Hérite de :** `QComboBox`

**Propriété :** `cornerRadius`

```python
from arrera_qt import AComboBox, Arrera_Theme

themes = AComboBox(parent)
themes.addItems(Arrera_Theme.availableThemes())
themes.currentTextChanged.connect(Arrera_Theme.instance().setTheme)
```

### `ASpinBox`

**Hérite de :** `QSpinBox`

- **Propriété :** `cornerRadius`
- **Signal :** `cornerRadiusChanged(int)`

```python
from arrera_qt import ASpinBox

volume = ASpinBox(parent)
volume.setRange(0, 100)
volume.setValue(42)
volume.setSuffix(" %")
```

### `ASwitch`

**Hérite de :** `QAbstractButton`

- **Constructeurs :** `ASwitch()`, `ASwitch(texte)`
- **Propriété :** `activeColor` (et `resetActiveColor()`)

```python
from arrera_qt import ASwitch

notifications = ASwitch("Activer les notifications", parent)
notifications.setChecked(True)
notifications.toggled.connect(lambda actif: print(actif))
```

### `ACheckBox`

**Hérite de :** `QCheckBox`

Case à cocher animée, avec état partiel si `setTristate(True)`.

```python
from arrera_qt import ACheckBox

accept = ACheckBox("Accepter les conditions", parent)
accept.toggled.connect(lambda coche: print(coche))
```

### `ARadioButton`

**Hérite de :** `QRadioButton`

Un seul est coché à la fois parmi ceux qui ont le même parent.

```python
from arrera_qt import ARadioButton

first = ARadioButton("Option 1", parent)
second = ARadioButton("Option 2", parent)
first.setChecked(True)
```

---

## 7. Affichage

### `ASlider`

**Hérite de :** `QSlider`

**Constructeurs :** `ASlider()`, `ASlider(orientation)`. Un clic sur la piste y amène directement le curseur.

```python
from PySide6.QtCore import Qt

from arrera_qt import ASlider

slider = ASlider(Qt.Orientation.Horizontal, parent)
slider.setRange(0, 100)
slider.setValue(50)
```

### `AProgressBar`

**Hérite de :** `QProgressBar`

Barre fine par défaut ; `setTextVisible(True)` l'épaissit et affiche le pourcentage. `setRange(0, 0)` lance
l'animation d'attente.

```python
from arrera_qt import AProgressBar

progress = AProgressBar(parent)
progress.setValue(65)
progress.setTextVisible(True)

waiting = AProgressBar(parent)
waiting.setRange(0, 0)
```

### `ALabel`

**Hérite de :** `QLabel`

**Constructeurs :** `ALabel()`, `ALabel(texte)`, `ALabel(texte, typographie)`

- **`Typography` :** `Title`, `Subtitle`, `Body` (par défaut), `Caption` (petit et atténué)
- **Propriétés :** `typography`, `muted` (texte atténué)
- **Signaux :** `typographyChanged(Typography)`, `mutedChanged(bool)`

```python
from arrera_qt import ALabel

title = ALabel("Paramètres", ALabel.Typography.Title, parent)
```

### `ASettingRow`

**Hérite de :** `QWidget`

Ligne de réglage : icône facultative, titre, sous-titre, et un widget à droite.

- **Propriétés :** `title`, `subtitle`, `icon`, `activatable`, `showDivider`
- **Méthodes :** `setWidget(widget)`, `widget()`
- **Signaux :** `activated()`, `titleChanged(str)`, `subtitleChanged(str)`

Avec `setActivatable(True)`, un clic n'importe où sur la ligne bascule le bouton à cocher placé à droite.

```python
from arrera_qt import ASettingRow, ASwitch

row = ASettingRow("Mode sombre", "Suit l'apparence du système", parent)
row.setActivatable(True)
row.setWidget(ASwitch(row))
```

### `ACalendar`

**Hérite de :** `QWidget`

Calendrier d'un mois. Le jour choisi est dans un rond plein, aujourd'hui dans un rond pâle, et un point
signale les jours voulus. La semaine commence le lundi ; les noms suivent la langue du système, ou celle
donnée par `setLocale()`.

- **Propriété :** `selectedDate` (aujourd'hui au départ ; `QDate()` retire le choix)
- **Méthodes :** `markedDates()`, `setMarkedDates(dates)`, `displayedMonth()` (le premier jour du mois),
  `setDisplayedMonth(date)`, `showPreviousMonth()`, `showNextMonth()`
- **Signaux :** `dateSelected(QDate)` quand l'utilisateur choisit un jour, `selectedDateChanged(QDate)` à
  chaque changement, même par le code, `monthChanged(int annee, int mois)`

Les dates peuvent être données en `QDate` ou en `datetime.date`. Au clavier : flèches pour changer de jour,
Page précédente et Page suivante pour changer de mois, Début et Fin pour aller au bord du mois.

```python
from PySide6.QtCore import QDate

from arrera_qt import ACalendar

calendar = ACalendar(parent)
calendar.setMarkedDates([QDate(2026, 12, 3), QDate(2026, 12, 9)])
calendar.dateSelected.connect(lambda date: print(date.toString("yyyy-MM-dd")))
```

### `AToast`

**Hérite de :** `QWidget`

Notification en bas de la fenêtre.

- **`Type` :** `Info`, `Success`, `Warning`, `Danger`
- **Le plus simple :** `AToast.showToast(fenetre, message, type, duree_ms)`, qui affiche la notification,
  la renvoie, puis la supprime. La durée est de 3500 ms par défaut ; `0` la laisse jusqu'à sa fermeture.
- **Méthodes :** `setMessage()`, `setToastType()`, `setAction(texte)`, `clearAction()`, `setDuration(ms)`,
  `showAnimated()`, `dismiss()`
- **Signaux :** `actionTriggered()`, `dismissed()`

```python
from arrera_qt import AToast

toast = AToast.showToast(parent, "Fichier supprimé", AToast.Type.Success, 4000)
toast.setAction("Annuler")
toast.actionTriggered.connect(lambda: print("annulé"))
```

---

## 8. Chat

Ces trois widgets n'existent que dans la version Python.

### Exemple complet

La réponse est produite dans un `QThread`, pour ne pas bloquer la fenêtre. Remplacez le contenu de `run()`
par l'appel à votre assistant.

```python
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QVBoxLayout, QWidget

from arrera_qt import AChatBubble, AChatInput, AChatView


class Reponse(QThread):
    morceau = Signal(str)

    def __init__(self, question, parent):
        super().__init__(parent)
        self._question = question

    def run(self):
        for mot in ["Vous", " avez", " écrit", " :", f" **{self._question}**"]:
            if self.isInterruptionRequested():
                return
            self.morceau.emit(mot)
            self.msleep(100)


class Chat(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._view = AChatView()
        self._input = AChatInput()
        self._input.setPlaceholderText("Votre message")
        self._input.sendRequested.connect(self._send)
        layout = QVBoxLayout(self)
        layout.addWidget(self._view, 1)
        layout.addWidget(self._input)

    def _send(self, text):
        self._view.addMessage(text, AChatBubble.Sender.User, "Vous")
        bubble = self._view.addMessage("", AChatBubble.Sender.Assistant, "Assistant")
        self._input.setBusy(True)

        reponse = Reponse(text, self)
        reponse.morceau.connect(bubble.appendText)
        reponse.finished.connect(self._done)
        reponse.finished.connect(reponse.deleteLater)
        self._input.stopRequested.connect(reponse.requestInterruption)
        reponse.start()

    def _done(self):
        self._input.setBusy(False)
```

Attendez la fin du thread avant de fermer l'application : Qt s'arrête brutalement si un `QThread` est
détruit pendant qu'il travaille.

### `AChatView`

**Hérite de :** `AScrollArea`

La conversation. Elle suit la réponse en cours, sauf si l'utilisateur est remonté pour relire.

- **`addMessage(texte, sender=Sender.Assistant, author="")`** : ajoute un message et renvoie sa bulle. Un
  message `User` ramène toujours en bas.
- **Méthodes :** `messages()`, `messageCount()`, `clear()`, `scrollToEnd()`, `isFollowing()`

Après `clear()`, n'utilisez plus les anciennes bulles : elles sont supprimées.

### `AChatBubble`

**Hérite de :** `QWidget`

**Constructeurs :** `AChatBubble()`, `AChatBubble(texte)`, `AChatBubble(texte, sender)`

- **`Sender` :** `User` (à droite), `Assistant` (par défaut, à gauche)
- **Propriétés :** `text`, `messageSender`, `author` (nom au-dessus du texte), `maximumTextWidth` (520 px par
  défaut), `markdownEnabled` (se lit aussi avec `isMarkdownEnabled()`)
- **Méthodes :** `appendText(morceau)` pour une réponse progressive, `setOpenExternalLinks(actif)`
- **Signaux :** `textChanged(str)`, `linkActivated(str)`

Une bulle `Assistant` vide affiche « … ».

**Markdown.** Il est mis en forme chez `Assistant` et laissé tel quel chez `User`, sauf choix contraire avec
`setMarkdownEnabled()`. `text()` renvoie toujours le texte d'origine. Sont pris en charge : titres, gras,
italique, listes, cases à cocher, citations, tableaux, liens et blocs de code. Un simple retour à la ligne
devient un espace ; il faut une ligne vide pour changer de paragraphe.

**Sécurité.**

- Le HTML s'affiche comme du texte.
- Les images deviennent des liens, et rien n'est chargé tout seul. Une image sans texte descriptif
  n'apparaît pas.
- Un clic n'ouvre que les liens web et e-mail, et la vraie adresse s'affiche au survol.
- `setOpenExternalLinks(False)` empêche l'ouverture ; `linkActivated` est émis dans tous les cas.

```python
from arrera_qt import AChatBubble

bubble = AChatBubble("", AChatBubble.Sender.Assistant, parent)
bubble.setAuthor("Assistant")
bubble.appendText("Du **gras** et ")
bubble.appendText("du `code`.")
```

### `AChatInput`

**Hérite de :** `QWidget`

Champ de plusieurs lignes : Entrée envoie, Maj+Entrée va à la ligne. Il se vide à l'envoi.

- **Propriétés :** `text`, `placeholderText`, `busy` (se lit aussi avec `isBusy()`), `maximumVisibleLines`
  (6 par défaut)
- **Méthode :** `clear()`
- **Signaux :** `sendRequested(str)`, `stopRequested()`, `textChanged()`, `busyChanged(bool)`

Avec `setBusy(True)`, le bouton devient « Arrêter » et l'envoi est bloqué, mais on peut déjà écrire la suite.

---

## 9. Qt Designer

Qt Designer est installé avec PySide6. Cette commande l'ouvre avec les widgets Arrera Qt, à glisser-déposer
depuis le groupe **Arrera Qt** :

```bash
arrera-qt-designer interface.ui
```

- Lancez-la dans l'environnement Python où `arrera-qt` est installé ; le nom du fichier est facultatif.
- `AChatView` montre de faux messages dans Designer. Ils ne sont pas enregistrés dans le `.ui`.
- Les choix d'un `ASegmentedButton` s'ajoutent dans le code, avec `addSegment()`.
- Les styles (`cardStyle`, `variant`…) sont des nombres : ce sont les valeurs des énumérations, à partir de 0.
  Par exemple, `cardStyle` vaut 0 pour `Filled`, 1 pour `Elevated` et 2 pour `Outlined`.

Pour un `.ui` destiné au C++, ou pour utiliser le Designer de votre installation de Qt, compilez plutôt le
plugin du [dépôt C++](https://github.com/Arrera-Librairy/Arrera_qt#qt-designer).

Sans plugin, placez un widget Qt standard, puis **Promote to…** avec le nom de la classe Arrera (par exemple
`APushButton`) et le fichier d'en-tête `arrera_qt/apushbutton.h`. Pour `AChatView` et `AChatInput`, partez d'un
**Widget** (`QWidget`) : promouvoir une *Scroll Area* en `AChatView` provoque une erreur au premier message.

### `load_ui`

Charge un `.ui` directement, sans conversion :

```python
from arrera_qt import load_ui

window, ui = load_ui("interface.ui")
ui.pushButton.clicked.connect(window.close)
window.show()
```

`load_ui(ui_file, parent=None)` renvoie la fenêtre et un objet qui donne accès aux widgets par leur nom.

- **Application compilée :** `load_ui` fonctionne avec PyInstaller, contrairement à `loadUiType` de PySide6.
  Ajoutez vos `.ui` à l'application, par exemple avec `--add-data "ui:ui"`. Les thèmes d'Arrera Qt sont
  embarqués automatiquement.
- **Chemin :** un chemin relatif part du dossier courant. Dans une application, partez plutôt du fichier Python :
  `Path(__file__).parent / "interface.ui"`.
- **Images :** si le `.ui` utilise `images.qrc`, le module `images_rc` doit exister
  (`pyside6-rcc images.qrc -o images_rc.py`). Importez-le aussi dans votre code, pour que PyInstaller l'embarque.
- **Styles :** ceux choisis dans Qt Designer (`variant`, `cardStyle`, `tabStyle`…) sont appliqués, que le `.ui`
  vienne du Designer C++ ou de `arrera-qt-designer`.
- **Espaceurs :** ils sont affichés, mais pas accessibles par leur nom.

Vous pouvez aussi convertir le fichier en Python, à refaire après chaque modification :

```bash
pyside6-uic interface.ui -o ui_interface.py
```
