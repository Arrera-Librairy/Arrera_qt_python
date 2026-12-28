# Portage C++ → Python

| | |
|---|---|
| Version C++ portée | `v1.1.2` (`778d4e7a72fb26502aec691c6a94196369d723e9`) |
| Source | sous-module `upstream/cpp`, **lecture seule** |

## Correspondance

- `include/arrera_qt/<nom>.h` + `src/<nom>.cpp` → `src/arrera_qt/<nom>.py`
- `theme/*.json` et `examples/test_ui/test_ui.ui` : copies octet pour octet, vérifiées par `tests/test_upstream.py`
- `blendColors` / `withAlpha` locaux à chaque `.cpp` → `src/arrera_qt/_qt.py`

## Avancement

- [x] Lot 0 : squelette, `_qt.py`, thèmes, CI
- [x] Lot 1 : `arrera_theme.py`
- [x] Lot 2 : AScrollBar, AScrollArea, AFrame, ALabel, APushButton, ALineEdit
- [x] Lot 3 : `examples/demo_chat.py`
- [x] Lot 4 : ASwitch, ACheckBox, ARadioButton, AComboBox, ASearchBar, ASpinBox
- [x] Lot 5 : ANavButton, AApplicationBar, ASettingRow, ASegmentedButton
- [x] Lot 6 : ASlider, AProgressBar, AToast, ATabWidget
- Lot 7, écarté pour l'instant : essai PyInstaller, documentation finale. La galerie et le test du
  `.ui` existent déjà : `examples/test_ui/main.py` (portage de `test_ui.cpp`)

## Versions

La version Python est celle du C++ porté. Un correctif propre au Python ajoute un suffixe :
`1.1.2.post1`, `1.1.2.post2`, etc.

## Écarts admis avec le C++

- Enums en `enum.IntEnum`, transportées par des `Signal(object)`.
- Toasts sans parent gardés en vie par une référence forte.
- Thèmes lus dans le package, sans `.qrc`.
- `ALineEdit.clearButtonEnabled` : PySide6 ne peut pas redéclarer une propriété de `QLineEdit`.
  `property()` et `setProperty()` sont donc redirigés en Python ; en QSS,
  `qproperty-clearButtonEnabled` agirait sur le bouton natif de Qt.

## Défauts connus du C++ (non corrigés ici)

1. `AApplicationBar` crée son layout, puis uic en crée un second : Qt avertit et ignore le second.
2. `find_package(arrera_qt)` échoue après `cmake --install` avec Qt 6.12.1.
3. `APushButton.setBaseColor` n'a d'effet durable que pour Primary, Destructive et l'état coché.
4. `ASearchBar` est déclarée comme étendant `QLineEdit` dans `test_ui.ui`, mais hérite de `QWidget`.
5. Le QSS `opacity` des boutons de défilement d'`ATabBar` n'est pas pris en charge par Qt.

## Corrections en avance sur le C++ v1.1.2

Faites aussi dans le dépôt C++, mais absentes de la v1.1.2 figée dans `upstream/cpp` : à retirer de
cette liste quand le sous-module pointera sur une version qui les contient.

1. `ALineEdit` et `ASpinBox` suivent les changements de thème à chaud. `ALineEdit` ne fixe plus que
   ses propres rôles de palette ; `ASpinBox` n'a plus de feuille de style sur son champ interne.
2. `ASlider` n'émet plus `sliderMoved` qu'une fois par changement, et plus du tout si la valeur ne
   change pas.
3. Le menu d'`AComboBox` et celui du bouton ▾ d'`ATabWidget` n'ont plus de coins carrés derrière
   l'arrondi. Dans `AComboBox`, l'élément choisi a aussi ses coins arrondis et ses marges.

Les images `combobox_popup*` et `tabs_menu_{light,dark}` viennent donc du C++ corrigé : ajouter
`-DARRERA_QT_CPP_DIR=<dépôt C++>` à la première commande ci-dessous pour les régénérer.

## Widgets propres au Python

`AChatBubble`, `AChatView` et `AChatInput` n'existent pas en C++ : ils ont été écrits ici, sans images
de référence. S'ils sont portés un jour en C++, le comportement à suivre est celui de
`tests/test_chat_widgets.py` et `tests/test_chat_markdown.py`.

## Images de référence

`tests/test_golden.py` compare chaque rendu à celui du C++, avec 0 pixel d'écart exigé.
Les scènes de `tools/golden/main.cpp` et de `tests/golden_scenes.py` doivent rester équivalentes.
Les images de `tests/golden/darwin` viennent de macOS (Qt 6.12.0) ; le test est ignoré en CI et sur
les autres systèmes, faute de références. Pour les régénérer :

```bash
cmake -S tools/golden -B build/golden -DCMAKE_PREFIX_PATH=<chemin de Qt 6.12>
cmake --build build/golden
QT_QPA_PLATFORM=offscreen build/golden/golden tests/golden/theme_golden.json tests/fonts/JetBrainsMono-Regular.ttf tests/golden/darwin
```

## Suivre une nouvelle version C++

1. `git -C upstream/cpp fetch --tags`
2. `git -C upstream/cpp diff v<ancienne>..v<nouvelle> -- include src theme examples`
3. `git -C upstream/cpp checkout v<nouvelle>`
4. Recopier les JSON et le `.ui`, porter les fichiers modifiés, régénérer les images de référence.
5. Aligner `__version__` et ce fichier.
