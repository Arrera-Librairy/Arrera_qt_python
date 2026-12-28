# Arrera Qt pour Python

Portage Python (PySide6) de la bibliothèque de widgets [Arrera Qt](https://github.com/Arrera-Librairy/Arrera_qt).

> **Portage en cours.** Disponibles : `Arrera_Theme`, `AScrollBar`, `AScrollArea`, `AFrame`, `ALabel`,
> `APushButton`, `ALineEdit`, `ASwitch`, `ACheckBox`, `ARadioButton`, `AComboBox`, `ASearchBar`,
> `ASpinBox`, `ANavButton`, `AApplicationBar`, `ASettingRow` et `ASegmentedButton`.
> L'avancement est suivi dans [PORTING.md](PORTING.md).

Prérequis : Python 3.14 ou 3.15 ; macOS 14 au minimum sur Mac.

## Développement

Le code C++ de référence est un sous-module Git, dans `upstream/cpp` :

```bash
git submodule update --init
python3.14 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest
```

## Démo

```bash
.venv/bin/python examples/demo_chat.py
```

## Qt Designer

Le plugin Designer reste dans le dépôt C++ (`upstream/cpp/designer`) et sert aux deux langages.
Il se compile avec la même version de Qt et le même compilateur que votre Qt Designer ; voir le
[README C++](https://github.com/Arrera-Librairy/Arrera_qt#qt-designer).

Une fois les widgets portés, un `.ui` se convertira ainsi :

```bash
pyside6-uic interface.ui -o ui_interface.py
```

## Threads

Aucun widget n'est utilisable hors du thread principal. Faites tout travail long dans un `QThread`
et renvoyez le résultat par un signal.
