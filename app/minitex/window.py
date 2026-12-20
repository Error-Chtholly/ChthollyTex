"""Main application window: title bar, workspace, editor tabs, preview and orchestration."""
from __future__ import annotations

import base64
import copy
import html
import os
import re
import shutil
import time
from pathlib import Path

from PySide6.QtCore import QByteArray, QEvent, QFile, QPoint, QProcess, QSize, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QColor, QDesktopServices, QIcon, QKeySequence, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizeGrip,
    QSizePolicy,
    QStackedWidget,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from . import adaptive as adaptive_mod
from . import feedback, i18n, journal_templates, theme, updater
from .adaptive import AdaptiveProfile
from .branding import APP_BUILD, APP_CHANNEL, APP_CODENAME, APP_NAME, APP_VERSION, COPYRIGHT
from .compiler import BuildWorker, ENGINE_LABELS, QUALITY_OPTIONS, clean_auxiliary, diagnose_build
from .dialogs import (
    AboutDialog,
    BuildErrorDialog,
    CommandPalette,
    ExportDialog,
    FeedbackDialog,
    HelpCenterDialog,
    JournalTemplateDialog,
    NewProjectDialog,
    ProjectSearchDialog,
    QuickOpenDialog,
    SettingsDialog,
    ShortcutsDialog,
    UpdateDialog,
    UpdateDownloadDialog,
    UpdateNotesDialog,
)
from .editor import LatexEditor
from .icons import icon, pixmap
from .paths import assets_dir, exe_dir, find_tinytex, user_data_dir
from .preview import PreviewPane
from .project import (
    IMAGE_EXTS,
    TEMPLATES,
    Project,
    TEXT_EXTS,
    create_project,
    discover_main,
    file_kind,
    human_size,
    open_project,
    read_text_auto,
    should_hide,
    valid_project_name,
    write_text_utf8,
)
from .settings import Settings
from .sidebar import Sidebar
from .widgets import AcademicSplitter, BaseDialog, InputDialog, MessageDialog, VersionBadge, WelcomePage, icon_button, show_toast


def _key(path: str | Path) -> str:
    try:
        return os.path.normcase(str(Path(path).resolve()))
    except OSError:
        return os.path.normcase(str(path))


def _is_under(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except Exception:
        return False


def _base_name(path: str) -> str:
    return Path(path).name if path else "main.tex"


LATEX_SNIPPETS: dict[str, tuple[str, str]] = {
    "section": ("章节标题", "\\section{|}\n"),
    "equation": ("行间公式 equation", "\\begin{equation}\n  |\n\\end{equation}\n"),
    "align": ("多行对齐 align", "\\begin{align}\n  |\n\\end{align}\n"),
    "figure": ("插图 figure", "\\begin{figure}[htbp]\n  \\centering\n  \\includegraphics[width=0.8\\linewidth]{|}\n  \\caption{}\n  \\label{fig:}\n\\end{figure}\n"),
    "table": ("表格 table", "\\begin{table}[htbp]\n  \\centering\n  \\caption{|}\n  \\label{tab:}\n  \\begin{tabular}{lcr}\n    \n  \\end{tabular}\n\\end{table}\n"),
    "itemize": ("无序列表 itemize", "\\begin{itemize}\n  \\item |\n\\end{itemize}\n"),
    "enumerate": ("有序列表 enumerate", "\\begin{enumerate}\n  \\item |\n\\end{enumerate}\n"),
    "cite": ("文献引用 \\cite", "\\cite{|}"),
    "ref": ("交叉引用 \\ref", "\\ref{|}"),
    "abstract": ("摘要 abstract", "\\begin{abstract}\n  |\n\\end{abstract}\n"),
    "theorem": ("定理环境 theorem", "\\begin{theorem}\n  |\n\\end{theorem}\n"),
    "proof": ("证明环境 proof", "\\begin{proof}\n  |\n\\end{proof}\n"),
    "booktabs": ("三线表 booktabs", "\\begin{table}[htbp]\n  \\centering\n  \\caption{|}\n  \\begin{tabular}{lcc}\n    \\toprule\n    项目 & 指标 A & 指标 B \\\\\n    \\midrule\n    方法一 & 0.82 & 0.76 \\\\\n    \\bottomrule\n  \\end{tabular}\n\\end{table}\n"),
    "quote": ("引用 quote", "\\begin{quote}\n  |\n\\end{quote}\n"),
    "verbatim": ("等宽 verbatim", "\\begin{verbatim}\n|\n\\end{verbatim}\n"),
}


# ---------------------------------------------------------------------------
# Custom title bar
# ---------------------------------------------------------------------------
class TemplateSyncWorker(QThread):
    """Refresh / repair a publisher template in a background thread."""

    done = Signal(object)

    def __init__(self, project_root: str | Path, tid: str, context: str = "", parent=None):
        super().__init__(parent)
        self.project_root = Path(project_root)
        self.tid = str(tid)
        self.context = context

    def run(self):
        res = {"ok": False, "online": False, "updated": [], "repaired": [], "error": "", "source": "",
               "fallback": False, "tid": self.tid, "root": str(self.project_root), "context": self.context}
        try:
            res.update(journal_templates.sync_project_template(self.project_root, self.tid))
        except Exception as exc:
            res["ok"] = False
            res["error"] = str(exc)
        try:
            res["missing"] = journal_templates.missing_required(self.project_root, self.tid)
        except Exception:
            res["missing"] = []
        self.done.emit(res)


class TitleBar(QFrame):
    def __init__(self, window: "MainWindow"):
        super().__init__(window)
        self._win = window
        self._manual_drag = False
        self._drag_offset = QPoint()
        self.setObjectName("TitleBar")
        self.setFixedHeight(48)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 0, 8, 0)
        lay.setSpacing(6)

        logo = QLabel()
        lp = QPixmap(str(assets_dir() / "logo_128.png"))
        logo.setPixmap(lp.scaled(28, 28, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        logo.setFixedSize(28, 28)
        lay.addWidget(logo)
        brand = QLabel(APP_NAME)
        brand.setObjectName("BrandLabel")
        lay.addWidget(brand)
        ver = VersionBadge()
        ver.setObjectName("VersionBadge")
        self.version_badge = ver
        lay.addWidget(ver)

        self.menu_btn = icon_button("menu", "主菜单 · 全部功能分类", 30, 17)
        self.menu_btn.clicked.connect(window._show_main_menu)
        lay.addWidget(self.menu_btn)

        div = QFrame(); div.setFixedSize(1, 18); div.setStyleSheet(f"background: {theme.BORDER};")
        lay.addSpacing(2); lay.addWidget(div); lay.addSpacing(4)

        self.project_pill = QLabel("未打开工程")
        self.project_pill.setObjectName("ProjectPill")
        self.project_pill.setFixedHeight(26)
        self.project_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.project_pill.setMaximumWidth(420)
        lay.addWidget(self.project_pill)
        self.update_btn = QPushButton("")
        self.update_btn.setObjectName("UpdatePill")
        self.update_btn.setFixedHeight(26)
        self.update_btn.setIconSize(QSize(13, 13))
        self.update_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update_btn.setVisible(False)
        self.update_btn.clicked.connect(window._on_update_pill_clicked)
        self.update_state = ""
        self._update_info: dict | None = None
        lay.addWidget(self.update_btn)
        lay.addStretch(1)

        self.compile_btn = QPushButton("  编译 PDF")
        self.compile_btn.setProperty("variant", "primary")
        self.compile_btn.setIcon(icon("play", theme.PRIMARY_TEXT, 16))
        self.compile_btn.setIconSize(QSize(16, 16))
        self.compile_btn.setFixedHeight(34)
        self.compile_btn.setMinimumWidth(156 if i18n.is_en() else 120)
        self.compile_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.compile_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.compile_btn.setToolTip("保存全部文件并编译 (Ctrl + Enter)")
        self.compile_btn.setFont(theme.ui_font(12, 700))
        self.compile_btn.clicked.connect(window._compile)
        lay.addWidget(self.compile_btn)

        self.export_btn = QPushButton("  导出")
        self.export_btn.setProperty("variant", "secondary")
        self.export_btn.setIcon(icon("export", theme.TEXT, 16))
        self.export_btn.setIconSize(QSize(16, 16))
        self.export_btn.setFixedHeight(34)
        self.export_btn.setMinimumWidth(112 if i18n.is_en() else 90)
        self.export_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_btn.setToolTip("导出无损或按质量压缩的 PDF")
        self.export_btn.clicked.connect(window._export_pdf)
        lay.addWidget(self.export_btn)

        self.log_btn = icon_button("terminal", "编译日志 (Ctrl + J)", 34, 17, checkable=True)
        self.log_btn.clicked.connect(lambda: window._toggle_log())
        lay.addWidget(self.log_btn)

        lay.addSpacing(2)
        self.help_btn = icon_button("book", "功能说明与帮助中心 (F1)", 34, 17)
        self.help_btn.clicked.connect(lambda: window._show_help_center())
        lay.addWidget(self.help_btn)
        self.settings_btn = icon_button("settings", "偏好设置与主题 (Ctrl + ,)", 34, 17)
        self.settings_btn.clicked.connect(window._open_settings)
        lay.addWidget(self.settings_btn)
        lay.addSpacing(4)

        wdiv = QFrame(); wdiv.setFixedSize(1, 18); wdiv.setStyleSheet(f"background: {theme.BORDER};")
        lay.addWidget(wdiv); lay.addSpacing(2)

        self.min_btn = QPushButton(); self.min_btn.setIcon(icon("minimize", theme.TEXT2, 15)); self.min_btn.setIconSize(QSize(15, 15)); self.min_btn.setFixedSize(36, 30); self.min_btn.setProperty("variant", "win"); self.min_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.min_btn.setToolTip("最小化"); self.min_btn.clicked.connect(window.showMinimized)
        self.max_btn = QPushButton(); self.max_btn.setIcon(icon("maximize", theme.TEXT2, 14)); self.max_btn.setIconSize(QSize(14, 14)); self.max_btn.setFixedSize(36, 30); self.max_btn.setProperty("variant", "win"); self.max_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.max_btn.setToolTip("最大化"); self.max_btn.clicked.connect(window.toggle_maximized)
        self.close_btn = QPushButton(); self.close_btn.setIcon(icon("close", theme.TEXT, 15)); self.close_btn.setIconSize(QSize(15, 15)); self.close_btn.setFixedSize(36, 30); self.close_btn.setProperty("variant", "win-close"); self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.close_btn.setToolTip("关闭"); self.close_btn.clicked.connect(window.close)
        lay.addWidget(self.min_btn); lay.addWidget(self.max_btn); lay.addWidget(self.close_btn)

        self._workspace_widgets = [self.compile_btn, self.export_btn, self.log_btn]
        self.set_workspace_mode(False)

    def set_workspace_mode(self, on: bool):
        for w in self._workspace_widgets:
            w.setVisible(on)

    def _apply_update_pill(self, state: str, text: str, tip: str, icon_name: str = "", icon_color: str = ""):
        """Single entry point that swaps the pill's state, icon, width and tooltip."""
        self.update_state = state
        if not state:
            self.update_btn.setVisible(False)
            return
        self.update_btn.setIcon(icon(icon_name, icon_color or theme.TEXT2, 13) if icon_name else QIcon())
        self.update_btn.setText(text)
        self.update_btn.setToolTip(tip)
        self.update_btn.setProperty("state", state)
        self.update_btn.style().unpolish(self.update_btn)
        self.update_btn.style().polish(self.update_btn)
        self.update_btn.ensurePolished()
        need = self.update_btn.fontMetrics().horizontalAdvance(text) + (36 if icon_name else 24)
        self.update_btn.setFixedWidth(min(236, max(88, need)))
        self.update_btn.setVisible(True)

    def set_update_available(self, info: dict | None):
        if not info or not info.get("version"):
            self._update_info = None
            self._apply_update_pill("", "", "")
            return
        self._update_info = info
        ver = str(info.get("version") or "")
        if i18n.is_en():
            self._apply_update_pill("available", f"Update available v{ver}",
                                    f"{APP_NAME} v{ver} is available — click to view the release notes and decide whether to update.",
                                    "download", theme.GOLD_SOFT)
        else:
            self._apply_update_pill("available", f"有可用更新 v{ver}",
                                    f"发现 {APP_NAME} v{ver}，点击查看更新说明并选择是否下载更新",
                                    "download", theme.GOLD_SOFT)

    def set_update_status(self, state: str, detail: str = ""):
        """Show the GitHub check outcome: ``latest`` / ``offline`` / ``available`` / empty."""
        stamp = time.strftime("%H:%M")
        if state == "available":
            info = self._update_info
            if info and info.get("version"):
                self.set_update_available(info)
            else:
                self._apply_update_pill("", "", "")
            return
        self._update_info = None
        if state == "latest":
            if i18n.is_en():
                self._apply_update_pill("latest", f"Up to date v{APP_VERSION}",
                                        f"GitHub Release checked at {stamp}: you are running the latest version. Click to check again.",
                                        "check-circle", theme.GREEN)
            else:
                self._apply_update_pill("latest", f"已是最新版本 v{APP_VERSION}",
                                        f"已于 {stamp} 检查 GitHub Release：当前为最新版本。点击可重新检查更新",
                                        "check-circle", theme.GREEN)
            return
        if state == "offline":
            reason = (detail or "").strip()
            if i18n.is_en():
                tip = "GitHub offline — update status is unknown. Click to check again."
                if reason:
                    tip += "\n" + reason
                self._apply_update_pill("offline", "GitHub offline", tip, "alert-triangle", theme.RED)
            else:
                tip = "GitHub 断连，暂时无法获取更新信息。点击可重新检查更新"
                if reason:
                    tip += "\n" + reason
                self._apply_update_pill("offline", "GitHub 断连", tip, "alert-triangle", theme.RED)
            return
        self._apply_update_pill("", "", "")

    def set_project(self, name: str, modified: bool = False, path: str = ""):
        if not name:
            self.project_pill.setText("未打开工程")
            self.project_pill.setToolTip("从欢迎页新建或打开一个工程")
            self.project_pill.setFixedWidth(118)
            return
        self.project_pill.ensurePolished()
        fm = self.project_pill.fontMetrics()
        display = ("●  " if modified else "") + name
        if path:
            display += f"   ·   {path}"
        elided = fm.elidedText(display, Qt.TextElideMode.ElideMiddle, 384)
        self.project_pill.setText(elided)
        tip = f"工程：{name}"
        if path:
            tip += f"\n工程目录：{path}"
        if modified:
            tip += "\n状态：有未保存的更改"
        self.project_pill.setToolTip(tip)
        self.project_pill.setFixedWidth(min(430, fm.horizontalAdvance(elided) + 42))

    def set_compiling(self, compiling: bool):
        self.compile_btn.setEnabled(not compiling)
        self.compile_btn.setText("  编译中…" if compiling else "  编译 PDF")
        self.compile_btn.setIcon(icon("stop" if compiling else "play", theme.PRIMARY_DISABLED_TEXT if compiling else theme.PRIMARY_TEXT, 16))

    def set_maximized(self, maximized: bool):
        self.max_btn.setIcon(icon("restore" if maximized else "maximize", theme.TEXT2, 14))
        self.max_btn.setToolTip("还原" if maximized else "最大化")

    # native move with snap when possible; double-click toggles maximize
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            wh = self._win.windowHandle()
            self._manual_drag = True
            try:
                if wh is not None and wh.startSystemMove():
                    self._manual_drag = False
                    event.accept()
                    return
            except Exception:
                pass
            self._drag_offset = event.globalPosition().toPoint() - self._win.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._manual_drag and event.buttons() & Qt.MouseButton.LeftButton:
            self._win.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._manual_drag = False
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._win.toggle_maximized()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


# ---------------------------------------------------------------------------
# Find & replace bar
# ---------------------------------------------------------------------------
class FindBar(QFrame):
    closed = Signal()
    searchChanged = Signal(str, bool, bool, bool)
    nextRequested = Signal(bool)
    replaceRequested = Signal(str)
    replaceAllRequested = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"FindBar {{ background: {theme.FIND_BG}; border-bottom: 1px solid {theme.BORDER}; }}")
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 6, 8, 6)
        root.setSpacing(6)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(130)
        self._timer.timeout.connect(self._emit_search)

        row1 = QHBoxLayout(); row1.setSpacing(4)
        ic = QLabel(); ic.setPixmap(pixmap("search", theme.MUTED, 15)); row1.addWidget(ic)
        self.find_edit = QLineEdit(); self.find_edit.setPlaceholderText("查找…"); self.find_edit.setFixedHeight(30); self.find_edit.setMinimumWidth(140); self.find_edit.setMaximumWidth(280)
        row1.addWidget(self.find_edit, 1)
        self.prev_btn = self._tool("chevron-up", "上一个 (Shift + Enter)")
        self.next_btn = self._tool("chevron-down", "下一个 (Enter)")
        self.case_btn = self._toggle("Aa", "区分大小写")
        self.word_btn = self._toggle("词", "全词匹配")
        self.regex_btn = self._toggle(".*", "正则表达式")
        self.count_label = QLabel(""); self.count_label.setFont(theme.mono_font(10, 500)); self.count_label.setStyleSheet(f"color: {theme.MUTED}; min-width: 62px;")
        self.replace_toggle = self._tool("replace", "显示替换栏 (Ctrl + H)")
        self.close_btn = self._tool("close", "关闭查找 (Esc)")
        for w in (self.prev_btn, self.next_btn, self.case_btn, self.word_btn, self.regex_btn, self.replace_toggle, self.count_label, self.close_btn):
            row1.addWidget(w)
        root.addLayout(row1)

        self.replace_row_widget = QWidget()
        row2 = QHBoxLayout(self.replace_row_widget); row2.setContentsMargins(0, 0, 0, 0); row2.setSpacing(4)
        ic2 = QLabel(); ic2.setPixmap(pixmap("replace", theme.MUTED, 15)); row2.addWidget(ic2)
        self.replace_edit = QLineEdit(); self.replace_edit.setPlaceholderText("替换为…"); self.replace_edit.setFixedHeight(30); self.replace_edit.setMinimumWidth(140); self.replace_edit.setMaximumWidth(280)
        row2.addWidget(self.replace_edit, 1)
        self.replace_btn = QPushButton("替换"); self.replace_btn.setProperty("variant", "tool"); self.replace_btn.setFixedHeight(28); self.replace_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.replace_all_btn = QPushButton("全部替换"); self.replace_all_btn.setProperty("variant", "tool"); self.replace_all_btn.setFixedHeight(28); self.replace_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        row2.addWidget(self.replace_btn); row2.addWidget(self.replace_all_btn); row2.addStretch(1)
        self.replace_row_widget.hide()
        root.addWidget(self.replace_row_widget)

        self.find_edit.textChanged.connect(lambda _t: self._timer.start())
        self.find_edit.returnPressed.connect(lambda: self.nextRequested.emit(True))
        self.find_edit.installEventFilter(self)
        self.replace_edit.installEventFilter(self)
        self.prev_btn.clicked.connect(lambda: self.nextRequested.emit(False))
        self.next_btn.clicked.connect(lambda: self.nextRequested.emit(True))
        self.case_btn.clicked.connect(self._emit_search)
        self.word_btn.clicked.connect(self._emit_search)
        self.regex_btn.clicked.connect(self._emit_search)
        self.close_btn.clicked.connect(self.closed.emit)
        self.replace_toggle.clicked.connect(lambda: self.set_replace_visible(not self.replace_row_widget.isVisible()))
        self.replace_btn.clicked.connect(lambda: self.replaceRequested.emit(self.replace_edit.text()))
        self.replace_all_btn.clicked.connect(lambda: self.replaceAllRequested.emit(self.replace_edit.text()))
        self.replace_edit.returnPressed.connect(lambda: self.replaceRequested.emit(self.replace_edit.text()))

    def _tool(self, name: str, tip: str) -> QPushButton:
        b = icon_button(name, tip, 28, 16)
        b.setProperty("variant", "tool")
        return b

    def _toggle(self, text: str, tip: str) -> QPushButton:
        b = QPushButton(text); b.setCheckable(True); b.setFixedHeight(28); b.setMinimumWidth(28); b.setProperty("variant", "tool"); b.setCursor(Qt.CursorShape.PointingHandCursor); b.setToolTip(tip)
        if text in ("Aa", ".*"):
            b.setFont(theme.mono_font(11, 600))
        return b

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress and obj in (self.find_edit, self.replace_edit):
            if event.key() == Qt.Key.Key_Escape:
                self.closed.emit()
                return True
            if obj is self.find_edit and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.nextRequested.emit(not bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier))
                return True
        return super().eventFilter(obj, event)

    def params(self):
        return self.find_edit.text(), self.case_btn.isChecked(), self.word_btn.isChecked(), self.regex_btn.isChecked()

    def _emit_search(self):
        self._timer.stop()
        t, c, w, r = self.params()
        self.searchChanged.emit(t, c, w, r)

    def open(self, replace: bool = False):
        self.show()
        if replace:
            self.set_replace_visible(True)
        self.find_edit.setFocus()
        self.find_edit.selectAll()

    def set_replace_visible(self, visible: bool):
        self.replace_row_widget.setVisible(visible)
        self.replace_toggle.blockSignals(True)
        self.replace_toggle.setChecked(visible)
        self.replace_toggle.blockSignals(False)
        self.updateGeometry()

    def set_count(self, text: str):
        self.count_label.setText(text)


# ---------------------------------------------------------------------------
# Build output drawer
# ---------------------------------------------------------------------------
class LogDrawer(QFrame):
    """Build output, diagnostics, and error history drawer."""

    issueActivated = Signal(object)
    closeRequested = Signal()
    diagnosticAction = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("LogDrawer")
        self.setMinimumHeight(150)
        self.setMaximumHeight(680)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet(f"LogDrawer {{ background: {theme.LOG_BG}; border-top: 1px solid {theme.BORDER}; }}")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.last_result: dict | None = None
        self.history: list[dict] = []
        self._all_issues: list[dict] = []
        self._diagnosis: list[dict] = []
        self._current_issue: dict | None = None
        self._current_tab = "problems"

        head = QFrame()
        head.setFixedHeight(38)
        head.setStyleSheet(f"QFrame {{ background: {theme.BG1}; border-bottom: 1px solid {theme.BORDER_SOFT}; }}")
        hl = QHBoxLayout(head); hl.setContentsMargins(14, 0, 8, 0); hl.setSpacing(4)
        title = QLabel("构建与诊断")
        title.setFont(theme.display_font(10, 600, 1.2))
        title.setStyleSheet(f"color: {theme.TEXT2}; border: none; background: transparent;")
        hl.addWidget(title); hl.addSpacing(8)

        self.problem_btn = self._tab_button("问题")
        self.raw_btn = self._tab_button("原始日志")
        self.diag_btn = self._tab_button("诊断建议")
        self.history_btn = self._tab_button("历史")
        for b in (self.problem_btn, self.raw_btn, self.diag_btn, self.history_btn):
            hl.addWidget(b)
        hl.addStretch(1)
        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet(f"color: {theme.MUTED}; font-size: 9px; border: none; background: transparent;")
        self.status_label = QLabel("尚未编译")
        self.status_label.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; border: none; background: transparent;")
        hl.addWidget(self.status_dot); hl.addWidget(self.status_label); hl.addSpacing(6)
        cb = icon_button("close", "关闭日志 (Ctrl + J)", 26, 15)
        cb.clicked.connect(self.closeRequested.emit)
        hl.addWidget(cb)
        root.addWidget(head)

        # toolbar
        toolbar = QFrame()
        toolbar.setObjectName("LogToolbar")
        toolbar.setFixedHeight(32)
        toolbar.setStyleSheet(f"#LogToolbar {{ background: {theme.LOG_BG}; border-bottom: 1px solid {theme.BORDER_SOFT}; }}")
        tl = QHBoxLayout(toolbar); tl.setContentsMargins(12, 0, 8, 0); tl.setSpacing(5)
        self.filter_combo = QComboBox()
        self.filter_combo.addItem("全部问题", "all")
        self.filter_combo.addItem("仅错误", "error")
        self.filter_combo.addItem("仅警告", "warning")
        self.filter_combo.setFixedHeight(25); self.filter_combo.setMinimumWidth(118); self.filter_combo.setMaximumWidth(210)
        self.filter_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.filter_combo.setFont(theme.ui_font(10))
        self.filter_combo.setToolTip("按严重级别筛选问题列表")
        self.filter_combo.currentIndexChanged.connect(lambda _i: self._populate_problems())
        tl.addWidget(self.filter_combo)
        self.count_label = QLabel("")
        self.count_label.setFont(theme.mono_font(9, 500))
        self.count_label.setStyleSheet(f"color: {theme.MUTED}; background: transparent;")
        tl.addWidget(self.count_label)
        tl.addStretch(1)
        self.tool_diag_btn = self._tool_button("自动诊断", "查看自动排查建议")
        self.tool_diag_btn.clicked.connect(lambda: self.switch_tab("diagnosis"))
        self.tool_clean_btn = self._tool_button("清理并重试", "删除辅助文件并重新编译")
        self.tool_clean_btn.clicked.connect(lambda: self.diagnosticAction.emit("clean_rebuild"))
        self.tool_copy_btn = self._tool_button("复制日志", "复制完整原始编译日志到剪贴板")
        self.tool_copy_btn.clicked.connect(self._copy_log)
        self.tool_export_btn = self._tool_button("导出日志…", "将本次编译日志保存为 .txt 文件")
        self.tool_export_btn.clicked.connect(self._export_log)
        self.tool_feedback_btn = self._tool_button("反馈问题", "将当前编译错误整理为反馈草稿，由您选择是否发往官方邮箱")
        self.tool_feedback_btn.clicked.connect(lambda: self.diagnosticAction.emit("feedback"))
        for b in (self.tool_diag_btn, self.tool_clean_btn, self.tool_copy_btn, self.tool_export_btn, self.tool_feedback_btn):
            tl.addWidget(b)
        root.addWidget(toolbar)

        self.root_banner = QFrame()
        self.root_banner.setObjectName("RootCauseBanner")
        self.root_banner.setStyleSheet(
            f"#RootCauseBanner {{ background: {theme.rgba(0.09)}; border-bottom: 1px solid {theme.BORDER}; }}"
        )
        rbl = QHBoxLayout(self.root_banner); rbl.setContentsMargins(14, 7, 10, 7); rbl.setSpacing(10)
        self.root_title = QLabel("")
        self.root_title.setStyleSheet(f"color: {theme.AMBER}; font-size: 11.5px; font-weight: 700; background: transparent; border: none;")
        self.root_title.setWordWrap(True); self.root_title.setMinimumWidth(0); self.root_title.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.root_btn = QPushButton("补全模板")
        self.root_btn.setProperty("variant", "primary"); self.root_btn.setFixedHeight(26); self.root_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.root_btn.setStyleSheet("padding: 0 12px; min-height: 24px;")
        self.root_btn.clicked.connect(lambda: self.diagnosticAction.emit("repair_template"))
        rbl.addWidget(self.root_title, 1); rbl.addWidget(self.root_btn, 0)
        self.root_banner.hide()
        root.addWidget(self.root_banner)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)

        # ---- page 0: problems + detail
        problem_page = QWidget()
        pl = QHBoxLayout(problem_page); pl.setContentsMargins(10, 8, 10, 8); pl.setSpacing(10)
        left = QWidget(); ll = QVBoxLayout(left); ll.setContentsMargins(0, 0, 0, 0); ll.setSpacing(0)
        self.problem_stack = QStackedWidget()
        self.problems_list = QListWidget()
        self.problems_list.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.problems_list.setFont(theme.mono_font(10))
        self.problems_list.setStyleSheet(
            f"QListWidget {{ background: {theme.BG0}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 8px; padding: 4px; outline: none; }}"
            f"QListWidget::item {{ padding: 5px 8px; border-radius: 5px; color: {theme.TEXT2}; }}"
            f"QListWidget::item:hover {{ background: {theme.rgba(0.045)}; }}"
            f"QListWidget::item:selected {{ background: {theme.rgba(0.09)}; color: {theme.TEXT}; }}"
        )
        self.problem_stack.addWidget(self.problems_list)
        self.empty_label = QLabel("构建干净，没有错误或警告。")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setWordWrap(True)
        self.empty_label.setStyleSheet(f"color: {theme.MUTED}; font-size: 12px; background: {theme.BG0}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 8px;")
        self.problem_stack.addWidget(self.empty_label)
        ll.addWidget(self.problem_stack)
        pl.addWidget(left, 1)

        detail = QFrame()
        detail.setObjectName("LogDetail")
        detail.setFixedWidth(430)
        detail.setStyleSheet(f"#LogDetail {{ background: {theme.BG1}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 8px; }}")
        dl = QVBoxLayout(detail); dl.setContentsMargins(13, 9, 12, 9); dl.setSpacing(4)
        dtop = QHBoxLayout(); dtop.setSpacing(6)
        self.detail_title = QLabel("问题详情")
        self.detail_title.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 700; background: transparent;")
        self.detail_loc = QLabel("")
        self.detail_loc.setFont(theme.mono_font(9, 500))
        self.detail_loc.setStyleSheet(f"color: {theme.MUTED}; background: transparent;")
        self.detail_loc.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        dtop.addWidget(self.detail_title, 1); dtop.addWidget(self.detail_loc)
        dl.addLayout(dtop)
        self.detail_msg = QLabel("从左侧选择一条问题，可在此查看原因、修复建议与源码上下文。")
        self.detail_msg.setWordWrap(True)
        self.detail_msg.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.detail_msg.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11px; background: transparent;")
        dl.addWidget(self.detail_msg)
        self.detail_hint = QLabel("")
        self.detail_hint.setWordWrap(True)
        self.detail_hint.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11px; background: {theme.rgba(0.03)}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 6px; padding: 6px 8px;")
        self.detail_hint.hide()
        dl.addWidget(self.detail_hint)
        self.detail_ctx_label = QLabel("源码上下文")
        self.detail_ctx_label.setFont(theme.mono_font(9, 500))
        self.detail_ctx_label.setStyleSheet(f"color: {theme.MUTED}; background: transparent;")
        self.detail_ctx_label.hide()
        dl.addWidget(self.detail_ctx_label)
        self.detail_ctx = QPlainTextEdit()
        self.detail_ctx.setReadOnly(True)
        self.detail_ctx.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.detail_ctx.setFont(theme.mono_font(10))
        self.detail_ctx.setFixedHeight(46)
        self.detail_ctx.setStyleSheet(f"QPlainTextEdit {{ background: {theme.LOG_BG}; color: {theme.TEXT}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 6px; padding: 4px 6px; }}")
        self.detail_ctx.hide()
        dl.addWidget(self.detail_ctx)
        dl.addStretch(1)
        dbtns = QHBoxLayout(); dbtns.setSpacing(6)
        self.locate_btn = QPushButton("定位并闪烁")
        self.locate_btn.setProperty("variant", "primary")
        self.locate_btn.setFixedHeight(27); self.locate_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.locate_btn.setStyleSheet("padding: 0 12px; min-height: 26px;")
        self.locate_btn.clicked.connect(self._locate_current)
        self.help_btn = QPushButton("排查帮助")
        self.help_btn.setProperty("variant", "secondary")
        self.help_btn.setFixedHeight(27); self.help_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.help_btn.setStyleSheet("padding: 0 10px; min-height: 26px;")
        self.help_btn.clicked.connect(lambda: self.diagnosticAction.emit("open_help"))
        dbtns.addStretch(1); dbtns.addWidget(self.help_btn); dbtns.addWidget(self.locate_btn)
        dl.addLayout(dbtns)
        pl.addWidget(detail)
        self.stack.addWidget(problem_page)

        # ---- page 1: raw log
        self.raw_log = QPlainTextEdit()
        self.raw_log.setReadOnly(True)
        self.raw_log.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.raw_log.setFont(theme.mono_font(10))
        self.raw_log.setStyleSheet(f"QPlainTextEdit {{ background: {theme.LOG_BG}; color: {theme.TEXT2}; border: none; padding: 10px 14px; selection-background-color: {theme.SELECT_BG}; selection-color: white; }}")
        self.stack.addWidget(self.raw_log)

        # ---- page 2: diagnosis
        diag_page = QWidget()
        dgl = QVBoxLayout(diag_page); dgl.setContentsMargins(12, 8, 12, 8); dgl.setSpacing(6)
        self.diag_browser = QTextBrowser()
        self.diag_browser.setFrameShape(QFrame.Shape.NoFrame)
        self.diag_browser.setOpenExternalLinks(False)
        self.diag_browser.setStyleSheet(f"QTextBrowser {{ background: {theme.BG0}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 8px; color: {theme.TEXT2}; font-size: 12px; padding: 8px 10px; }}")
        dgl.addWidget(self.diag_browser, 1)
        da = QHBoxLayout(); da.setSpacing(6)
        self.diag_hint = QLabel("")
        self.diag_hint.setStyleSheet(f"color: {theme.MUTED}; font-size: 10px; background: transparent;")
        da.addWidget(self.diag_hint, 1)
        self.act_locate_btn = self._action_button("定位首个错误", "locate")
        self.act_clean_btn = self._action_button("清理并重新编译", "clean_rebuild")
        self.act_xelatex_btn = self._action_button("切换 XeLaTeX 并重试", "switch_xelatex")
        self.act_repair_btn = self._action_button("补全期刊模板", "repair_template")
        self.act_help_btn = self._action_button("打开排查帮助", "open_help")
        for b in (self.act_locate_btn, self.act_clean_btn, self.act_xelatex_btn, self.act_repair_btn, self.act_help_btn):
            da.addWidget(b)
        dgl.addLayout(da)
        self.stack.addWidget(diag_page)

        # ---- page 3: history
        history_page = QWidget()
        hgl = QVBoxLayout(history_page); hgl.setContentsMargins(12, 8, 12, 8); hgl.setSpacing(5)
        self.history_note = QLabel("本次会话的构建历史 · 点击条目回看问题与日志，双击返回问题页")
        self.history_note.setStyleSheet(f"color: {theme.MUTED}; font-size: 10px; background: transparent;")
        hgl.addWidget(self.history_note)
        self.history_list = QListWidget()
        self.history_list.setFont(theme.mono_font(10))
        self.history_list.setStyleSheet(
            f"QListWidget {{ background: {theme.BG0}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 8px; padding: 4px; outline: none; }}"
            f"QListWidget::item {{ padding: 6px 9px; border-radius: 5px; color: {theme.TEXT2}; }}"
            f"QListWidget::item:hover {{ background: {theme.rgba(0.045)}; }}"
            f"QListWidget::item:selected {{ background: {theme.rgba(0.09)}; color: {theme.TEXT}; }}"
        )
        self.history_list.itemClicked.connect(self._on_history_clicked)
        self.history_list.itemDoubleClicked.connect(lambda _i: self.switch_tab("problems"))
        hgl.addWidget(self.history_list, 1)
        self.stack.addWidget(history_page)

        self.problem_btn.clicked.connect(lambda: self.switch_tab("problems"))
        self.raw_btn.clicked.connect(lambda: self.switch_tab("raw"))
        self.diag_btn.clicked.connect(lambda: self.switch_tab("diagnosis"))
        self.history_btn.clicked.connect(lambda: self.switch_tab("history"))
        self.problems_list.currentItemChanged.connect(lambda item, _prev: self._show_detail(item))
        self.problems_list.itemClicked.connect(self._on_problem_click)
        self.problems_list.itemDoubleClicked.connect(self._on_problem_click)
        self.problems_list.itemActivated.connect(self._on_problem_click)
        self.switch_tab("problems")

    @staticmethod
    def _tab_button(text: str) -> QPushButton:
        b = QPushButton(text)
        b.setCheckable(True)
        b.setProperty("variant", "tool")
        b.setFixedHeight(26)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        return b

    @staticmethod
    def _tool_button(text: str, tip: str = "") -> QPushButton:
        b = QPushButton(text)
        b.setProperty("variant", "tool")
        b.setFixedHeight(25)
        b.setFont(theme.ui_font(10))
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setToolTip(tip)
        return b

    def _action_button(self, text: str, action: str) -> QPushButton:
        b = QPushButton(text)
        b.setProperty("variant", "secondary")
        b.setFixedHeight(27)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setStyleSheet("padding: 0 10px; min-height: 26px;")
        b.clicked.connect(lambda: self.diagnosticAction.emit(action))
        return b

    def switch_tab(self, name: str):
        names = {"problems": 0, "raw": 1, "diagnosis": 2, "history": 3}
        idx = names.get(name, 0)
        self._current_tab = name
        self.problem_btn.setChecked(idx == 0)
        self.raw_btn.setChecked(idx == 1)
        self.diag_btn.setChecked(idx == 2)
        self.history_btn.setChecked(idx == 3)
        self.stack.setCurrentIndex(idx)
        self.filter_combo.setVisible(idx == 0)
        self.count_label.setVisible(idx == 0)

    def reset_state(self):
        self.last_result = None
        self.history = []
        self._all_issues = []
        self._diagnosis = []
        self._current_issue = None
        self.root_banner.hide()
        self.problems_list.clear()
        self.history_list.clear()
        self.raw_log.clear()
        self.diag_browser.clear()
        self.problem_stack.setCurrentIndex(1)
        self.empty_label.setText("构建干净，没有错误或警告。")
        self.count_label.setText("")
        self.status_dot.setStyleSheet(f"color: {theme.MUTED}; font-size: 9px; border: none; background: transparent;")
        self.status_label.setText("尚未编译")
        self._clear_detail()

    def restore_session(self, history: list, result: dict | None, tab: str):
        self.history = list(history)[:12]
        self._rebuild_history()
        if result:
            self.last_result = result
            self._render_result(result, from_history=True)
        if tab in ("problems", "raw", "diagnosis", "history"):
            self.switch_tab(tab)

    # ---- detail helpers ----------------------------------------------------
    def _clear_detail(self):
        self._current_issue = None
        self.detail_title.setText(i18n.tr("问题详情"))
        self.detail_loc.setText("")
        self.detail_msg.setText(i18n.tr("从左侧选择一条问题，可在此查看原因、修复建议与源码上下文。"))
        self.detail_hint.hide()
        self.detail_ctx_label.hide()
        self.detail_ctx.hide()
        self.locate_btn.setEnabled(False)
        self.help_btn.setEnabled(False)

    def _show_detail(self, item: QListWidgetItem | None):
        if item is None:
            self._clear_detail()
            return
        issue = item.data(Qt.ItemDataRole.UserRole)
        if not issue:
            return
        self._current_issue = issue
        sev = issue.get("severity", "error")
        self.detail_title.setText(i18n.tr(issue.get("title") or ("错误" if sev == "error" else "警告")))
        self.detail_title.setStyleSheet(f"color: {theme.RED if sev == 'error' else theme.AMBER}; font-size: 12px; font-weight: 700; background: transparent;")
        name = _base_name(issue.get("file", ""))
        line = int(issue.get("line", 0) or 0)
        col = int(issue.get("col", 0) or 0)
        loc = f"{name}:{line}" if line else name
        if col:
            loc += f":{col}"
        self.detail_loc.setText(loc)
        self.detail_msg.setText(i18n.tr(issue.get("message", "")))
        hint = issue.get("hint", "")
        self.detail_hint.setText((i18n.tr("修复建议") + "  ·  " + i18n.tr(hint)) if hint else "")
        self.detail_hint.setVisible(bool(hint))
        ctx = issue.get("context", "")
        self.detail_ctx.setPlainText(ctx)
        self.detail_ctx_label.setVisible(bool(ctx))
        self.detail_ctx.setVisible(bool(ctx))
        self.locate_btn.setEnabled(bool(line > 0 or issue.get("file")))
        self.help_btn.setEnabled(True)

    def _on_problem_click(self, item: QListWidgetItem, *_args):
        if item is None:
            return
        issue = item.data(Qt.ItemDataRole.UserRole)
        if issue:
            self._show_detail(item)
            self.issueActivated.emit(issue)

    def _locate_current(self):
        if self._current_issue:
            self.issueActivated.emit(self._current_issue)

    def _copy_log(self):
        text = self.raw_log.toPlainText()
        if not text and self.last_result:
            text = self.last_result.get("log") or self.last_result.get("error") or ""
        try:
            QApplication.clipboard().setText(text)
            show_toast(self.window(), "编译日志已复制到剪贴板", "success", 1600)
        except Exception:
            pass

    def _export_log(self):
        text = self.raw_log.toPlainText()
        if not text and self.last_result:
            text = self.last_result.get("log") or self.last_result.get("error") or ""
        if not text:
            show_toast(self.window(), "暂无可导出的日志", "info", 1600)
            return
        default_dir = str(self.window().project.root) if getattr(self.window(), "project", None) is not None else str(Path.home())
        default = str(Path(default_dir) / time.strftime("compile-log-%Y%m%d-%H%M%S.txt"))
        path, _ = QFileDialog.getSaveFileName(self, "导出编译日志", default, "文本文件 (*.txt);;所有文件 (*)")
        if not path:
            return
        try:
            Path(path).write_text(text, encoding="utf-8")
            show_toast(self.window(), f"日志已导出到 {Path(path).name}", "success", 2200)
        except Exception as exc:
            show_toast(self.window(), f"导出日志失败：{exc}", "error", 2600)

    # ---- build state -------------------------------------------------------
    def set_busy(self):
        self.status_dot.setStyleSheet(f"color: {theme.GOLD}; font-size: 9px; border: none; background: transparent;")
        self.status_label.setText("正在编译…")
        self.root_banner.hide()

    def set_result(self, result: dict):
        self.last_result = result
        entry = {
            "time": time.strftime("%H:%M:%S"),
            "result": result,
            "success": bool(result.get("success")),
            "cancelled": bool(result.get("cancelled")),
            "errors": len([i for i in result.get("issues", []) if i.get("severity") == "error"]),
            "warnings": len([i for i in result.get("issues", []) if i.get("severity") != "error"]),
            "duration": float(result.get("duration", 0.0) or 0.0),
        }
        self.history.insert(0, entry)
        self.history = self.history[:12]
        self._rebuild_history()
        self._render_result(result)

    def _rebuild_history(self):
        self.history_list.clear()
        for i, entry in enumerate(self.history):
            res = entry["result"]
            if entry["cancelled"]:
                state = i18n.tr("已取消")
                color = theme.AMBER
            elif entry["success"] and res.get("warning_status"):
                state = i18n.tr("成功（有警告）")
                color = theme.AMBER
            elif entry["success"]:
                state = i18n.tr("成功")
                color = theme.GREEN
            else:
                state = i18n.tr("失败")
                color = theme.RED
            engine = str(res.get("engine", "") or "")
            if i18n.is_en():
                item_text = f"  {entry['time']}    {state}  ·  {entry['errors']} {'error' if entry['errors'] == 1 else 'errors'} / {entry['warnings']} {'warning' if entry['warnings'] == 1 else 'warnings'}  ·  {entry['duration']:.2f} s" + (f"  ·  {engine}" if engine else "")
            else:
                item_text = f"  {entry['time']}    {state}  ·  {entry['errors']} 错误 / {entry['warnings']} 提示  ·  {entry['duration']:.2f} s" + (f"  ·  {engine}" if engine else "")
            item = QListWidgetItem(item_text)
            item.setForeground(QColor(color))
            item.setData(Qt.ItemDataRole.UserRole, i)
            item.setToolTip("点击回看本次编译的问题、诊断与原始日志")
            self.history_list.addItem(item)

    def _on_history_clicked(self, item: QListWidgetItem):
        idx = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(idx, int) and 0 <= idx < len(self.history):
            self.last_result = self.history[idx]["result"]
            self._render_result(self.last_result, from_history=True)
            self.switch_tab("problems")

    def _render_result(self, result: dict, from_history: bool = False):
        issues = result.get("issues", [])
        self._all_issues = list(issues)
        errors = [i for i in issues if i.get("severity") == "error"]
        warnings = [i for i in issues if i.get("severity") != "error"]
        duration = float(result.get("duration", 0.0) or 0.0)
        prefix = "历史 · " if from_history else ""
        if result.get("cancelled"):
            dot_color, status = theme.AMBER, f"{prefix}已取消 · {duration:.2f} s"
        elif result.get("success") and result.get("warning_status"):
            root_title = str((result.get("root_cause") or {}).get("title") or "")
            if root_title:
                status = f"{prefix}编译完成（有警告）· 正文 PDF 已生成，但模板 / 参考文献未完成（{root_title}）· {duration:.2f} s"
            else:
                status = f"{prefix}编译完成（有警告）· 正文 PDF 已生成 · {len(warnings)} 条提示 · {duration:.2f} s"
            dot_color = theme.AMBER
        elif result.get("success"):
            status = f"{prefix}编译成功 · {duration:.2f} s · 0 个错误"
            if warnings:
                status += f" · {len(warnings)} 条提示"
            dot_color = theme.GREEN
        else:
            status = f"{prefix}编译失败 · {len(errors)} 个错误 · {len(warnings)} 条提示 · {duration:.2f} s"
            dot_color = theme.RED
        self.status_dot.setStyleSheet(f"color: {dot_color}; font-size: 9px; border: none; background: transparent;")
        self.status_label.setText(i18n.tr(status))
        self.status_label.setStyleSheet(f"color: {dot_color if (result.get('warning_status') or not result.get('success')) else theme.MUTED}; font-size: 11px; border: none; background: transparent;")
        self._render_root_banner(result)

        self._clear_detail()
        self._populate_problems()
        raw = result.get("log") or result.get("error") or ""
        if len(raw) > 180000:
            raw = raw[-180000:]
        self.raw_log.setPlainText(raw)
        self._diagnosis = diagnose_build(
            issues, raw, str(result.get("engine", "pdflatex") or "pdflatex"),
            pdf_generated=bool(result.get("pdf_generated")),
            missing_template_files=list(result.get("missing_template_files") or []),
        )
        self._render_diagnosis()
        if not result.get("success") and not result.get("cancelled") and issues:
            self.switch_tab("problems")

    def _render_root_banner(self, result: dict):
        if result.get("cancelled"):
            self.root_banner.hide(); return
        root = result.get("root_cause") if isinstance(result.get("root_cause"), dict) else {}
        missing = list(result.get("missing_template_files") or [])
        if (root.get("code") == "missing_template" or missing) and not result.get("status") == "ok":
            name = str(root.get("file") or (missing[0] if missing else "")) or "模板文件"
            if result.get("warning_status") and result.get("pdf_generated"):
                msg = f"根因：缺少模板文件 {name} · 正文 PDF 已生成，但参考文献 / 模板未完成（警告状态），补全后请重新编译"
            else:
                msg = f"根因：缺少模板文件 {name} · 需补全期刊 / 出版社模板后重新编译"
            self.root_title.setText(i18n.tr(msg))
            self.root_btn.setText(i18n.tr("检查并补全模板"))
            self.root_btn.show()
            self.root_banner.show()
        elif result.get("warning_status"):
            self.root_title.setText(i18n.tr("编译完成（有警告）：正文 PDF 已生成，请查看下方问题与诊断建议。"))
            self.root_btn.hide()
            self.root_banner.show()
        else:
            self.root_banner.hide()

    def _populate_problems(self):
        issues = list(self._all_issues)
        mode = self.filter_combo.currentData() if hasattr(self, "filter_combo") else "all"
        if mode == "error":
            issues = [i for i in issues if i.get("severity") == "error"]
        elif mode == "warning":
            issues = [i for i in issues if i.get("severity") != "error"]
        self.problems_list.blockSignals(True)
        self.problems_list.clear()
        for issue in issues[:120]:
            sev = issue.get("severity", "error")
            name = _base_name(issue.get("file", ""))
            line = int(issue.get("line", 0) or 0)
            col = int(issue.get("col", 0) or 0)
            loc = f"{name}:{line}" if line else name
            if col:
                loc += f":{col}"
            title = i18n.tr(issue.get("title", ""))
            msg = i18n.tr(issue.get("message", ""))
            label = f"  {loc}    {('[' + title + '] ') if title else ''}{msg}"
            item = QListWidgetItem(icon("x-circle" if sev == "error" else "alert-triangle", theme.RED if sev == "error" else theme.AMBER, 14), label)
            item.setData(Qt.ItemDataRole.UserRole, issue)
            item.setForeground(QColor(theme.DANGER_SOFT if sev == "error" else theme.GOLD_SOFT))
            item.setToolTip(issue.get("raw") or msg)
            self.problems_list.addItem(item)
        self.problems_list.blockSignals(False)
        total = len(self._all_issues)
        err_n = len([i for i in self._all_issues if i.get("severity") == "error"])
        warn_n = total - err_n
        self.count_label.setText((f"{len(issues)} / {total}  ·  {err_n} {'error' if err_n == 1 else 'errors'} / {warn_n} {'warning' if warn_n == 1 else 'warnings'}" if i18n.is_en() else f"{len(issues)} / {total}  ·  {err_n} 错误 / {warn_n} 提示") if total else "")
        if self.problems_list.count():
            self.problem_stack.setCurrentIndex(0)
            self.problems_list.setCurrentRow(0)
        else:
            self.problem_stack.setCurrentIndex(1)
            if not total:
                self.empty_label.setText("构建干净，没有错误或警告。")
            else:
                self.empty_label.setText("当前筛选条件下没有匹配项。")

    def _render_diagnosis(self):
        steps = self._diagnosis
        if not steps:
            self.diag_browser.setHtml(
                f"<div style='color:{theme.MUTED}; font-size:12px; line-height:170%;'>"
                + i18n.tr("尚无诊断建议。编译完成后，这里会自动汇总错误类型，并给出一键定位、清理重试或切换引擎等修复步骤。") + "</div>"
            )
            self.diag_hint.setText("")
            for b in (self.act_locate_btn, self.act_clean_btn, self.act_xelatex_btn, self.act_help_btn, getattr(self, "act_repair_btn", None)):
                if b is not None:
                    b.hide()
            return
        blocks = []
        for idx, step in enumerate(steps, start=1):
            title = html.escape(i18n.tr(step.get("title", "")))
            detail = html.escape(i18n.tr(step.get("detail", "")))
            color = theme.RED if step.get("action") in ("clean_rebuild", "locate", "switch_xelatex") else theme.AMBER
            blocks.append(
                f"<div style='margin:0 0 10px 0;'>"
                f"<div style='color:{theme.TEXT}; font-size:12.5px; font-weight:700;'>"
                f"<span style='color:{color};'>{idx:02d}</span>&nbsp;&nbsp;{title}</div>"
                f"<div style='color:{theme.TEXT2}; font-size:12px; line-height:160%; margin-top:2px;'>{detail}</div>"
                f"</div>"
            )
        self.diag_browser.setHtml("".join(blocks))
        actions = {s.get("action") for s in steps}
        has_line = any(i.get("severity") == "error" and i.get("line") for i in self._all_issues)
        self.act_locate_btn.setVisible("locate" in actions and has_line)
        self.act_clean_btn.setVisible("clean_rebuild" in actions)
        self.act_xelatex_btn.setVisible("switch_xelatex" in actions)
        self.act_help_btn.setVisible("open_help" in actions)
        repair_btn = getattr(self, "act_repair_btn", None)
        if repair_btn is not None:
            repair_btn.setVisible("repair_template" in actions)
        self.diag_hint.setText(i18n.tr(f"自动诊断 · {len(steps)} 条可执行建议"))


# ---------------------------------------------------------------------------
# Error & exception log viewer
# ---------------------------------------------------------------------------
class ErrorLogDialog(BaseDialog):
    """Viewer for the crash log and the most recent failed build log."""

    def __init__(self, parent=None):
        super().__init__(parent, width=880, title="异常与报错日志", subtitle="查看程序异常记录与最近一次构建失败的完整日志；日志仅保存在本地数据目录", icon_name="alert-triangle", accent=theme.AMBER)
        self.program_path = user_data_dir() / "last_error.log"
        self.build_path = user_data_dir() / "last_build.log"

        self.tabs = QTabWidget()
        self.tabs.setMinimumHeight(438)
        self.tabs.setStyleSheet(
            f"QTabWidget::pane {{ border: 1px solid {theme.BORDER}; border-radius: 8px; background: {theme.LOG_BG}; }}"
            f"QTabBar::tab {{ background: transparent; color: {theme.MUTED}; padding: 8px 16px; border-bottom: 2px solid transparent; font-size: 12px; }}"
            f"QTabBar::tab:selected {{ color: {theme.TEXT}; border-bottom: 2px solid {theme.ACCENT}; }}"
            f"QTabBar::tab:hover {{ color: {theme.TEXT2}; }}"
        )
        self.program_edit = self._make_page(self.tabs, "last_error.log", "程序运行期间未捕获的 Python 异常会记录在此，便于反馈与排查。")
        self.build_edit = self._make_page(self.tabs, "last_build.log", "最近一次编译失败时的完整日志与问题摘要会覆盖保存于此。")
        self.body.addWidget(self.tabs)

        refresh_btn = self.add_footer_button("刷新", "ghost", 82)
        refresh_btn.clicked.connect(self._load_logs)
        copy_btn = self.add_footer_button("复制当前", "ghost", 96)
        copy_btn.clicked.connect(self._copy_current)
        clear_btn = self.add_footer_button("清空当前", "ghost", 96)
        clear_btn.clicked.connect(self._clear_current)
        dir_btn = self.add_footer_button("打开数据目录", "secondary", 116)
        dir_btn.clicked.connect(self._open_dir)
        close_btn = self.add_footer_button("关闭", "primary", 96)
        close_btn.clicked.connect(self.accept)
        self._load_logs()

    def _make_page(self, tabs: QTabWidget, filename: str, hint: str) -> QPlainTextEdit:
        page = QWidget()
        lay = QVBoxLayout(page); lay.setContentsMargins(12, 10, 12, 12); lay.setSpacing(6)
        top = QLabel(f"{hint}    路径：{filename}")
        top.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; background: transparent;")
        lay.addWidget(top)
        edit = QPlainTextEdit()
        edit.setReadOnly(True)
        edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        edit.setFont(theme.mono_font(11))
        edit.setStyleSheet(
            f"QPlainTextEdit {{ background: {theme.BG0}; color: {theme.TEXT2}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 8px; padding: 10px 12px; selection-background-color: {theme.SELECT_BG}; selection-color: {theme.SELECT_TEXT}; }}"
        )
        edit.setPlaceholderText("暂无日志记录。")
        lay.addWidget(edit, 1)
        tabs.addTab(page, filename)
        return edit

    def _load_logs(self):
        for path, edit in ((self.program_path, self.program_edit), (self.build_path, self.build_edit)):
            try:
                text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
            except OSError as exc:
                text = f"无法读取日志：{exc}"
            edit.setPlainText(text)
            edit.verticalScrollBar().setValue(0)

    def _current_edit(self) -> tuple[Path, QPlainTextEdit]:
        if self.tabs.currentIndex() == 1:
            return self.build_path, self.build_edit
        return self.program_path, self.program_edit

    def _copy_current(self):
        _path, edit = self._current_edit()
        text = edit.toPlainText()
        if not text:
            show_toast(self, "当前日志为空", "info", 1500)
            return
        QApplication.clipboard().setText(text)
        show_toast(self, "日志已复制到剪贴板", "success", 1600)

    def _clear_current(self):
        path, edit = self._current_edit()
        if not edit.toPlainText():
            show_toast(self, "当前日志已为空", "info", 1500)
            return
        if not MessageDialog.ask(self, "清空日志？", f"将删除 {path.name} 中的全部内容，此操作不可撤销。", "warning", "清空", "取消", danger=True):
            return
        try:
            path.unlink(missing_ok=True)
        except OSError as exc:
            MessageDialog.notify(self, "清空失败", str(exc), "error", "好的", None)
            return
        self._load_logs()
        show_toast(self, "日志已清空", "success", 1600)

    @staticmethod
    def _open_dir():
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(user_data_dir())))


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------
class MainWindow(QMainWindow):
    def __init__(self, settings: Settings | None = None, tinytex: Path | None = None, rebuild_callback=None):
        super().__init__()
        self.settings = settings or Settings()
        self.tinytex = tinytex or find_tinytex()
        self._rebuild_callback = rebuild_callback
        self._rebuilding = False
        self._symbol_cache: dict = {"labels": [], "cites": []}
        self._symbol_cache_time = 0.0
        self.project: Project | None = None
        self.editors: dict[str, LatexEditor] = {}
        self.editor_paths: dict[str, str] = {}
        self.tab_keys: list[str] = []
        self.worker: BuildWorker | None = None
        self.last_build: dict | None = None
        self.last_export: dict | None = None
        self._had_pdf = False
        self.pdf_current = False
        self._outline_timer = QTimer(self)
        self._outline_timer.setSingleShot(True)
        self._outline_timer.setInterval(280)
        self._outline_timer.timeout.connect(self._update_outline)
        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(True)
        self._auto_timer.setInterval(1350)
        self._auto_timer.timeout.connect(self._auto_tick)
        self._layout_timer = QTimer(self)
        self._layout_timer.setSingleShot(True)
        self._layout_timer.setInterval(320)
        self._layout_timer.timeout.connect(self.settings.save)
        self._toast = None
        self._template_worker = None
        self._template_recompile_after_sync = False
        self._missing_template_declined = set()
        self._build_progress_token = 0
        self.adaptive = AdaptiveProfile(self.settings)
        self._update_info: dict | None = None
        self._update_check_worker = None
        self._update_manual = False
        self._update_manual_pending = False
        self._update_detail = ""
        self._updating_installer = False
        self._pending_feedback_prompted = False
        self._build_feedback_sig = ""

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(str(assets_dir() / "logo.ico")))
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setMinimumSize(1100, 700)
        self.setMouseTracking(True)
        self._init_window_geometry()

        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.root_frame = QFrame(); self.root_frame.setObjectName("RootFrame")
        outer.addWidget(self.root_frame)
        root_lay = QVBoxLayout(self.root_frame)
        root_lay.setContentsMargins(0, 0, 0, 0)
        root_lay.setSpacing(0)

        self.titlebar = TitleBar(self)
        root_lay.addWidget(self.titlebar)

        self.stack = QStackedWidget()
        root_lay.addWidget(self.stack, 1)

        self.welcome = WelcomePage(self)
        self.stack.addWidget(self.welcome)

        self.workspace = QWidget()
        self.stack.addWidget(self.workspace)
        self._build_workspace()
        self._apply_saved_layout()

        self.statusbar_frame = QFrame(); self.statusbar_frame.setObjectName("StatusBar"); self.statusbar_frame.setFixedHeight(27)
        self._build_statusbar()
        root_lay.addWidget(self.statusbar_frame)

        self._connect_signals()
        self._register_shortcuts()
        self._show_welcome()
        self._update_editor_preferences()
        QApplication.instance().installEventFilter(self)
        # Re-apply saved panel sizes once the window has a real geometry.
        QTimer.singleShot(0, self._apply_saved_layout)
        if not os.environ.get("CHTHOLLY_SELF_TEST"):
            QTimer.singleShot(650, self._maybe_show_update_notes)
            QTimer.singleShot(1600, self._maybe_prompt_pending_feedback)
            if bool(self.settings.get("auto_update_check", True)):
                QTimer.singleShot(2400, lambda: self._check_updates(manual=False))

    # ---- construction helpers ---------------------------------------------
    def _init_window_geometry(self):
        saved = str(self.settings.get("window_geometry", "") or "")
        if saved:
            try:
                if self.restoreGeometry(QByteArray.fromBase64(saved.encode("ascii"))):
                    if self.width() >= self.minimumWidth() and self.height() >= self.minimumHeight():
                        return
            except Exception:
                pass
        screen = QApplication.primaryScreen()
        avail = screen.availableGeometry() if screen else None
        w, h = 1500, 930
        if avail is not None:
            w = min(w, max(self.minimumWidth(), avail.width() - 56))
            h = min(h, max(self.minimumHeight(), avail.height() - 56))
            self.resize(w, h)
            self.move(avail.x() + (avail.width() - w) // 2, avail.y() + (avail.height() - h) // 2)
        else:
            self.resize(w, h)

    def _apply_saved_layout(self):
        # Before the window is shown/laid out, QSplitter has no meaningful extent;
        # applying saved pixel sizes then would crush every panel to its minimum.
        try:
            if self.splitter.width() < 400 or self.height() < 300:
                return
        except Exception:
            return
        try:
            sizes = self.settings.get("splitter_sizes", [])
            if isinstance(sizes, list) and len(sizes) == 3 and all(int(s) > 0 for s in sizes):
                self.splitter.setSizes([int(s) for s in sizes])
        except Exception:
            pass
        try:
            self.sidebar.setVisible(bool(self.settings.get("sidebar_visible", True)))
            self.preview.setVisible(bool(self.settings.get("preview_visible", True)))
        except Exception:
            pass
        try:
            saved_w = int(self.settings.get("sidebar_width", 0) or 0)
            sizes = [int(x) for x in self.splitter.sizes()]
            if 180 <= saved_w <= 480 and len(sizes) == 3 and sum(sizes) > saved_w + 400:
                rest = sum(sizes) - saved_w
                ratio = sizes[1] / max(1, sizes[1] + sizes[2])
                e = max(220, int(rest * ratio))
                self.splitter.setSizes([saved_w, e, max(220, rest - e)])
        except Exception:
            pass
        try:
            h = int(self.settings.get("log_panel_height", 300) or 300)
            total = int(self.log_splitter.height() or 0)
            if total >= 360:
                h = max(160, min(660, min(h, total - 220)))
                self.log_splitter.setSizes([max(220, total - h), h])
        except Exception:
            pass

    def _ensure_workspace_views(self):
        """Opening or creating any project/file always reveals explorer and PDF preview."""
        was_hidden = self.sidebar.isHidden() or self.preview.isHidden()
        self.sidebar.setVisible(True)
        self.preview.setVisible(True)
        self.settings.set("sidebar_visible", True, save=False)
        self.settings.set("preview_visible", True, save=False)
        try:
            sizes = [int(s) for s in self.splitter.sizes()]
            total = sum(s for s in sizes if s > 0)
            if was_hidden or len(sizes) != 3 or any(s <= 0 for s in sizes):
                if total < 800:
                    total = max(self.splitter.width(), 1486)
                if total < 800:
                    total = 1486
                sidebar_w = max(260, min(310, total // 5))
                rest = max(600, total - sidebar_w)
                editor_w = max(320, rest // 2)
                preview_w = max(300, rest - editor_w)
                self.splitter.setSizes([sidebar_w, editor_w, preview_w])
        except Exception:
            pass

    def _build_workspace(self):
        lay = QVBoxLayout(self.workspace)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self.log_splitter = AcademicSplitter(Qt.Orientation.Vertical, self.workspace)
        self.log_splitter.setHandleWidth(5)
        self.log_splitter.setChildrenCollapsible(False)
        self.splitter = AcademicSplitter(Qt.Orientation.Horizontal, self.workspace)

        # -- sidebar
        self.sidebar = Sidebar(self.splitter)
        self.sidebar.set_outline_sizes(self.settings.get("sidebar_outline_sizes", []))
        self.splitter.addWidget(self.sidebar)

        # -- editor pane
        self.editor_pane = QFrame(); self.editor_pane.setObjectName("EditorPane"); self.editor_pane.setMinimumWidth(360)
        ep = QVBoxLayout(self.editor_pane); ep.setContentsMargins(0, 0, 0, 0); ep.setSpacing(0)
        self.editor_container = QWidget()
        ecl = QVBoxLayout(self.editor_container); ecl.setContentsMargins(0, 0, 0, 0); ecl.setSpacing(0)

        self.tabs = QTabWidget(); self.tabs.setObjectName("EditorTabs")
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(False)
        self.tabs.setUsesScrollButtons(True)
        self.tabs.setElideMode(Qt.TextElideMode.ElideMiddle)
        self.tabs.setIconSize(QSize(15, 15))
        self.tabs.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.tabs.setStyleSheet(f"QTabWidget#EditorTabs::pane {{ border: none; background: {theme.EDITOR_BG}; }}")
        corner = QWidget(); cl = QHBoxLayout(corner); cl.setContentsMargins(0, 0, 8, 0); cl.setSpacing(2)
        self.tab_new_btn = icon_button("plus", "新建文件 (Ctrl+N 可新建工程)", 28, 16)
        self.tab_new_btn.clicked.connect(self._new_file_dialog)
        cl.addWidget(self.tab_new_btn)
        self.tabs.setCornerWidget(corner, Qt.Corner.TopRightCorner)
        ecl.addWidget(self.tabs)

        # editor toolbar
        etb = QFrame(); etb.setObjectName("EditorToolbar"); etb.setFixedHeight(36)
        etl = QHBoxLayout(etb); etl.setContentsMargins(14, 0, 8, 0); etl.setSpacing(2)
        self.breadcrumb = QLabel("未打开文件"); self.breadcrumb.setObjectName("Breadcrumb"); self.breadcrumb.setTextFormat(Qt.TextFormat.RichText)
        etl.addWidget(self.breadcrumb, 1)
        self.tb_goto = icon_button("arrow-right", "跳转到行 (Ctrl+G)", 28, 15)
        self.tb_proj_search = icon_button("layers", "全工程搜索 (Ctrl+Shift+F)", 28, 15)
        self.tb_search = icon_button("search", "查找 / 替换 (Ctrl+F)", 28, 15)
        self.tb_bold = icon_button("bold", "加粗 (Ctrl+B)", 28, 16)
        self.tb_italic = icon_button("italic", "斜体 (Ctrl+I)", 28, 16)
        self.tb_underline = icon_button("underline", "下划线 (Ctrl+U)", 28, 16)
        self.tb_comment = icon_button("quote", "切换注释 (Ctrl+/)", 28, 15)
        self.tb_wrap = icon_button("wrap", "自动换行显示 (Alt+Z)", 28, 15, checkable=True)
        self.tb_wrap.setChecked(bool(self.settings.get("editor_wrap", True)))
        self.tb_save = icon_button("save", "保存 (Ctrl+S)", 28, 15)
        for b in (self.tb_goto, self.tb_proj_search, self.tb_search, self.tb_bold, self.tb_italic, self.tb_underline, self.tb_comment, self.tb_wrap, self.tb_save):
            etl.addWidget(b)
        ecl.addWidget(etb)

        # find bar
        self.find_bar = FindBar(self.editor_pane)
        self.find_bar.hide()
        ecl.addWidget(self.find_bar)

        # editor stack
        self.editor_stack = QStackedWidget()
        self.editor_placeholder = QWidget()
        ph = QVBoxLayout(self.editor_placeholder); ph.setContentsMargins(24, 24, 24, 24); ph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ph_icon = QLabel(); ph_icon.setPixmap(pixmap("file-text", theme.ACCENT, 52)); ph_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ph.addWidget(ph_icon)
        ph_t = QLabel("没有打开的文件"); ph_t.setAlignment(Qt.AlignmentFlag.AlignCenter); ph_t.setStyleSheet(f"color: {theme.TEXT2}; font-size: 15px; font-weight: 600;")
        ph.addWidget(ph_t); ph.addSpacing(4)
        ph_s = QLabel("在左侧工程树中双击文件，或使用右上角的 + 新建文件"); ph_s.setAlignment(Qt.AlignmentFlag.AlignCenter); ph_s.setStyleSheet(f"color: {theme.MUTED}; font-size: 12px;")
        ph.addWidget(ph_s)
        self.editor_stack.addWidget(self.editor_container)
        self.editor_stack.addWidget(self.editor_placeholder)
        self.editor_stack.setCurrentWidget(self.editor_placeholder)
        ep.addWidget(self.editor_stack, 1)

        self.splitter.addWidget(self.editor_pane)

        # -- preview pane
        self.preview = PreviewPane(self.splitter)
        self.splitter.addWidget(self.preview)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setStretchFactor(2, 1)
        self.splitter.setSizes([286, 600, 600])
        self.log_splitter.addWidget(self.splitter)
        self.log_drawer = LogDrawer(self.log_splitter)
        self.log_drawer.hide()
        self.log_splitter.addWidget(self.log_drawer)
        self.log_splitter.setStretchFactor(0, 1)
        self.log_splitter.setStretchFactor(1, 0)
        self.log_splitter.setSizes([640, 300])
        lay.addWidget(self.log_splitter, 1)

    def _build_statusbar(self):
        lay = QHBoxLayout(self.statusbar_frame); lay.setContentsMargins(12, 0, 4, 0); lay.setSpacing(8)
        self.status_dot = QLabel("●"); self.status_dot.setStyleSheet(f"color: {theme.ACCENT}; font-size: 9px;")
        self.status_label = QLabel("就绪"); self.status_label.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11px;")
        self.status_label.setMinimumWidth(0)
        self.status_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        lay.addWidget(self.status_dot); lay.addWidget(self.status_label, 1)
        # Compile progress lives inside the fixed-height status bar, so showing it
        # never changes the window layout or pushes the workspace down.
        self.build_status_wrap = QWidget(self.statusbar_frame)
        self.build_status_wrap.setFixedHeight(23)
        self.build_status_wrap.setFixedWidth(260)
        self.build_status_wrap.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        bl = QHBoxLayout(self.build_status_wrap); bl.setContentsMargins(0, 0, 0, 0); bl.setSpacing(5)
        self.build_stage_label = QLabel("正在准备编译…")
        self.build_stage_label.setStyleSheet(f"color: {theme.TEXT}; font-size: 10px; font-weight: 600; background: transparent; border: none;")
        self.build_stage_label.setFixedWidth(104)
        self.build_stage_label.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        self.build_stage_label.setToolTip("正在准备编译…")
        self.build_stage_label.hide()  # stage text is shown in the main status label; keep state/tooltip only
        self.build_progress = QProgressBar(); self.build_progress.setRange(0, 100); self.build_progress.setValue(0)
        self.build_progress.setTextVisible(False); self.build_progress.setFixedHeight(8)
        self.build_progress.setFixedWidth(96)
        self.build_progress.setStyleSheet(
            f"QProgressBar {{ min-height: 8px; max-height: 8px; height: 8px; background: {theme.INPUT_BG}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 4px; }}"
            f"QProgressBar::chunk {{ min-height: 6px; max-height: 6px; background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {theme.PRIMARY_GRAD_1}, stop:1 {theme.PRIMARY_GRAD_2}); border-radius: 3px; }}"
        )
        bl.addWidget(self.build_progress, 0, Qt.AlignmentFlag.AlignVCenter)
        self.build_pct_label = QLabel("0%"); self.build_pct_label.setFont(theme.mono_font(9, 600)); self.build_pct_label.setFixedWidth(30)
        self.build_pct_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.build_pct_label.setStyleSheet(f"color: {theme.TEXT2}; font-size: 9.5px; background: transparent; border: none;")
        bl.addWidget(self.build_pct_label)
        self.build_elapsed_label = QLabel("0.0 s"); self.build_elapsed_label.setFont(theme.mono_font(9, 500)); self.build_elapsed_label.setFixedWidth(42)
        self.build_elapsed_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.build_elapsed_label.setStyleSheet(f"color: {theme.MUTED}; font-size: 9.5px; background: transparent; border: none;")
        bl.addWidget(self.build_elapsed_label)
        self.build_cancel_btn = QPushButton(i18n.tr("停止编译")); self.build_cancel_btn.setProperty("variant", "ghost"); self.build_cancel_btn.setFixedHeight(19)
        self.build_cancel_btn.setFixedWidth(77); self.build_cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.build_cancel_btn.setStyleSheet(f"QPushButton {{ min-height: 0px; max-height: 19px; height: 19px; color: {theme.TEXT2}; background: transparent; border: 1px solid {theme.BORDER}; border-radius: 6px; padding: 0 5px; font-size: 9.5px; }} QPushButton:hover {{ color: {theme.TEXT}; border-color: {theme.ACCENT}; }}")
        self.build_cancel_btn.clicked.connect(self._cancel_compile)
        bl.addWidget(self.build_cancel_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        self.build_status_wrap.hide()
        lay.addWidget(self.build_status_wrap, 0, Qt.AlignmentFlag.AlignVCenter)
        self.engine_label = QLabel("pdfLaTeX"); self.engine_label.setFont(theme.mono_font(10, 500)); self.engine_label.setStyleSheet(f"color: {theme.MUTED};")
        self.pos_label = QLabel("行 1，列 1")
        self.stats_label = QLabel("0 词 · 0 字符")
        self.encoding_label = QLabel("UTF-8")
        self.mode_label = QLabel("LaTeX")
        for w in (self.engine_label, self.pos_label, self.stats_label, self.encoding_label, self.mode_label):
            s = QFrame(); s.setFixedSize(1, 11); s.setStyleSheet(f"background: {theme.BORDER};")
            lay.addWidget(s); lay.addWidget(w)
        grip = QSizeGrip(self.statusbar_frame); grip.setFixedSize(14, 14); grip.setStyleSheet("background: transparent;")
        lay.addWidget(grip, 0, Qt.AlignmentFlag.AlignBottom)

    def _connect_signals(self):
        self.welcome.newProjectRequested.connect(self._new_project)
        self.welcome.openProjectRequested.connect(lambda: self._open_project_dialog())
        self.welcome.openFileRequested.connect(self._open_file_dialog)
        self.welcome.openRecentRequested.connect(self._open_recent)
        self.welcome.recentRemoveRequested.connect(self._remove_recent)
        self.welcome.recentRevealRequested.connect(self._reveal_recent)
        self.welcome.recentCopyPathRequested.connect(self._copy_recent_path)
        self.welcome.recentOrderChanged.connect(self._reorder_recent)
        self.welcome.recentViewChanged.connect(self._on_recent_view_changed)

        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.splitter.splitterMoved.connect(self._on_main_splitter_moved)
        self.log_splitter.splitterMoved.connect(self._on_log_splitter_moved)

        self.tb_goto.clicked.connect(self._goto_line_dialog)
        self.tb_proj_search.clicked.connect(self._project_search)
        self.tb_search.clicked.connect(lambda: self._show_find(False))
        self.tb_bold.clicked.connect(lambda: self._with_editor(lambda e: e.wrap_bold()))
        self.tb_italic.clicked.connect(lambda: self._with_editor(lambda e: e.wrap_italic()))
        self.tb_underline.clicked.connect(lambda: self._with_editor(lambda e: e.wrap_underline()))
        self.tb_comment.clicked.connect(lambda: self._with_editor(lambda e: e.toggle_comment()))
        self.tb_wrap.toggled.connect(self._toggle_word_wrap)
        self.tb_save.clicked.connect(self._save_current)

        self.find_bar.closed.connect(self._hide_find)
        self.find_bar.searchChanged.connect(self._on_search_changed)
        self.find_bar.nextRequested.connect(self._on_find_next)
        self.find_bar.replaceRequested.connect(self._on_replace)
        self.find_bar.replaceAllRequested.connect(self._on_replace_all)

        self.preview.engineChanged.connect(self._on_engine_changed)
        self.preview.autoChanged.connect(self._on_auto_changed)
        self.preview.showLogRequested.connect(lambda: self._toggle_log(True))
        self.preview.openExternalRequested.connect(self._open_external_pdf)
        self.preview.notify.connect(lambda msg, level="info": show_toast(self, msg, level, 2200))

        self.sidebar.openFileRequested.connect(self._on_sidebar_open)
        self.sidebar.externalFileRequested.connect(lambda p: QDesktopServices.openUrl(QUrl.fromLocalFile(p)))
        self.sidebar.switchRootRequested.connect(lambda: self._open_project_dialog())
        self.sidebar.outlineSplitterMoved.connect(self._on_sidebar_outline_moved)
        self.sidebar.outlineActivated.connect(self._on_outline_activated)
        self.sidebar.newFileRequested.connect(self._new_file_in)
        self.sidebar.newFolderRequested.connect(self._new_folder_in)
        self.sidebar.treeMenuRequested.connect(self._tree_context_menu)

        self.log_drawer.issueActivated.connect(self._on_issue_activated)
        self.log_drawer.diagnosticAction.connect(self._on_diagnostic_action)
        self.log_drawer.closeRequested.connect(lambda: self._toggle_log(False))

    def _register_shortcuts(self):
        mapping = [
            ("Ctrl+N", lambda: self._new_project("")), ("Ctrl+O", lambda: self._open_project_dialog()),
            ("Ctrl+Shift+O", self._open_file_dialog), ("Ctrl+S", self._save_current),
            ("Ctrl+Alt+S", lambda: self._save_all(False)),
            ("Ctrl+Shift+S", lambda: self._save_current(save_as=True)), ("Ctrl+W", lambda: self.close_tab(self.tabs.currentIndex())),
            ("Ctrl+Return", lambda: self._compile()), ("Ctrl+Enter", lambda: self._compile()), ("F5", lambda: self._compile()),
            ("Ctrl+F", lambda: self._show_find(False)), ("Ctrl+H", lambda: self._show_find(True)),
            ("Ctrl+Shift+F", self._project_search), ("Ctrl+G", self._goto_line_dialog),
            ("Ctrl+P", self._quick_open), ("Ctrl+Shift+P", self._command_palette),
            ("Ctrl+1", lambda: self._toggle_sidebar()), ("Ctrl+2", lambda: self._toggle_preview()),
            ("Ctrl+J", lambda: self._toggle_log()), ("Ctrl+,", self._open_settings),
            ("F1", lambda: self._show_help_center()),
            ("Ctrl+Shift+E", self._export_pdf),
            ("Ctrl+Shift+J", self._auto_debug),
            ("Ctrl+Tab", lambda: self._cycle_tab(1)), ("Ctrl+Shift+Tab", lambda: self._cycle_tab(-1)),
            ("Ctrl+=", lambda: self.preview.view.zoom_in()), ("Ctrl++", lambda: self.preview.view.zoom_in()),
            ("Ctrl+-", lambda: self.preview.view.zoom_out()), ("Ctrl+0", lambda: self.preview.view.reset_zoom()),
            ("Alt+Z", lambda: self._toggle_word_wrap()),
        ]
        self._shortcut_actions = []
        for seq, slot in mapping:
            act = QAction(self)
            act.setShortcut(QKeySequence(seq))
            act.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
            act.triggered.connect(slot)
            self.addAction(act)
            self._shortcut_actions.append(act)

    # ---- QSS / DPI helpers ------------------------------------------------
    def _create_editor(self, text: str) -> LatexEditor:
        s = self.settings
        ed = LatexEditor(
            text,
            font_size=int(s.get("editor_font_size", 14)),
            tab_width=int(s.get("tab_width", 4)),
            line_spacing=float(s.get("editor_line_spacing", 1.55)),
            font_family=str(s.get("editor_font_family", "Consolas") or ""),
            auto_pair=bool(s.get("auto_pair", True)),
            auto_complete=bool(s.get("auto_complete", True)),
            wrap=bool(s.get("editor_wrap", True)),
            highlight_current=bool(s.get("highlight_current_line", True)),
            show_whitespace=bool(s.get("show_whitespace", False)),
        )
        ed.symbol_provider = self._collect_project_symbols
        ed.token_counts_provider = self._learned_token_counts
        ed.context_menu_provider = self._editor_context_menu
        ed.tokenUsed.connect(self._on_token_used)
        ed.formatApplied.connect(self._on_format_applied)
        ed.referenceClicked.connect(lambda kind, value, e=ed: self._on_reference_clicked(kind, value, e))
        return ed

    def _collect_project_symbols(self) -> dict:
        now = time.time()
        if now - self._symbol_cache_time < 1.2:
            cached = {"labels": list(self._symbol_cache.get("labels", [])), "cites": list(self._symbol_cache.get("cites", []))}
            # merge live labels from open editors so unsaved edits are immediately available
            for ed in self.editors.values():
                _l, _c = self._scan_symbol_text(ed.toPlainText(), "", cached["labels"], cached["cites"])
            return cached
        labels: list[str] = []
        cites: list[str] = []
        seen_l, seen_c = set(), set()
        if self.project is not None:
            try:
                rels = self.project.list_text_files()
            except Exception:
                rels = []
            for rel in rels:
                p = self.project.root / rel
                ext = p.suffix.lower()
                if ext not in (".tex", ".ltx", ".bib"):
                    continue
                try:
                    if p.stat().st_size > 2 * 1024 * 1024:
                        continue
                    txt = p.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                self._scan_symbol_text(txt, ext, labels, cites, seen_l, seen_c)
        for ed in self.editors.values():
            self._scan_symbol_text(ed.toPlainText(), "", labels, cites, seen_l, seen_c)
        data = {"labels": labels[:300], "cites": cites[:600]}
        self._symbol_cache = data
        self._symbol_cache_time = now
        return {"labels": list(data["labels"]), "cites": list(data["cites"])}

    @staticmethod
    def _scan_symbol_text(text: str, ext: str, labels: list[str], cites: list[str], seen_l: set | None = None, seen_c: set | None = None) -> tuple[list[str], list[str]]:
        if ext == ".bib":
            for m in re.finditer(r"@\w+\s*\{\s*([^,\s{}]+)\s*,", text):
                key = m.group(1).strip()
                if key and (seen_c is None or key not in seen_c):
                    if seen_c is not None:
                        seen_c.add(key)
                    cites.append(key)
            return labels, cites
        for m in re.finditer(r"\\label\s*\{([^{}]+)\}", text):
            key = m.group(1).strip()
            if key and (seen_l is None or key not in seen_l):
                if seen_l is not None:
                    seen_l.add(key)
                if key not in labels:
                    labels.append(key)
        for m in re.finditer(r"\\(?:cite[a-zA-Z]*|nocite|parencite|textcite|autocite)\*?\s*(?:\[[^\]]*\]){0,2}\s*\{([^{}]+)\}", text):
            for key in m.group(1).split(","):
                key = key.strip()
                if key and key != "*" and (seen_c is None or key not in seen_c):
                    if seen_c is not None:
                        seen_c.add(key)
                    if key not in cites:
                        cites.append(key)
        return labels, cites

    def _on_reference_clicked(self, kind: str, value: str, editor=None):
        """Resolve Ctrl+click on citations, \ref labels and file paths across the project."""
        if self.project is None or not value:
            return
        key = str(value).strip()
        if not key:
            return
        cur_path: Path | None = None
        for k, ed in self.editors.items():
            if ed is editor:
                cur_path = Path(self.editor_paths.get(k, ""))
                break
        cur_dir = cur_path.parent if cur_path else self.project.main_file.parent
        root = self.project.root
        try:
            project_files = [root / rel for rel in self.project.list_text_files()]
        except Exception:
            project_files = []
        if not project_files:
            try:
                project_files = [p for p in root.rglob("*") if p.is_file() and not any(part.startswith(".") for part in p.relative_to(root).parts) and p.suffix.lower() in TEXT_EXTS | {".bib", ".sty", ".cls"}]
            except Exception:
                project_files = []
        live: dict[str, str] = {}
        for k, ed in self.editors.items():
            pth = self.editor_paths.get(k, "")
            if pth:
                live[_key(pth)] = ed.toPlainText()

        def text_of(path: Path) -> str:
            lk = _key(path)
            if lk in live:
                return live[lk]
            try:
                return path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                return ""

        def find_first(exts: tuple[str, ...], pattern: str) -> tuple[Path, int, int, str] | None:
            rx = re.compile(pattern)
            ordered = sorted(project_files, key=lambda p: (0 if cur_path and p.resolve() == cur_path.resolve() else 1, p.as_posix().lower()))
            for pth in ordered:
                if pth.suffix.lower() not in exts or not pth.exists():
                    continue
                for idx, line in enumerate(text_of(pth).splitlines(), start=1):
                    m = rx.search(line)
                    if m:
                        return pth, idx, m.start() + 1, line.strip()
            return None

        if kind == "cite":
            esc = re.escape(key)
            hit = find_first((".bib",), r"@\w+\s*\{\s*" + esc + r"\s*,")
            if hit is None:
                hit = find_first((".tex", ".ltx"), r"\\bibitem(?:\[[^\]]*\])?\{\s*" + esc + r"\s*\}|\\bibentry\s*\{\s*" + esc + r"\s*\}")
            if hit:
                pth, line, col, _src = hit
                self._open_file(pth, line=line, col=col, activate=True, flash=True)
                self._set_status(f"已跳转到文献条目 {key} · {pth.name}:{line}", "ok")
            else:
                show_toast(self, i18n.tr("未找到文献条目：{key}").replace("{key}", key), "info", 2200)
            return
        if kind == "ref":
            hit = find_first((".tex", ".ltx"), r"\\label\s*\{\s*" + re.escape(key) + r"\s*\}")
            if hit:
                pth, line, col, _src = hit
                self._open_file(pth, line=line, col=col, activate=True, flash=True)
                self._set_status(f"已跳转到标签定义 {key} · {pth.name}:{line}", "ok")
            else:
                show_toast(self, i18n.tr("未找到标签定义：{key}").replace("{key}", key), "warning", 2200)
            return
        if kind == "label_def":
            hit = find_first((".tex", ".ltx"), r"\\(?:ref|eqref|autoref|pageref|cref|Cref)\*?\s*\{[^{}]*" + re.escape(key) + r"[^{}]*\}")
            if hit:
                pth, line, col, _src = hit
                self._open_file(pth, line=line, col=col, activate=True, flash=True)
                self._set_status(f"已跳转到标签引用 {key} · {pth.name}:{line}", "ok")
            else:
                show_toast(self, i18n.tr("当前是标签定义；工程中暂未找到对应的引用：{key}").replace("{key}", key), "info", 2400)
            return

        def resolve_file(raw: str, suffixes: tuple[str, ...]) -> Path | None:
            raw = raw.strip().strip('"').strip("'").replace("\\", "/")
            if not raw:
                return None
            base = Path(raw)
            candidates: list[Path] = []
            if base.is_absolute():
                candidates.append(base)
            else:
                candidates.append(cur_dir / base)
                candidates.append(root / base)
            out: list[Path] = []
            for c in candidates:
                out.append(c)
                if not c.suffix:
                    for suf in suffixes:
                        out.append(c.with_suffix(suf))
            for c in out:
                try:
                    if c.is_file():
                        return c.resolve()
                except OSError:
                    continue
            return None

        if kind == "file_input":
            target = resolve_file(key, (".tex", ".ltx", ".tikz"))
            if target is not None and target.suffix.lower() in TEXT_EXTS | {".tikz"}:
                self._open_file(target, line=1, col=1, activate=True, flash=False)
                self._set_status(f"已跳转到文件 {target.name}", "ok")
                return
            show_toast(self, i18n.tr("未找到文件：{f}").replace("{f}", key), "warning", 2200)
            return
        if kind == "file_bib":
            raw = key.split(",")[0].strip()
            target = resolve_file(raw, (".bib",))
            if target is not None and target.suffix.lower() in TEXT_EXTS | {".bib"}:
                self._open_file(target, line=1, col=1, activate=True, flash=False)
                self._set_status(f"已跳转到参考文献库 {target.name}", "ok")
            else:
                show_toast(self, i18n.tr("未找到参考文献库：{f}").replace("{f}", raw), "warning", 2200)
            return
        if kind == "file_graphics":
            suffixes = tuple(sorted(IMAGE_EXTS)) if IMAGE_EXTS else (".png", ".jpg", ".jpeg", ".pdf", ".eps")
            target = resolve_file(key, suffixes)
            if target is not None and target.suffix.lower() in TEXT_EXTS:
                self._open_file(target, line=1, col=1, activate=True, flash=False)
            elif target is not None:
                try:
                    self._reveal_in_explorer(target)
                except Exception:
                    pass
                show_toast(self, i18n.tr("已定位图片文件：{f}").replace("{f}", target.name), "info", 2200)
            else:
                show_toast(self, i18n.tr("未找到图片文件：{f}").replace("{f}", key), "warning", 2200)

    def _update_editor_preferences(self):
        s = self.settings
        fs = int(s.get("editor_font_size", 14))
        tw = int(s.get("tab_width", 4))
        show = bool(s.get("show_line_numbers", True))
        kwargs = dict(
            line_spacing=float(s.get("editor_line_spacing", 1.55)),
            font_family=str(s.get("editor_font_family", "Consolas") or "Consolas"),
            auto_pair=bool(s.get("auto_pair", True)),
            auto_complete=bool(s.get("auto_complete", True)),
            wrap=bool(s.get("editor_wrap", True)),
            highlight_current=bool(s.get("highlight_current_line", True)),
            show_whitespace=bool(s.get("show_whitespace", False)),
        )
        for ed in self.editors.values():
            ed.symbol_provider = self._collect_project_symbols
            ed.token_counts_provider = self._learned_token_counts
            ed.context_menu_provider = self._editor_context_menu
            try:
                ed.tokenUsed.disconnect(self._on_token_used)
            except Exception:
                pass
            try:
                ed.formatApplied.disconnect(self._on_format_applied)
            except Exception:
                pass
            ed.tokenUsed.connect(self._on_token_used)
            ed.formatApplied.connect(self._on_format_applied)
            ed.apply_preferences(fs, tw, show, **kwargs)
        if getattr(self, "tb_wrap", None) is not None:
            self.tb_wrap.blockSignals(True)
            self.tb_wrap.setChecked(bool(s.get("editor_wrap", True)))
            self.tb_wrap.blockSignals(False)
        self.preview.set_auto(bool(s.get("auto_compile", False)))

    # ---- project title & session state -------------------------------------
    def _sync_titlebar_project(self):
        if self.project is not None:
            self.titlebar.set_project(self.project.root.name, self._any_dirty(), str(self.project.root))
        else:
            self.titlebar.set_project("", False)

    def _persist_open_tabs(self, save: bool = False):
        paths = [self.editor_paths.get(k, "") for k in self.tab_keys if self.editor_paths.get(k)]
        self.settings.set("open_tabs", paths, save=False)
        self.settings.set("last_active_file", self._current_path() or "", save=False)
        if self.project is not None:
            self.settings.set("last_project", str(self.project.root), save=False)
        if save:
            self.settings.save()

    def _apply_preview_fit_mode(self):
        try:
            if not self.preview.view.has_document():
                return
            mode = str(self.settings.get("preview_fit_mode", "width"))
            if mode == "page":
                self.preview.view.fit_page()
            else:
                self.preview.view.fit_width()
        except Exception:
            pass

    def _save_state_to_settings(self, save: bool = True):
        try:
            geo = bytes(self.saveGeometry().toBase64()).decode("ascii")
            self.settings.set("window_geometry", geo, save=False)
        except Exception:
            pass
        try:
            self.settings.set("splitter_sizes", [int(s) for s in self.splitter.sizes()], save=False)
            self.settings.set("sidebar_width", int(self.splitter.sizes()[0]), save=False)
        except Exception:
            pass
        try:
            if self.log_drawer.isVisible():
                ls = self.log_splitter.sizes()
                if len(ls) == 2 and ls[1] > 0:
                    self.settings.set("log_panel_height", int(ls[1]), save=False)
        except Exception:
            pass
        try:
            osz = self.sidebar.outline_sizes()
            if osz:
                self.settings.set("sidebar_outline_sizes", osz, save=False)
        except Exception:
            pass
        self.settings.set("sidebar_visible", bool(self.sidebar.isVisible()), save=False)
        self.settings.set("preview_visible", bool(self.preview.isVisible()), save=False)
        self.settings.set("log_visible", bool(self.log_drawer.isVisible()), save=False)
        try:
            self.settings.set("auto_compile", bool(self.preview.auto_switch.isChecked()), save=False)
        except Exception:
            pass
        paths = [self.editor_paths.get(k, "") for k in self.tab_keys if self.editor_paths.get(k)]
        self.settings.set("open_tabs", paths, save=False)
        self.settings.set("last_active_file", self._current_path() or "", save=False)
        if self.project is not None:
            self.settings.set("last_project", str(self.project.root), save=False)
        if save:
            self.settings.save()

    def _capture_ui_state(self) -> dict:
        try:
            geo = bytes(self.saveGeometry().toBase64()).decode("ascii")
        except Exception:
            geo = ""
        return {
            "project_root": str(self.project.root) if self.project is not None else "",
            "tabs": [self.editor_paths.get(k, "") for k in self.tab_keys if self.editor_paths.get(k)],
            "active_file": self._current_path() or "",
            "splitter_sizes": [int(s) for s in self.splitter.sizes()],
            "sidebar_outline_sizes": self.sidebar.outline_sizes(),
            "log_panel_height": int(self.log_splitter.sizes()[1]) if len(self.log_splitter.sizes()) == 2 and self.log_drawer.isVisible() else int(self.settings.get("log_panel_height", 300) or 300),
            "sidebar_visible": bool(self.sidebar.isVisible()),
            "preview_visible": bool(self.preview.isVisible()),
            "log_visible": bool(self.log_drawer.isVisible()),
            "log_history": list(getattr(self.log_drawer, "history", []) or []),
            "log_result": getattr(self.log_drawer, "last_result", None),
            "log_tab": getattr(self.log_drawer, "_current_tab", "problems"),
            "maximized": bool(self.isMaximized()),
            "geometry": geo,
            "update_state": getattr(self.titlebar, "update_state", ""),
            "update_info": self._update_info,
            "update_detail": getattr(self, "_update_detail", ""),
        }

    def restore_ui_state(self, state: dict | None):
        state = state or {}
        geo = state.get("geometry")
        if geo:
            try:
                self.restoreGeometry(QByteArray.fromBase64(str(geo).encode("ascii")))
            except Exception:
                pass
        root = str(state.get("project_root") or "")
        if root and Path(root).is_dir():
            try:
                project = open_project(root)
                self._load_project(
                    project,
                    tabs=list(state.get("tabs") or []),
                    active_file=str(state.get("active_file") or ""),
                    silent=True,
                )
            except Exception:
                self._show_welcome()
        else:
            self._show_welcome()
        try:
            sizes = state.get("splitter_sizes") or []
            if isinstance(sizes, list) and len(sizes) == 3 and all(int(s) > 0 for s in sizes):
                self.splitter.setSizes([int(s) for s in sizes])
        except Exception:
            pass
        try:
            osz = state.get("sidebar_outline_sizes") or []
            if isinstance(osz, list) and len(osz) == 2 and all(int(s) > 0 for s in osz):
                self.sidebar.set_outline_sizes([int(s) for s in osz])
        except Exception:
            pass
        try:
            self.sidebar.setVisible(bool(state.get("sidebar_visible", True)))
            self.preview.setVisible(bool(state.get("preview_visible", True)))
        except Exception:
            pass
        try:
            hist = state.get("log_history") or []
            if hist:
                self.log_drawer.restore_session(hist, state.get("log_result"), str(state.get("log_tab") or "problems"))
        except Exception:
            pass
        if state.get("log_visible"):
            QTimer.singleShot(0, lambda: self._toggle_log(True))
        ust = str(state.get("update_state") or "")
        if ust == "available" and isinstance(state.get("update_info"), dict):
            self._update_info = state.get("update_info")
            self.titlebar.set_update_available(self._update_info)
        elif ust == "latest":
            self.titlebar.set_update_status("latest")
        elif ust == "offline":
            self._update_detail = str(state.get("update_detail") or "")
            self.titlebar.set_update_status("offline", self._update_detail)

    def _set_theme(self, key: str):
        if key not in theme.PALETTES or key == theme.CURRENT_THEME:
            return
        old = theme.CURRENT_THEME
        self.settings.set("theme", key, save=True)
        self.adaptive.record("theme", key)
        self._recreate_for_theme(key, old)

    def _cycle_theme(self):
        keys = list(theme.THEME_ORDER)
        try:
            idx = keys.index(theme.CURRENT_THEME)
        except ValueError:
            idx = -1
        self._set_theme(keys[(idx + 1) % len(keys)])

    def _recreate_for_theme(self, new_theme: str, old_theme: str | None = None, force: bool = False, old_lang: str | None = None):
        if new_theme == theme.CURRENT_THEME and not force:
            return
        old = old_theme or theme.CURRENT_THEME
        lang_before = old_lang if old_lang else i18n.get_language()
        if not callable(self._rebuild_callback):
            theme.apply_theme(new_theme)
            app = QApplication.instance()
            if app is not None:
                app.setFont(theme.ui_font(10))
                app.setStyleSheet(theme.qss())
            self._update_editor_preferences()
            show_toast(self, i18n.tr(f"已切换到{theme.theme_meta(new_theme).get('name', new_theme)}主题"), "success", 1800)
            return
        if not self._save_all(silent=True):
            self.settings.set("theme", old, save=True)
            if lang_before != i18n.get_language():
                self.settings.set("language", lang_before, save=True)
                i18n.set_language(lang_before)
            return
        if self.worker is not None and self.worker.isRunning():
            self.worker.cancel()
            try:
                self.worker.wait(4000)
            except Exception:
                pass
            self.worker = None
        self._save_state_to_settings(save=True)
        state = self._capture_ui_state()
        self._rebuilding = True
        try:
            new_win = self._rebuild_callback(self, state)
            if new_win is None:
                raise RuntimeError("窗口重建失败")
        except Exception as exc:
            self._rebuilding = False
            self.settings.set("theme", old, save=True)
            if old_lang:
                self.settings.set("language", old_lang, save=True)
                i18n.set_language(old_lang)
            theme.apply_theme(old)
            app = QApplication.instance()
            if app is not None:
                app.setStyleSheet(theme.qss())
            show_toast(self, i18n.tr(f"切换主题失败：{exc}"), "error", 2600)
            return
        try:
            self.hide()
            new_win.restore_ui_state(state)
            new_win.show()
            if state.get("maximized"):
                new_win.showMaximized()
            new_win.raise_()
            new_win.activateWindow()
        except Exception as exc:
            show_toast(new_win, f"恢复界面失败：{exc}", "error", 2600)
        try:
            self.close()
            self.deleteLater()
        except Exception:
            pass

    # ---- window state ------------------------------------------------------
    def toggle_maximized(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()
        self.titlebar.set_maximized(self.isMaximized())

    def changeEvent(self, event):
        if event.type() == QEvent.Type.WindowStateChange:
            self.titlebar.set_maximized(self.isMaximized())
        super().changeEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._toast is not None and self._toast.isVisible():
            self._toast.reposition()

    def eventFilter(self, obj, event):
        # 5 px edge resize on the frameless window
        try:
            if event.type() == QEvent.Type.MouseButtonPress and isinstance(obj, QWidget) and obj.window() is self and not self.isMaximized() and event.button() == Qt.MouseButton.LeftButton:
                pos = self.mapFromGlobal(event.globalPosition().toPoint())
                b = 5
                edges = None
                w, h = self.width(), self.height()
                if pos.x() <= b:
                    edges = Qt.Edge.LeftEdge
                elif pos.x() >= w - b:
                    edges = Qt.Edge.RightEdge
                if pos.y() <= b:
                    edges = Qt.Edge.TopEdge if edges is None else (edges | Qt.Edge.TopEdge)
                elif pos.y() >= h - b:
                    edges = Qt.Edge.BottomEdge if edges is None else (edges | Qt.Edge.BottomEdge)
                if edges is not None and self.windowHandle() is not None:
                    self.windowHandle().startSystemResize(edges)
                    return True
        except Exception:
            pass
        return super().eventFilter(obj, event)

    # ---- status helpers ----------------------------------------------------
    def _set_status(self, text: str, kind: str = "idle"):
        colors = {"idle": theme.ACCENT, "busy": theme.GOLD, "ok": theme.GREEN, "error": theme.RED, "warn": theme.AMBER}
        self.status_dot.setStyleSheet(f"color: {colors.get(kind, theme.ACCENT)}; font-size: 9px;")
        self.status_label.setText(text)
        self.status_label.setStyleSheet(f"color: {theme.TEXT2 if kind in ('idle', 'busy') else colors.get(kind, theme.TEXT2)}; font-size: 11px;")

    # ---- welcome / workspace ----------------------------------------------
    def _show_welcome(self):
        self.stack.setCurrentIndex(0)
        self.setWindowTitle(APP_NAME)
        self.titlebar.set_workspace_mode(False)
        self.titlebar.set_project("", False)
        self.welcome.set_recent_view_mode(str(self.settings.get("recent_view", "grid") or "grid"))
        self.welcome.set_recent(self.settings.recent_display())
        self._set_status("欢迎使用 ChthollyTeX · 本地离线排版", "idle")
        self.engine_label.setText("—")
        self.pos_label.setText("")
        self.stats_label.setText("")
        self._safe_clear_log()

    def _safe_clear_log(self):
        pass

    def _show_workspace(self):
        self.stack.setCurrentIndex(1)
        self.titlebar.set_workspace_mode(True)
        # Saved panel widths/heights can only be applied once the workspace is laid out.
        QTimer.singleShot(0, self._apply_saved_layout)

    # ---- project lifecycle -------------------------------------------------
    def restore_startup_project(self):
        if not bool(self.settings.get("restore_last_project", True)):
            return
        last = self.settings.get("last_project", "")
        if not last or not Path(last).is_dir():
            return
        try:
            project = open_project(last)
        except Exception:
            self.settings.remove_recent(last)
            self._show_welcome()
            return
        self._load_project(project, silent=True)

    def _maybe_save_all_for_transition(self) -> bool:
        for key in list(self.tab_keys):
            ed = self.editors.get(key)
            if ed is not None and ed.document().isModified():
                path = self.editor_paths[key]
                res = self._ask_save_changes(Path(path).name)
                if res == "cancel":
                    return False
                if res == "save":
                    if not self._write_file(path, ed):
                        return False
        return True

    def _ask_save_changes(self, name: str) -> str:
        dlg = BaseDialog(self, width=470, title="保存更改？", subtitle=f"“{name}” 有尚未保存的更改。", icon_name="file-text", accent=theme.GOLD)
        lbl = QLabel("如果关闭而不保存，这些更改将永久丢失。")
        lbl.setWordWrap(True); lbl.setStyleSheet(f"color: {theme.TEXT2}; font-size: 13px;")
        dlg.body.addWidget(lbl)
        outcome = {"value": "cancel"}
        cancel = dlg.add_footer_button("取消", "ghost", 86)
        discard = dlg.add_footer_button("不保存", "secondary", 96)
        save = dlg.add_footer_button("保存", "primary", 94)
        cancel.clicked.connect(dlg.reject)
        def _discard():
            outcome["value"] = "discard"; dlg.accept()
        def _save():
            outcome["value"] = "save"; dlg.accept()
        discard.clicked.connect(_discard); save.clicked.connect(_save)
        save.setDefault(True)
        dlg.exec()
        return outcome["value"]

    def _new_project(self, template_key: str = ""):
        if isinstance(template_key, bool):
            template_key = ""
        dlg = NewProjectDialog(self, self.settings, template_key or "")
        if dlg.exec() != QDialog.DialogCode.Accepted or dlg.project is None:
            return
        if not self._maybe_save_all_for_transition():
            return
        self._clear_project_state()
        self._load_project(dlg.project)
        try:
            self.adaptive.record("template", getattr(dlg, "template_key", "") or template_key)
        except Exception:
            pass
        tpl = TEMPLATES.get(getattr(dlg, "template_key", "") or template_key, {})
        if getattr(dlg.project, "journal_template", "") or tpl.get("journal_id"):
            tid = getattr(dlg.project, "journal_template", "") or str(tpl.get("journal_id") or "")
            # New journal project: try to refresh the newest official template files online;
            # any offline failure silently falls back to the complete bundled package.
            self._start_template_sync(tid, context="new", recompile=False)

    def _open_recent(self, path: str):
        if not Path(path).is_dir():
            if MessageDialog.ask(self, "工程不存在", f"找不到工程文件夹：\n{path}\n\n是否从最近工程中移除？", "warning", "移除记录", "取消"):
                self.settings.remove_recent(path)
                self.welcome.set_recent(self.settings.recent_display())
            return
        self._open_project_path(path)

    # ---- recent-project management (reorder / view / delete) ---------------
    def _refresh_welcome_recents(self):
        self.welcome.set_recent(self.settings.recent_display())

    def _remove_recent(self, path: str):
        try:
            self.settings.remove_recent(path)
        except Exception:
            pass
        self._refresh_welcome_recents()
        show_toast(self, i18n.tr("已从最近工程中移除"), "info", 1500)

    def _reveal_recent(self, path: str):
        p = Path(path)
        if p.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))
        else:
            show_toast(self, i18n.tr("该工程文件夹已不存在"), "warning", 1800)

    def _copy_recent_path(self, path: str):
        try:
            QApplication.clipboard().setText(str(path))
            show_toast(self, i18n.tr("工程路径已复制到剪贴板"), "success", 1600)
        except Exception:
            pass

    def _reorder_recent(self, paths: list):
        try:
            self.settings.reorder_recent(list(paths or []))
        except Exception:
            pass
        self._refresh_welcome_recents()

    def _on_recent_view_changed(self, mode: str):
        mode = "list" if str(mode).lower() == "list" else "grid"
        self.settings.set("recent_view", mode, save=True)

    # ---- resizable independent panels (persisted sizes) --------------------
    def _on_main_splitter_moved(self, *_args):
        try:
            sizes = [int(x) for x in self.splitter.sizes()]
            if len(sizes) == 3 and all(x > 0 for x in sizes):
                self.settings.set("splitter_sizes", sizes, save=False)
                self.settings.set("sidebar_width", sizes[0], save=False)
                self._layout_timer.start()
        except Exception:
            pass

    def _on_sidebar_outline_moved(self, sizes):
        try:
            vals = [int(x) for x in (sizes or [])]
            if len(vals) == 2 and all(x > 0 for x in vals):
                self.settings.set("sidebar_outline_sizes", vals, save=False)
                self._layout_timer.start()
        except Exception:
            pass

    def _on_log_splitter_moved(self, *_args):
        try:
            if not self.log_drawer.isVisible():
                return
            sizes = [int(x) for x in self.log_splitter.sizes()]
            if len(sizes) == 2 and sizes[1] > 0:
                h = max(150, min(680, sizes[1]))
                self.settings.set("log_panel_height", h, save=False)
                self._layout_timer.start()
        except Exception:
            pass

    # ---- publisher / journal template definition & background sync --------
    def _define_journal_template(self, initial_tid: str | None = None, after_success_recompile: bool = False):
        if self.project is None:
            show_toast(self, i18n.tr("请先打开或新建一个工程"), "info", 1900)
            return
        current = getattr(self.project, "journal_template", "") or ""
        if initial_tid is None:
            dlg = JournalTemplateDialog(self, current=current, project_name=self.project.root.name)
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return
            tid = str(dlg.selected_tid or "")
        else:
            tid = str(initial_tid or "")
        if tid == current and tid == "":
            return
        # persist definition
        project = self.project
        if not tid:
            project.config["journal_template"] = ""
            project.config["publisher"] = ""
            project.save_config()
            show_toast(self, i18n.tr("已取消该工程的期刊 / 出版社模板定义"), "info", 2000)
            return
        meta = journal_templates.get_template(tid)
        if not meta:
            show_toast(self, i18n.tr("未知的期刊模板"), "warning", 2000)
            return
        old_tid = current
        project.config["journal_template"] = tid
        project.config["publisher"] = str(meta.get("publisher_en") or meta.get("publisher") or "")
        project.save_config()
        title = str(meta.get("title_en") if i18n.is_en() and meta.get("title_en") else meta.get("title") or tid)
        missing = journal_templates.missing_required(project.root, tid)
        if not missing:
            show_toast(self, i18n.tr("已定义模板：{t} · 必需模板文件完整，无需补全").replace("{t}", title), "success", 2600)
            self._set_status(i18n.tr("期刊模板已定义 · 模板文件完整"), "ok")
            if after_success_recompile:
                QTimer.singleShot(160, lambda: self._compile(source="diagnostic"))
            return
        show_toast(self, i18n.tr("已定义模板：{t} · 检测到缺少 {n} 个必需文件，正在在线优先补全…").replace("{t}", title).replace("{n}", str(len(missing))), "info", 2600)
        self._start_template_sync(tid, context="define" if old_tid != tid or initial_tid is None else "repair", recompile=after_success_recompile)

    def _start_template_sync(self, tid: str, context: str = "new", recompile: bool = False):
        if self.project is None or not tid:
            return
        if self._template_worker is not None and self._template_worker.isRunning():
            show_toast(self, i18n.tr("模板同步正在进行中，请稍候…"), "info", 1900)
            return
        self._template_recompile_after_sync = bool(recompile)
        self._set_status(i18n.tr("正在联网获取最新期刊模板…（离线自动回退本地完整模板）"), "busy")
        worker = TemplateSyncWorker(self.project.root, tid, context=context, parent=self)
        self._template_worker = worker
        worker.done.connect(self._on_template_sync_done)
        worker.start()

    def _on_template_sync_done(self, res: dict):
        worker = self._template_worker
        self._template_worker = None
        if worker is not None:
            try:
                worker.deleteLater()
            except Exception:
                pass
        res = res if isinstance(res, dict) else {}
        tid = str(res.get("tid") or "")
        meta = journal_templates.get_template(tid) or {}
        title = str(meta.get("title_en") if i18n.is_en() and meta.get("title_en") else meta.get("title") or tid)
        missing = list(res.get("missing") or [])
        ctx = str(res.get("context") or "")
        if res.get("ok") and not missing:
            self._missing_template_declined.clear()
            updated = list(res.get("updated") or [])
            changed = list(res.get("changed") or [])
            repaired = list(res.get("repaired") or [])
            if res.get("online") and updated:
                if changed:
                    msg = i18n.tr("已联网更新最新官方模板：{t}（更新 {c} 个文件，校验 {n} 个）").replace("{t}", title).replace("{c}", str(len(changed))).replace("{n}", str(len(updated)))
                else:
                    msg = i18n.tr("已联网校验最新官方模板：{t}（{n} 个文件均为最新）").replace("{t}", title).replace("{n}", str(len(updated)))
                level = "success"
            else:
                msg = i18n.tr("当前无法联网，已使用本地完整模板校验 / 补全：{t}（补全 {n} 个文件）").replace("{t}", title).replace("{n}", str(len(repaired)))
                level = "info"
            show_toast(self, msg, level, 3000)
            self._set_status(msg, "ok")
            if self.project is not None:
                try:
                    self.project.config["journal_template"] = tid
                    self.project.config["publisher"] = str(meta.get("publisher_en") or meta.get("publisher") or "")
                    self.project.save_config()
                except Exception:
                    pass
                try:
                    self.sidebar.refresh()
                except Exception:
                    try:
                        self.sidebar.set_project(self.project)
                    except Exception:
                        pass
            if self._template_recompile_after_sync:
                self._template_recompile_after_sync = False
                QTimer.singleShot(220, lambda: self._compile(source="diagnostic"))
        else:
            err = str(res.get("error") or "")
            detail = i18n.tr("缺少模板文件：{files}").replace("{files}", ", ".join(missing[:5])) if missing else err
            show_toast(self, i18n.tr("模板补全未完成：{d}").replace("{d}", detail), "warning", 3400)
            self._set_status(i18n.tr("模板补全未完成，可在「工程 → 期刊 / 出版社模板」重试"), "warn")
            if ctx == "manual":
                MessageDialog.notify(self, i18n.tr("模板补全未完成"), detail, "warning", i18n.tr("好的"), None)

    def _maybe_confirm_missing_template(self, result: dict):
        """Ask (never silently modify) before completing a publisher template detected from build errors."""
        if self.project is None or os.environ.get("CHTHOLLY_SELF_TEST"):
            return
        root_cause = result.get("root_cause") if isinstance(result.get("root_cause"), dict) else {}
        missing = list(result.get("missing_template_files") or root_cause.get("missing_files") or [])
        if not missing and root_cause.get("code") != "missing_template":
            return
        sig = (str(self.project.root), tuple(sorted(str(x) for x in missing)))
        if sig in self._missing_template_declined:
            return
        try:
            main_text = self.project.main_file.read_text(encoding="utf-8", errors="replace") if self.project.main_file.exists() else ""
        except OSError:
            main_text = ""
        issue_text = " ".join(str(i.get("message") or "") for i in result.get("issues", []) if isinstance(i, dict))
        tid = journal_templates.infer_template(main_text, issue_text, [str(x) for x in missing])
        meta = journal_templates.get_template(tid) if tid else None
        if meta:
            title = str(meta.get("title_en") if i18n.is_en() and meta.get("title_en") else meta.get("title") or tid)
            msg = (i18n.tr("检测到当前工程缺少必要的期刊 / 出版社模板文件：") + "\n" + "\n".join(f"  ·  {m}" for m in missing[:6]) +
                   "\n\n" + i18n.tr("这些文件与模板「{t}」匹配。是否现在由 ChthollyTeX 联网获取最新官方模板并自动补全？（无法联网时自动使用本地完整模板）").replace("{t}", title) +
                   "\n\n" + i18n.tr("补全前会由您确认；不会覆盖主文档与参考文献，完成后自动重新编译。"))
            if MessageDialog.ask(self, i18n.tr("缺少期刊模板文件"), msg, "question", i18n.tr("补全模板"), i18n.tr("暂不补全")):
                self._define_journal_template(str(tid), after_success_recompile=True)
                return
            self._missing_template_declined.add(sig)
            self._set_status(i18n.tr("已暂不补全模板 · 可稍后在「工程 → 期刊 / 出版社模板」中定义并补全"), "warn")
        else:
            msg = (i18n.tr("检测到工程缺少必要模板文件：") + "\n" + "\n".join(f"  ·  {m}" for m in missing[:6]) +
                   "\n\n" + i18n.tr("是否打开「期刊 / 出版社模板」选择所属期刊或出版社并自动补全？（联网优先获取最新官方模板，离线回退本地完整模板；不会覆盖主文档）"))
            if MessageDialog.ask(self, i18n.tr("缺少期刊模板文件"), msg, "question", i18n.tr("选择模板并补全"), i18n.tr("暂不补全")):
                self._define_journal_template(None, after_success_recompile=True)
            else:
                self._missing_template_declined.add(sig)

    def _open_project_dialog(self, start_dir: str | None = None):
        if start_dir is None:
            last = self.settings.get("last_project", "")
            start_dir = str(Path(last).parent) if last and Path(last).parent.exists() else str(Path.home())
        path = QFileDialog.getExistingDirectory(self, "打开 LaTeX 工程文件夹", start_dir)
        if path:
            self._open_project_path(path)

    def _open_file_dialog(self):
        last = self.settings.get("last_project", "")
        start_dir = last if last and Path(last).is_dir() else str(Path.home())
        path, _ = QFileDialog.getOpenFileName(self, "打开 LaTeX 文件", start_dir, "LaTeX 文档 (*.tex *.ltx);;所有文件 (*)")
        if not path:
            return
        p = Path(path).resolve()
        if not p.exists():
            return
        if not self._maybe_save_all_for_transition():
            return
        try:
            project = open_project(p.parent)
        except Exception as exc:
            # create a project-like context around a single .tex file
            project = Project(root=p.parent.resolve(), main_file=p, engine="pdflatex")
            if p.suffix.lower() in (".tex", ".ltx"):
                project.save_config()
        self._clear_project_state()
        self._load_project(project, target_file=p)
        if p.resolve() != project.main_file.resolve():
            self._set_status(f"已打开 {p.name} · 主文档为 {project.main_file.name}", "idle")

    def open_path(self, path: str | Path):
        p = Path(path).expanduser().resolve()
        if p.is_dir():
            self._open_project_path(str(p))
            return
        if not p.is_file():
            show_toast(self, f"找不到路径：{p}", "error", 2600)
            return
        if not self._maybe_save_all_for_transition():
            return
        try:
            project = open_project(p.parent)
        except Exception:
            project = Project(root=p.parent.resolve(), main_file=p, engine="pdflatex")
            if p.suffix.lower() in (".tex", ".ltx"):
                project.save_config()
        self._clear_project_state()
        self._load_project(project, target_file=p)

    def _open_project_path(self, path: str, target_file: str | None = None, silent: bool = False):
        if not self._maybe_save_all_for_transition():
            return
        try:
            project = open_project(path)
        except Exception as exc:
            if not silent:
                MessageDialog.notify(self, "无法打开工程", str(exc), "warning", "好的", None)
            return
        self._clear_project_state()
        self._load_project(project, target_file=target_file, silent=silent)

    def _clear_project_state(self):
        if self.worker is not None and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(3500)
        self.worker = None
        self.titlebar.set_compiling(False)
        self._auto_timer.stop()
        self._outline_timer.stop()
        # remove tabs silently
        self.tabs.blockSignals(True)
        while self.tabs.count():
            self.tabs.removeTab(0)
        self.tabs.blockSignals(False)
        for ed in list(self.editors.values()):
            ed.deleteLater()
        self.editors.clear(); self.editor_paths.clear(); self.tab_keys.clear()
        self.editor_stack.setCurrentWidget(self.editor_placeholder)
        self.sidebar.clear()
        self.preview.clear_document()
        self.preview.clear_error()
        self.preview.set_busy(False)
        self.preview.set_idle()
        self.log_drawer.hide(); self.titlebar.log_btn.setChecked(False)
        self.log_drawer.reset_state()
        self.find_bar.hide()
        self.project = None
        self._had_pdf = False
        self.pdf_current = False
        self._symbol_cache_time = 0.0
        self.setWindowTitle(APP_NAME)
        self.last_build = None

    def _load_project(self, project: Project, target_file: str | None = None, silent: bool = False,
                      tabs: list[str] | None = None, active_file: str | None = None):
        self.project = project
        self._symbol_cache_time = 0.0
        self.sidebar.set_project(project)
        self.preview.set_engine(project.engine)
        self.preview.set_auto(bool(self.settings.get("auto_compile", False)))
        self.engine_label.setText(ENGINE_LABELS.get(project.engine, project.engine))
        self.titlebar.set_project(project.root.name, False, str(project.root))
        self.titlebar.log_btn.setChecked(False)
        self.log_drawer.hide()
        self.settings.add_recent(project.root, name=project.root.name)
        self.log_drawer.status_label.setText("尚未编译")
        self.log_drawer.status_dot.setStyleSheet(f"color: {theme.MUTED}; font-size: 9px; border: none; background: transparent;")
        self._show_workspace()
        self._ensure_workspace_views()

        self._had_pdf = False
        self.pdf_current = False
        if project.pdf_path.exists():
            if self.preview.load_pdf(project.pdf_path, preserve_view=False):
                self._had_pdf = True
                self.pdf_current = True
                QTimer.singleShot(0, self._apply_preview_fit_mode)
        if not self._had_pdf:
            self.preview.clear_document("等待首次编译", "点击「编译 PDF」或按 Ctrl + Enter")
            self.preview.set_idle()

        main_target = Path(target_file) if target_file and Path(target_file).exists() else project.main_file
        restore_paths: list[str] = []
        desired_active = ""
        if tabs is not None:
            for p in tabs:
                try:
                    pp = Path(p).resolve()
                except OSError:
                    continue
                if pp.exists() and pp.is_file() and _is_under(pp, project.root) and pp.suffix.lower() in TEXT_EXTS:
                    restore_paths.append(str(pp))
            if active_file:
                try:
                    ap = Path(active_file).resolve()
                    if ap.exists() and _is_under(ap, project.root):
                        desired_active = str(ap)
                except OSError:
                    pass
        elif target_file is None and bool(self.settings.get("restore_tabs", True)):
            for p in self.settings.get("open_tabs", []) or []:
                try:
                    pp = Path(p).resolve()
                except OSError:
                    continue
                if pp.exists() and pp.is_file() and _is_under(pp, project.root) and pp.suffix.lower() in TEXT_EXTS:
                    restore_paths.append(str(pp))
            af = self.settings.get("last_active_file", "")
            if af:
                try:
                    ap = Path(af).resolve()
                    if ap.exists() and _is_under(ap, project.root):
                        desired_active = str(ap)
                except OSError:
                    pass

        opened_keys: list[str] = []
        for path in dict.fromkeys(restore_paths):
            ed = self._open_file(path, activate=False)
            if ed is not None:
                opened_keys.append(_key(Path(path)))
        if target_file and Path(target_file).exists():
            ed = self._open_file(main_target, activate=False)
            k = _key(Path(main_target))
            if ed is not None and k not in opened_keys:
                opened_keys.append(k)
            desired_active = str(Path(main_target).resolve())
        if not opened_keys:
            ed = self._open_file(main_target, activate=False)
            if ed is not None:
                opened_keys.append(_key(main_target))
            if not desired_active:
                desired_active = str(Path(main_target).resolve())

        target_key = _key(desired_active) if desired_active else ""
        if target_key and target_key in self.tab_keys:
            active_idx = self.tab_keys.index(target_key)
        elif _key(main_target) in self.tab_keys:
            active_idx = self.tab_keys.index(_key(main_target))
        else:
            active_idx = 0
        if self.tabs.count():
            self.tabs.setCurrentIndex(active_idx)
            self._on_tab_changed(active_idx)
        else:
            self.editor_stack.setCurrentWidget(self.editor_placeholder)
        self._sync_titlebar_project()
        self._persist_open_tabs(save=False)
        self._set_status(f"工程已就绪 · {project.main_file.name} 为主文档 · Ctrl + Enter 编译", "idle")
        QTimer.singleShot(0, self._focus_current_editor)
        # A project that already defines its journal / publisher template is checked on
        # open; any missing required files are completed (online-first, local fallback).
        try:
            jtid = str(project.config.get("journal_template", "") or getattr(project, "journal_template", "") or "")
            if jtid and journal_templates.get_template(jtid) and journal_templates.missing_required(project.root, jtid):
                QTimer.singleShot(0, lambda tid=jtid: self._start_template_sync(tid, context="open", recompile=False))
        except Exception:
            pass

    def _close_project(self, silent: bool = False) -> bool:
        if not self._maybe_save_all_for_transition():
            return False
        self._clear_project_state()
        self.settings.set("open_tabs", [], save=False)
        self.settings.set("last_active_file", "", save=False)
        self._show_welcome()
        self.settings.save()
        return True

    # ---- editor tabs & files ----------------------------------------------
    def _current_index(self) -> int:
        return self.tabs.currentIndex()

    def _current_key(self) -> str | None:
        idx = self._current_index()
        if 0 <= idx < len(self.tab_keys):
            return self.tab_keys[idx]
        return None

    def _current_path(self) -> str | None:
        key = self._current_key()
        return self.editor_paths.get(key) if key else None

    def _current_editor(self) -> LatexEditor | None:
        key = self._current_key()
        return self.editors.get(key) if key else None

    def _with_editor(self, fn):
        ed = self._current_editor()
        if ed is None:
            return
        fn(ed)
        ed.setFocus()

    def _toggle_word_wrap(self, checked: bool | None = None):
        if checked is None:
            checked = not bool(self.settings.get("editor_wrap", True))
        enabled = bool(checked)
        self.settings.set("editor_wrap", enabled)
        for ed in self.editors.values():
            try:
                ed.apply_preferences(font_size=ed.font_size, tab_width=ed.tab_width, wrap=enabled)
            except Exception:
                pass
        if getattr(self, "tb_wrap", None) is not None and self.tb_wrap.isChecked() != enabled:
            self.tb_wrap.blockSignals(True)
            self.tb_wrap.setChecked(enabled)
            self.tb_wrap.blockSignals(False)
        show_toast(self, "自动换行已开启" if enabled else "自动换行已关闭", "info", 1600)

    def _focus_current_editor(self):
        ed = self._current_editor()
        if ed is not None and self.stack.currentIndex() == 1:
            ed.setFocus()

    def _tab_icon_for(self, path: str) -> QIcon:
        p = Path(path)
        kind = file_kind(p)
        mapping = {"tex": ("file-tex", theme.CYAN), "bib": ("bib", theme.VIOLET), "text": ("file-text", theme.TEXT2), "pdf": ("file-text", theme.RED)}
        name, color = mapping.get(kind, ("file", theme.MUTED))
        return QIcon(pixmap(name, color, 15))

    def _open_file(self, path: str | Path, line: int | None = None, col: int = 1, activate: bool = True,
                   select_len: int = 0, flash: bool = False) -> LatexEditor | None:
        try:
            p = Path(path).resolve()
        except OSError:
            return None
        if not p.exists() or p.is_dir():
            show_toast(self, "文件不存在或已被移动", "warning", 2200)
            return None
        ext = p.suffix.lower()
        if ext in IMAGE_EXTS and ext != ".pdf" or ext == ".pdf":
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))
            return None
        if ext not in TEXT_EXTS and ext not in {".ltx", ".latexmkrc"}:
            try:
                head = p.read_bytes()[:4096]
                if b"\x00" in head:
                    QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))
                    return None
            except OSError as exc:
                show_toast(self, f"无法读取文件：{exc}", "error", 2600)
                return None
        if activate:
            self._ensure_workspace_views()
        key = _key(p)
        if key in self.editors:
            idx = self.tab_keys.index(key) if key in self.tab_keys else -1
            if idx >= 0 and activate:
                self.tabs.setCurrentIndex(idx)
            if line is not None:
                ed = self.editors[key]
                ed.goto_line(line, col, select_len)
                if flash:
                    ed.flash_line(line, col, select_len)
            self._focus_current_editor()
            return self.editors[key]
        try:
            text = read_text_auto(p)
        except Exception as exc:
            show_toast(self, f"无法打开文件：{exc}", "error", 2800)
            return None
        ed = self._create_editor(text)
        ed.document().setModified(False)
        ed.cursorInfoChanged.connect(lambda l, c, s, e=ed: self._on_cursor_info(l, c, s, e))
        ed.statsChanged.connect(lambda w, c, l, e=ed: self._on_stats_changed(w, c, l, e))
        ed.textChanged.connect(lambda e=ed: self._on_editor_changed(e))

        self.editors[key] = ed
        self.editor_paths[key] = str(p)
        idx = self.tabs.count()
        self.tabs.blockSignals(True)
        self.tabs.addTab(ed, self._tab_icon_for(str(p)), p.name)
        self.tabs.setTabToolTip(idx, str(p))
        self.tabs.blockSignals(False)
        self.tab_keys.append(key)
        self._update_tab_title(idx)
        if activate:
            self.tabs.setCurrentIndex(idx)
            self._on_tab_changed(idx)
            QTimer.singleShot(0, self._focus_current_editor)
        if line is not None:
            if flash:
                ed.flash_line(line, col, select_len)
            else:
                ed.goto_line(line, col, select_len)
        return ed

    def _update_tab_title(self, idx: int):
        if not (0 <= idx < len(self.tab_keys)):
            return
        key = self.tab_keys[idx]
        ed = self.editors.get(key)
        path = self.editor_paths.get(key, "")
        if ed is None:
            return
        name = Path(path).name
        same = sum(1 for k in self.tab_keys if Path(self.editor_paths.get(k, "")).name == name)
        label = name
        if same > 1 and self.project is not None:
            try:
                label = Path(path).resolve().relative_to(self.project.root.resolve()).as_posix()
            except Exception:
                label = path
        modified = ed.document().isModified()
        self.tabs.setTabText(idx, f"{label}  ●" if modified else label)
        self.tabs.setTabToolTip(idx, path + ("  ·  已修改" if modified else ""))

    def _on_tab_changed(self, idx: int):
        if idx < 0 or idx >= len(self.tab_keys):
            self.editor_stack.setCurrentWidget(self.editor_placeholder)
            self.breadcrumb.setText("未打开文件")
            self.sidebar.set_outline([])
            self.pos_label.setText("行 —，列 —")
            self.stats_label.setText("0 词 · 0 字符")
            self._persist_open_tabs(save=False)
            return
        key = self.tab_keys[idx]
        ed = self.editors.get(key)
        path = self.editor_paths.get(key, "")
        if ed is None:
            return
        self.editor_stack.setCurrentWidget(self.editor_container)
        root_name = self.project.root.name if self.project else ""
        rel = path
        if self.project:
            try:
                rel = Path(path).resolve().relative_to(self.project.root.resolve()).as_posix()
            except Exception:
                rel = Path(path).name
        parts = rel.split("/")
        crumb = f"<span style='color:{theme.MUTED}'>{html.escape(root_name)}</span>"
        for part in parts[:-1]:
            crumb += f"  <span style='color:{theme.FAINT}'>/</span>  <span style='color:{theme.TEXT2}'>{html.escape(part)}</span>"
        crumb += f"  <span style='color:{theme.FAINT}'>/</span>  <b style='color:{theme.TEXT}'>{html.escape(parts[-1])}</b>"
        self.breadcrumb.setText(crumb)
        self.sidebar.reveal_file(path)
        self._update_outline()
        l, c = ed.current_page_cursor()
        self._on_cursor_info(l, c, len(ed.textCursor().selectedText()), ed)
        self._on_stats_changed(*self._last_stats_of(ed), ed)
        if self.find_bar.isVisible():
            self._apply_search(select=False)
        self.setWindowTitle(f"{Path(path).name} — {APP_NAME}")
        self._sync_titlebar_project()
        self._persist_open_tabs(save=False)
        QTimer.singleShot(0, self._focus_current_editor)

    @staticmethod
    def _last_stats_of(ed: LatexEditor):
        plain = ed.toPlainText()
        import re as _re
        cleaned = _re.sub(r"(?<!\\)%.*", "", plain)
        cleaned = _re.sub(r"\\[A-Za-z@]+\*?", " ", cleaned)
        cjk = len(_re.findall(r"[\u3400-\u9fff\uf900-\ufaff]", cleaned))
        latin = len(_re.findall(r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*", cleaned))
        return cjk + latin, len(plain), plain.count("\n") + (1 if plain else 0)

    def _on_cursor_info(self, line: int, col: int, sel: int, editor: LatexEditor):
        if editor is not self._current_editor():
            return
        text = f"行 {line}，列 {col}"
        if sel:
            text += f"  ·  已选 {sel}"
        self.pos_label.setText(text)

    def _on_stats_changed(self, words: int, chars: int, lines: int, editor: LatexEditor):
        if editor is not self._current_editor():
            return
        self.stats_label.setText(f"{words:,} 词 · {chars:,} 字符")

    def _on_editor_changed(self, editor: LatexEditor):
        if self.project is not None:
            self.pdf_current = False
        if editor is self._current_editor():
            self._outline_timer.start()
        if bool(self.settings.get("auto_compile", False)) and self.project is not None:
            self._auto_timer.start()

    def _any_dirty(self) -> bool:
        return any(ed.document().isModified() for ed in self.editors.values())

    def _update_outline(self):
        ed = self._current_editor()
        if ed is None:
            self.sidebar.set_outline([])
            return
        self.sidebar.set_outline(ed.outline_items())

    def _on_outline_activated(self, line: int):
        ed = self._current_editor()
        if ed is not None:
            ed.goto_line(line)
            self._focus_current_editor()

    def _on_sidebar_open(self, path: str):
        self._open_file(path)

    def _write_file(self, path: str, editor: LatexEditor) -> bool:
        try:
            write_text_utf8(Path(path), editor.toPlainText())
            editor.document().setModified(False)
            self._update_all_tab_titles()
            self._symbol_cache_time = 0.0
            self._sync_titlebar_project()
            self._persist_open_tabs(save=False)
            return True
        except Exception as exc:
            MessageDialog.notify(self, "保存失败", f"无法写入文件：\n{path}\n\n{exc}", "error", "好的", None)
            return False

    def _update_all_tab_titles(self):
        for i in range(len(self.tab_keys)):
            self._update_tab_title(i)

    def _save_current(self, save_as: bool = False, silent: bool = False) -> bool:
        key = self._current_key()
        if key is None:
            return False
        ed = self.editors[key]
        path = self.editor_paths[key]
        if save_as:
            base = Path(path)
            new_path, _ = QFileDialog.getSaveFileName(self, "另存为", str(base), "LaTeX 文档 (*.tex);;文本文件 (*.txt *.md *.bib);;所有文件 (*)")
            if not new_path:
                return False
            np = Path(new_path)
            if not np.suffix:
                np = np.with_suffix(".tex")
            if not self._write_file(str(np), ed):
                return False
            old_idx = self.tabs.currentIndex()
            old_path = path
            was_main = bool(self.project and _key(Path(old_path)) == _key(self.project.main_file))
            self._close_tab_silently(old_idx)
            self._open_file(np, activate=True)
            if was_main and self.project is not None:
                self.project.main_file = np.resolve()
                self.project.save_config()
            self._persist_open_tabs(save=False)
            if not silent:
                show_toast(self, f"已另存为 {np.name}", "success", 2000)
            return True
        ok = self._write_file(path, ed)
        if ok and not silent:
            show_toast(self, f"已保存 {Path(path).name}", "success", 1600)
            self._set_status(f"已保存 · {path}", "ok")
            if bool(self.settings.get("auto_compile", False)):
                self._auto_timer.start(350)
        return ok

    def _save_all(self, silent: bool = False) -> bool:
        changed = 0
        for key in list(self.tab_keys):
            ed = self.editors.get(key)
            path = self.editor_paths.get(key)
            if ed is not None and path and ed.document().isModified():
                if not self._write_file(path, ed):
                    return False
                changed += 1
        if changed and not silent:
            show_toast(self, f"已保存 {changed} 个文件", "success", 1800)
        return True

    def _close_tab_silently(self, index: int) -> bool:
        if not (0 <= index < len(self.tab_keys)):
            return False
        key = self.tab_keys[index]
        ed = self.editors.pop(key, None)
        self.editor_paths.pop(key, None)
        self.tab_keys.pop(index)
        self.tabs.blockSignals(True)
        self.tabs.removeTab(index)
        self.tabs.blockSignals(False)
        if ed is not None:
            ed.deleteLater()
        new_idx = min(index, len(self.tab_keys) - 1) if self.tab_keys else -1
        if new_idx >= 0:
            self.tabs.blockSignals(True)
            self.tabs.setCurrentIndex(new_idx)
            self.tabs.blockSignals(False)
            self._on_tab_changed(new_idx)
        else:
            self._on_tab_changed(-1)
            self.sidebar.reveal_file("") if False else None
        if self.project:
            self._sync_titlebar_project()
        self._persist_open_tabs(save=False)
        return True

    def close_tab(self, index: int) -> bool:
        if not (0 <= index < len(self.tab_keys)):
            return False
        key = self.tab_keys[index]
        ed = self.editors.get(key)
        if ed is not None and ed.document().isModified():
            path = self.editor_paths.get(key, "")
            res = self._ask_save_changes(Path(path).name)
            if res == "cancel":
                return False
            if res == "save" and not self._write_file(path, ed):
                return False
        return self._close_tab_silently(index)

    # ---- file operations from sidebar / tree ------------------------------
    def _validate_new_filename(self, base_dir: str, name: str, want_dir: bool) -> str | None:
        if not name:
            return "请输入名称。"
        if not valid_project_name(name):
            return "名称包含无效字符，或使用了系统保留名。"
        target = Path(base_dir) / name
        if target.exists():
            return "同名文件或文件夹已存在。"
        return None

    def _new_file_in(self, base_dir: str = ""):
        if not self.project:
            return
        base = Path(base_dir) if base_dir and Path(base_dir).is_dir() else self.project.root
        name = InputDialog.ask(self, "新建文件", f"将在 {base} 中创建文件；未写扩展名时默认使用 .tex", "文件名", "", "例如：section.tex", "创建文件", "file-plus", lambda v: self._validate_new_filename(str(base), v if Path(v).suffix else v + ".tex", False))
        if not name:
            return
        if not Path(name).suffix:
            name += ".tex"
        target = base / name
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            write_text_utf8(target, "")
        except Exception as exc:
            MessageDialog.notify(self, "新建失败", str(exc), "error", "好的"); return
        self.sidebar.refresh_tree()
        self._open_file(target)
        show_toast(self, f"已创建 {name}", "success", 1800)

    def _new_file_dialog(self):
        if not self.project:
            return
        self._new_file_in(str(self.project.root))

    def _new_folder_in(self, base_dir: str = ""):
        if not self.project:
            return
        base = Path(base_dir) if base_dir and Path(base_dir).is_dir() else self.project.root
        name = InputDialog.ask(self, "新建文件夹", f"将在 {base} 中创建子文件夹", "文件夹名称", "", "例如：figures", "创建文件夹", "folder-plus", lambda v: self._validate_new_filename(str(base), v, True))
        if not name:
            return
        try:
            (base / name).mkdir(parents=True, exist_ok=False)
        except Exception as exc:
            MessageDialog.notify(self, "新建失败", str(exc), "error", "好的"); return
        self.sidebar.refresh_tree()
        show_toast(self, f"已创建文件夹 {name}", "success", 1800)

    def _tree_context_menu(self, path: str, is_dir: bool, global_pos: QPoint):
        if not self.project:
            return
        self._build_tree_context_menu(path, is_dir).exec(global_pos)

    def _build_tree_context_menu(self, path: str, is_dir: bool) -> QMenu:
        p = Path(path) if path else self.project.root
        is_root = _key(p) == _key(self.project.root)
        m = QMenu(self)
        kept_submenus: list[QMenu] = []

        def act(menu: QMenu, title: str, slot=None, icon_name: str | None = None,
                shortcut: str = "", enabled: bool = True, key: str | None = None):
            text = f"{title}\t{shortcut}" if shortcut else title
            a = menu.addAction(text)
            if icon_name:
                a.setIcon(icon(icon_name, theme.TEXT2, 14))
            a.setEnabled(enabled)
            if key:
                a.setProperty("adaptive_key", key)
                a.setProperty("adaptive_text", title)

            def _run(_checked=False, k=key, f=slot):
                if k:
                    self._track_action(k)
                if callable(f):
                    f()

            a.triggered.connect(_run)
            return a

        def add_copy_paths(menu: QMenu, is_tex: bool):
            cm = menu.addMenu("复制路径")
            cm.setIcon(icon("link", theme.TEXT2, 14))
            kept_submenus.append(cm)

            def copy_item(title: str, mode: str, key: str):
                a = cm.addAction(title)
                a.setProperty("adaptive_key", key)
                a.setProperty("adaptive_text", title)
                a.triggered.connect(lambda _checked=False, md=mode, k=key: (self._track_action(k), self._copy_path_text(p, md)))
                return a

            copy_item("复制相对路径", "rel", "tree:copy_rel")
            copy_item("复制完整路径", "full", "tree:copy_full")
            if is_tex:
                copy_item("复制为 \\input{…}", "input", "tree:copy_input")
            return cm

        if is_dir:
            act(m, "新建文件", lambda: self._new_file_in(str(p)), "file-plus", key="tree:new_file")
            act(m, "新建文件夹", lambda: self._new_folder_in(str(p)), "folder-plus", key="tree:new_folder")
            m.addSeparator()
            if not is_root:
                act(m, "重命名…", lambda: self._rename_path(p), "edit", key="tree:rename")
                act(m, "移至回收站…", lambda: self._delete_path(p), "trash", key="tree:delete")
                m.addSeparator()
            act(m, "在资源管理器中显示", lambda: self._reveal_in_explorer(p), "folder-open", key="tree:reveal")
            act(m, "刷新", self.sidebar.refresh_tree, "refresh")
        else:
            is_tex = p.suffix.lower() in (".tex", ".ltx")
            act(m, "打开", lambda: self._open_file(p), "file-tex" if is_tex else "file-text", key="tree:open")
            if is_tex:
                is_main = _key(p) == _key(self.project.main_file)
                if is_main:
                    act(m, "编译此文件", self._compile, "play", "Ctrl+Enter", True, "compile")
                    a = m.addAction("当前主文档（编译入口）")
                    a.setEnabled(False)
                else:
                    act(m, "设为主文档并编译", lambda: self._compile_file(p), "play", "", True, "tree:compile_file")
                    act(m, "设为工程主文档", lambda: self._set_main_file(p), "sparkles", key="set_main")
            m.addSeparator()
            act(m, "全工程搜索…", self._project_search, "search", "Ctrl+Shift+F", True, "project_search")
            add_copy_paths(m, is_tex)
            m.addSeparator()
            act(m, "重命名…", lambda: self._rename_path(p), "edit", key="tree:rename")
            act(m, "移至回收站…", lambda: self._delete_path(p), "trash", key="tree:delete")
            m.addSeparator()
            act(m, "在资源管理器中显示", lambda: self._reveal_in_explorer(p), "folder-open", key="tree:reveal")
            act(m, "刷新", self.sidebar.refresh_tree, "refresh")
        self._prioritize_menu(m)
        m._keep_submenus = kept_submenus
        return m

    def _copy_path_text(self, path: Path, mode: str = "rel"):
        p = Path(path).resolve()
        root = self.project.root.resolve() if self.project else None
        try:
            rel = p.relative_to(root).as_posix() if root else p.name
        except Exception:
            rel = p.as_posix()
        if mode == "full":
            text, label = str(p), "完整路径"
        elif mode == "input":
            base = rel
            for ext in (".tex", ".ltx"):
                if base.lower().endswith(ext):
                    base = base[: -len(ext)]
                    break
            text, label = "\\input{" + base + "}", "\\input 语句"
        else:
            text, label = rel, "相对路径"
        try:
            QApplication.clipboard().setText(text)
        except Exception:
            pass
        if i18n.is_en():
            en_label = {"full": "full path", "input": "\\input statement"}.get(mode, "relative path")
            show_toast(self, f"Copied {en_label}: {text}", "success", 2000)
        else:
            show_toast(self, f"已复制{label}：{text}", "success", 2000)

    def _compile_file(self, path: Path):
        """Switch the build entry to *path* (if needed) and start compiling."""
        if not self.project:
            return
        p = Path(path).resolve()
        if not p.exists():
            MessageDialog.notify(self, "编译失败", f"找不到文件：\n{p}", "error", "好的")
            return
        if _key(p) != _key(self.project.main_file):
            self._set_main_file(p)
        self._compile()

    def _set_main_file(self, path: Path):
        if not self.project:
            return
        self.project.main_file = Path(path).resolve()
        self.project.save_config()
        self.preview.clear_document("主文档已切换", "点击「编译 PDF」生成新的预览")
        self._had_pdf = False
        self.pdf_current = False
        self._set_status(f"主文档已设为 {self.project.main_file.name}", "idle")
        show_toast(self, f"主文档：{self.project.main_file.name}", "info", 2200)

    def _rename_path(self, path: Path):
        old = Path(path).resolve()
        new_name = InputDialog.ask(self, "重命名", f"为 {old.name} 输入新名称", "新名称", old.name, "", "重命名", "edit", lambda v: ("请输入名称。" if not v else ("名称包含无效字符。" if not valid_project_name(v) else ("同名项目已存在。" if v != old.name and (old.parent / v).exists() else None))))
        if not new_name or new_name == old.name:
            return
        new = old.with_name(new_name)
        try:
            old.rename(new)
        except Exception as exc:
            MessageDialog.notify(self, "重命名失败", str(exc), "error", "好的"); return
        # remap open editors
        for k in list(self.tab_keys):
            p = Path(self.editor_paths[k])
            try:
                rel = p.relative_to(old)
            except Exception:
                continue
            np = new if old.is_file() else new / rel
            nk = _key(np)
            ed = self.editors.pop(k)
            self.editors[nk] = ed
            self.editor_paths.pop(k, None); self.editor_paths[nk] = str(np.resolve())
            idx = self.tab_keys.index(k)
            self.tab_keys[idx] = nk
            self.tabs.setTabIcon(idx, self._tab_icon_for(str(np)))
            self._update_tab_title(idx)
        if self.project and _is_under(self.project.main_file, old):
            rel = self.project.main_file.resolve().relative_to(old)
            self.project.main_file = (new if old.is_file() else new / rel).resolve()
            self.project.save_config()
        self.sidebar.refresh_tree()
        self.sidebar.reveal_file(str(new))
        self._set_status(f"已重命名为 {new.name}", "ok")

    def _delete_path(self, path: Path):
        target = Path(path).resolve()
        if not self.project or _key(target) == _key(self.project.root):
            return
        keys_under = [k for k in self.tab_keys if _is_under(Path(self.editor_paths[k]), target)]
        dirty_under = any(self.editors[k].document().isModified() for k in keys_under if k in self.editors)
        msg = f"将把以下项目移至系统回收站：\n{target}\n\n"
        if dirty_under:
            msg += "其中包含尚未保存的修改，继续将丢弃这些修改。\n"
        msg += "你仍可以从回收站恢复它。"
        if not MessageDialog.ask(self, "移至回收站？", msg, "warning", "移至回收站", "取消", danger=True):
            return
        for k in list(self.tab_keys):
            if _is_under(Path(self.editor_paths[k]), target):
                idx = self.tab_keys.index(k)
                self._close_tab_silently(idx)
        moved = False
        try:
            moved = bool(QFile.moveToTrash(str(target)))
        except Exception:
            moved = False
        if not moved:
            MessageDialog.notify(self, "无法移至回收站", "系统未能移动该项目。请检查文件是否被其他程序占用，或手动关闭占用后重试。", "error", "好的", None)
            return
        self.sidebar.refresh_tree()
        if self.project and _is_under(self.project.main_file, target):
            try:
                main, engine, cfg, has = discover_main(self.project.root)
                self.project.main_file = main
                self.project.engine = engine
                self.project.save_config()
                self.preview.set_engine(engine)
                self.engine_label.setText(ENGINE_LABELS.get(engine, engine))
                self.preview.clear_document("主文档已更新", "点击「编译 PDF」生成新的预览")
                self._had_pdf = False; self.pdf_current = False
                show_toast(self, f"已删除 {target.name}，主文档更新为 {main.name}", "info", 2600)
            except Exception:
                self._clear_project_state()
                self._show_welcome()
                show_toast(self, "工程已删除，已返回欢迎页", "info", 2400)
        else:
            self.pdf_current = False
            show_toast(self, f"已移至回收站：{target.name}", "success", 2000)

    def _reveal_in_explorer(self, path: Path):
        try:
            QProcess.startDetached("explorer.exe", ["/select,", os.path.normpath(str(path))])
        except Exception:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent if path.is_file() else path)))

    # ---- find / replace ----------------------------------------------------
    def _show_find(self, replace: bool = False):
        fw = QApplication.focusWidget()
        pv = self.preview.view
        if not replace and fw is not None and (
            fw is pv or pv.isAncestorOf(fw)
            or (hasattr(self.preview, "search_edit") and (fw is self.preview.search_edit or self.preview.search_bar.isAncestorOf(fw)))
        ):
            self.preview.open_search()
            return
        if self.project is None and self._current_editor() is None:
            return
        self.find_bar.open(replace)
        self._apply_search(select=True)

    def _hide_find(self):
        self.find_bar.hide()
        for ed in self.editors.values():
            ed.set_search("")
        self._focus_current_editor()

    def _apply_search(self, select: bool = True):
        ed = self._current_editor()
        if ed is None:
            self.find_bar.set_count("")
            return
        term, case, word, regex = self.find_bar.params()
        ed.set_search(term, case, word, regex)
        if not term:
            self.find_bar.set_count("")
            return
        n = ed.search_count()
        if n == 0:
            self.find_bar.set_count("无结果")
            return
        if select:
            ed.search_next(True)
        self._update_find_count()

    def _update_find_count(self):
        ed = self._current_editor()
        if ed is None:
            return
        n = ed.search_count()
        if n == 0:
            self.find_bar.set_count("无结果")
            return
        cur = ed._search_current
        idx = 1
        if cur in ed._search_ranges:
            idx = ed._search_ranges.index(cur) + 1
        self.find_bar.set_count(f"{idx} / {n}")

    def _on_search_changed(self, *_args):
        self._apply_search(select=True)

    def _on_find_next(self, forward: bool):
        ed = self._current_editor()
        if ed is None:
            return
        if not self.find_bar.find_edit.text():
            return
        if not ed.search_next(forward, wrap=True):
            self.find_bar.set_count("无结果")
        else:
            self._update_find_count()

    def _on_replace(self, replacement: str):
        ed = self._current_editor()
        if ed is None or not self.find_bar.find_edit.text():
            return
        ed.replace_current(replacement)
        self._update_find_count()

    def _on_replace_all(self, replacement: str):
        ed = self._current_editor()
        if ed is None or not self.find_bar.find_edit.text():
            return
        count = ed.replace_all(replacement)
        self._update_find_count()
        show_toast(self, f"已替换 {count} 处" if count else "没有可替换的匹配项", "success" if count else "info", 1900)

    # ---- engine & compile --------------------------------------------------
    def _on_engine_changed(self, key: str):
        if self.project is None:
            return
        if key not in ENGINE_LABELS:
            return
        if self.project.engine == key:
            return
        self.project.engine = key
        self.project.save_config()
        self.engine_label.setText(ENGINE_LABELS[key])
        self.adaptive.record("engine", key)
        show_toast(self, f"排版引擎已切换为 {ENGINE_LABELS[key]}", "info", 1800)

    def _on_auto_changed(self, checked: bool):
        old_auto = bool(self.settings.get("auto_compile", False))
        self.settings.set("auto_compile", bool(checked))
        if old_auto != bool(checked):
            try:
                self.adaptive.record("auto_compile", bool(checked))
            except Exception:
                pass
        if self.project is not None and checked:
            self._auto_timer.start(300)
            show_toast(self, "自动编译已开启 · 停止输入约 1 秒后自动保存并编译", "info", 2200)

    def _auto_tick(self):
        if self.project is None or not bool(self.settings.get("auto_compile", False)):
            return
        if self.worker is not None and self.worker.isRunning():
            self._auto_timer.start(550)
            return
        view = self.preview.view
        if view.needs_annotation_protection():
            if not getattr(self, "_auto_annot_paused", False):
                self._auto_annot_paused = True
                if view.has_pending_annotations():
                    msg = "PDF 有未保存的标注，自动编译已暂停 · 保存或撤销标注后继续"
                else:
                    msg = "PDF 含有已保存的标注，自动编译已暂停 · 请先手动编译并确认保留方式"
                show_toast(self, msg, "info", 3000)
            return
        self._auto_annot_paused = False
        if not self._any_dirty() and self.pdf_current:
            return
        self._compile(source="auto")

    @staticmethod
    def _annotated_copy_path(pdf: Path) -> Path:
        """Pick a non-clobbering name for an annotated safety copy."""
        base = pdf.with_name(pdf.stem + "_annotated.pdf")
        if not base.exists():
            return base
        for i in range(2, 1000):
            cand = pdf.with_name(f"{pdf.stem}_annotated_{i}.pdf")
            if not cand.exists():
                return cand
        return pdf.with_name(pdf.stem + "_annotated_copy.pdf")

    def _resolve_pdf_annotations_for_compile(self) -> bool:
        """Before a build overwrites the preview PDF, protect pending AND saved annotations."""
        view = self.preview.view
        pending = view.pending_annotation_count()
        saved = view.saved_annotation_count()
        if pending <= 0 and saved <= 0:
            return True
        if pending > 0 and saved > 0:
            title = i18n.tr("PDF 含有标注")
            msg_text = i18n.tr(
                "当前有 {n} 处未保存的标注，当前 PDF 中还写入了 {m} 处标注。继续编译会覆盖它们；可将带标注的 PDF 另存副本后再编译。"
            ).replace("{n}", str(pending)).replace("{m}", str(saved))
        elif pending > 0:
            title = i18n.tr("PDF 标注尚未保存")
            msg_text = i18n.tr(
                "当前有 {n} 处尚未写入 PDF 的标注。可将它们另存为带标注的副本，再继续编译；也可以放弃标注后编译。"
            ).replace("{n}", str(pending))
        else:
            title = i18n.tr("PDF 含有已保存的标注")
            msg_text = i18n.tr(
                "当前 PDF 中已有 {m} 处已写入的标注。继续编译会重新生成 PDF 并覆盖这些标注；可先将带标注的 PDF 另存为副本，再继续编译。"
            ).replace("{m}", str(saved))
        dlg = BaseDialog(
            self, width=560, title=title,
            subtitle=i18n.tr("继续编译会重新生成 PDF 并刷新预览，请先处理当前标注。"),
            icon_name="alert-triangle", accent=theme.AMBER,
        )
        msg = QLabel(msg_text)
        msg.setWordWrap(True)
        msg.setStyleSheet(f"color: {theme.TEXT2}; font-size: 13px;")
        dlg.body.addWidget(msg)
        choice = {"v": "cancel"}
        cancel = dlg.add_footer_button(i18n.tr("取消"), "ghost", 86)
        cancel.clicked.connect(dlg.reject)
        discard_label = i18n.tr("放弃标注并编译") if saved <= 0 else i18n.tr("不另存并编译")
        discard = dlg.add_footer_button(discard_label, "secondary", 142)
        discard.clicked.connect(lambda: (choice.__setitem__("v", "discard"), dlg.accept()))
        keep = dlg.add_footer_button(i18n.tr("另存副本并编译"), "primary", 136)
        keep.clicked.connect(lambda: (choice.__setitem__("v", "save"), dlg.accept()))
        keep.setDefault(True)
        dlg.exec()
        if choice["v"] == "cancel":
            return False
        if choice["v"] == "discard":
            if pending > 0:
                view.clear_pending_annotations()
            return True
        # Save an annotated copy beside the current PDF, then rebuild the original.
        pdf = Path(self.preview.view.pdf_path) if self.preview.view.pdf_path else None
        if pdf is None or not pdf.exists():
            if pending > 0:
                view.clear_pending_annotations()
            return True
        target = self._annotated_copy_path(pdf)
        if target.resolve() == pdf.resolve():
            target = pdf.with_name(pdf.stem + "_annotated_copy.pdf")
        try:
            if pending > 0:
                if not view.save_annotations(target, flatten=False):
                    return False
                view.clear_pending_annotations()
            else:
                # Annotations are already inside the current PDF; copy it as-is.
                tmp = target.with_name(target.name + ".ctcopy")
                shutil.copy2(pdf, tmp)
                tmp.replace(target)
        except Exception as exc:
            show_toast(self, i18n.tr("保存标注副本失败：{err}").replace("{err}", str(exc)), "error", 3200)
            return False
        show_toast(self, i18n.tr("标注已另存为 {name}，继续编译…").replace("{name}", target.name), "success", 2600)
        return True

    def _compile(self, source: str = "manual"):
        if self.project is None:
            show_toast(self, "请先打开或新建一个工程", "info", 2000)
            return
        if self.worker is not None and self.worker.isRunning():
            return
        if source == "auto" and self.preview.view.needs_annotation_protection():
            return
        if source != "auto" and not self._resolve_pdf_annotations_for_compile():
            return
        if not self.project.main_file.exists():
            MessageDialog.notify(self, "找不到主文档", f"工程主文档不存在：\n{self.project.main_file}\n\n请在文件树中重新指定主文档。", "error", "好的", None)
            return
        if self.tinytex is None:
            MessageDialog.notify(self, "找不到 TinyTeX", "便携运行时中缺少 TinyTeX 排版引擎。请确认应用目录下的 TinyTeX 文件夹完整。", "error", "好的", None)
            return
        self._auto_timer.stop()
        if not self._save_all(silent=True):
            return
        self.preview.set_busy(True, f"{ENGINE_LABELS.get(self.project.engine, self.project.engine)} · {self.project.main_file.name}")
        self.log_drawer.set_busy()
        self.titlebar.set_compiling(True)
        self.preview.engine_combo.setEnabled(False)
        self._set_status(f"正在编译 {self.project.main_file.name} · {ENGINE_LABELS.get(self.project.engine, self.project.engine)}…", "busy")
        self._build_progress_token += 1
        self.build_stage_label.setToolTip(i18n.tr("准备编译环境…"))
        self.build_stage_label.setText(self._elide_build_stage(i18n.tr("准备编译环境…")))
        self.build_progress.setValue(0)
        self.build_pct_label.setText("0%")
        self.build_elapsed_label.setText("0.0 s")
        self.build_cancel_btn.setEnabled(True)
        self.build_status_wrap.show()
        worker = BuildWorker(self.tinytex, self.project.root, self.project.main_file, self.project.engine, self.project.build_dir, parent=self)
        self.worker = worker
        worker.progressChanged.connect(self._on_build_progress)
        worker.buildFinished.connect(self._on_build_finished)
        worker.start()

    def _elide_build_stage(self, text: str) -> str:
        text = str(text or "")
        try:
            fm = self.build_stage_label.fontMetrics()
            return fm.elidedText(text, Qt.TextElideMode.ElideRight, 102)
        except Exception:
            return text

    def _on_build_progress(self, percent: int, stage: str, elapsed: float):
        try:
            pct = max(0, min(100, int(percent)))
            stage_text = i18n.tr(str(stage or "正在编译…"))
            self.build_progress.setValue(pct)
            self.build_pct_label.setText(f"{pct}%")
            self.build_elapsed_label.setText(f"{float(elapsed):.1f} s")
            self.build_stage_label.setToolTip(stage_text)
            self.build_stage_label.setText(self._elide_build_stage(stage_text))
            self._set_status(stage_text, "busy")
        except Exception:
            pass

    def _hide_build_banner(self, token: int):
        if token == self._build_progress_token:
            self.build_status_wrap.hide()

    def _cancel_compile(self):
        if self.worker is not None and self.worker.isRunning():
            self._set_status("正在停止编译…", "warn")
            self.worker.cancel()

    def _record_build_error_log(self, result: dict):
        try:
            issues = result.get("issues", []) or []
            errors = [i for i in issues if i.get("severity") == "error"]
            warnings = [i for i in issues if i.get("severity") != "error"]
            lines = [
                time.strftime("%Y-%m-%d %H:%M:%S"),
                f"Project : {self.project.root if self.project else ''}",
                f"Main    : {self.project.main_file if self.project else ''}",
                f"Engine  : {result.get('engine', '')}",
                f"Duration: {float(result.get('duration', 0.0) or 0.0):.2f} s",
                f"Issues  : {len(errors)} error(s), {len(warnings)} warning(s)",
                "",
                "---- ISSUES ----",
            ]
            for i in issues[:120]:
                sev = str(i.get("severity", "error")).upper()
                loc = f"{i.get('file', '')}:{int(i.get('line', 0) or 0)}:{int(i.get('col', 0) or 0)}"
                lines.append(f"[{sev}] {i.get('title', '')} | {loc} | {i.get('message', '')}")
                if i.get("context"):
                    lines.append(f"    > {i.get('context')}")
                if i.get("hint"):
                    lines.append(f"    建议: {i.get('hint')}")
            lines += ["", "=" * 72, "RAW LOG", "=" * 72, result.get("log") or result.get("error") or ""]
            (user_data_dir() / "last_build.log").write_text("\n".join(lines), encoding="utf-8")
        except Exception:
            pass

    def _on_build_finished(self, result: dict):
        worker = self.worker
        self.worker = None
        if worker is not None:
            worker.deleteLater()
        self.titlebar.set_compiling(False)
        self.preview.engine_combo.setEnabled(True)
        self.preview.set_busy(False)
        self.log_drawer.set_result(result)
        self.last_build = result
        token = self._build_progress_token
        try:
            self.build_progress.setValue(100)
            self.build_pct_label.setText("100%")
            self.build_elapsed_label.setText(f"{float(result.get('duration', 0.0) or 0.0):.1f} s")
        except Exception:
            pass
        QTimer.singleShot(900, lambda t=token: self._hide_build_banner(t))
        if result.get("success"):
            first_pdf = not self._had_pdf
            pdf = result.get("pdf", "")
            ok = self.preview.load_pdf(pdf, preserve_view=not first_pdf)
            if not ok:
                QTimer.singleShot(160, lambda p=pdf, fp=first_pdf: self._reload_pdf_after_build(p, fp))
            self._had_pdf = True
            self.preview.set_success()
            self.preview.clear_error()
            try:
                self.adaptive.record_compile(str(result.get("engine", "") or (self.project.engine if self.project else "")))
            except Exception:
                pass
            if first_pdf:
                QTimer.singleShot(80, self._apply_preview_fit_mode)
            duration = result.get("duration", 0.0)
            pages = self.preview.view.page_count()
            warnings = len([i for i in result.get("issues", []) if i.get("severity") != "error"])
            if result.get("warning_status"):
                # Body PDF exists, but template / bibliography generation did not finish:
                # surface a warning state (never a generic failure), keep the PDF preview.
                self._record_build_error_log(result)
                self._capture_build_feedback(result)
                self.pdf_current = False
                self.titlebar.log_btn.setChecked(True)
                self._toggle_log(True)
                self.log_drawer.switch_tab("problems")
                root_title = i18n.tr(str((result.get("root_cause") or {}).get("title") or ""))
                msg = f"正文 PDF 已生成（有警告）· {pages} 页 · {duration:.2f} s"
                if root_title:
                    msg += f" · {root_title}"
                self._set_status(i18n.tr(msg), "warn")
                show_toast(self, i18n.tr("正文 PDF 已生成，但模板 / 参考文献未完成（警告状态）：{r} · 请补全后重新编译").replace("{r}", root_title or i18n.tr("请查看诊断"), ), "warning", 4200)
                if self.isVisible() and not getattr(self, "_selftest_quiet", False):
                    QTimer.singleShot(180, lambda r=result: self._maybe_confirm_missing_template(r))
            else:
                self.pdf_current = True
                msg = f"编译成功 · {pages} 页 · {duration:.2f} s"
                if warnings:
                    msg += f" · {warnings} 条提示"
                self._set_status(msg, "ok" if not warnings else "warn")
                show_toast(self, f"PDF 已更新 · {pages} 页 · {duration:.2f} 秒", "success", 2400)
        elif result.get("cancelled"):
            self.preview.set_idle()
            if self._had_pdf:
                self.preview.body.error.hide()
            else:
                self.preview.clear_document("已停止编译", "点击「编译 PDF」重新开始")
            self._set_status("编译已取消", "warn")
            show_toast(self, "已停止编译", "info", 1800)
        else:
            issues = result.get("issues", [])
            error_items = [i for i in issues if i.get("severity") == "error"]
            errors = len(error_items) or 1
            self._record_build_error_log(result)
            self._capture_build_feedback(result)
            self.preview.show_error(errors)
            self._toggle_log(True)
            self.log_drawer.switch_tab("problems")
            has_precise = any(int(i.get("line", 0) or 0) > 0 for i in error_items)
            steps = getattr(self.log_drawer, "_diagnosis", []) or []
            if not has_precise and steps:
                self.log_drawer.switch_tab("diagnosis")
            else:
                self.log_drawer.switch_tab("problems")
            self.pdf_current = False
            self._set_status(f"编译未通过 · {errors} 个错误 · 已生成 {len(steps)} 条诊断建议" if steps else f"编译未通过 · {errors} 个错误", "error")
            show_toast(self, "编译未通过：问题已定位，自动诊断建议已生成", "error", 2800)
            if self.isVisible() and not getattr(self, "_selftest_quiet", False):
                QTimer.singleShot(140, self._show_build_error_dialog)
        if self.project is not None:
            self._sync_titlebar_project()

    def _reload_pdf_after_build(self, pdf: str, first_pdf: bool):
        if self.preview.load_pdf(pdf, preserve_view=not first_pdf) and first_pdf:
            QTimer.singleShot(60, self._apply_preview_fit_mode)

    # ---- export ------------------------------------------------------------
    def _export_pdf(self):
        if self.project is None:
            show_toast(self, "请先打开一个工程", "info", 1900); return
        if self.worker is not None and self.worker.isRunning():
            show_toast(self, "正在编译，请等待排版完成后再导出", "info", 2200); return
        pdf = self.project.pdf_path
        if not pdf.exists():
            show_toast(self, "还没有可导出的 PDF，请先编译", "warning", 2300); return
        if self._any_dirty():
            show_toast(self, "有未保存的修改，请先编译再导出", "warning", 2400); return
        if not self.pdf_current:
            if not MessageDialog.ask(self, "导出上一次的 PDF？", "当前 PDF 可能不是最新版本（源码已更改或最近一次编译未通过）。\n\n仍要导出上一次成功生成的 PDF 吗？", "warning", "继续导出", "取消"):
                return
        pages = self.preview.view.page_count()
        try:
            import pymupdf
            with pymupdf.open(pdf) as d:
                pages = d.page_count
        except Exception:
            pass
        dlg = ExportDialog(self, pdf, self.project.root, self.project.main_file.stem, pages, default_quality=str(self.settings.get("export_quality", "lossless")))
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result:
            self.last_export = dlg.result
            r = dlg.result
            if r.get("quality"):
                self.settings.set("export_quality", str(r.get("quality")), save=True)
                self.adaptive.record("export_quality", str(r.get("quality")))
            opt = next((q for q in QUALITY_OPTIONS if q["key"] == r.get("quality")), QUALITY_OPTIONS[0])
            show_toast(self, f"已导出{opt['title']} · {human_size(r.get('size', 0))} · {r.get('path', '')}", "success", 3200)
            self._set_status(f"已导出 PDF · {r.get('path', '')}", "ok")
        self.preview.setFocus()

    def _open_external_pdf(self):
        if self.project is not None and self.project.pdf_path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.project.pdf_path)))
        else:
            show_toast(self, "还没有可打开的 PDF，请先编译", "info", 2000)

    def _clean_aux(self, confirm: bool = True, silent: bool = False) -> bool:
        if self.project is None:
            return False
        if self.worker is not None and self.worker.isRunning():
            show_toast(self, "编译进行中，暂时无法清理", "info", 1900)
            return False
        if not self.project.build_dir.exists():
            if not silent:
                show_toast(self, "没有需要清理的辅助文件", "info", 1800)
            return True
        if confirm and not MessageDialog.ask(self, "清理辅助文件", "将删除编译产生的 aux、log、toc 等中间文件，并保留 PDF 预览与导出文件。", "question", "清理", "取消"):
            return False
        n = clean_auxiliary(self.project.build_dir)
        if not silent:
            show_toast(self, f"已清理 {n} 个辅助文件", "success", 2000)
            self._set_status(f"已清理 {n} 个辅助文件", "ok")
        return True

    def _on_diagnostic_action(self, action: str):
        if action == "clean_rebuild":
            if self.project is None:
                return
            self._toggle_log(True)
            if self._clean_aux(confirm=False, silent=True):
                show_toast(self, "已清理辅助文件，正在重新编译…", "info", 1900)
                QTimer.singleShot(90, lambda: self._compile(source="diagnostic"))
        elif action == "switch_xelatex":
            if self.project is None:
                return
            if self.project.engine != "xelatex":
                self.project.engine = "xelatex"
                self.project.save_config()
                self.preview.set_engine("xelatex")
                self.engine_label.setText(ENGINE_LABELS.get("xelatex", "XeLaTeX"))
                show_toast(self, "已切换为 XeLaTeX，正在重新编译…", "info", 2100)
            QTimer.singleShot(90, lambda: self._compile(source="diagnostic"))
        elif action == "locate":
            errors = [i for i in getattr(self.log_drawer, "_all_issues", []) if i.get("severity") == "error" and int(i.get("line", 0) or 0) > 0]
            if errors:
                self._on_issue_activated(errors[0])
            else:
                show_toast(self, "当前没有带精确行号的错误可供定位", "info", 2000)
        elif action == "repair_template":
            if self.project is None:
                return
            current = getattr(self.project, "journal_template", "") or ""
            missing = journal_templates.missing_required(self.project.root, current) if current else []
            if current and missing:
                self._define_journal_template(current, after_success_recompile=True)
                return
            last = self.last_build if isinstance(self.last_build, dict) else {}
            root = last.get("root_cause") if isinstance(last.get("root_cause"), dict) else {}
            missing_files = list(last.get("missing_template_files") or root.get("missing_files") or [])
            try:
                main_text = self.project.main_file.read_text(encoding="utf-8", errors="replace") if self.project.main_file.exists() else ""
            except OSError:
                main_text = ""
            tid = journal_templates.infer_template(main_text, "", [str(x) for x in missing_files])
            if tid:
                self._define_journal_template(tid, after_success_recompile=True)
            else:
                self._define_journal_template(None, after_success_recompile=True)
        elif action == "open_help":
            self._show_help_center("错误排查")
        elif action == "feedback":
            self._show_feedback()

    def _auto_debug(self):
        if self.project is None:
            show_toast(self, "请先打开工程并编译一次", "info", 1900)
            return
        if self.last_build is None and not getattr(self.log_drawer, "_all_issues", None):
            show_toast(self, "请先编译一次，自动诊断会分析错误并给出修复步骤", "info", 2300)
            return
        self._toggle_log(True)
        self.log_drawer.switch_tab("diagnosis")
        n = len(getattr(self.log_drawer, "_diagnosis", []) or [])
        if n:
            show_toast(self, f"自动诊断完成 · 生成 {n} 条可执行建议", "info", 2200)
        else:
            show_toast(self, "自动诊断完成 · 未发现需要处理的错误或警告", "success", 2100)

    # ---- logs --------------------------------------------------------------
    def _toggle_log(self, force: bool | None = None):
        if self.project is None and force is not False:
            return
        visible = (not self.log_drawer.isVisible()) if force is None else bool(force)
        if self.stack.currentIndex() != 1 and visible:
            return
        self.log_drawer.setVisible(visible)
        if visible:
            self._apply_log_drawer_height()
        self.settings.set("log_visible", visible, save=False)
        self.titlebar.log_btn.blockSignals(True)
        self.titlebar.log_btn.setChecked(visible)
        self.titlebar.log_btn.blockSignals(False)

    def _apply_log_drawer_height(self):
        try:
            total = max(360, self.log_splitter.height())
            h = int(self.settings.get("log_panel_height", 300) or 300)
            h = max(160, min(660, min(h, total - 210)))
            QTimer.singleShot(0, lambda: self.log_splitter.setSizes([max(210, total - h), h]))
        except Exception:
            pass

    def _on_issue_activated(self, issue: dict):
        if not issue:
            return
        path = str(issue.get("file", "") or "")
        line = int(issue.get("line", 0) or 0)
        col = int(issue.get("col", 0) or 0) or 1
        target = Path(path) if path else None
        if target is not None and target.exists():
            self._open_file(target, line=max(1, line), col=col, activate=True, flash=line > 0)
            if line <= 0:
                show_toast(self, "该问题没有精确行号，已打开相关文件并显示源码上下文", "info", 2200)
            return
        if self.project is not None and self.project.main_file.exists():
            self._open_file(self.project.main_file, line=max(1, line), col=col, activate=True, flash=line > 0)
            if line <= 0:
                show_toast(self, "未提供精确行号，已打开主文档", "info", 2000)
            return
        show_toast(self, f"找不到对应的源文件：{Path(path).name if path else '未知文件'}", "warning", 2400)

    # ---- view toggles ------------------------------------------------------
    def _toggle_sidebar(self, visible: bool | None = None):
        new = (not self.sidebar.isVisible()) if visible is None else bool(visible)
        self.sidebar.setVisible(new)
        self.settings.set("sidebar_visible", new, save=False)
        if new:
            sizes = self.splitter.sizes()
            total = sum(sizes)
            if total > 0:
                self.splitter.setSizes([280, max(300, (total - 280) // 2), max(320, total - 280 - max(300, (total - 280) // 2))])

    def _toggle_preview(self, visible: bool | None = None):
        new = (not self.preview.isVisible()) if visible is None else bool(visible)
        self.preview.setVisible(new)
        self.settings.set("preview_visible", new, save=False)

    # ---- quick open / project search / goto line / palette -----------------
    def _quick_open(self):
        if self.project is None:
            show_toast(self, "请先打开一个工程", "info", 1800); return
        dlg = QuickOpenDialog(self, self.project)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.selected:
            self._open_file(self.project.root / dlg.selected["rel"])
            self._focus_current_editor()

    def _project_search(self):
        if self.project is None:
            show_toast(self, "请先打开一个工程", "info", 1800); return
        dlg = ProjectSearchDialog(self, self.project)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.selected_match:
            m = dlg.selected_match
            self._open_file(m.get("file", ""), line=int(m.get("line", 1) or 1), col=int(m.get("col", 1) or 1),
                            activate=True, select_len=int(m.get("length", 0) or 0))
            self._focus_current_editor()

    def _cycle_tab(self, step: int):
        if self.tabs.count() <= 1:
            return
        idx = (self.tabs.currentIndex() + step) % self.tabs.count()
        self.tabs.setCurrentIndex(idx)

    def _goto_line_dialog(self):
        ed = self._current_editor()
        if ed is None:
            show_toast(self, "当前没有打开的文件", "info", 1800)
            return

        def validate(v: str) -> str | None:
            t = v.strip().replace("：", ":").replace(",", ":")
            m = re.match(r"^(\d+)(?:[:\s]+(\d+))?$", t)
            if not m:
                return "请输入行号，例如 42 或 42:8。"
            line = int(m.group(1)); col = int(m.group(2) or 1)
            if line < 1:
                return "行号必须大于 0。"
            if line > ed.blockCount():
                return f"行号超出范围（当前共 {ed.blockCount()} 行）。"
            if col < 1:
                return "列号必须大于 0。"
            return None

        cur = ed.textCursor()
        default = f"{cur.blockNumber() + 1}:{cur.positionInBlock() + 1}"
        value = InputDialog.ask(self, "跳转到行", "输入目标行号；也可以使用「行:列」精确定位到某一列。", "行 : 列", default, "例如：120 或 120:5", "跳转", "arrow-right", validate)
        if not value:
            return
        t = value.strip().replace("：", ":").replace(",", ":")
        m = re.match(r"^(\d+)(?:[:\s]+(\d+))?$", t)
        if not m:
            return
        ed.flash_line(int(m.group(1)), int(m.group(2) or 1), 0)
        self._focus_current_editor()

    def _insert_snippet(self, key: str):
        item = LATEX_SNIPPETS.get(key)
        if item is None:
            return
        ed = self._current_editor()
        if ed is None:
            show_toast(self, "请先打开一个文件", "info", 1600)
            return
        ed.insert_snippet(item[1])
        self._set_status(f"已插入片段 · {item[0]}", "ok")

    def _show_help_center(self, category: str = "", query: str = ""):
        dlg = HelpCenterDialog(self, initial_category=category, initial_query=query)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.selected_command:
            cmd = dlg.selected_command
            QTimer.singleShot(0, lambda c=cmd: self._run_help_command(c))

    def _run_help_command(self, cmd: str):
        mapping = {
            "new_project": lambda: self._new_project(""),
            "open_project": lambda: self._open_project_dialog(),
            "compile": lambda: self._compile(),
            "settings": self._open_settings,
            "project_search": self._project_search,
            "goto_line": self._goto_line_dialog,
            "shortcuts": self._show_shortcuts,
            "toggle_auto": lambda: self.preview.auto_switch.click(),
            "export_pdf": self._export_pdf,
            "clean_aux": lambda: self._clean_aux(),
            "auto_debug": self._auto_debug,
            "theme": self._cycle_theme,
            "toggle_log": lambda: self._toggle_log(True),
            "view_error_log": self._show_error_log,
            "about": self._show_about,
        }
        fn = mapping.get(cmd)
        if fn is not None:
            fn()

    def _show_build_error_dialog(self):
        issues = list(getattr(self.log_drawer, "_all_issues", []) or [])
        errors = [i for i in issues if i.get("severity") == "error"] or issues
        if not errors:
            return
        diagnosis = list(getattr(self.log_drawer, "_diagnosis", []) or [])
        dlg = BuildErrorDialog(self, errors, diagnosis)
        accepted = dlg.exec() == QDialog.DialogCode.Accepted
        if accepted and dlg.action == "locate" and dlg.selected_issue is not None:
            self._on_issue_activated(dlg.selected_issue)
        elif accepted and dlg.action == "log":
            self._toggle_log(True)
            self.log_drawer.switch_tab("diagnosis" if diagnosis else "problems")
        elif accepted and dlg.action == "feedback":
            QTimer.singleShot(0, self._show_feedback)
        if isinstance(self.last_build, dict) and not self.last_build.get("success"):
            QTimer.singleShot(0, lambda r=self.last_build: self._maybe_confirm_missing_template(r))

    def _show_error_log(self):
        ErrorLogDialog(self).exec()

    def _open_userdata_dir(self):
        try:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(user_data_dir())))
        except Exception as exc:
            show_toast(self, f"无法打开目录：{exc}", "error", 2200)

    def _command_commands(self) -> list[dict]:
        cmds = []
        try:
            counts = self.adaptive.action_counts()
        except Exception:
            counts = {}
        def add(title, cb, group, shortcut="", keywords="", key="", record=True):
            k = key or self._adaptive_key_for_title(title)
            cmds.append({"title": title, "command": {"callback": cb}, "group": group,
                         "shortcut": shortcut, "keywords": keywords,
                         "adaptive_count": int(counts.get(k, 0)), "record": record, "key": k})
        has_project = self.project is not None
        has_editor = self._current_editor() is not None
        if has_project:
            if self.worker is not None and self.worker.isRunning():
                add("停止编译", self._cancel_compile, "构建", "", "stop cancel", key="stop_compile")
            else:
                add("编译 PDF", self._compile, "构建", "Ctrl+Enter", "build compile latex", key="compile")
            add("导出 PDF…", self._export_pdf, "构建", "Ctrl+Shift+E", "export quality pdf", key="export_pdf")
            add("切换自动编译", lambda: self.preview.auto_switch.click(), "构建", "", "auto compile", key="auto_compile")
            add("清理辅助文件", lambda: self._clean_aux(), "构建", "", "clean aux", key="clean_aux")
            add("自动诊断与修复建议", self._auto_debug, "构建", "Ctrl+Shift+J", "auto debug diagnose", key="auto_debug")
            add("快速打开文件…", self._quick_open, "文件", "Ctrl+P", "quick open file", key="quick_open")
            add("全工程搜索…", self._project_search, "编辑", "Ctrl+Shift+F", "search project grep find", key="project_search")
            add("关闭当前标签页", lambda: self.close_tab(self.tabs.currentIndex()), "文件", "Ctrl+W", "close tab", key="close_tab")
            add("另存为…", lambda: self._save_current(save_as=True), "文件", "Ctrl+Shift+S", "save as", key="save_as")
            add("全部保存", lambda: self._save_all(False), "文件", "Ctrl+Alt+S", "save all", key="save_all")
            add("设为工程主文档", lambda: self._set_main_file(Path(self._current_path())) if self._current_path() else None, "工程", "", "main root", key="set_main")
            add("新建文件…", self._new_file_dialog, "工程", "", "new file", key="new_file")
            add("新建文件夹…", lambda: self._new_folder_in(str(self.project.root)), "工程", "", "new folder", key="new_folder")
            add("适合宽度", self.preview.view.fit_width, "视图", "", "fit width preview", key="preview_fit_width")
            add("适合整页", self.preview.view.fit_page, "视图", "", "fit page preview", key="preview_fit_page")
            add("放大预览", self.preview.view.zoom_in, "视图", "Ctrl+=", "zoom in", key="preview_zoom_in")
            add("缩小预览", self.preview.view.zoom_out, "视图", "Ctrl+-", "zoom out", key="preview_zoom_out")
            add("重置预览缩放", self.preview.view.reset_zoom, "视图", "Ctrl+0", "reset zoom", key="preview_reset_zoom")
            add("打开 PDF 阅读器", self._open_external_pdf, "视图", "", "external preview", key="open_external_pdf")
            add("关闭当前工程", lambda: self._close_project(), "文件", "", "close project welcome", key="close_project")
        if has_editor:
            add("跳转到行…", self._goto_line_dialog, "编辑", "Ctrl+G", "goto line jump", key="goto_line")
            add("复制当前行", lambda: self._with_editor(lambda e: e.duplicate_line()), "编辑", "Ctrl+D", "duplicate line", key="duplicate_line")
            add("删除当前行", lambda: self._with_editor(lambda e: e.delete_line()), "编辑", "Ctrl+Shift+K", "delete line", key="delete_line")
            add("上移当前行", lambda: self._with_editor(lambda e: e.move_lines(True)), "编辑", "Alt+Up", "move line up", key="move_line_up")
            add("下移当前行", lambda: self._with_editor(lambda e: e.move_lines(False)), "编辑", "Alt+Down", "move line down", key="move_line_down")
            add("选中当前行", lambda: self._with_editor(lambda e: e.select_line()), "编辑", "Ctrl+L", "select line", key="select_line")
            add("切换注释", lambda: self._with_editor(lambda e: e.toggle_comment()), "编辑", "Ctrl+/", "comment", key="toggle_comment")
            add("切换自动换行", lambda: self._toggle_word_wrap(), "视图", "Alt+Z", "wrap word wrap line", key="toggle_wrap")
            add("加粗", lambda: self._with_editor(lambda e: e.wrap_bold()), "编辑", "Ctrl+B", "bold", key="bold")
            add("斜体", lambda: self._with_editor(lambda e: e.wrap_italic()), "编辑", "Ctrl+I", "italic", key="italic")
            add("下划线", lambda: self._with_editor(lambda e: e.wrap_underline()), "编辑", "Ctrl+U", "underline", key="underline")
            add("规则化全文结构", lambda: self._format_structure("document"), "编辑", "Ctrl+Shift+L", "format normalize structure indent document", key="format:document", record=False)
            add("规则化所选结构", lambda: self._format_structure("selection"), "编辑", "", "format normalize structure indent selection", key="format:selection", record=False)
            for key, (title, _tpl) in LATEX_SNIPPETS.items():
                add(f"插入片段：{title}", lambda k=key: self._insert_snippet(k), "插入", "", f"snippet template {key}", key=f"snippet:{key}")
        add("新建工程…", lambda: self._new_project(""), "文件", "Ctrl+N", "new project", key="new_project")
        add("打开工程…", lambda: self._open_project_dialog(), "文件", "Ctrl+O", "open project", key="open_project")
        add("打开 .tex 文件…", self._open_file_dialog, "文件", "Ctrl+Shift+O", "open file", key="open_file")
        add("查找…", lambda: self._show_find(False), "编辑", "Ctrl+F", "find search", key="find")
        add("查找与替换…", lambda: self._show_find(True), "编辑", "Ctrl+H", "replace", key="find_replace")
        add("撤销", lambda: self._with_editor(lambda e: e.undo()), "编辑", "Ctrl+Z", "undo", key="undo")
        add("重做", lambda: self._with_editor(lambda e: e.redo()), "编辑", "Ctrl+Y", "redo", key="redo")
        add("命令面板", self._command_palette, "编辑", "Ctrl+Shift+P", "palette command", key="command_palette")
        add("切换侧栏", lambda: self._toggle_sidebar(), "视图", "Ctrl+1", "sidebar explorer", key="toggle_sidebar")
        add("切换预览", lambda: self._toggle_preview(), "视图", "Ctrl+2", "preview", key="toggle_preview")
        add("切换编译日志", lambda: self._toggle_log(), "视图", "Ctrl+J", "log output console", key="toggle_log")
        for key in theme.THEME_ORDER:
            meta = theme.theme_meta(key)
            add(f"切换主题：{meta.get('name', key)}", lambda k=key: self._set_theme(k), "主题", "", f"theme palette {meta.get('en', '')}", key=f"theme:{key}")
        add("循环切换主题", self._cycle_theme, "主题", "", "cycle next theme palette", key="theme_cycle")
        add("偏好设置与主题…", self._open_settings, "应用", "Ctrl+,", "settings preferences theme", key="settings")
        add("功能说明与帮助中心…", lambda: self._show_help_center(), "帮助", "F1", "help docs manual guide search", key="help")
        add("快捷键速查", self._show_shortcuts, "帮助", "", "shortcuts keys", key="shortcuts")
        add("查看异常与报错日志…", self._show_error_log, "帮助", "", "error log diagnostic exception", key="error_log")
        add("问题反馈…", self._show_feedback, "帮助", "", "feedback bug report email", key="feedback")
        add("检查更新…", lambda: self._check_updates(manual=True), "帮助", "", "update release github version", key="check_update")
        add("备份偏好设置…", self._backup_preferences_dialog, "帮助", "", "backup preferences export", key="backup_prefs")
        add("从备份恢复偏好…", self._restore_preferences_dialog, "帮助", "", "restore preferences import", key="restore_prefs")
        add("打开用户数据目录", self._open_userdata_dir, "帮助", "", "userdata settings folder", key="userdata")
        add("关于 ChthollyTeX", self._show_about, "帮助", "", "about copyright version", key="about")
        return cmds

    def _command_palette(self):
        dlg = CommandPalette(self, self._command_commands())
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.selected:
            self._run_palette_selection(dlg.selected)

    def _run_palette_selection(self, selected) -> bool:
        """Execute the callback carried by a command-palette entry."""
        if not isinstance(selected, dict):
            return False
        cmd = selected.get("command")
        if isinstance(cmd, dict) and not callable(cmd.get("callback")):
            inner = cmd.get("command")
            if isinstance(inner, dict) and callable(inner.get("callback")):
                merged = dict(cmd)
                merged.update(inner)
                if cmd.get("record") is False:
                    merged["record"] = False
                if cmd.get("key") and not inner.get("key"):
                    merged["key"] = cmd.get("key")
                cmd = merged
        cb = cmd.get("callback") if isinstance(cmd, dict) else None
        if not callable(cb):
            return False
        if bool(cmd.get("record", True)) and cmd.get("key"):
            try:
                self._track_action(str(cmd.get("key")))
            except Exception:
                pass
        QTimer.singleShot(0, cb)
        return True

    def _open_settings(self):
        old_theme = theme.CURRENT_THEME
        old_lang = i18n.get_language()
        before = copy.deepcopy(self.settings.data)
        dlg = SettingsDialog(self, self.settings)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.adaptive = AdaptiveProfile(self.settings)
            new_theme = str(self.settings.get("theme", theme.DEFAULT_THEME))
            new_lang = i18n.normalize(str(self.settings.get("language", old_lang)))
            lang_changed = new_lang != old_lang
            if lang_changed:
                i18n.set_language(new_lang)
            if new_theme != old_theme or lang_changed:
                self._recreate_for_theme(new_theme, old_theme, force=lang_changed, old_lang=old_lang)
                return
            self._update_editor_preferences()
            show_toast(self, "设置已保存", "success", 1700)
        else:
            self.settings.data = before
            i18n.set_language(old_lang)

    def _show_about(self):
        dlg = AboutDialog(self)
        dlg.exec()
        if getattr(dlg, "check_update_requested", False):
            QTimer.singleShot(0, lambda: self._check_updates(manual=True))

    def _show_shortcuts(self):
        ShortcutsDialog(self).exec()

    # ---- adaptive preference learning, formatting & context tools ----------
    def _adaptive_key_for_title(self, title: str) -> str:
        clean = (title or "").strip()
        snippet_map = {t: f"snippet:{k}" for k, (t, _tpl) in LATEX_SNIPPETS.items()}
        if clean in snippet_map:
            return snippet_map[clean]
        mapping = {
            "新建工程…": "new_project", "打开工程文件夹…": "open_project",
            "打开 .tex 文件…": "open_file", "快速打开文件…": "quick_open",
            "保存": "save", "另存为…": "save_as", "全部保存": "save_all",
            "关闭当前标签页": "close_tab", "关闭当前工程": "close_project", "退出": "quit",
            "撤销": "undo", "重做": "redo", "查找…": "find", "查找与替换…": "find_replace",
            "全工程搜索…": "project_search", "跳转到行…": "goto_line",
            "复制当前行": "duplicate_line", "删除当前行": "delete_line",
            "上移当前行": "move_line_up", "下移当前行": "move_line_down",
            "选中当前行": "select_line", "切换行注释": "toggle_comment",
            "命令面板…": "command_palette", "加粗": "bold", "斜体": "italic",
            "下划线": "underline", "编译 PDF": "compile", "停止编译": "stop_compile",
            "导出 PDF…": "export_pdf", "自动编译": "auto_compile",
            "清理辅助文件": "clean_aux", "自动诊断与修复建议": "auto_debug",
            "显示工程侧栏": "toggle_sidebar", "显示 PDF 预览": "toggle_preview",
            "显示编译与诊断日志": "toggle_log", "预览适合宽度": "preview_fit_width",
            "预览适合整页": "preview_fit_page", "放大预览": "preview_zoom_in",
            "缩小预览": "preview_zoom_out", "重置预览缩放": "preview_reset_zoom",
            "用系统 PDF 阅读器打开": "open_external_pdf", "新建文件…": "new_file",
            "新建文件夹…": "new_folder", "将当前文件设为主文档": "set_main",
            "在资源管理器中显示当前文件": "reveal_file", "打开工程目录": "open_project_dir",
            "循环切换主题": "theme_cycle", "主题与偏好设置…": "settings",
            "功能说明与帮助中心…": "help", "快捷键速查…": "shortcuts",
            "查看异常与报错日志…": "error_log", "打开用户数据目录": "userdata",
            "关于 ChthollyTeX": "about", "规则化全文结构": "format:document",
            "规则化所选结构": "format:selection", "检查更新…": "check_update",
            "问题反馈…": "feedback", "备份偏好设置…": "backup_prefs",
            "从备份恢复偏好…": "restore_prefs",
        }
        return mapping.get(clean, f"menu:{clean}")

    def _track_action(self, key: str):
        if key and self.adaptive.is_enabled():
            try:
                self.adaptive.record_action(key)
            except Exception:
                pass

    def _learned_token_counts(self) -> dict:
        try:
            return self.adaptive.token_counts() if self.adaptive.is_enabled() else {}
        except Exception:
            return {}

    def _on_token_used(self, token: str):
        if token and self.adaptive.is_enabled():
            try:
                self.adaptive.record_token(token)
            except Exception:
                pass

    def _format_structure(self, mode: str = "document"):
        ed = self._current_editor()
        if ed is None:
            show_toast(self, "请先打开一个 .tex 文件", "info", 1800)
            return
        ed.format_structure(mode)

    def _on_format_applied(self, result: str):
        if result in ("document", "selection"):
            self._track_action(f"format:{result}")
            show_toast(self, "全文结构已按 LaTeX 规范规则化" if result == "document" else "所选代码结构已规则化", "success", 1900)
        elif result == "unchanged":
            show_toast(self, "当前结构已符合规范，无需调整", "info", 1700)
        elif result == "no_selection":
            show_toast(self, "请先选中需要规则化的代码，或使用「规则化全文结构」", "info", 2200)

    def _instrument_menu_action(self, act: QAction):
        if act is None or act.isSeparator() or act.menu() is not None:
            return
        if act.property("adaptive_instrumented"):
            return
        key = act.property("adaptive_key")
        if not key:
            raw = act.text() or ""
            title = raw.split("\t")[0].strip()
            if not title:
                return
            key = self._adaptive_key_for_title(title)
            act.setProperty("adaptive_key", key)
            act.setProperty("adaptive_text", raw)
        act.setProperty("adaptive_instrumented", True)
        if self.adaptive.is_enabled() and not str(key).startswith("format:"):
            def _record(_checked=False, k=str(key)):
                self._track_action(k)
            try:
                act.triggered.connect(_record)
            except Exception:
                pass

    def _prioritize_menu(self, menu: QMenu):
        try:
            counts = self.adaptive.action_counts()
        except Exception:
            counts = {}
        if not counts or menu is None:
            return
        actions = list(menu.actions())
        if not actions:
            return
        rows = []
        for idx, act in enumerate(actions):
            key = act.property("adaptive_key") or ""
            cnt = int(counts.get(key, 0)) if key else 0
            rows.append((act, cnt, idx))
        if not any(cnt > 0 for _a, cnt, _i in rows):
            return
        learned = sorted([r for r in rows if r[1] > 0], key=lambda r: (-r[1], r[2]))
        rest = [r for r in rows if r[1] <= 0]
        for act, _cnt, _idx in rows:
            menu.removeAction(act)
        for act, _cnt, _idx in learned:
            base = act.property("adaptive_text") or act.text()
            base = i18n.tr(str(base))
            act.setText("★ " + str(base))
            if act.icon().isNull():
                act.setIcon(icon("sparkles", theme.GOLD, 14))
            try:
                act.setFont(theme.ui_font(10, 700))
            except Exception:
                pass
            menu.addAction(act)
        if rest:
            sep = menu.addSeparator()
            prev_sep = True
            last_added = sep
            for act, _cnt, _idx in rest:
                if act.isSeparator():
                    if prev_sep:
                        continue
                    menu.addAction(act)
                    last_added = act
                    prev_sep = True
                else:
                    menu.addAction(act)
                    last_added = act
                    prev_sep = False
            if last_added.isSeparator():
                menu.removeAction(last_added)

    def _editor_context_menu(self, editor: LatexEditor, pos: QPoint):
        self._build_editor_context_menu(editor).exec(pos)

    def _build_editor_context_menu(self, editor: LatexEditor) -> QMenu:
        menu = QMenu(self)
        busy = self.worker is not None and self.worker.isRunning()
        has_sel = editor.textCursor().hasSelection()
        has_project = self.project is not None

        def act(title: str, slot, shortcut: str = "", enabled: bool = True,
                icon_name: str | None = None, key: str | None = None,
                record: bool = True, checkable: bool = False, checked: bool = False):
            text = f"{title}\t{shortcut}" if shortcut else title
            a = menu.addAction(text)
            if icon_name:
                a.setIcon(icon(icon_name, theme.TEXT2, 14))
            if checkable:
                a.setCheckable(True); a.setChecked(checked)
            a.setEnabled(enabled)
            if key:
                a.setProperty("adaptive_key", key)
                a.setProperty("adaptive_text", title)
            def _run(_checked=False, k=key, f=slot, do_record=record):
                if do_record and k:
                    self._track_action(k)
                f()
            a.triggered.connect(_run)
            return a

        act("撤销", editor.undo, "Ctrl+Z", editor.document().isUndoAvailable(), "undo")
        act("重做", editor.redo, "Ctrl+Y", editor.document().isRedoAvailable(), "redo")
        menu.addSeparator()
        act("剪切", editor.cut, "Ctrl+X", has_sel)
        act("复制", editor.copy, "Ctrl+C", has_sel)
        act("粘贴", editor.paste, "Ctrl+V", True)
        act("删除", lambda: editor.textCursor().removeSelectedText() if has_sel else None, "Del", has_sel)
        act("全选", editor.selectAll, "Ctrl+A")
        menu.addSeparator()
        act("查找…", lambda: self._show_find(False), "Ctrl+F", True, "search")
        act("查找与替换…", lambda: self._show_find(True), "Ctrl+H", True, "replace")
        act("跳转到行…", self._goto_line_dialog, "Ctrl+G", True)
        menu.addSeparator()
        act("一键规则化全文结构", lambda: self._format_structure("document"), "Ctrl+Shift+L", True, "braces", "format:document", record=False)
        act("一键规则化所选结构", lambda: self._format_structure("selection"), "", has_sel, "braces", "format:selection", record=False)
        menu.addSeparator()
        act("加粗", editor.wrap_bold, "Ctrl+B", True, "bold", "bold")
        act("斜体", editor.wrap_italic, "Ctrl+I", True, "italic", "italic")
        act("下划线", editor.wrap_underline, "Ctrl+U", True, "underline", "underline")
        act("切换行注释", editor.toggle_comment, "Ctrl+/", True, "quote", "toggle_comment")
        act("自动换行显示", lambda: self._toggle_word_wrap(), "Alt+Z", True, "wrap", "toggle_wrap",
            checkable=True, checked=bool(editor.wrap_enabled))
        menu.addSeparator()
        act("复制当前行", editor.duplicate_line, "Ctrl+D", True, None, "duplicate_line")
        act("删除当前行", editor.delete_line, "Ctrl+Shift+K", True, "trash", "delete_line")
        act("上移当前行", lambda: editor.move_lines(True), "Alt+↑", True, None, "move_line_up")
        act("下移当前行", lambda: editor.move_lines(False), "Alt+↓", True, None, "move_line_down")
        act("选中当前行", editor.select_line, "Ctrl+L", True, None, "select_line")
        menu.addSeparator()
        sm = menu.addMenu("插入 LaTeX 片段")
        sm.setIcon(icon("plus", theme.TEXT2, 14))
        menu._keep_submenus = [sm]
        for key, (title, _tpl) in LATEX_SNIPPETS.items():
            a = sm.addAction(title)
            a.setProperty("adaptive_key", f"snippet:{key}")
            a.setProperty("adaptive_text", title)
            a.triggered.connect(lambda _checked=False, k=key: (self._track_action(f"snippet:{k}"), self._insert_snippet(k)))
        menu.addSeparator()
        act("保存当前文件", self._save_current, "Ctrl+S", True, "save", "save")
        act("编译当前工程", self._compile, "Ctrl+Enter", has_project and not busy, "play", "compile")
        return menu

    # ---- updates, feedback & preference backups ----------------------------
    def _check_updates(self, manual: bool = False):
        if not manual and not bool(self.settings.get("auto_update_check", True)):
            return
        if self._update_check_worker is not None and self._update_check_worker.isRunning():
            if manual:
                self._update_manual_pending = True
                show_toast(self, "正在检查更新，结果出来后会自动告知您…", "info", 2200)
            return
        self._update_manual = bool(manual)
        self._update_manual_pending = bool(manual)
        if manual:
            show_toast(self, "正在连接 GitHub 检查更新…", "info", 1600)
        try:
            worker = updater.UpdateCheckWorker(APP_VERSION, parent=self)
        except Exception as exc:
            self._on_update_failed(str(exc), manual)
            return
        self._update_check_worker = worker
        worker.checked.connect(lambda info, m=manual: self._on_update_checked(info, m))
        worker.failed.connect(lambda msg, m=manual: self._on_update_failed(msg, m))
        worker.finished.connect(self._on_update_worker_finished)
        worker.start()

    def _on_update_worker_finished(self):
        worker = self._update_check_worker
        self._update_check_worker = None
        if worker is not None:
            try:
                worker.deleteLater()
            except Exception:
                pass

    def _on_update_checked(self, info: dict | None, manual: bool):
        manual = bool(manual or getattr(self, "_update_manual_pending", False))
        self._update_manual_pending = False
        if isinstance(info, dict) and info.get("available"):
            self._update_info = info
            self._update_detail = ""
            self.titlebar.set_update_available(info)
            if manual:
                self._open_update_dialog()
            else:
                if i18n.is_en():
                    show_toast(self, f"New version v{info.get('version')} available · see the title bar badge", "info", 3200)
                else:
                    show_toast(self, i18n.tr("发现新版本 v{v} · 点击标题栏「有可用更新」查看").replace("{v}", str(info.get('version'))), "info", 3200)
        else:
            self._update_info = None
            self._update_detail = ""
            self.titlebar.set_update_status("latest")
            if manual:
                MessageDialog.notify(self, "检查更新", i18n.tr("当前已是最新版本 v{v}。\n\nGitHub Release 中没有更高的版本。").replace("{v}", APP_VERSION), "success", "好的")

    def _on_update_failed(self, message: str, manual: bool):
        manual = bool(manual or getattr(self, "_update_manual_pending", False))
        self._update_manual_pending = False
        message = i18n.tr(str(message or ""))
        self._update_detail = str(message or "")
        # Keep an already discovered update clickable; otherwise surface the offline badge.
        if self._update_info and self._update_info.get("available"):
            self.titlebar.set_update_available(self._update_info)
        else:
            self.titlebar.set_update_status("offline", self._update_detail)
        if manual:
            MessageDialog.notify(self, "检查更新", i18n.tr("{message}\n\n当前版本不受影响，可继续正常使用。").replace("{message}", str(message)), "warning", "好的")

    def _on_update_pill_clicked(self):
        """Available update opens the release dialog; latest / offline re-runs the check."""
        if self._update_info and self.titlebar.update_state == "available":
            self._open_update_dialog()
        else:
            self._check_updates(manual=True)

    def _open_update_dialog(self):
        if not self._update_info:
            self._check_updates(manual=True)
            return
        dlg = UpdateDialog(self, self._update_info)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.action == "update":
            QTimer.singleShot(0, self._start_update_download)

    def _start_update_download(self):
        info = self._update_info or {}
        asset = info.get("asset") if isinstance(info.get("asset"), dict) else None
        if not asset or not str(asset.get("url", "")).startswith("https://"):
            MessageDialog.notify(self, "无法更新", "该 Release 未附带可下载的安装包（.exe）。", "warning", "好的", None)
            return
        import tempfile
        dest = Path(tempfile.gettempdir()) / "ChthollyTeX-update"
        dlg = UpdateDownloadDialog(self, info, dest)
        accepted = dlg.exec() == QDialog.DialogCode.Accepted
        if not accepted or not dlg.path:
            if dlg.error and dlg.error != "已取消更新下载":
                MessageDialog.notify(self, "更新下载失败", i18n.tr("{error}\n\n当前版本与偏好设置未受影响。").replace("{error}", str(dlg.error)), "error", "好的", None)
            return
        self._install_update(Path(dlg.path), info)

    def _install_update(self, installer: Path, info: dict):
        try:
            if not installer.exists() or installer.stat().st_size < 500_000:
                raise OSError(i18n.tr("安装包文件不完整"))
        except Exception as exc:
            MessageDialog.notify(self, "无法更新", i18n.tr("更新安装包无效：{error}").replace("{error}", str(exc)), "error", "好的", None)
            return
        ver = str(info.get("version") or "")
        if not MessageDialog.ask(self, "安装更新",
                                 i18n.tr("v{ver} 安装包已下载完成。\n\n现在将关闭当前程序并启动安装程序；升级会保留您的偏好设置与学习记录（更新前还会自动备份一份）。\n\n是否立即安装？").replace("{ver}", ver),
                                 "info", "立即安装", "稍后"):
            return
        backup_note = ""
        try:
            bp = self.settings.backup_preferences(tag=f"pre-update-{ver or 'new'}")
            backup_note = str(bp)
        except Exception:
            pass
        try:
            self._save_state_to_settings(save=True)
        except Exception:
            pass
        root = exe_dir()
        installed = (root / "uninstall.exe").exists()
        cmdline = f'"{installer}" /S' if installed else f'"{installer}" /S /D={root}'
        started = False
        try:
            import subprocess
            flags = int(getattr(subprocess, "DETACHED_PROCESS", 0)) | int(getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
            subprocess.Popen(cmdline, cwd=str(root), close_fds=True, creationflags=flags)
            started = True
        except Exception as exc:
            MessageDialog.notify(self, "无法启动安装程序", i18n.tr("启动更新安装程序失败：\n{error}\n\n当前版本与偏好设置未受影响。").replace("{error}", str(exc)), "error", "好的", None)
        if not started:
            return
        # Persist the release notes so the restarted, updated app can show a
        # "What's new" dialog once after a successful installation.
        try:
            pending = {
                "version": str(info.get("version") or info.get("tag") or "").lstrip("v"),
                "tag": str(info.get("tag") or ""),
                "name": str(info.get("name") or ""),
                "notes": str(info.get("notes") or ""),
                "html_url": str(info.get("html_url") or updater.RELEASES_URL),
                "published_at": str(info.get("published_at") or ""),
                "installed_from": APP_VERSION,
                "show_after_restart": True,
            }
            self.settings.set("pending_update_notes", pending, save=True)
        except Exception:
            pass
        self._updating_installer = True
        QTimer.singleShot(260, lambda: QApplication.instance().quit() if QApplication.instance() else None)

    def _maybe_show_update_notes(self):
        pending = self.settings.get("pending_update_notes")
        if not isinstance(pending, dict) or not pending.get("show_after_restart", True):
            return
        # Show exactly once, right after the restarted app reaches the new version.
        self.settings.set("pending_update_notes", None, save=True)

        def _ver_tuple(v: str) -> tuple:
            nums = re.findall(r"\d+", str(v or ""))
            return tuple(int(x) for x in nums[:4])
        ver = str(pending.get("version") or pending.get("tag") or "").lstrip("v")
        try:
            if ver and _ver_tuple(APP_VERSION) < _ver_tuple(ver):
                # The installer did not actually upgrade this copy; don't show stale notes.
                return
        except Exception:
            pass
        try:
            dlg = UpdateNotesDialog(self, pending)
            dlg.exec()
        except Exception:
            pass

    def _backup_preferences_dialog(self):
        default = str(Path.home() / f"ChthollyTeX-preferences-{time.strftime('%Y%m%d')}.zip")
        path, _ = QFileDialog.getSaveFileName(self, i18n.tr("备份偏好设置"), default, "ChthollyTeX Preferences (*.zip)")
        if not path:
            return
        self._track_action("backup_prefs")
        try:
            target = self.settings.backup_preferences(dest=path, tag="manual")
            MessageDialog.notify(self, "偏好已备份", i18n.tr("偏好设置与学习记录（若启用）已保存为：\n{path}").replace("{path}", str(target)), "success", "好的", None)
        except Exception as exc:
            MessageDialog.notify(self, "备份失败", i18n.tr("无法写入偏好备份：\n{error}").replace("{error}", str(exc)), "error", "好的", None)

    def _restore_preferences_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, i18n.tr("从备份恢复偏好"), str(Path.home()), "ChthollyTeX Preferences (*.zip)")
        if not path:
            return
        if not MessageDialog.ask(self, "恢复偏好备份", "恢复备份将覆盖当前设置与可选学习记录，界面会立即重新载入。\n\n确定要恢复吗？", "warning", "恢复备份", "取消"):
            return
        self._track_action("restore_prefs")
        old_theme = theme.CURRENT_THEME
        old_lang = i18n.get_language()
        try:
            self.settings.restore_preferences(path)
        except Exception as exc:
            MessageDialog.notify(self, "恢复失败", i18n.tr("该备份文件无法恢复：\n{error}").replace("{error}", str(exc)), "error", "好的", None)
            return
        self.adaptive = AdaptiveProfile(self.settings)
        new_theme = str(self.settings.get("theme", theme.DEFAULT_THEME))
        new_lang = i18n.normalize(str(self.settings.get("language", old_lang)))
        lang_changed = new_lang != old_lang
        if lang_changed:
            i18n.set_language(new_lang)
        if new_theme != old_theme or lang_changed:
            self._recreate_for_theme(new_theme, old_theme, force=lang_changed, old_lang=old_lang)
        else:
            self._update_editor_preferences()
            show_toast(self, "偏好设置已从备份恢复", "success", 1900)

    def _maybe_prompt_pending_feedback(self):
        if self._pending_feedback_prompted:
            return
        self._pending_feedback_prompted = True
        if not bool(self.settings.get("auto_bug_capture", True)):
            feedback.clear_pending()
            return
        report = feedback.load_pending()
        if not report:
            return
        if not bool(report.get("software_bug")):
            # Non-software problems (document errors, missing templates/packages, external
            # environment issues) must never trigger an automatic e-mail feedback prompt.
            feedback.clear_pending()
            return
        try:
            dlg = FeedbackDialog(self, report=report, pending=True)
            dlg.exec()
        finally:
            feedback.clear_pending()

    def _show_feedback(self):
        report = None
        try:
            if self.last_build or getattr(self.log_drawer, "_all_issues", None):
                result = self.last_build if isinstance(self.last_build, dict) else {}
                if not result:
                    result = {"issues": list(getattr(self.log_drawer, "_all_issues", []) or []),
                              "log": self.log_drawer.raw_log.toPlainText()}
                proj = self.project.root.name if self.project else ""
                cur = Path(self._current_path()).name if self._current_path() else ""
                report = feedback.build_build_report(result, self.settings, proj, cur)
        except Exception:
            report = None
        if report is None:
            report = feedback.build_report("manual", i18n.tr("用户手动反馈：请在下方补充问题描述"), i18n.tr("（请描述复现步骤、期望结果与实际结果）"), settings=self.settings)
        dlg = FeedbackDialog(self, report=report, pending=False)
        dlg.exec()

    def _capture_build_feedback(self, result: dict):
        if os.environ.get("CHTHOLLY_SELF_TEST") or not bool(self.settings.get("auto_bug_capture", True)):
            return
        try:
            # ONLY genuine software bugs may create an automatic feedback draft.
            if not feedback.should_auto_capture(result):
                return
            proj = self.project.root.name if self.project else ""
            cur = Path(self._current_path()).name if self._current_path() else ""
            report = feedback.build_build_report(result, self.settings, proj, cur)
            if not report.get("software_bug"):
                return
            sig = report.get("summary", "") + "|" + str((result.get("issues") or [{}])[0].get("line", "") if isinstance(result.get("issues"), list) and result.get("issues") else "")
            if sig and sig == self._build_feedback_sig:
                return
            self._build_feedback_sig = sig
            feedback.save_report(report, pending=True)
        except Exception:
            pass

    def _show_main_menu(self):
        pos = self.titlebar.menu_btn.mapToGlobal(QPoint(0, self.titlebar.menu_btn.height() + 6))
        self._build_main_menu().exec(pos)

    def _build_main_menu(self) -> QMenu:
        m = QMenu(self)
        m.setObjectName("MainMenu")
        kept_submenus: list[QMenu] = []

        def add(menu: QMenu, title: str, slot, shortcut: str = ""):
            text = f"{title}\t{shortcut}" if shortcut else title
            return menu.addAction(text, slot)

        def sub(title: str, icon_name: str) -> QMenu:
            sm = m.addMenu(title)
            sm.setIcon(icon(icon_name, theme.TEXT2, 14))
            kept_submenus.append(sm)
            return sm

        has_project = self.project is not None
        has_editor = self._current_editor() is not None
        busy = self.worker is not None and self.worker.isRunning()

        # ---- 文件
        fm = sub("文件", "file-text")
        add(fm, "新建工程…", lambda: self._new_project(""), "Ctrl+N")
        add(fm, "打开工程文件夹…", self._open_project_dialog, "Ctrl+O")
        add(fm, "打开 .tex 文件…", self._open_file_dialog, "Ctrl+Shift+O")
        a = add(fm, "快速打开文件…", self._quick_open, "Ctrl+P"); a.setEnabled(has_project)
        fm.addSeparator()
        a = add(fm, "保存", self._save_current, "Ctrl+S"); a.setEnabled(has_editor)
        a = add(fm, "另存为…", lambda: self._save_current(save_as=True), "Ctrl+Shift+S"); a.setEnabled(has_editor)
        add(fm, "全部保存", lambda: self._save_all(False), "Ctrl+Alt+S")
        a = add(fm, "关闭当前标签页", lambda: self.close_tab(self.tabs.currentIndex()), "Ctrl+W"); a.setEnabled(has_editor)
        a = add(fm, "关闭当前工程", lambda: self._close_project()); a.setEnabled(has_project)
        fm.addSeparator()
        add(fm, "退出", self.close, "Alt+F4")

        # ---- 编辑
        em = sub("编辑", "edit")
        a = add(em, "撤销", lambda: self._with_editor(lambda e: e.undo()), "Ctrl+Z"); a.setEnabled(has_editor)
        a = add(em, "重做", lambda: self._with_editor(lambda e: e.redo()), "Ctrl+Y"); a.setEnabled(has_editor)
        em.addSeparator()
        a = add(em, "查找…", lambda: self._show_find(False), "Ctrl+F"); a.setEnabled(has_editor)
        a = add(em, "查找与替换…", lambda: self._show_find(True), "Ctrl+H"); a.setEnabled(has_editor)
        a = add(em, "全工程搜索…", self._project_search, "Ctrl+Shift+F"); a.setEnabled(has_project)
        a = add(em, "跳转到行…", self._goto_line_dialog, "Ctrl+G"); a.setEnabled(has_editor)
        em.addSeparator()
        a = add(em, "复制当前行", lambda: self._with_editor(lambda e: e.duplicate_line()), "Ctrl+D"); a.setEnabled(has_editor)
        a = add(em, "删除当前行", lambda: self._with_editor(lambda e: e.delete_line()), "Ctrl+Shift+K"); a.setEnabled(has_editor)
        a = add(em, "上移当前行", lambda: self._with_editor(lambda e: e.move_lines(True)), "Alt+Up"); a.setEnabled(has_editor)
        a = add(em, "下移当前行", lambda: self._with_editor(lambda e: e.move_lines(False)), "Alt+Down"); a.setEnabled(has_editor)
        a = add(em, "选中当前行", lambda: self._with_editor(lambda e: e.select_line()), "Ctrl+L"); a.setEnabled(has_editor)
        a = add(em, "切换行注释", lambda: self._with_editor(lambda e: e.toggle_comment()), "Ctrl+/"); a.setEnabled(has_editor)
        em.addSeparator()
        a = add(em, "规则化全文结构", lambda: self._format_structure("document"), "Ctrl+Shift+L"); a.setEnabled(has_editor)
        a = add(em, "规则化所选结构", lambda: self._format_structure("selection")); a.setEnabled(has_editor)
        em.addSeparator()
        add(em, "命令面板…", self._command_palette, "Ctrl+Shift+P")

        # ---- 插入
        im = sub("插入", "braces")
        for key, (title, _tpl) in LATEX_SNIPPETS.items():
            a = add(im, title, lambda k=key: self._insert_snippet(k)); a.setEnabled(has_editor)
        im.addSeparator()
        a = add(im, "加粗", lambda: self._with_editor(lambda e: e.wrap_bold()), "Ctrl+B"); a.setEnabled(has_editor)
        a = add(im, "斜体", lambda: self._with_editor(lambda e: e.wrap_italic()), "Ctrl+I"); a.setEnabled(has_editor)
        a = add(im, "下划线", lambda: self._with_editor(lambda e: e.wrap_underline()), "Ctrl+U"); a.setEnabled(has_editor)

        # ---- 构建
        bm = sub("构建", "play")
        if busy:
            a = add(bm, "停止编译", self._cancel_compile)
        else:
            a = add(bm, "编译 PDF", self._compile, "Ctrl+Enter")
        a.setEnabled(has_project)
        a = add(bm, "导出 PDF…", self._export_pdf, "Ctrl+Shift+E"); a.setEnabled(has_project)
        a = add(bm, "自动编译", lambda: self.preview.auto_switch.click()); a.setCheckable(True); a.setChecked(self.preview.auto_switch.isChecked()); a.setEnabled(has_project)
        bm.addSeparator()
        a = add(bm, "清理辅助文件", lambda: self._clean_aux()); a.setEnabled(has_project)
        a = add(bm, "自动诊断与修复建议", self._auto_debug, "Ctrl+Shift+J"); a.setEnabled(has_project)

        # ---- 视图
        vm = sub("视图", "layout")
        a = add(vm, "显示工程侧栏", lambda: self._toggle_sidebar()); a.setCheckable(True); a.setChecked(self.sidebar.isVisible())
        a = add(vm, "显示 PDF 预览", lambda: self._toggle_preview()); a.setCheckable(True); a.setChecked(self.preview.isVisible())
        a = add(vm, "显示编译与诊断日志", lambda: self._toggle_log(), "Ctrl+J"); a.setCheckable(True); a.setChecked(self.log_drawer.isVisible()); a.setEnabled(has_project)
        vm.addSeparator()
        a = add(vm, "自动换行显示", lambda: self._toggle_word_wrap(), "Alt+Z"); a.setCheckable(True); a.setChecked(bool(self.settings.get("editor_wrap", True)))
        add(vm, "预览适合宽度", self.preview.view.fit_width)
        add(vm, "预览适合整页", self.preview.view.fit_page)
        add(vm, "放大预览", self.preview.view.zoom_in, "Ctrl+=")
        add(vm, "缩小预览", self.preview.view.zoom_out, "Ctrl+-")
        add(vm, "重置预览缩放", self.preview.view.reset_zoom, "Ctrl+0")
        a = add(vm, "用系统 PDF 阅读器打开", self._open_external_pdf); a.setEnabled(has_project)

        # ---- 工程
        pm = sub("工程", "folder")
        a = add(pm, "新建文件…", self._new_file_dialog); a.setEnabled(has_project)
        a = add(pm, "新建文件夹…", lambda: self._new_folder_in(str(self.project.root)) if self.project else None); a.setEnabled(has_project)
        a = add(pm, "将当前文件设为主文档", lambda: self._set_main_file(Path(self._current_path())) if self._current_path() else None); a.setEnabled(has_editor and has_project)
        a = add(pm, "期刊 / 出版社模板…", lambda: self._define_journal_template()); a.setEnabled(has_project)
        a = add(pm, "在资源管理器中显示当前文件", lambda: self._reveal_in_explorer(Path(self._current_path())) if self._current_path() else None); a.setEnabled(has_editor)
        a = add(pm, "打开工程目录", lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.project.root))) if self.project else None); a.setEnabled(has_project)
        pm.addSeparator()
        a = add(pm, "关闭当前工程", lambda: self._close_project()); a.setEnabled(has_project)

        # ---- 主题
        tm = sub("主题", "palette")
        for key in theme.THEME_ORDER:
            meta = theme.theme_meta(key)
            label = f"{meta.get('name', key)}  ·  {meta.get('en', '')}"
            act = tm.addAction(label, lambda k=key: self._set_theme(k))
            act.setProperty("adaptive_key", f"theme:{key}")
            act.setProperty("adaptive_text", label)
            act.setProperty("adaptive_instrumented", True)
            if self.adaptive.is_enabled():
                act.triggered.connect(lambda _checked=False, k=key: self._track_action(f"theme:{k}"))
            act.setCheckable(True)
            act.setChecked(key == theme.CURRENT_THEME)
        tm.addSeparator()
        add(tm, "循环切换主题", self._cycle_theme)
        add(tm, "主题与偏好设置…", self._open_settings, "Ctrl+,")

        # ---- 帮助
        hm = sub("帮助", "book")
        add(hm, "功能说明与帮助中心…", lambda: self._show_help_center(), "F1")
        add(hm, "快捷键速查…", self._show_shortcuts)
        hm.addSeparator()
        add(hm, "自动诊断与修复建议", self._auto_debug, "Ctrl+Shift+J")
        add(hm, "查看异常与报错日志…", self._show_error_log)
        add(hm, "问题反馈…", self._show_feedback)
        hm.addSeparator()
        add(hm, "检查更新…", lambda: self._check_updates(manual=True))
        add(hm, "备份偏好设置…", self._backup_preferences_dialog)
        add(hm, "从备份恢复偏好…", self._restore_preferences_dialog)
        add(hm, "打开用户数据目录", self._open_userdata_dir)
        hm.addSeparator()
        add(hm, "关于 ChthollyTeX", self._show_about)

        for sm in m.findChildren(QMenu):
            for act in sm.actions():
                self._instrument_menu_action(act)
        for sm in m.findChildren(QMenu):
            self._prioritize_menu(sm)
        m._keep_submenus = kept_submenus
        return m

    # ---- close event -------------------------------------------------------
    def closeEvent(self, event):
        if self._rebuilding or getattr(self, "_updating_installer", False):
            try:
                if self._update_check_worker is not None and self._update_check_worker.isRunning():
                    self._update_check_worker.wait(80)
            except Exception:
                pass
            try:
                QApplication.instance().removeEventFilter(self)
            except Exception:
                pass
            event.accept()
            return
        # Release checks run on a daemon thread; a slow DNS lookup must never
        # delay closing the window or block process exit.
        if self._update_check_worker is not None and self._update_check_worker.isRunning():
            try:
                self._update_check_worker.wait(160)
            except Exception:
                pass
        if self.worker is not None and self.worker.isRunning():
            if not MessageDialog.ask(self, "正在编译", "排版引擎仍在运行。确定要停止编译并退出吗？", "warning", "停止并退出", "继续编译"):
                event.ignore()
                return
            self.worker.cancel()
            try:
                self.worker.wait(4000)
            except Exception:
                pass
            self.worker = None
            self.titlebar.set_compiling(False)
        if not self.preview._resolve_pending_for("退出软件"):
            event.ignore()
            return
        if not self._maybe_save_all_for_transition():
            event.ignore()
            return
        self._save_state_to_settings(save=True)
        try:
            QApplication.instance().removeEventFilter(self)
        except Exception:
            pass
        event.accept()