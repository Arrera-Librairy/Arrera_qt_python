# Arrera Qt pour Python

Portage Python (PySide6) de la bibliothèque de widgets [Arrera Qt](https://github.com/Arrera-Librairy/Arrera_qt).

Les 21 widgets de la version C++ 1.1.2 sont portés. Les écarts et défauts connus sont listés dans
[PORTING.md](PORTING.md).

Prérequis : Python 3.14 ou 3.15 ; macOS 14 au minimum sur Mac.

## Développement

Le code C++ de référence est un sous-module Git, dans `upstream/cpp` :

```bash
git submodule update --init
python3.14 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest
```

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

## Qt Designer

Le plugin Designer reste dans le dépôt C++ (`upstream/cpp/designer`) et sert aux deux langages.
Il se compile avec la même version de Qt et le même compilateur que votre Qt Designer ; voir le
[README C++](https://github.com/Arrera-Librairy/Arrera_qt#qt-designer).

Un `.ui` se convertit ainsi :

```bash
pyside6-uic interface.ui -o ui_interface.py
```

## Threads

Aucun widget n'est utilisable hors du thread principal. Faites tout travail long dans un `QThread`
et renvoyez le résultat par un signal.
