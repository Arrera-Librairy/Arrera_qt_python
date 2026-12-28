"""Rendu du Markdown d'AChatBubble aux couleurs du thème. Ne pas exporter."""

from __future__ import annotations

from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QTextBlock,
    QTextBlockFormat,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextFormat,
    QTextFrameFormat,
    QTextTable,
)

from arrera_qt._qt import blend_colors, with_alpha
from arrera_qt.arrera_theme import Arrera_Theme

# Le HTML d'une réponse s'affiche comme du texte, il n'est jamais interprété.
_FEATURES = (
    QTextDocument.MarkdownFeature.MarkdownDialectGitHub
    | QTextDocument.MarkdownFeature.MarkdownNoHTML
)
_Property = QTextFormat.Property
_HEADING_SIZES = {1: 2, 2: 1}  # crans au-dessus du texte ; les titres suivants sont juste gras
_INDENT = 22
_OBJECT = "\ufffc"  # caractère qui tient la place d'une image


def render_markdown(document: QTextDocument, text: str, text_col: QColor, accent: QColor) -> None:
    """Remplace le contenu du document par le rendu du texte Markdown."""
    document.setMarkdown(text, _FEATURES)
    document.setIndentWidth(_INDENT)
    # Un seul bloc d'édition : sinon, Qt remet le document en page à chaque retouche.
    edit = QTextCursor(document)
    edit.beginEditBlock()
    _style_document(document, text_col, accent)
    edit.endEditBlock()


def _style_document(document: QTextDocument, text_col: QColor, accent: QColor) -> None:
    tokens = Arrera_Theme.currentTokens()
    code_background = blend_colors(tokens.surfaceElevated, text_col, 0.08)
    _replace_images(document)

    tables: dict[int, QTextTable] = {}
    code_runs: list[list[QTextBlock]] = []
    block = document.begin()
    while block.isValid():
        if _is_code(block):
            if code_runs and code_runs[-1][-1].next() == block:
                code_runs[-1].append(block)
            else:
                code_runs.append([block])
        else:
            _style_block(block, text_col)
            _style_fragments(block, accent, code_background)
        table = QTextCursor(block).currentTable()
        if table is not None:
            tables[table.objectIndex()] = table
        block = block.next()

    for table in tables.values():
        _style_table(table, tokens.outline)
    # En partant de la fin : encadrer un bloc de code décale tout ce qui le suit.
    for run in reversed(code_runs):
        _frame_code(run, code_background)
    _trim_margins(document)


def _is_code(block: QTextBlock) -> bool:
    block_format = block.blockFormat()
    return block_format.hasProperty(_Property.BlockCodeFence) or (
        block_format.nonBreakableLines() and not block_format.headingLevel()
    )


def _code_font_format() -> QTextCharFormat:
    char_format = QTextCharFormat()
    font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
    char_format.setFontFamilies(font.families())
    char_format.setFontFixedPitch(True)
    return char_format


def _replace_images(document: QTextDocument) -> None:
    """Une image devient un lien : rien n'est chargé sans que l'utilisateur ne clique."""
    cursor = document.find(_OBJECT)
    while not cursor.isNull():
        image = cursor.charFormat().toImageFormat()
        link = QTextCharFormat()
        link.setAnchor(True)
        link.setAnchorHref(image.name())
        label = image.property(_Property.ImageAltText) or image.name() or "image"
        cursor.insertText(str(label).replace(_OBJECT, ""), link)
        cursor = document.find(_OBJECT, cursor)


def _style_block(block: QTextBlock, text_col: QColor) -> None:
    cursor = QTextCursor(block)
    block_format = block.blockFormat()
    level = block_format.headingLevel()
    if level:
        block_format.setTopMargin(10)
        block_format.setBottomMargin(4)
        size = QTextCharFormat()
        size.setProperty(_Property.FontSizeAdjustment, _HEADING_SIZES.get(level, 0))
        size.setFontWeight(QFont.Weight.Bold)
        _merge(block, size)
    elif block.textList() is not None:
        block_format.setTopMargin(2)
        block_format.setBottomMargin(2)
    quote = block_format.intProperty(_Property.BlockQuoteLevel)
    if quote:
        block_format.setLeftMargin(_INDENT * quote)
        muted = QTextCharFormat()
        muted.setForeground(with_alpha(text_col, 165))
        _merge(block, muted)
    cursor.setBlockFormat(block_format)


def _merge(block: QTextBlock, char_format: QTextCharFormat) -> None:
    cursor = QTextCursor(block)
    cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
    cursor.mergeCharFormat(char_format)


def _style_fragments(block: QTextBlock, accent: QColor, code_background: QColor) -> None:
    changes = []
    iterator = block.begin()
    while not iterator.atEnd():
        fragment = iterator.fragment()
        char_format = fragment.charFormat()
        if char_format.fontFixedPitch():
            char_format.merge(_code_font_format())
            char_format.setBackground(code_background)
        if char_format.isAnchor():
            # Texte de la couleur normale, souligné par la couleur d'accent : certains thèmes ont
            # un accent trop pâle pour être lu.
            char_format.clearForeground()
            char_format.setFontUnderline(True)
            char_format.setUnderlineColor(accent)
        if char_format != fragment.charFormat():
            changes.append((fragment.position(), fragment.length(), char_format))
        iterator += 1

    for position, length, char_format in changes:
        cursor = QTextCursor(block)
        cursor.setPosition(position)
        cursor.setPosition(position + length, QTextCursor.MoveMode.KeepAnchor)
        cursor.setCharFormat(char_format)


def _style_table(table: QTextTable, outline: QColor) -> None:
    table_format = table.format()
    table_format.setBorder(1)
    table_format.setBorderCollapse(True)
    table_format.setBorderStyle(QTextFrameFormat.BorderStyle.BorderStyle_Solid)
    table_format.setBorderBrush(outline)
    table_format.setCellPadding(5)
    table_format.setCellSpacing(0)
    table.setFormat(table_format)
    first = table.cellAt(0, 0).firstCursorPosition()
    if (
        not first.block().text()
        and first.block() != table.cellAt(0, 0).lastCursorPosition().block()
    ):
        first.deleteChar()  # Qt laisse une ligne vide dans la première case
    bold = QTextCharFormat()
    bold.setFontWeight(QFont.Weight.Bold)
    for row in range(table.rows()):
        for column in range(table.columns()):
            cell = table.cellAt(row, column)
            cursor = cell.firstCursorPosition()
            block_format = cursor.blockFormat()
            block_format.setTopMargin(0)
            block_format.setBottomMargin(0)
            cursor.setBlockFormat(block_format)
            if row == 0:
                _merge(cursor.block(), bold)
    _collapse(table.firstCursorPosition().block().previous())
    _collapse(table.lastCursorPosition().block().next())


def _frame_code(run: list[QTextBlock], background: QColor) -> None:
    cursor = QTextCursor(run[0])
    last = run[-1]
    cursor.setPosition(last.position() + last.length() - 1, QTextCursor.MoveMode.KeepAnchor)
    block_format = QTextBlockFormat()
    block_format.setNonBreakableLines(False)  # sinon, les lignes longues seraient coupées net
    cursor.setBlockFormat(block_format)
    cursor.mergeCharFormat(_code_font_format())

    frame_format = QTextFrameFormat()
    frame_format.setBackground(background)
    frame_format.setPadding(8)
    frame_format.setTopMargin(4)
    frame_format.setBottomMargin(4)
    frame = cursor.insertFrame(frame_format)
    _collapse(frame.firstCursorPosition().block().previous())
    _collapse(frame.lastCursorPosition().block().next())


def _collapse(block: QTextBlock) -> None:
    """Réduit la ligne vide que Qt impose avant et après un cadre ou un tableau."""
    if not block.isValid() or block.text():
        return
    block_format = QTextBlockFormat()
    block_format.setLineHeight(1, QTextBlockFormat.LineHeightTypes.FixedHeight.value)
    QTextCursor(block).setBlockFormat(block_format)


def _trim_margins(document: QTextDocument) -> None:
    first, last = document.firstBlock(), document.lastBlock()
    block_format = first.blockFormat()
    block_format.setTopMargin(0)
    QTextCursor(first).setBlockFormat(block_format)
    block_format = last.blockFormat()
    block_format.setBottomMargin(0)
    QTextCursor(last).setBlockFormat(block_format)
