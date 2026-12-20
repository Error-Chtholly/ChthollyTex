"""Project explorer and document outline sidebar."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QStackedWidget,
    QStyle,
    QStyledItemDelegate,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from . import i18n, theme
from .icons import icon, pixmap
from .project import ARTIFACT_EXTS, Project, file_kind, should_hide
from .widgets import AcademicSplitter, icon_button

ROLE_PATH = Qt.ItemDataRole.UserRole
ROLE_DIR = Qt.ItemDataRole.UserRole + 1
ROLE_LOADED = Qt.ItemDataRole.UserRole + 2


class ProjectTree(QTreeWidget):
    openRequested = Signal(str)
    externalRequested = Signal(str)
    menuRequested = Signal(str, bool, QPoint)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.root_path: Path | None = None
        self.setHeaderHidden(True)
        self.setColumnCount(1)
        self.setIndentation(15)
        self.setIconSize(QSize(18, 18))
        self.setUniformRowHeights(True)
        self.setAnimated(True)
        self.setRootIsDecorated(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.setSelectionMode(QTreeWidget.SelectionMode.SingleSelection)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.setStyleSheet("QTreeWidget { show-decoration-selected: 0; }")
        self.itemExpanded.connect(self._on_expanded)
        self.itemCollapsed.connect(self._on_collapsed)
        self.itemDoubleClicked.connect(self._on_double_clicked)
        self.customContextMenuRequested.connect(self._on_menu)

    def _icon_for(self, path: Path, is_dir: bool, expanded: bool = False):
        if is_dir:
            return icon("folder-open" if expanded else "folder", theme.ACCENT_HOVER if expanded else theme.ACCENT, 18)
        kind = file_kind(path)
        mapping = {"tex": ("file-tex", theme.ACCENT_HOVER), "bib": ("bib", theme.VIOLET), "image": ("image", theme.GOLD), "pdf": ("file-text", theme.RED), "text": ("file-text", theme.TEXT2)}
        name, color = mapping.get(kind, ("file", theme.MUTED))
        return icon(name, color, 18)

    def has_visible_children(self, directory: Path) -> bool:
        try:
            for p in directory.iterdir():
                if p.is_dir():
                    if not should_hide(p.name, True):
                        return True
                else:
                    if not should_hide(p.name, False) and p.suffix.lower() not in ARTIFACT_EXTS and not p.name.endswith(".synctex.gz"):
                        return True
        except OSError:
            return False
        return False

    def _visible_entries(self, directory: Path):
        dirs, files = [], []
        try:
            entries = list(directory.iterdir())
        except OSError:
            return dirs, files
        for p in entries:
            try:
                if p.is_dir():
                    if not should_hide(p.name, True):
                        dirs.append(p)
                else:
                    if should_hide(p.name, False):
                        continue
                    if p.suffix.lower() in ARTIFACT_EXTS or p.name.endswith(".synctex.gz"):
                        continue
                    files.append(p)
            except OSError:
                continue
        dirs.sort(key=lambda x: x.name.lower())
        files.sort(key=lambda x: x.name.lower())
        return dirs, files

    def _make_item(self, path: Path, is_dir: bool) -> QTreeWidgetItem:
        item = QTreeWidgetItem([path.name])
        item.setData(0, ROLE_PATH, str(path))
        item.setData(0, ROLE_DIR, is_dir)
        item.setData(0, ROLE_LOADED, False)
        item.setIcon(0, self._icon_for(path, is_dir))
        item.setSizeHint(0, QSize(0, 30))
        if is_dir:
            item.setForeground(0, QColor(theme.TEXT))
            if self.has_visible_children(path):
                dummy = QTreeWidgetItem([""])
                dummy.setFlags(Qt.ItemFlag.NoItemFlags)
                item.addChild(dummy)
        else:
            item.setForeground(0, QColor(theme.TEXT2))
        return item

    def _populate(self, item: QTreeWidgetItem):
        if item.data(0, ROLE_LOADED) or not item.data(0, ROLE_DIR):
            return
        path = Path(item.data(0, ROLE_PATH))
        item.takeChildren()
        dirs, files = self._visible_entries(path)
        for p in dirs + files:
            try:
                item.addChild(self._make_item(p, p.is_dir()))
            except OSError:
                continue
        item.setData(0, ROLE_LOADED, True)

    def _on_expanded(self, item: QTreeWidgetItem):
        if item is None or not item.data(0, ROLE_PATH):
            return
        self._populate(item)
        item.setIcon(0, self._icon_for(Path(item.data(0, ROLE_PATH)), True, True))

    def _on_collapsed(self, item: QTreeWidgetItem):
        if item is None or not item.data(0, ROLE_PATH):
            return
        try:
            item.setIcon(0, self._icon_for(Path(item.data(0, ROLE_PATH)), True, False))
        except OSError:
            pass

    def _branch_contains(self, pos: QPoint, item: QTreeWidgetItem) -> bool:
        """Return True when *pos* is on the disclosure arrow of *item*.

        With a stylesheet-styled ``QTreeWidget::branch`` Qt's default
        disclosure click-detection can collapse to the item rect, so the arrow
        becomes inert.  Hit-testing the indentation strip explicitly makes
        expand/collapse deterministic across styles and DPI scales.
        """
        rect = self.visualItemRect(item)
        if rect.isNull():
            return False
        indent = max(12, self.indentation())
        x = pos.x()
        y = pos.y()
        return (rect.top() <= y <= rect.bottom()) and (max(0, rect.left() - indent - 2) <= x < rect.left())

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            item = self.itemAt(pos)
            if item is not None and self._branch_contains(pos, item):
                if item.data(0, ROLE_PATH) is not None and (item.data(0, ROLE_DIR) or item.childCount() > 0):
                    item.setExpanded(not item.isExpanded())
                    event.accept()
                    return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            item = self.itemAt(pos)
            if item is not None and self._branch_contains(pos, item):
                # Do not toggle twice: mousePressEvent already toggled once.
                event.accept()
                return
        super().mouseDoubleClickEvent(event)

    def _on_double_clicked(self, item: QTreeWidgetItem, _col: int):
        if not item or item.data(0, ROLE_PATH) is None:
            return
        path = Path(item.data(0, ROLE_PATH))
        if item.data(0, ROLE_DIR):
            item.setExpanded(not item.isExpanded())
            return
        kind = file_kind(path)
        if kind in ("tex", "bib", "text", "generic", "pdf"):
            # text-like files open in editor; binary/unknown generic files may fail, handled by caller
            self.openRequested.emit(str(path))
        else:
            self.externalRequested.emit(str(path))

    def _on_menu(self, pos: QPoint):
        item = self.itemAt(pos)
        if item is None:
            self.menuRequested.emit(str(self.root_path or ""), True, self.viewport().mapToGlobal(pos))
            return
        path = item.data(0, ROLE_PATH)
        if path:
            self.menuRequested.emit(str(Path(path)), bool(item.data(0, ROLE_DIR)), self.viewport().mapToGlobal(pos))

    def set_root(self, root: Path | None):
        self.clear()
        self.root_path = Path(root) if root else None
        if not self.root_path:
            return
        root_item = self._make_item(self.root_path, True)
        root_item.setText(0, self.root_path.name)
        self.addTopLevelItem(root_item)
        root_item.setExpanded(True)
        self._populate(root_item)
        root_item.setIcon(0, self._icon_for(self.root_path, True, True))

    def refresh(self, expanded_paths: set[str] | None = None):
        if not self.root_path:
            return
        if expanded_paths is None:
            expanded_paths = set()
            for i in range(self.topLevelItemCount()):
                self._collect_expanded(self.topLevelItem(i), expanded_paths)
        self.set_root(self.root_path)
        for p in expanded_paths:
            item = self.find_item(p)
            if item is not None and item.data(0, ROLE_DIR):
                item.setExpanded(True)
                self._populate(item)

    def _collect_expanded(self, item: QTreeWidgetItem, out: set[str]):
        if item.isExpanded() and item.data(0, ROLE_PATH):
            out.add(item.data(0, ROLE_PATH))
        for i in range(item.childCount()):
            self._collect_expanded(item.child(i), out)

    def find_item(self, path: str | Path) -> QTreeWidgetItem | None:
        target = str(Path(path).resolve()).lower().replace("\\", "/")
        def walk(item: QTreeWidgetItem):
            p = item.data(0, ROLE_PATH)
            if p:
                try:
                    if str(Path(p).resolve()).lower().replace("\\", "/") == target:
                        return item
                except OSError:
                    pass
            for i in range(item.childCount()):
                res = walk(item.child(i))
                if res is not None:
                    return res
            return None
        for i in range(self.topLevelItemCount()):
            res = walk(self.topLevelItem(i))
            if res is not None:
                return res
        return None

    def reveal(self, path: str | Path, select: bool = True):
        if not self.root_path:
            return
        try:
            resolved = Path(path).resolve()
        except OSError:
            return
        if resolved == self.root_path.resolve():
            return
        # Expand path ancestors from root to target lazily
        try:
            rel_parts = resolved.relative_to(self.root_path.resolve()).parts
        except ValueError:
            return
        if not self.topLevelItemCount():
            return
        item = self.topLevelItem(0)
        for i, part in enumerate(rel_parts):
            self._populate(item)
            match = None
            for c in range(item.childCount()):
                if item.child(c).text(0) == part:
                    match = item.child(c)
                    break
            if match is None:
                break
            item = match
            if i < len(rel_parts) - 1 or item.data(0, ROLE_DIR):
                item.setExpanded(True)
        if select and Path(item.data(0, ROLE_PATH) or "").resolve() == resolved:
            self.setCurrentItem(item)
            self.scrollToItem(item, QTreeWidget.ScrollHint.EnsureVisible)


class OutlineDelegate(QStyledItemDelegate):
    def sizeHint(self, option, index):
        return QSize(200, 29)

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = option.rect.adjusted(4, 1, -4, -1)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hover = bool(option.state & QStyle.StateFlag.State_MouseOver)
        if selected:
            painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(theme.color(theme.ACCENT, 0.16)); painter.drawRoundedRect(rect, 6, 6)
        elif hover:
            painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(theme.overlay_qcolor(0.045)); painter.drawRoundedRect(rect, 6, 6)
        level = int(index.data(Qt.ItemDataRole.UserRole + 2) or 1)
        kind = index.data(Qt.ItemDataRole.UserRole + 3) or "section"
        title = index.data(Qt.ItemDataRole.UserRole + 1) or ""
        indent = 10 + max(0, min(4, level - 1)) * 11 if kind not in ("part", "chapter") else 9
        if level == 0:
            indent = 9
        painter.setPen(Qt.PenStyle.NoPen)
        if level <= 1:
            painter.setBrush(QColor(theme.GOLD if level == 0 else theme.ACCENT))
            painter.drawRoundedRect(QRect(rect.left() + 6, rect.top() + 9, 2.5, 10), 1.2, 1.2)
        else:
            painter.setBrush(QColor(theme.MUTED))
            painter.drawEllipse(QRect(rect.left() + 7, rect.top() + 12, 4, 4))
        font = theme.ui_font(12, 700 if level <= 1 else 500)
        painter.setFont(font)
        painter.setPen(QColor(theme.TEXT if selected else (theme.TEXT2 if level <= 2 else theme.MUTED)))
        text_rect = QRect(rect.left() + indent + 11, rect.top(), rect.width() - indent - 16, rect.height())
        fm = painter.fontMetrics()
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, fm.elidedText(i18n.tr(title), Qt.TextElideMode.ElideRight, text_rect.width()))
        painter.restore()


class Sidebar(QFrame):
    openFileRequested = Signal(str)
    externalFileRequested = Signal(str)
    switchRootRequested = Signal()
    outlineActivated = Signal(int)
    treeMenuRequested = Signal(str, bool, QPoint)
    newFileRequested = Signal(str)
    newFolderRequested = Signal(str)
    outlineSplitterMoved = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setMinimumWidth(220)
        self.setMaximumWidth(420)
        self.project: Project | None = None
        self._pending_outline_sizes: list[int] = []
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # header
        head = QFrame(); head.setObjectName("PaneHeader"); head.setFixedHeight(46)
        hl = QHBoxLayout(head); hl.setContentsMargins(14, 0, 8, 0); hl.setSpacing(2)
        lbl = QLabel("PROJECT"); lbl.setFont(theme.display_font(11, 600, 1.3)); lbl.setStyleSheet(f"color: {theme.TEXT2};")
        hl.addWidget(lbl); hl.addStretch(1)
        self.btn_new_file = icon_button("file-plus", "新建文件", 28, 16)
        self.btn_new_folder = icon_button("folder-plus", "新建文件夹", 28, 16)
        self.btn_refresh = icon_button("refresh", "刷新文件树", 28, 16)
        self.btn_collapse = icon_button("chevron-up", "折叠全部", 28, 16)
        for b in (self.btn_new_file, self.btn_new_folder, self.btn_refresh, self.btn_collapse):
            hl.addWidget(b)
        root.addWidget(head)

        # project caption
        cap = QWidget(); cl = QHBoxLayout(cap); cl.setContentsMargins(12, 10, 8, 7); cl.setSpacing(8)
        self.proj_name = QLabel("未打开工程"); self.proj_name.setStyleSheet(f"color: {theme.TEXT}; font-size: 13px; font-weight: 700;")
        self.proj_name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.proj_name.setToolTip("")
        cl.addWidget(self.proj_name, 1)
        self.btn_switch = icon_button("layers", "切换工程", 26, 15)
        self.btn_switch.clicked.connect(self.switchRootRequested.emit)
        cl.addWidget(self.btn_switch)
        root.addWidget(cap)

        # Resizable middle area: the file tree and the OUTLINE pane are two
        # real panes of a vertical splitter, so dragging the grip changes how
        # much room each one gets.  Sizes are persisted by MainWindow.
        self.outline_splitter = AcademicSplitter(Qt.Orientation.Vertical, self)
        self.outline_splitter.setHandleWidth(7)
        self.outline_splitter.setChildrenCollapsible(False)

        tree_panel = QWidget()
        tree_lay = QVBoxLayout(tree_panel)
        tree_lay.setContentsMargins(0, 0, 0, 0)
        tree_lay.setSpacing(0)
        self.tree = ProjectTree(tree_panel)
        self.tree.setMinimumHeight(120)
        tree_lay.addWidget(self.tree, 1)
        tree_panel.setMinimumHeight(126)
        self.outline_splitter.addWidget(tree_panel)

        outline_panel = QWidget()
        outline_panel.setMinimumHeight(108)
        oplay = QVBoxLayout(outline_panel)
        oplay.setContentsMargins(0, 0, 0, 0)
        oplay.setSpacing(0)
        oh = QWidget(); ol = QHBoxLayout(oh); ol.setContentsMargins(14, 6, 12, 6); ol.setSpacing(6)
        ot = QLabel("OUTLINE"); ot.setFont(theme.display_font(11, 600, 1.3)); ot.setStyleSheet(f"color: {theme.TEXT2};")
        self.outline_count = QLabel("0"); self.outline_count.setFont(theme.mono_font(10, 500)); self.outline_count.setStyleSheet(f"color: {theme.MUTED};")
        ol.addWidget(ot); ol.addWidget(self.outline_count); ol.addStretch(1)
        self.outline_grip_hint = QLabel("↕")
        self.outline_grip_hint.setFixedWidth(13)
        self.outline_grip_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.outline_grip_hint.setToolTip(i18n.tr("拖动分隔条可上下调整 PROJECT 与 OUTLINE 的高度"))
        self.outline_grip_hint.setStyleSheet(f"color: {theme.FAINT}; font-size: 11px;")
        ol.addWidget(self.outline_grip_hint)
        oplay.addWidget(oh)

        self.outline_stack = QStackedWidget()
        self.outline_stack.setMinimumHeight(64)
        self.outline_list = QListWidget()
        self.outline_list.setObjectName("OutlineList")
        self.outline_list.setMouseTracking(True)
        self.outline_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.outline_list.setItemDelegate(OutlineDelegate(self.outline_list))
        self.outline_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.outline_list.setStyleSheet("QListWidget { padding: 0 4px 6px 4px; } QListWidget::item { border: none; }")
        self.outline_stack.addWidget(self.outline_list)
        self.outline_empty = QLabel(i18n.tr("当前文档暂无章节标题\n使用 \\section{...} 创建大纲"))
        self.outline_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.outline_empty.setStyleSheet(f"color: {theme.FAINT}; font-size: 11px; padding: 18px 12px;")
        self.outline_stack.addWidget(self.outline_empty)
        oplay.addWidget(self.outline_stack, 1)
        self.outline_splitter.addWidget(outline_panel)
        self.outline_splitter.setStretchFactor(0, 3)
        self.outline_splitter.setStretchFactor(1, 2)
        self.outline_splitter.setSizes([340, 240])
        self.outline_splitter.splitterMoved.connect(self._emit_outline_sizes)
        root.addWidget(self.outline_splitter, 1)

        # engine footer
        foot = QFrame(); foot.setStyleSheet(f"QFrame {{ border-top: 1px solid {theme.BORDER_SOFT}; }}")
        fl = QHBoxLayout(foot); fl.setContentsMargins(14, 7, 12, 8); fl.setSpacing(7)
        dot = QLabel("●"); dot.setStyleSheet(f"color: {theme.GREEN}; font-size: 9px; border: none;")
        txt = QLabel("TinyTeX 2026  ·  TeX Live 内核"); txt.setStyleSheet(f"color: {theme.MUTED}; font-size: 10px; border: none;")
        fl.addWidget(dot); fl.addWidget(txt); fl.addStretch(1)
        root.addWidget(foot)

        # signals
        self.tree.openRequested.connect(self.openFileRequested.emit)
        self.tree.externalRequested.connect(self.externalFileRequested.emit)
        self.tree.menuRequested.connect(self.treeMenuRequested.emit)
        self.btn_new_file.clicked.connect(lambda: self.newFileRequested.emit(self._target_dir()))
        self.btn_new_folder.clicked.connect(lambda: self.newFolderRequested.emit(self._target_dir()))
        self.btn_refresh.clicked.connect(lambda: self.refresh_tree())
        self.btn_collapse.clicked.connect(self._collapse_all)
        self.outline_list.itemClicked.connect(self._outline_clicked)

    def outline_sizes(self) -> list[int]:
        try:
            sizes = [int(x) for x in self.outline_splitter.sizes()]
        except Exception:
            sizes = []
        return sizes if len(sizes) == 2 and all(x > 0 for x in sizes) else []

    def set_outline_sizes(self, sizes) -> None:
        try:
            vals = [int(x) for x in (sizes or []) if int(x) > 0]
        except Exception:
            vals = []
        if len(vals) != 2:
            return
        self._pending_outline_sizes = vals
        self._apply_pending_outline_sizes()

    def _apply_pending_outline_sizes(self) -> None:
        vals = list(self._pending_outline_sizes)
        if len(vals) != 2:
            return
        if not self.isVisible() or self.outline_splitter.height() < 120:
            return
        self._pending_outline_sizes = []
        self.outline_splitter.setSizes(vals)

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._apply_pending_outline_sizes)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._pending_outline_sizes:
            QTimer.singleShot(0, self._apply_pending_outline_sizes)

    def _emit_outline_sizes(self, *_args):
        sizes = self.outline_sizes()
        if sizes:
            self.outlineSplitterMoved.emit(sizes)

    def _target_dir(self) -> str:
        if not self.project:
            return ""
        item = self.tree.currentItem()
        if item is not None and item.data(0, ROLE_PATH):
            p = Path(item.data(0, ROLE_PATH))
            return str(p if item.data(0, ROLE_DIR) else p.parent)
        return str(self.project.root)

    def _collapse_all(self):
        self.tree.collapseAll()
        if self.tree.topLevelItemCount():
            self.tree.topLevelItem(0).setExpanded(True)

    def _outline_clicked(self, item: QListWidgetItem):
        line = item.data(Qt.ItemDataRole.UserRole)
        if line:
            self.outlineActivated.emit(int(line))

    def clear(self):
        self.project = None
        self.proj_name.setText("未打开工程")
        self.proj_name.setToolTip("")
        self.tree.set_root(None)
        self.set_outline([])

    def set_project(self, project: Project):
        self.project = project
        self.proj_name.setText(project.root.name)
        self.proj_name.setToolTip(str(project.root))
        self.tree.set_root(project.root)
        self.set_outline([])

    def refresh_tree(self):
        if self.project:
            self.tree.refresh()

    def reveal_file(self, path: str | Path):
        if self.project:
            self.tree.reveal(path)

    def set_outline(self, items: list[tuple[int, str, int, str]]):
        self.outline_list.clear()
        if not items:
            self.outline_count.setText("0")
            self.outline_stack.setCurrentWidget(self.outline_empty)
            return
        self.outline_count.setText(str(len(items)))
        for level, title, line, kind in items:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, line)
            item.setData(Qt.ItemDataRole.UserRole + 1, title)
            item.setData(Qt.ItemDataRole.UserRole + 2, level)
            item.setData(Qt.ItemDataRole.UserRole + 3, kind)
            item.setToolTip(f"{title}  ·  第 {line} 行")
            self.outline_list.addItem(item)
        self.outline_stack.setCurrentWidget(self.outline_list)