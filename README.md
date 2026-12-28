# Arrera Qt pour Python

Portage Python (PySide6) de la bibliothèque de widgets [Arrera Qt](https://github.com/Arrera-Librairy/Arrera_qt).

Les 21 widgets de la version C++ 1.1.3 sont portés, avec trois widgets de chat en plus.
Les écarts et défauts connus sont listés dans [PORTING.md](PORTING.md).

Prérequis : Python 3.14 ou 3.15 ; macOS 14 au minimum sur Mac.

## Installation

Depuis un tag GitHub :

```bash
python -m pip install "arrera-qt @ git+https://github.com/Arrera-Librairy/Arrera_qt_python.git@v1.1.3"
```

La même ligne, sans `python -m pip install` ni guillemets, se place dans un `requirements.txt`.

## Développement

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest
```

Si le dépôt C++ est présent à côté de celui-ci, dans un dossier `arrera_qt`, les tests vérifient aussi
que les thèmes, le `.ui` et le numéro de version sont identiques.

## Exemples

GUI de test avec tous les widgets, construit à partir de `examples/test_ui/test_ui.ui` :

```bash
.venv/bin/python examples/test_ui/main.py
```

Le `.ui` est relu à chaque lancement : modifiez-le dans Qt Designer, enregistrez, relancez. Un test
vérifie qu'il reste identique à celui du dépôt C++ ; il échouera tant que votre version en diffère.

Démo de chat :

```bash
.venv/bin/python examples/demo_chat.py
```

## Widgets de chat

`AChatView` (la conversation), `AChatBubble` (un message) et `AChatInput` (la saisie) n'existent que
dans la version Python.

```python
from arrera_qt import AChatBubble, AChatInput, AChatView

view = AChatView()
saisie = AChatInput()
saisie.setPlaceholderText("Votre message")


def envoyer(texte):
    view.addMessage(texte, AChatBubble.Sender.User, "Vous")
    saisie.setBusy(True)  # le bouton devient « Arrêter »
    bulle = view.addMessage("", AChatBubble.Sender.Assistant, "Assistant")  # affiche « … »
    worker = MonAssistant(texte, saisie)
    worker.morceau.connect(bulle.appendText)
    worker.finished.connect(lambda: saisie.setBusy(False))
    saisie.stopRequested.connect(worker.requestInterruption)
    worker.start()


saisie.sendRequested.connect(envoyer)
```

`MonAssistant(texte, parent)` est votre propre `QThread` : il interroge l'assistant, émet chaque
morceau par un signal `morceau = Signal(str)` et s'arrête si `isInterruptionRequested()`.
Après `view.clear()`, n'utilisez plus les anciennes bulles.

Le Markdown est mis en forme dans les bulles de l'assistant, y compris pendant que la réponse arrive ;
celles de l'utilisateur gardent le texte tel quel. `bulle.setMarkdownEnabled()` change ce choix et
`bulle.text()` renvoie toujours le texte d'origine. Par prudence :

- le HTML s'affiche comme du texte et les images deviennent des liens : rien n'est chargé tout seul
  (une image sans texte descriptif n'apparaît pas) ;
- un clic n'ouvre que les liens web et e-mail, et la vraie adresse s'affiche au survol ;
- `bulle.setOpenExternalLinks(False)` empêche l'ouverture, pour gérer soi-même `linkActivated`.

## Qt Designer

Le plugin Designer reste dans le dépôt C++ (dossier `designer`) et sert aux deux langages.
Il se compile avec la même version de Qt et le même compilateur que votre Qt Designer ; voir le
[README C++](https://github.com/Arrera-Librairy/Arrera_qt#qt-designer).

Un `.ui` se convertit ainsi :

```bash
pyside6-uic interface.ui -o ui_interface.py
```

## Threads

Aucun widget n'est utilisable hors du thread principal. Faites tout travail long dans un `QThread`
et renvoyez le résultat par un signal.
