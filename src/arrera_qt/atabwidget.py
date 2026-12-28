"""Onglets compacts : ATabBar (la barre) et ATabWidget (la barre et ses pages)."""

from __future__ import annotations

import sys
from enum import IntEnum

import shiboken6
from PySide6.QtCore import (
    QAbstractAnimation,
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
)
from PySide6.QtWidgets import QMenu, QTabBar, QTabWidget, QToolButton

from arrera_qt._qt import AProperty, with_alpha
from arrera_qt.arrera_theme import Arrera_Theme

_BAR_HEIGHT = 30
_BAR_GAP = 6


def _argb(color: QColor) -> str:
    return color.name(QColor.NameFormat.HexArgb)


class OverflowMenuButton(QToolButton):
    """Bouton qui liste tous les onglets. Interne à ATabWidget."""

    def __init__(self, parent=None):
        self._hovered = False
        super().__init__(parent)
        self.setFixedSize(_BAR_HEIGHT, _BAR_HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setToolTip(self.tr("Tous les onglets"))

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
            tokens = Arrera_Theme.currentTokens()
            window_text = self.palette().color(QPalette.ColorRole.WindowText)

            background = tokens.surfaceContainer
            if self.isDown():
                background = with_alpha(window_text, 40)
            elif self._hovered:
                background = with_alpha(window_text, 24)

            rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
            painter.setBrush(background)
            painter.setPen(QPen(tokens.outlineVariant, 1.0))
            painter.drawRoundedRect(rect, rect.height() / 2.0, rect.height() / 2.0)

            painter.setPen(
                QPen(
                    with_alpha(window_text, 235 if self._hovered else 185),
                    1.6,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                    Qt.PenJoinStyle.RoundJoin,
                )
            )
            painter.setBrush(Qt.BrushStyle.NoBrush)
            cx = self.width() / 2.0
            cy = self.height() / 2.0
            chevron = QPainterPath()
            chevron.moveTo(cx - 4.0, cy - 1.5)
            chevron.lineTo(cx, cy + 2.5)
            chevron.lineTo(cx + 4.0, cy - 1.5)
            painter.drawPath(chevron)


class ATabBar(QTabBar):
    class TabStyle(IntEnum):
        Pill = 0
        Underline = 1

    layoutChanged = Signal()

    def __init__(self, parent=None):
        self._tabStyle = self.TabStyle.Pill
        self._hoveredIndex = -1
        self._animProgress = 1.0
        self._startX = 0.0
        self._startW = 0.0
        self._lastPaintedX = 0.0
        self._lastPaintedW = 0.0
        self._indicator = (0.0, 0.0)  # position et largeur
        self._anim = None
        super().__init__(parent)

        self.setDrawBase(False)
        self.setExpanding(False)
        self.setUsesScrollButtons(True)
        self.setElideMode(Qt.TextElideMode.ElideRight)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIconSize(QSize(14, 14))

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(Arrera_Theme.currentTokens().animationDuration)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._onAnimationValue)
        self.currentChanged.connect(self._animateIndicatorTo)

    def _onAnimationValue(self, value: float) -> None:
        self._animProgress = float(value)
        self.update()

    def tabStyle(self) -> TabStyle:
        return self._tabStyle

    def setTabStyle(self, style: TabStyle) -> None:
        style = self.TabStyle(style)
        if self._tabStyle == style:
            return
        self._tabStyle = style
        self.updateGeometry()
        self.update()

    def preferredTotalWidth(self) -> int:
        """Largeur nécessaire pour afficher tous les onglets."""
        return sum(self.tabSizeHint(index).width() for index in range(self.count()))

    def sizeHint(self) -> QSize:
        return QSize(super().sizeHint().width(), _BAR_HEIGHT + _BAR_GAP)

    def _tabFont(self) -> QFont:
        font = QFont(self.font())
        if font.pointSizeF() > 10.5:
            font.setPointSizeF(font.pointSizeF() - 0.5)
        return font

    def tabSizeHint(self, index: int) -> QSize:
        font = self._tabFont()
        font.setWeight(QFont.Weight.Medium)

        label = self.tabText(index)
        has_icon = not self.tabIcon(index).isNull()

        width = 20
        if has_icon:
            width += self.iconSize().width()
        if has_icon and label:
            width += 6
        if label:
            width += QFontMetrics(font).horizontalAdvance(label)
        if self.tabsClosable():
            width += 18
        return QSize(max(44, width), _BAR_HEIGHT + _BAR_GAP)

    def minimumTabSizeHint(self, index: int) -> QSize:
        return self.tabSizeHint(index)

    def _scrollButtons(self) -> list[QToolButton]:
        return self.findChildren(QToolButton, options=Qt.FindChildOption.FindDirectChildrenOnly)

    def _isSouth(self) -> bool:
        return self.shape() in (QTabBar.Shape.RoundedSouth, QTabBar.Shape.TriangularSouth)

    def _visibleTabsRightEdge(self) -> int:
        """Bord droit utilisable, avant les boutons de défilement."""
        right_edge = self.width()
        for button in self._scrollButtons():
            if button.isVisible():
                right_edge = min(right_edge, button.geometry().left() - 4)
        return max(0, right_edge)

    def _barFrameRect(self, right_edge: int) -> QRectF:
        if self.count() <= 0 or right_edge <= 0:
            return QRectF()
        top = _BAR_GAP if self._isSouth() else 0.0
        first = self.tabRect(0)
        last = self.tabRect(self.count() - 1)
        left = max(0.0, min(first.left(), last.left()))
        right = min(right_edge, max(first.right(), last.right()) + 1.0)
        return QRectF(left, top, max(0.0, right - left), _BAR_HEIGHT)

    def _animateIndicatorTo(self, index: int) -> None:
        if not 0 <= index < self.count() or not self.isVisible() or self._lastPaintedW <= 0.0:
            self._animProgress = 1.0
            self.update()
            return
        self._startX = self._lastPaintedX
        self._startW = self._lastPaintedW
        self._anim.stop()
        self._animProgress = 0.0
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def _updateScrollButtonsStyle(self) -> None:
        tokens = Arrera_Theme.currentTokens()
        window_text = self.palette().color(QPalette.ColorRole.WindowText)
        style = (
            "QToolButton {"
            f"  background-color: {_argb(tokens.surfaceContainer)};"
            f"  color: {_argb(window_text)};"
            f"  border: 1px solid {_argb(tokens.outlineVariant)};"
            "  border-radius: 11px;"
            "  margin: 3px 1px;"
            "  padding: 2px;"
            "}"
            "QToolButton:hover:!disabled {"
            f" background-color: {_argb(with_alpha(window_text, 24))}; }}"
            "QToolButton:pressed:!disabled {"
            f" background-color: {_argb(with_alpha(window_text, 40))}; }}"
            "QToolButton:disabled { opacity: 0.4; }"  # sans effet dans Qt, comme en C++
        )
        for button in self._scrollButtons():
            button.setStyleSheet(style)
            button.setCursor(Qt.CursorShape.PointingHandCursor)

    def mouseMoveEvent(self, event):
        pos = event.position().toPoint()
        index = self.tabAt(pos) if pos.x() <= self._visibleTabsRightEdge() else -1
        if index != self._hoveredIndex:
            self._hoveredIndex = index
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self._hoveredIndex = -1
        self.update()
        super().leaveEvent(event)

    def wheelEvent(self, event):
        """La molette fait défiler les onglets au lieu de changer d'onglet."""
        buttons = sorted(
            (button for button in self._scrollButtons() if button.isVisible()),
            key=lambda button: button.x(),
        )
        if len(buttons) >= 2:
            angle = event.angleDelta()
            delta = angle.x() if abs(angle.x()) > abs(angle.y()) else angle.y()
            for wanted, button in ((delta > 0, buttons[0]), (delta < 0, buttons[-1])):
                if wanted and button.isEnabled():
                    button.click()
                    event.accept()
                    return
        super().wheelEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        self._updateScrollButtonsStyle()
        self.layoutChanged.emit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._updateScrollButtonsStyle()
        self.layoutChanged.emit()

    def tabInserted(self, index: int) -> None:
        super().tabInserted(index)
        self.layoutChanged.emit()

    def tabRemoved(self, index: int) -> None:
        super().tabRemoved(index)
        self.layoutChanged.emit()

    def tabLayoutChange(self) -> None:
        super().tabLayoutChange()
        self._updateScrollButtonsStyle()
        self.layoutChanged.emit()

    def changeEvent(self, event):
        super().changeEvent(event)
        match event.type():
            case QEvent.Type.PaletteChange:
                if self._anim is not None:
                    self._anim.setDuration(Arrera_Theme.currentTokens().animationDuration)
                self._updateScrollButtonsStyle()
                self.update()
            case QEvent.Type.EnabledChange:
                enabled = self.isEnabled()
                self.setCursor(
                    Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor
                )
                self.update()
            case QEvent.Type.FontChange:
                self.updateGeometry()
                self.layoutChanged.emit()

    def paintEvent(self, event):
        if self.count() <= 0:
            return

        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            tokens = Arrera_Theme.currentTokens()
            window_text = self.palette().color(QPalette.ColorRole.WindowText)
            enabled = self.isEnabled()
            pill = self._tabStyle == self.TabStyle.Pill
            top = float(_BAR_GAP) if self._isSouth() else 0.0
            right_edge = self._visibleTabsRightEdge()
            bar_rect = self._barFrameRect(right_edge)
            bar_radius = _BAR_HEIGHT / 2.0

            self._updateIndicator()

            # 1. Fond de la barre
            painter.setPen(QPen(tokens.outlineVariant, 1.0))
            if not pill:
                line_y = top + 0.5 if self._isSouth() else top + _BAR_HEIGHT - 0.5
                painter.drawLine(QPointF(0.0, line_y), QPointF(right_edge, line_y))
            elif bar_rect.width() > 2.0:
                painter.setBrush(
                    tokens.surfaceContainer if enabled else with_alpha(window_text, 20)
                )
                painter.drawRoundedRect(
                    bar_rect.adjusted(0.5, 0.5, -0.5, -0.5), bar_radius, bar_radius
                )

            # 2. Découpe : ne jamais déborder sur les boutons de défilement
            painter.save()
            clip_rect = QRectF(0.0, 0.0, right_edge, self.height())
            if pill:
                if bar_rect.width() > 4.0:
                    clip_rect = bar_rect.adjusted(2.0, 0.0, -2.0, 0.0)
                clip_path = QPainterPath()
                clip_path.addRoundedRect(clip_rect, bar_radius, bar_radius)
                painter.setClipPath(clip_path)
            else:
                painter.setClipRect(clip_rect)

            # 3. Survol, indicateur, puis contenu des onglets
            self._paintHover(painter, top, pill, tokens.radiusSmall)
            self._paintIndicator(painter, top, pill)
            self._paintTabs(painter, top, pill, right_edge)
            painter.restore()

    def _updateIndicator(self) -> None:
        """Suit tabRect() à chaque dessin, pour rester calé pendant le défilement."""
        index = self.currentIndex()
        x = width = 0.0
        if 0 <= index < self.count():
            rect = self.tabRect(index)
            x, width = float(rect.x()), float(rect.width())
            if self._anim is not None and self._anim.state() == QAbstractAnimation.State.Running:
                x = self._startX + (x - self._startX) * self._animProgress
                width = self._startW + (width - self._startW) * self._animProgress
            self._lastPaintedX = x
            self._lastPaintedW = width
        self._indicator = (x, width)

    def _paintHover(self, painter: QPainter, top: float, pill: bool, small_radius: int) -> None:
        index = self._hoveredIndex
        if (
            index < 0
            or index == self.currentIndex()
            or not self.isTabEnabled(index)
            or not self.isEnabled()
        ):
            return
        window_text = self.palette().color(QPalette.ColorRole.WindowText)
        tab = self.tabRect(index)
        height = _BAR_HEIGHT - (4.0 if pill else 6.0)
        rect = QRectF(tab.x() + 2.0, top + 2.0, tab.width() - 4.0, height)
        radius = rect.height() / 2.0 if pill else small_radius
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(with_alpha(window_text, 18 if pill else 16))
        painter.drawRoundedRect(rect, radius, radius)

    def _paintIndicator(self, painter: QPainter, top: float, pill: bool) -> None:
        x, width = self._indicator
        if self.currentIndex() < 0 or width <= 0.0:
            return
        if pill:
            rect = QRectF(x + 2.0, top + 2.0, max(0.0, width - 4.0), _BAR_HEIGHT - 4.0)
            radius = rect.height() / 2.0
        else:
            line_width = max(14.0, width - 16.0)
            line_y = top if self._isSouth() else top + _BAR_HEIGHT - 2.5
            rect = QRectF(x + (width - line_width) / 2.0, line_y, line_width, 2.5)
            radius = 1.25

        if self.isEnabled():
            painter.setBrush(self.palette().color(QPalette.ColorRole.Highlight))
        else:
            window_text = self.palette().color(QPalette.ColorRole.WindowText)
            painter.setBrush(with_alpha(window_text, 65 if pill else 75))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(rect, radius, radius)

    def _tabTextColor(self, active: bool, enabled: bool, pill: bool) -> QColor:
        window_text = self.palette().color(QPalette.ColorRole.WindowText)
        if not enabled:
            return with_alpha(window_text, 97)
        if active:
            role = QPalette.ColorRole.HighlightedText if pill else QPalette.ColorRole.Highlight
            return self.palette().color(role)
        return with_alpha(window_text, 210 if pill else 180)

    def _paintTabs(self, painter: QPainter, top: float, pill: bool, right_edge: int) -> None:
        font = self._tabFont()
        icon_width = self.iconSize().width()
        icon_height = self.iconSize().height()
        close_reserve = 16 if self.tabsClosable() else 0

        for index in range(self.count()):
            tab = self.tabRect(index)
            if tab.right() < 0 or tab.left() > right_edge:
                continue

            rect = QRectF(tab.x(), top, tab.width(), _BAR_HEIGHT)
            active = index == self.currentIndex()
            enabled = self.isEnabled() and self.isTabEnabled(index)

            font.setWeight(QFont.Weight.DemiBold if active else QFont.Weight.Medium)
            painter.setFont(font)
            painter.setPen(self._tabTextColor(active, enabled, pill))

            icon = self.tabIcon(index)
            text = self.tabText(index)
            has_icon = not icon.isNull()
            spacing = 6 if has_icon and text else 0
            text_width = QFontMetrics(font).horizontalAdvance(text) if text else 0
            total_width = (icon_width if has_icon else 0) + spacing + text_width

            x = rect.center().x() - (total_width + close_reserve) / 2.0
            if has_icon:
                icon.paint(
                    painter,
                    int(x),
                    int(rect.center().y() - icon_height / 2.0),
                    icon_width,
                    icon_height,
                    Qt.AlignmentFlag.AlignCenter,
                    QIcon.Mode.Normal if enabled else QIcon.Mode.Disabled,
                )
                x += icon_width + spacing
            if text:
                painter.drawText(
                    QRectF(x, rect.top(), text_width + 4, rect.height()),
                    Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                    text,
                )


class ATabWidget(QTabWidget):
    TabStyle = ATabBar.TabStyle

    tabStyleChanged = Signal(object)
    cardPaneChanged = Signal(bool)
    cornerRadiusChanged = Signal(int)

    def __init__(self, parent=None):
        self._tabBar = None
        self._overflowBtn = None
        self._tabStyle = self.TabStyle.Pill
        self._cardPane = True
        self._overflowMenuEnabled = True
        self._hasCustomRadius = False
        self._cornerRadius = 16
        super().__init__(parent)

        self._tabBar = ATabBar(self)
        self._overflowBtn = OverflowMenuButton(self)
        self.setTabBar(self._tabBar)
        self.setDocumentMode(False)

        self._overflowBtn.setVisible(False)
        self.setCornerWidget(self._overflowBtn, Qt.Corner.TopRightCorner)

        self._overflowBtn.clicked.connect(self._showOverflowMenu)
        self._tabBar.layoutChanged.connect(self._updateOverflowButton)

        self._updateThemeTokens()

    def _get_tab_style(self) -> ATabBar.TabStyle:
        return self._tabStyle

    def setTabStyle(self, style: ATabBar.TabStyle) -> None:
        style = self.TabStyle(style)
        if self._tabStyle == style:
            return
        self._tabStyle = style
        self._tabBar.setTabStyle(style)
        self.update()
        self.tabStyleChanged.emit(self._tabStyle)

    def isCardPane(self) -> bool:
        return self._cardPane

    def setCardPane(self, enabled: bool) -> None:
        if self._cardPane == enabled:
            return
        self._cardPane = enabled
        self.update()
        self.cardPaneChanged.emit(self._cardPane)

    def _get_corner_radius(self) -> int:
        return self._cornerRadius

    def setCornerRadius(self, radius: int) -> None:
        self._hasCustomRadius = True
        clamped = max(0, radius)
        if self._cornerRadius == clamped:
            return
        self._cornerRadius = clamped
        self.update()
        self.cornerRadiusChanged.emit(self._cornerRadius)

    def isOverflowMenuEnabled(self) -> bool:
        return self._overflowMenuEnabled

    def setOverflowMenuEnabled(self, enabled: bool) -> None:
        if self._overflowMenuEnabled == enabled:
            return
        self._overflowMenuEnabled = enabled
        self._updateOverflowButton()

    tabStyle = AProperty(int, _get_tab_style, setTabStyle, notify=tabStyleChanged)
    cardPane = AProperty(bool, isCardPane, setCardPane, notify=cardPaneChanged)
    cornerRadius = AProperty(int, _get_corner_radius, setCornerRadius, notify=cornerRadiusChanged)
    overflowMenuEnabled = AProperty(bool, isOverflowMenuEnabled, setOverflowMenuEnabled)

    def _updateThemeTokens(self) -> None:
        if not self._hasCustomRadius:
            self._cornerRadius = Arrera_Theme.currentTokens().radiusLarge

    def _updateOverflowButton(self) -> None:
        if self._overflowBtn is None:  # construction en cours
            return
        has_overflow = (
            self._overflowMenuEnabled
            and self.count() > 1
            and self._tabBar.preferredTotalWidth() > self.width() - 8
        )
        if self._overflowBtn.isVisible() != has_overflow:
            self._overflowBtn.setVisible(has_overflow)
            self.updateGeometry()

    def _showOverflowMenu(self) -> None:
        tokens = Arrera_Theme.currentTokens()
        palette = self.palette()

        menu = QMenu(self)
        # Sans transparence, des coins carrés dépassent derrière l'arrondi.
        menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        if sys.platform == "win32":
            menu.setWindowFlags(
                menu.windowFlags()
                | Qt.WindowType.FramelessWindowHint
                | Qt.WindowType.NoDropShadowWindowHint
            )
        menu.setStyleSheet(
            "QMenu {"
            f"  background-color: {_argb(tokens.surfaceElevated)};"
            f"  color: {_argb(palette.color(QPalette.ColorRole.Text))};"
            f"  border: 1px solid {_argb(tokens.outline)};"
            f"  border-radius: {tokens.radiusMedium}px;"
            "  padding: 4px;"
            "}"
            "QMenu::item {"
            "  padding: 6px 14px;"
            f"  border-radius: {tokens.radiusSmall}px;"
            "}"
            "QMenu::item:selected {"
            f"  background-color: {_argb(palette.color(QPalette.ColorRole.Highlight))};"
            f"  color: {_argb(palette.color(QPalette.ColorRole.HighlightedText))};"
            "}"
        )
        for index in range(self.count()):
            action = menu.addAction(self.tabIcon(index), self.tabText(index))
            action.setCheckable(True)
            action.setChecked(index == self.currentIndex())
            action.setEnabled(self.isTabEnabled(index))
            action.setData(index)
        menu.triggered.connect(self._onOverflowActionTriggered)

        menu.exec(self._overflowBtn.mapToGlobal(QPoint(0, self._overflowBtn.height() + 4)))
        if shiboken6.isValid(menu):  # la fenêtre a pu être détruite pendant exec()
            menu.deleteLater()

    def _onOverflowActionTriggered(self, action: QAction) -> None:
        self.setCurrentIndex(action.data())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._updateOverflowButton()

    def showEvent(self, event):
        super().showEvent(event)
        self._updateOverflowButton()

    def tabInserted(self, index: int) -> None:
        super().tabInserted(index)
        self._updateOverflowButton()

    def tabRemoved(self, index: int) -> None:
        super().tabRemoved(index)
        self._updateOverflowButton()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self._updateThemeTokens()
            if self._overflowBtn is not None:
                self._overflowBtn.update()
            self.update()

    def paintEvent(self, event):
        if not self._cardPane:
            return

        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            tokens = Arrera_Theme.currentTokens()
            window_col = self.palette().color(QPalette.ColorRole.Window)
            bar = self._tabBar

            if self.tabPosition() == QTabWidget.TabPosition.South:
                bottom = bar.geometry().top() - 1.0 if bar.isVisible() else float(self.height())
                pane = QRectF(0.5, 0.5, self.width() - 1.0, max(0.0, bottom - 1.0))
            else:
                top = bar.geometry().bottom() + 1.0 if bar.isVisible() else 0.0
                height = max(0.0, self.height() - top - 1.0)
                pane = QRectF(0.5, top + 0.5, self.width() - 1.0, height)

            if pane.height() <= 2.0 or pane.width() <= 2.0:
                return

            painter.setBrush(
                tokens.surfaceElevated
                if tokens.surfaceElevated != window_col
                else tokens.surfaceContainer
            )
            painter.setPen(QPen(tokens.outlineVariant, 1.0))
            radius = float(self._cornerRadius)
            painter.drawRoundedRect(pane, radius, radius)
