"""Qt Designer avec les widgets Arrera Qt : commande « arrera-qt-designer »."""

import os
from pathlib import Path


def main() -> None:
    """Lance le Designer fourni par PySide6, qui charge register_arrera_qt.py au démarrage."""
    from PySide6.scripts.pyside_tool import designer

    paths = [str(Path(__file__).parent)]
    if existing := os.environ.get("PYSIDE_DESIGNER_PLUGINS"):
        paths.append(existing)
    os.environ["PYSIDE_DESIGNER_PLUGINS"] = os.pathsep.join(paths)
    designer()
