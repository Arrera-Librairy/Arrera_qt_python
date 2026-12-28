"""Barre de recherche en forme de pilule, avec loupe et bouton effacer."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QVariantAnimation, Signal, Slot
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPalette, QPen
from PySide6.QtWidgets import QAbstractButton, QHBoxLayout, QLineEdit, QWidget

from arrera_qt._qt import AProperty, blend_colors, with_alpha
from arrera_qt.arrera_theme import Arrera_Theme


class SearchIconWidget(QWidget):
    """Loupe, ou icône personnalisée de la barre parente. Interne à ASearchBar."""

    def __init__(self, parent: ASearchBar):
        super().__init__(parent)
        self.setFixedSize(20, 20)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            # Lue chez le parent : garder une référence vers lui créerait un cycle.
            custom_icon = self.parentWidget()._customSearchIcon
            if not custom_icon.isNull():
                mode = QIcon.Mode.Normal if self.isEnabled() else QIcon.Mode.Disabled
                custom_icon.paint(painter, self.rect(), Qt.AlignmentFlag.AlignCenter, mode)
                return

            text_col = self.palette().color(QPalette.ColorRole.WindowText)
            painter.setPen(
                QPen(
                    with_alpha(text_col, 155 if self.isEnabled() else 95),
                    1.8,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                    Qt.PenJoinStyle.RoundJoin,
                )
            )
            painter.setBrush(Qt.BrushStyle.NoBrush)

            # Loupe vectorielle centrée (20x20)
            painter.drawEllipse(QRectF(3.5, 3.5, 9.5, 9.5))
            painter.drawLine(QPointF(11.6, 11.6), QPointF(16.2, 16.2))


class ClearSearchButton(QAbstractButton):
    """Croix d'effacement. Interne à ASearchBar."""

    def __init__(self, parent=None):
        self._hovered = False
        super().__init__(parent)
        self.setFixedSize(26, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setToolTip(self.tr("Effacer"))

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            text_col = self.palette().color(QPalette.ColorRole.WindowText)

            if self.isDown() or self._hovered:
                painter.setBrush(with_alpha(text_col, 42 if self.isDown() else 24))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(self.rect())

            icon_col = with_alpha(text_col, 220 if self._hovered else 155)
            painter.setPen(QPen(icon_col, 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))

            m = 8.5
            width, height = self.width(), self.height()
            painter.drawLine(QPointF(m, m), QPointF(width - m, height - m))
            painter.drawLine(QPointF(width - m, m), QPointF(m, height - m))


class ASearchBar(QWidget):
    """Hérite de QWidget, pas de QLineEdit : voir lineEdit() pour le champ interne."""

    textChanged = Signal(str)
    textEdited = Signal(str)
    returnPressed = Signal()
    searchRequested = Signal(str)
    cleared = Signal()

    def __init__(self, parent=None):
        self._lineEdit = None
        self._layout = None
        self._searchIconWidget = None
        self._clearBtn = None
        self._clearButtonEnabled = True
        self._searchIconVisible = True
        self._hasCustomBaseCol = False
        self._customSearchIcon = QIcon()
        self._baseCol = QColor()
        self._hoverCol = QColor()
        self._focusCol = QColor()
        self._borderCol = QColor()
        self._currentCol = QColor()
        self._anim = None
        super().__init__(parent)

        self.setMinimumHeight(48)
        self.setCursor(Qt.CursorShape.IBeamCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._lineEdit = QLineEdit(self)
        self._lineEdit.setFrame(False)
        self._lineEdit.setAttribute(Qt.WidgetAttribute.WA_MacShowFocusRect, False)
        self._lineEdit.setStyleSheet("QLineEdit { background: transparent; border: none; }")
        self.setFocusProxy(self._lineEdit)

        self._searchIconWidget = SearchIconWidget(self)
        self._clearBtn = ClearSearchButton(self)
        self._clearBtn.setVisible(False)

        self._layout = QHBoxLayout(self)
        self._layout.setSpacing(10)
        self._layout.addWidget(self._searchIconWidget)
        self._layout.addWidget(self._lineEdit, 1)
        self._layout.addWidget(self._clearBtn)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(Arrera_Theme.currentTokens().animationDuration)
        self._anim.valueChanged.connect(self._onAnimationValue)

        self._updateLayoutMargins()
        self._updateLineEditFont()
        self._updateThemeColors()
        self._currentCol = self._targetBackgroundColor()

        self._lineEdit.textChanged.connect(self._onTextChanged)
        self._lineEdit.textEdited.connect(self.textEdited)
        self._lineEdit.returnPressed.connect(self._onReturnPressed)
        self._clearBtn.clicked.connect(self.clear)

        self._lineEdit.installEventFilter(self)

    def _onAnimationValue(self, value: QColor) -> None:
        self._currentCol = QColor(value)
        self.update()

    def _onTextChanged(self, text: str) -> None:
        self._updateClearButtonVisibility()
        self.textChanged.emit(text)

    def _onReturnPressed(self) -> None:
        self.returnPressed.emit()
        self.searchRequested.emit(self._lineEdit.text())

    def _get_text(self) -> str:
        return self._lineEdit.text()

    def setText(self, text: str) -> None:
        self._lineEdit.setText(text)

    def _get_placeholder_text(self) -> str:
        return self._lineEdit.placeholderText()

    def setPlaceholderText(self, text: str) -> None:
        self._lineEdit.setPlaceholderText(text)

    def isClearButtonEnabled(self) -> bool:
        return self._clearButtonEnabled

    def setClearButtonEnabled(self, enable: bool) -> None:
        if self._clearButtonEnabled == enable:
            return
        self._clearButtonEnabled = enable
        self._updateClearButtonVisibility()

    def isSearchIconVisible(self) -> bool:
        return self._searchIconVisible

    def setSearchIconVisible(self, visible: bool) -> None:
        if self._searchIconVisible == visible:
            return
        self._searchIconVisible = visible
        self._searchIconWidget.setVisible(visible)
        self._updateLayoutMargins()

    def _get_search_icon(self) -> QIcon:
        return QIcon(self._customSearchIcon)

    def setSearchIcon(self, icon: QIcon) -> None:
        """Remplace la loupe ; une icône vide la rétablit."""
        self._customSearchIcon = QIcon(icon)
        self._searchIconWidget.update()

    def _get_background_color(self) -> QColor:
        return QColor(self._baseCol)

    def setBackgroundColor(self, col: QColor) -> None:
        """Couleur de fond imposée ; une couleur invalide rend la main au thème."""
        col = QColor(col)
        self._hasCustomBaseCol = col.isValid()
        if self._hasCustomBaseCol:
            self._baseCol = col
        self._refreshColors()

    def resetBackgroundColor(self) -> None:
        self._hasCustomBaseCol = False
        self._refreshColors()

    text = AProperty(str, _get_text, setText, notify=textChanged)
    placeholderText = AProperty(str, _get_placeholder_text, setPlaceholderText)
    clearButtonEnabled = AProperty(bool, isClearButtonEnabled, setClearButtonEnabled)
    searchIconVisible = AProperty(bool, isSearchIconVisible, setSearchIconVisible)
    searchIcon = AProperty(QIcon, _get_search_icon, setSearchIcon)
    backgroundColor = AProperty(QColor, _get_background_color, setBackgroundColor)

    def lineEdit(self) -> QLineEdit:
        return self._lineEdit

    @Slot()
    def clear(self) -> None:
        if not self._lineEdit.text():
            return
        self._lineEdit.clear()
        self._lineEdit.setFocus()
        self.cleared.emit()

    @Slot()
    def selectAll(self) -> None:
        self._lineEdit.selectAll()

    def _refreshColors(self) -> None:
        self._updateThemeColors()
        self._currentCol = self._targetBackgroundColor()
        self.update()

    def _updateLayoutMargins(self) -> None:
        left = 16 if self._searchIconVisible else 20
        right = 12 if self._clearBtn.isVisible() else 20
        self._layout.setContentsMargins(left, 0, right, 0)

    def _updateClearButtonVisibility(self) -> None:
        should_show = self._clearButtonEnabled and bool(self._lineEdit.text()) and self.isEnabled()
        if self._clearBtn.isVisible() != should_show:
            self._clearBtn.setVisible(should_show)
            self._updateLayoutMargins()

    def _updateLineEditFont(self) -> None:
        font = QFont(self.font())
        if font.pointSizeF() > 0:
            font.setPointSizeF(font.pointSizeF() + 1.0)
        elif font.pixelSize() > 0:
            font.setPixelSize(font.pixelSize() + 1)
        self._lineEdit.setFont(font)

    def _updateThemeColors(self) -> None:
        own_palette = self.palette()
        text_col = own_palette.color(QPalette.ColorRole.Text)
        window_text = own_palette.color(QPalette.ColorRole.WindowText)
        tokens = Arrera_Theme.currentTokens()
        enabled = self.isEnabled()

        if self._anim is not None:
            self._anim.setDuration(tokens.animationDuration)

        if not self._hasCustomBaseCol:
            self._baseCol = tokens.surfaceContainer
        self._hoverCol = blend_colors(self._baseCol, window_text, 0.05)
        self._focusCol = tokens.surfaceElevated
        self._borderCol = tokens.outlineVariant

        palette = QPalette(self._lineEdit.palette())
        for role, color in (
            (QPalette.ColorRole.Text, text_col if enabled else with_alpha(text_col, 100)),
            (QPalette.ColorRole.PlaceholderText, with_alpha(text_col, 128 if enabled else 80)),
            (QPalette.ColorRole.Highlight, own_palette.color(QPalette.ColorRole.Highlight)),
            (
                QPalette.ColorRole.HighlightedText,
                own_palette.color(QPalette.ColorRole.HighlightedText),
            ),
        ):
            palette.setColor(role, color)
        self._lineEdit.setPalette(palette)

        self._searchIconWidget.update()
        self._clearBtn.update()

    def _targetBackgroundColor(self) -> QColor:
        if not self.isEnabled():
            return with_alpha(self.palette().color(QPalette.ColorRole.WindowText), 20)
        if self._lineEdit.hasFocus():
            return self._focusCol
        if self.underMouse():
            return self._hoverCol
        return self._baseCol

    def _animateToCurrentState(self) -> None:
        target = self._targetBackgroundColor()
        if not self._currentCol.isValid():
            self._currentCol = target
            self.update()
            return
        self._anim.stop()
        self._anim.setStartValue(self._currentCol)
        self._anim.setEndValue(target)
        self._anim.start()

    def _jumpToCurrentState(self) -> None:
        """Atteint la couleur cible sans animation."""
        self._anim.stop()
        self._currentCol = self._targetBackgroundColor()
        self.update()

    def changeEvent(self, event):
        super().changeEvent(event)
        if self._anim is None:  # construction en cours
            return
        match event.type():
            case QEvent.Type.PaletteChange:
                self._updateThemeColors()
                self._jumpToCurrentState()
            case QEvent.Type.EnabledChange:
                enabled = self.isEnabled()
                self.setCursor(
                    Qt.CursorShape.IBeamCursor if enabled else Qt.CursorShape.ArrowCursor
                )
                self._updateClearButtonVisibility()
                self._updateThemeColors()
                self._jumpToCurrentState()
            case QEvent.Type.FontChange:
                self._updateLineEditFont()
                self.updateGeometry()

    def enterEvent(self, event):
        if self.isEnabled() and not self._lineEdit.hasFocus():
            self._animateToCurrentState()
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self.isEnabled() and not self._lineEdit.hasFocus():
            self._animateToCurrentState()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if self.isEnabled():
            self._lineEdit.setFocus(Qt.FocusReason.MouseFocusReason)
        super().mousePressEvent(event)

    def eventFilter(self, watched, event):
        if watched is self._lineEdit and event.type() in (
            QEvent.Type.FocusIn,
            QEvent.Type.FocusOut,
        ):
            self._animateToCurrentState()
        return super().eventFilter(watched, event)

    def sizeHint(self) -> QSize:
        return QSize(260, max(48, QFontMetrics(self._lineEdit.font()).height() + 22))

    def minimumSizeHint(self) -> QSize:
        return QSize(140, 48)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            painter.setBrush(self._currentCol)
            if not self.isEnabled():
                window_text = self.palette().color(QPalette.ColorRole.WindowText)
                painter.setPen(QPen(with_alpha(window_text, 28), 1.0))
            elif self._lineEdit.hasFocus():
                painter.setPen(QPen(self.palette().color(QPalette.ColorRole.Highlight), 2.0))
            else:
                painter.setPen(QPen(self._borderCol, 1.0))

            rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)
            painter.drawRoundedRect(rect, rect.height() / 2.0, rect.height() / 2.0)
