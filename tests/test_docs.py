"""Les exemples Python du README et de docs.md s'exécutent, et leurs liens internes existent."""

import re
from pathlib import Path

import pytest
import shiboken6
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QWidget

import arrera_qt

ROOT = Path(__file__).parent.parent
PAGES = {name: (ROOT / name).read_text(encoding="utf-8") for name in ("README.md", "docs.md")}
EXAMPLES = [
    pytest.param(code, id=f"{name}-{index}")
    for name, page in PAGES.items()
    for index, code in enumerate(re.findall(r"```python\n(.*?)```", page, re.DOTALL))
]


@pytest.mark.parametrize("code", EXAMPLES)
def test_example_runs(qapp, code, tmp_path, monkeypatch):
    # Les icônes citées dans les exemples doivent exister : Qt signale sinon un fichier absent.
    for icon in re.findall(r'"(\w+\.svg)"', code):
        (tmp_path / icon).write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
    (tmp_path / "interface.ui").write_text(
        '<ui version="4.0"><class>F</class><widget class="QWidget" name="F">'
        '<widget class="QPushButton" name="pushButton"/></widget></ui>'
    )
    monkeypatch.chdir(tmp_path)
    parent = QWidget()
    parent.resize(500, 400)
    parent.show()
    exec(compile(code, "exemple", "exec"), {"__name__": "exemple", "parent": parent})
    qapp.processEvents()
    shiboken6.delete(parent)


def test_complete_chat_example(qapp):
    code = next(p.values[0] for p in EXAMPLES if "class Chat(" in p.values[0])
    namespace = {"__name__": "exemple"}
    exec(compile(code, "exemple", "exec"), namespace)
    chat = namespace["Chat"]()
    chat.show()
    chat._input.sendRequested.emit("Salut")
    assert chat._input.isBusy()
    loop = QEventLoop()
    chat._input.busyChanged.connect(loop.quit)
    QTimer.singleShot(10000, loop.quit)
    loop.exec()
    assert not chat._input.isBusy()
    assert chat._view.messages()[-1].text() == "Vous avez écrit : **Salut**"
    shiboken6.delete(chat)


def anchors(page):
    headings = re.findall(r"^#+ (.+)$", re.sub(r"```.*?```", "", page, flags=re.DOTALL), re.M)
    return {re.sub(r"[^\w\- ]", "", h.lower()).strip().replace(" ", "-") for h in headings}


@pytest.mark.parametrize("name", PAGES)
def test_links(name):
    for target in re.findall(r"\]\(([^)\s]+)\)", PAGES[name]):
        if target.startswith("http"):
            continue
        path, _, anchor = target.partition("#")
        assert not path or (ROOT / path).exists(), target
        if anchor:
            assert anchor in anchors(PAGES[path or name]), target


def test_every_public_class_is_documented():
    for name in arrera_qt.__all__:
        assert f"`{name}`" in PAGES["docs.md"], name


def test_install_commands_use_current_version():
    for page in PAGES.values():
        tags = set(re.findall(r"\.git@v([\w.]+)", page))
        assert tags == {arrera_qt.__version__}
