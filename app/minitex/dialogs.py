"""Modal surfaces: export, new project, settings, quick open, command palette,
project search, help centre, shortcuts and about."""
from __future__ import annotations

import html
import os
import re
import sys
import threading
import time
from pathlib import Path

from PySide6.QtCore import QEvent, QRect, QSize, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QFontMetrics, QGuiApplication, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStyle,
    QStyledItemDelegate,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from . import adaptive as adaptive_mod
from . import feedback, i18n, theme, updater
from .branding import APP_BUILD, APP_BUILD_NUMBER, APP_CHANNEL, APP_CODENAME, APP_NAME, APP_VERSION, AUTHOR, COPYRIGHT, LICENSE_LINE, TAGLINE, TAGLINE_ZH
from .compiler import QUALITY_OPTIONS, export_pdf
from .help_content import get_help_categories, get_help_topics
from .icons import icon, pixmap
from .paths import assets_dir, exe_dir, user_data_dir
from .project import TEMPLATES, create_project, human_size, valid_project_name
from .widgets import BaseDialog, MessageDialog, ToggleSwitch, icon_button


def _tint(color_hex: str, alpha: float) -> str:
    c = QColor(color_hex)
    return f"rgba({c.red()}, {c.green()}, {c.blue()}, {alpha})"


# ---------------------------------------------------------------------------
# Shared selection card
# ---------------------------------------------------------------------------
class SelectionCard(QFrame):
    clicked = Signal(str)

    def __init__(self, key: str, parent=None):
        super().__init__(parent)
        self.key = key
        self._selected = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self._apply_style()

    def _apply_style(self):
        sel = self._selected
        bg = _tint(theme.ACCENT, 0.12) if sel else theme.rgba(0.026)
        border = theme.ACCENT if sel else theme.BORDER
        hover = _tint(theme.ACCENT, 0.08)
        self.setStyleSheet(
            f"SelectionCard {{ background: {bg}; border: 1px solid {border}; border-radius: 11px; }}"
            f"SelectionCard QLabel {{ background: transparent; border: none; }}"
            f"SelectionCard:hover {{ background: {hover if not sel else _tint(theme.ACCENT, 0.16)}; border-color: {theme.ACCENT if sel else theme.BORDER_STRONG}; }}"
        )

    def set_selected(self, selected: bool):
        self._selected = selected
        self.setProperty("selected", "true" if selected else "false")
        self._apply_style()
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.key)
            event.accept()
            return
        super().mousePressEvent(event)


class _Dot(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(16, 16)
        self.checked = False

    def set_checked(self, checked: bool):
        self.checked = checked
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(QPen(QColor(theme.ACCENT if self.checked else theme.BORDER_STRONG), 1.5))
        p.setBrush(QColor(theme.ACCENT if self.checked else "transparent"))
        p.drawEllipse(2.5, 2.5, 11, 11)
        if self.checked:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(theme.INK))
            p.drawEllipse(6.2, 6.2, 4.6, 4.6)
        p.end()


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------
class ExportWorker(QThread):
    done = Signal(object)

    def __init__(self, src: Path, dst: Path, quality: str, parent=None):
        super().__init__(parent)
        self.src, self.dst, self.quality = src, dst, quality

    def run(self):
        self.done.emit(export_pdf(self.src, self.dst, self.quality))


class ExportDialog(BaseDialog):
    def __init__(self, parent, source_pdf: Path, project_root: Path, stem: str, pages: int = 0, default_quality: str = "lossless"):
        super().__init__(parent, width=640, title="导出 PDF", subtitle="选择输出质量与保存位置，将当前排版结果交付为最终文档", icon_name="export", accent=theme.GOLD)
        self.source_pdf = Path(source_pdf)
        self.project_root = Path(project_root)
        self.stem = stem
        self.pages = pages
        self.result: dict | None = None
        self.selected = default_quality if default_quality in {q["key"] for q in QUALITY_OPTIONS} else "lossless"
        self._worker: ExportWorker | None = None
        self._busy = False

        # source summary
        card = QFrame(); card.setObjectName("Card")
        cl = QHBoxLayout(card); cl.setContentsMargins(14, 11, 14, 11); cl.setSpacing(11)
        tile = QFrame(); tile.setFixedSize(34, 34); tile.setStyleSheet(f"QFrame {{ background: {_tint(theme.GOLD, 0.11)}; border: 1px solid {_tint(theme.GOLD, 0.24)}; border-radius: 9px; }}")
        tl = QVBoxLayout(tile); tl.setContentsMargins(0, 0, 0, 0); tl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        il = QLabel(); il.setPixmap(pixmap("file-text", theme.GOLD, 17)); il.setStyleSheet("border:none;background:transparent;"); tl.addWidget(il, 0, Qt.AlignmentFlag.AlignCenter)
        cl.addWidget(tile)
        col = QVBoxLayout(); col.setSpacing(2)
        name = QLabel(f"{self.stem}.pdf"); name.setStyleSheet(f"color: {theme.TEXT}; font-size: 13px; font-weight: 600;")
        try:
            src_size = self.source_pdf.stat().st_size
        except OSError:
            src_size = 0
        if pages <= 0:
            pages = 0
        meta_text = f"{pages} 页  ·  {human_size(src_size)}  ·  当前排版结果" if pages else f"{human_size(src_size)}  ·  当前排版结果"
        meta = QLabel(meta_text); meta.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        col.addWidget(name); col.addWidget(meta)
        cl.addLayout(col, 1)
        chip = QLabel("TinyTeX 2026"); chip.setFont(theme.mono_font(10, 500)); chip.setStyleSheet(f"color: {theme.ACCENT_HOVER}; background: {_tint(theme.ACCENT, 0.10)}; border: 1px solid {_tint(theme.ACCENT, 0.22)}; border-radius: 10px; padding: 4px 9px;")
        cl.addWidget(chip)
        self.body.addWidget(card)

        sec = QLabel("输出质量"); sec.setObjectName("SectionLabel"); self.body.addWidget(sec)
        grid = QGridLayout(); grid.setHorizontalSpacing(10); grid.setVerticalSpacing(10)
        self.cards: dict[str, SelectionCard] = {}
        self.dots: dict[str, _Dot] = {}
        for i, opt in enumerate(QUALITY_OPTIONS):
            c = SelectionCard(opt["key"])
            c.setFixedHeight(106)
            lay = QVBoxLayout(c); lay.setContentsMargins(13, 11, 12, 10); lay.setSpacing(4)
            top = QHBoxLayout(); top.setSpacing(7)
            title = QLabel(opt["title"]); title.setStyleSheet(f"color: {theme.TEXT}; font-size: 13px; font-weight: 700;")
            top.addWidget(title)
            badge = QLabel(opt["badge"]); badge.setFont(theme.mono_font(9, 600)); badge.setStyleSheet(f"color: {theme.GOLD_SOFT}; background: {_tint(theme.GOLD, 0.10)}; border: 1px solid {_tint(theme.GOLD, 0.22)}; border-radius: 8px; padding: 2px 6px;")
            top.addWidget(badge); top.addStretch(1)
            dot = _Dot(); self.dots[opt["key"]] = dot; top.addWidget(dot)
            lay.addLayout(top)
            d = QLabel(opt["desc"]); d.setWordWrap(True); d.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11px;")
            lay.addWidget(d, 1)
            det = QLabel(opt["detail"]); det.setStyleSheet(f"color: {theme.GOLD}; font-size: 11px; font-weight: 600;")
            lay.addWidget(det)
            c.clicked.connect(self._select)
            grid.addWidget(c, i // 2, i % 2)
            self.cards[opt["key"]] = c
        self.body.addLayout(grid)
        self.note = QLabel("")
        self.note.setWordWrap(True); self.note.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        self.body.addWidget(self.note)

        sec2 = QLabel("保存位置"); sec2.setObjectName("SectionLabel"); self.body.addWidget(sec2)
        row = QHBoxLayout(); row.setSpacing(8)
        default_path = self.project_root / f"{self.stem}.pdf"
        self.path_edit = QLineEdit(str(default_path)); self.path_edit.setMinimumWidth(200)
        self.browse_btn = QPushButton("浏览…"); self.browse_btn.setProperty("variant", "secondary"); self.browse_btn.setFixedHeight(36); self.browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.browse_btn.clicked.connect(self._browse)
        row.addWidget(self.path_edit, 1); row.addWidget(self.browse_btn)
        self.body.addLayout(row)

        self.cancel_btn = self.add_footer_button("取消", "ghost", 88)
        self.cancel_btn.clicked.connect(self.reject)
        self.ok_btn = self.add_footer_button("导出 PDF", "primary", 124)
        self.ok_btn.clicked.connect(self._export)
        self._select(self.selected)
        self.path_edit.returnPressed.connect(self._export)

    def _select(self, key: str):
        self.selected = key
        for k, card in self.cards.items():
            card.set_selected(k == key)
            self.dots[k].set_checked(k == key)
        opt = next((q for q in QUALITY_OPTIONS if q["key"] == key), QUALITY_OPTIONS[0])
        if key == "lossless":
            self.note.setText("无损原稿会逐字节复制当前 PDF，不经过任何图像重采样或字体子集化，文件内容与原稿完全一致。")
        else:
            self.note.setText(f"将以 {opt['dpi']} DPI / JPEG {opt['jpeg']} 优化高于目标分辨率的彩色与灰度位图；矢量图形、文字与无损图表保持原始精度，字体进行安全子集化。")

    def _browse(self):
        current = self.path_edit.text().strip() or str(self.project_root)
        start_dir = str(Path(current).parent if Path(current).suffix.lower() == ".pdf" else current)
        path, _ = QFileDialog.getSaveFileName(self, "导出 PDF", start_dir, "PDF 文档 (*.pdf)")
        if path:
            if not path.lower().endswith(".pdf"):
                path += ".pdf"
            self.path_edit.setText(path)

    def _set_busy(self, busy: bool):
        self._busy = busy
        self.ok_btn.setEnabled(not busy)
        self.cancel_btn.setEnabled(not busy)
        self.close_btn.setEnabled(not busy)
        self.browse_btn.setEnabled(not busy)
        self.path_edit.setEnabled(not busy)
        for c in self.cards.values():
            c.setEnabled(not busy)
        self.ok_btn.setText("正在导出…" if busy else "导出 PDF")

    def _export(self):
        if self._busy:
            return
        raw = self.path_edit.text().strip()
        if not raw:
            self._error("请填写保存位置。"); return
        dst = Path(raw)
        if dst.suffix.lower() != ".pdf":
            dst = dst.with_suffix(".pdf")
            self.path_edit.setText(str(dst))
        if not dst.parent.exists():
            try:
                dst.parent.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                self._error(f"无法创建保存目录：{exc}"); return
        if dst.exists() and dst.resolve() != self.source_pdf.resolve():
            if not MessageDialog.ask(self, "覆盖现有文件？", f"目标位置已存在同名文件：\n{dst}\n\n继续导出将覆盖该文件。", "warning", "覆盖导出", "取消", danger=False):
                return
        self._set_busy(True)
        self._worker = ExportWorker(self.source_pdf, dst, self.selected, self)
        self._worker.done.connect(self._done)
        self._worker.start()

    def _done(self, result: dict):
        self._set_busy(False)
        if result.get("ok"):
            self.result = result
            self.result["quality"] = self.selected
            self.accept()
        else:
            self._error(result.get("error") or "导出失败，请检查文件是否被其他程序占用。")

    def _error(self, message: str):
        MessageDialog.notify(self, "导出未完成", message, "error", "好的", None)

    def reject(self):
        if self._busy:
            return
        super().reject()


# ---------------------------------------------------------------------------
# New project
# ---------------------------------------------------------------------------
class NewProjectDialog(BaseDialog):
    """Create a project from any built-in template, including full publisher templates."""

    COLS = 2

    def __init__(self, parent, settings, initial_template: str = ""):
        super().__init__(parent, width=840, title="新建工程", subtitle="选择一个起点，ChthollyTeX 会准备好文件夹、主文档与工程配置", icon_name="folder-plus")
        self.settings = settings
        self.project = None
        self.template_key = initial_template if initial_template in TEMPLATES else "article_en"
        self.cards: dict[str, SelectionCard] = {}
        self._filter_query = ""

        row = QHBoxLayout(); row.setSpacing(12)
        name_col = QVBoxLayout(); name_col.setSpacing(6)
        nl = QLabel("工程名称"); nl.setObjectName("FieldLabel"); name_col.addWidget(nl)
        self.name_edit = QLineEdit(); self.name_edit.setPlaceholderText("例如：My-Paper-2026"); self.name_edit.setFixedHeight(38)
        name_col.addWidget(self.name_edit)
        loc_col = QVBoxLayout(); loc_col.setSpacing(6)
        ll = QLabel("保存位置"); ll.setObjectName("FieldLabel"); loc_col.addWidget(ll)
        loc_row = QHBoxLayout(); loc_row.setSpacing(8)
        default_parent = settings.get("last_new_parent") or str((Path.home() / "Documents") if (Path.home() / "Documents").exists() else Path.home())
        self.parent_edit = QLineEdit(default_parent); self.parent_edit.setFixedHeight(38)
        self.parent_btn = QPushButton("浏览…"); self.parent_btn.setProperty("variant", "secondary"); self.parent_btn.setFixedHeight(38); self.parent_btn.setMinimumWidth(68); self.parent_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.parent_btn.clicked.connect(self._browse_parent)
        loc_row.addWidget(self.parent_edit, 1); loc_row.addWidget(self.parent_btn)
        loc_col.addLayout(loc_row)
        row.addLayout(name_col, 5); row.addLayout(loc_col, 7)
        self.body.addLayout(row)

        self.error_label = QLabel(""); self.error_label.setWordWrap(True); self.error_label.setStyleSheet(f"color: {theme.RED}; font-size: 11px;")
        self.error_label.hide(); self.body.addWidget(self.error_label)

        sec_row = QHBoxLayout(); sec_row.setSpacing(10)
        sec = QLabel(i18n.tr(f"文档模板（共 {len(TEMPLATES)} 套）")); sec.setObjectName("SectionLabel")
        sec_row.addWidget(sec); sec_row.addStretch(1)
        self.tpl_filter = QLineEdit(); self.tpl_filter.setPlaceholderText(i18n.tr("搜索模板（标题、说明或期刊名）"))
        self.tpl_filter.setFixedHeight(32); self.tpl_filter.setMinimumWidth(300); self.tpl_filter.setMaximumWidth(360)
        self.tpl_filter.setClearButtonEnabled(True)
        sec_row.addWidget(self.tpl_filter)
        self.body.addLayout(sec_row)

        self._grid_host = QWidget()
        self._grid_host.setMinimumWidth(0)
        grid = QGridLayout(self._grid_host); grid.setContentsMargins(0, 0, 10, 4)
        grid.setHorizontalSpacing(10); grid.setVerticalSpacing(10)
        for c in range(self.COLS):
            grid.setColumnStretch(c, 1)
        self._tpl_grid = grid
        for key, tpl in TEMPLATES.items():
            c = SelectionCard(key)
            c.setFixedHeight(94)
            c.setMinimumWidth(0)
            c.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            blob = " ".join(str(tpl.get(k) or "") for k in ("title", "desc", "title_en", "desc_en", "badge", "publisher")) + " " + key
            c._search_text = blob.lower()
            lay = QVBoxLayout(c); lay.setContentsMargins(12, 8, 12, 8); lay.setSpacing(3)
            top = QHBoxLayout(); top.setSpacing(6)
            _t_disp = tpl.get("title_en") if i18n.is_en() and tpl.get("title_en") else tpl["title"]
            _d_disp = tpl.get("desc_en") if i18n.is_en() and tpl.get("desc_en") else tpl["desc"]
            title = QLabel(i18n.tr(_t_disp)); title.setWordWrap(True); title.setMinimumWidth(0); title.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred); title.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 700;")
            top.addWidget(title, 1)
            badge = QLabel(tpl["badge"]); badge.setFont(theme.mono_font(8, 600)); badge.setStyleSheet(f"color: {theme.TEXT2}; background: {theme.rgba(0.05)}; border-radius: 6px; padding: 2px 5px;")
            top.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
            lay.addLayout(top)
            desc = QLabel(i18n.tr(_d_disp)); desc.setWordWrap(True); desc.setMinimumWidth(0); desc.setStyleSheet(f"color: {theme.MUTED}; font-size: 10.5px;")
            lay.addWidget(desc, 1)
            c.clicked.connect(self._select_template)
            grid.addWidget(c, 0, 0)
            self.cards[key] = c
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        try:
            _avail_h = QGuiApplication.primaryScreen().availableGeometry().height() if QGuiApplication.primaryScreen() else 900
        except Exception:
            _avail_h = 900
        scroll.setFixedHeight(max(200, min(430, _avail_h - 485)))
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; } QScrollArea > QWidget > QWidget { background: transparent; }")
        scroll.setWidget(self._grid_host)
        self.body.addWidget(scroll)
        self.tpl_filter.textChanged.connect(self._filter_templates)

        self.tpl_note = QLabel(""); self.tpl_note.setWordWrap(True); self.tpl_note.setStyleSheet(f"color: {theme.MUTED}; font-size: 10.5px;")
        self.body.addWidget(self.tpl_note)

        engine_row = QHBoxLayout(); engine_row.setSpacing(8)
        el = QLabel("默认引擎"); el.setObjectName("FieldLabel")
        self.engine_chip = QLabel(""); self.engine_chip.setFont(theme.mono_font(10, 600)); self.engine_chip.setStyleSheet(f"color: {theme.ACCENT_HOVER}; background: {_tint(theme.ACCENT, 0.10)}; border: 1px solid {_tint(theme.ACCENT, 0.22)}; border-radius: 8px; padding: 4px 9px;")
        self.engine_note = QLabel(""); self.engine_note.setWordWrap(True); self.engine_note.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        engine_row.addWidget(el); engine_row.addWidget(self.engine_chip); engine_row.addWidget(self.engine_note, 1)
        self.body.addLayout(engine_row)

        self.cancel_btn = self.add_footer_button("取消", "ghost", 88); self.cancel_btn.clicked.connect(self.reject)
        self.ok_btn = self.add_footer_button("创建工程", "primary", 112); self.ok_btn.clicked.connect(self._create)
        self._filter_templates("")
        self._select_template(self.template_key)
        self.name_edit.returnPressed.connect(self._create)
        QTimer.singleShot(60, self.name_edit.setFocus)

    def _filter_templates(self, text: str):
        self._filter_query = (text or "").strip().lower()
        q = self._filter_query
        visible = []
        for key, card in self.cards.items():
            hit = (not q) or (q in getattr(card, "_search_text", key.lower()))
            card.setVisible(hit)
            if hit:
                visible.append(key)
        # Re-flow visible cards so the grid never leaves holes.
        for key in self.cards:
            self._tpl_grid.removeWidget(self.cards[key])
        for i, key in enumerate(visible):
            self._tpl_grid.addWidget(self.cards[key], i // self.COLS, i % self.COLS)
        if q and visible and self.template_key not in visible:
            self._select_template(visible[0])

    def _select_template(self, key: str):
        if key not in TEMPLATES:
            key = "article_en"
        self.template_key = key
        for k, c in self.cards.items():
            c.set_selected(k == key)
        tpl = TEMPLATES[key]
        eng = "XeLaTeX" if tpl["engine"] == "xelatex" else "pdfLaTeX"
        self.engine_chip.setText(eng + "  ·  TinyTeX")
        if tpl.get("journal_id"):
            self.engine_note.setText(i18n.tr("完整期刊模板已内置于本地；新建时会优先尝试联网下载最新官方模板，离线则自动使用本地完整模板（含全部必需文件）。"))
        elif tpl["engine"] == "xelatex":
            self.engine_note.setText(i18n.tr("中文模板使用 XeLaTeX 与 Fandol 字体"))
        else:
            self.engine_note.setText(i18n.tr("可随时在预览工具栏切换引擎"))

    def _browse_parent(self):
        start = self.parent_edit.text().strip() or str(Path.home())
        path = QFileDialog.getExistingDirectory(self, "选择工程保存位置", start)
        if path:
            self.parent_edit.setText(path)

    def _show_error(self, msg: str):
        self.error_label.setText(msg)
        self.error_label.show()

    def _create(self):
        name = self.name_edit.text().strip()
        parent = self.parent_edit.text().strip()
        if not name:
            self._show_error("请先填写工程名称。"); self.name_edit.setFocus(); return
        if not valid_project_name(name):
            self._show_error("名称包含无效字符，或使用了系统保留名。请使用字母、数字、中文、空格、短横线或下划线。"); self.name_edit.setFocus(); return
        if not parent or not Path(parent).exists():
            self._show_error("保存位置不存在，请选择一个有效的文件夹。"); return
        target = Path(parent) / name
        if target.exists() and any(target.iterdir()):
            self._show_error(i18n.tr("目标文件夹已存在且不为空，请更换名称或保存位置。") ); return
        try:
            self.project = create_project(parent, name, self.template_key)
        except Exception as exc:
            self._show_error(str(exc)); return
        self.settings.set("last_new_parent", str(Path(parent)), save=False)
        self.settings.save()
        self.accept()


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
class ThemeCard(QFrame):
    clicked = Signal(str)

    def __init__(self, key: str, parent=None):
        super().__init__(parent)
        self.key = key
        self._selected = False
        meta = theme.theme_meta(key)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(118)
        lay = QVBoxLayout(self); lay.setContentsMargins(12, 8, 11, 8); lay.setSpacing(2)
        name = QLabel(meta["name"] if i18n.is_en() else meta["name"])
        name.setStyleSheet(f"color: {meta['TEXT']}; font-size: 13.5px; font-weight: 700; background: transparent;")
        name.setMinimumWidth(0); name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        lay.addWidget(name)
        tag = QLabel(meta.get("tag", ""))
        tag.setFont(theme.mono_font(7.5, 600))
        tag.setStyleSheet(f"color: {meta['GOLD_SOFT']}; background: {_tint(meta['GOLD'], 0.14)}; border-radius: 5px; padding: 1px 5px;")
        tag.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        tag_row = QHBoxLayout(); tag_row.setContentsMargins(0, 0, 0, 0); tag_row.setSpacing(0)
        tag_row.addWidget(tag); tag_row.addStretch(1)
        lay.addLayout(tag_row)
        en_text = meta["desc"] if i18n.is_en() else f"{meta['en']}  ·  {meta['desc']}"
        en = QLabel(en_text); en.setStyleSheet(f"color: {meta['TEXT2']}; font-size: 10px; background: transparent;")
        en.setWordWrap(True)
        en.setMinimumWidth(0)
        en.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        lay.addWidget(en)
        lay.addStretch(1)
        sw = QHBoxLayout(); sw.setSpacing(4)
        for col in (meta["ACCENT"], meta["VIOLET"], meta["GOLD"], meta["PRIMARY_GRAD_1"], meta["PRIMARY_GRAD_2"], meta["GREEN"]):
            dot = QLabel(); dot.setFixedSize(15, 8); dot.setStyleSheet(f"background: {col}; border-radius: 4px; border: none;")
            sw.addWidget(dot)
        sw.addStretch(1)
        mark = QLabel(""); mark.setObjectName("themeMark"); mark.setMinimumWidth(0); mark.setFont(theme.ui_font(9.5, 600)); mark.setStyleSheet(f"color: {meta['ACCENT']}; background: transparent;")
        sw.addWidget(mark, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addLayout(sw)
        self._meta = meta
        self._apply_style()

    def _apply_style(self):
        m = self._meta
        border = m["ACCENT"] if self._selected else m["BORDER_STRONG"]
        self.setStyleSheet(
            f"ThemeCard {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {m['WELCOME_GRAD_1']}, stop:0.6 {m['WELCOME_GRAD_2']}, stop:1 {m['SPLASH_GRAD_2']}); "
            f"border: {2 if self._selected else 1}px solid {border}; border-radius: 12px; }}"
        )

    def set_selected(self, selected: bool):
        self._selected = selected
        mark = self.findChild(QLabel, "themeMark")
        if mark is not None:
            mark.setText(("● In use" if i18n.is_en() else "● 当前使用") if selected else "")
        self._apply_style()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.key)
            event.accept()
            return
        super().mousePressEvent(event)


class FirstRunLanguageDialog(BaseDialog):
    """First-launch language chooser. Bilingual by design; asked exactly once."""

    def __init__(self, parent=None):
        super().__init__(parent, width=620, title="选择界面语言 · Choose your language",
                         subtitle="首次启动设置 · First-run setup", icon_name=None)
        self.choice = "zh"
        intro = QLabel("请选择界面语言；之后每次启动都会沿用这一选择。\nChoose the interface language. ChthollyTeX will remember it for future launches.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {theme.TEXT2}; font-size: 12.5px; line-height: 160%;")
        self.body.addWidget(intro)

        row = QHBoxLayout(); row.setSpacing(12)
        self.cards: dict[str, SelectionCard] = {}
        for key, title, native, sample in (
            ("zh", "简体中文", "Simplified Chinese", "菜单、编辑器提示、帮助中心与诊断信息均以中文显示。"),
            ("en", "English", "English interface", "Menus, editor hints, Help Centre and diagnostics in English."),
        ):
            card = SelectionCard(key)
            card.setMinimumHeight(128)
            lay = QVBoxLayout(card); lay.setContentsMargins(16, 14, 16, 13); lay.setSpacing(5)
            top = QHBoxLayout(); top.setSpacing(8)
            t = QLabel(title); t.setStyleSheet(f"color: {theme.TEXT}; font-size: 16px; font-weight: 700; background: transparent;")
            dot = _Dot(); dot.set_checked(key == self.choice)
            top.addWidget(t, 1); top.addWidget(dot, 0, Qt.AlignmentFlag.AlignTop)
            nat = QLabel(native); nat.setStyleSheet(f"color: {theme.ACCENT_HOVER}; font-size: 10.5px; font-weight: 600; background: transparent;")
            desc = QLabel(sample); desc.setWordWrap(True); desc.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11.5px; background: transparent;")
            lay.addLayout(top); lay.addWidget(nat); lay.addWidget(desc); lay.addStretch(1)
            card.clicked.connect(self._select)
            self.cards[key] = card
            row.addWidget(card, 1)
        self.body.addLayout(row)

        note = QFrame(); note.setStyleSheet(f"QFrame {{ background: {theme.rgba(0.03)}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 9px; }}")
        nl = QVBoxLayout(note); nl.setContentsMargins(12, 9, 12, 9); nl.setSpacing(3)
        n1 = QLabel("之后可随时在「偏好设置 → 语言与偏好学习」中更改界面语言。")
        n2 = QLabel("You can change the interface language later in Preferences → Language & Adaptive Learning.")
        for lab in (n1, n2):
            lab.setWordWrap(True); lab.setStyleSheet(f"color: {theme.MUTED}; font-size: 11.5px; background: transparent; border: none;")
            nl.addWidget(lab)
        self.body.addWidget(note)

        self.cont_btn = self.add_footer_button("继续 · Continue", "primary", 168)
        self.cont_btn.clicked.connect(self.accept)
        self._select("zh")

    def _select(self, key: str):
        self.choice = key if key in ("zh", "en") else "zh"
        for k, card in self.cards.items():
            card.set_selected(k == self.choice)
            dot = card.findChild(_Dot)
            if dot is not None:
                dot.set_checked(k == self.choice)
        self.cont_btn.setText("继续 · Continue" if self.choice == "zh" else "Continue")


class AdaptivePromptDialog(BaseDialog):
    """First-launch opt-in prompt for local adaptive preference learning."""

    def __init__(self, parent=None):
        en = i18n.is_en()
        title = "Adaptive preference learning" if en else "自适应偏好学习"
        subtitle = "Optional · Off by default · You can change this later in Preferences" if en else "可选功能 · 默认关闭 · 后续可在偏好设置中更改"
        super().__init__(parent, width=600, title=title, subtitle=subtitle, icon_name="info")
        self.choice = False
        if en:
            question = "May ChthollyTeX learn from your local habits to fine-tune its preferences?"
            detail = (
                "It can remember signals such as your favourite theme, editor font size, line spacing, indent width, "
                "export quality, preview fit, auto compile and the templates or engines you use. "
                "In Preferences you can review a short local summary and apply one-click suggestions.\n\n"
                "• Everything stays on this computer in the portable userdata folder.\n"
                "• Document text, file contents and citations are never recorded.\n"
                "• Nothing is uploaded; you can switch learning off or clear all records at any time.\n\n"
                "If you choose either option now, this prompt will not appear again. "
                "You can change your choice later in Preferences → Language & Adaptive Learning."
            )
            keep = "Keep it off"; enable = "Enable adaptive learning"
            foot = "Off by default — nothing is recorded unless you enable it."
        else:
            question = "是否允许 ChthollyTeX 根据本机使用习惯微调偏好设置？"
            detail = (
                "开启后仅在本机记录常用主题、代码字号、行距、缩进宽度、导出质量、预览适配、自动编译以及使用过的模板和引擎，"
                "并可在偏好设置中查看简短统计、一键应用建议。\n\n"
                "• 所有记录只保存在本机便携版的 userdata 文件夹中。\n"
                "• 绝不记录文档正文、文件内容与引用信息。\n"
                "• 不会上传任何数据；可随时在偏好设置中关闭或清除全部记录。\n\n"
                "本次选择「开启」或「暂不开启」后都不会再次弹窗，"
                "之后可随时在「偏好设置 → 语言与偏好学习」中修改。"
            )
            keep = "暂不开启"; enable = "开启偏好学习"
            foot = "默认关闭 — 未开启前不会记录任何内容。"
        q = QLabel(question); q.setWordWrap(True)
        q.setStyleSheet(f"color: {theme.TEXT}; font-size: 14px; font-weight: 700;")
        self.body.addWidget(q)
        box = QFrame(); box.setStyleSheet(f"QFrame {{ background: {theme.rgba(0.03)}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 10px; }}")
        bl = QVBoxLayout(box); bl.setContentsMargins(14, 11, 14, 11); bl.setSpacing(0)
        d = QLabel(detail); d.setWordWrap(True); d.setStyleSheet(f"color: {theme.TEXT2}; font-size: 12px; line-height: 165%; background: transparent; border: none;")
        bl.addWidget(d)
        self.body.addWidget(box)
        note = QLabel(foot); note.setWordWrap(True); note.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        self.body.addWidget(note)
        self.keep_btn = self.add_footer_button(keep, "ghost", 116 if en else 108)
        self.enable_btn = self.add_footer_button(enable, "primary", 218 if en else 172)
        self.keep_btn.clicked.connect(self._deny)
        self.enable_btn.clicked.connect(self._allow)
        self.keep_btn.setDefault(True)

    def _allow(self):
        self.choice = True
        self.accept()

    def _deny(self):
        self.choice = False
        self.accept()


class SettingsDialog(BaseDialog):
    def __init__(self, parent, settings):
        super().__init__(parent, width=900, title="偏好设置", subtitle="主题、编辑器排版与构建偏好；所有更改都会实时保存并随下次启动恢复", icon_name="settings")
        self.settings = settings
        self.original_theme = settings.get("theme", "crimson")

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        try:
            _avail_h2 = QGuiApplication.primaryScreen().availableGeometry().height() if QGuiApplication.primaryScreen() else 900
        except Exception:
            _avail_h2 = 900
        scroll.setFixedHeight(max(260, min(620, _avail_h2 - 300)))
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; } QScrollArea > QWidget > QWidget { background: transparent; }")
        self.panel = QWidget(); self.panel.setMinimumWidth(0); self.panel.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.pv = QVBoxLayout(self.panel); self.pv.setContentsMargins(0, 0, 8, 4); self.pv.setSpacing(11)
        scroll.setWidget(self.panel)
        self.body.addWidget(scroll)

        # ---- Appearance: theme cards
        self.pv.addWidget(self._section("外观主题", "四套暗色与两套淡色主题，点击卡片即可实时切换整套界面配色并写入偏好"))
        tgrid = QGridLayout(); tgrid.setHorizontalSpacing(10); tgrid.setVerticalSpacing(10)
        self.theme_cards: dict[str, ThemeCard] = {}
        for i, key in enumerate(theme.THEME_ORDER):
            card = ThemeCard(key)
            card.clicked.connect(self._select_theme)
            tgrid.addWidget(card, i // 3, i % 3)
            self.theme_cards[key] = card
        self.pv.addLayout(tgrid)

        # ---- Language & adaptive learning
        self.pv.addWidget(self._section("语言与偏好学习", "切换界面语言；可选的本机偏好学习默认关闭，记录不涉及文档内容、不会上传"))
        soft_card = QFrame(); soft_card.setObjectName("Card")
        sl = QVBoxLayout(soft_card); sl.setContentsMargins(14, 11, 14, 11); sl.setSpacing(9)

        lang_row = QHBoxLayout(); lang_row.setSpacing(10)
        lang_col = QVBoxLayout(); lang_col.setSpacing(2)
        lang_t = QLabel("界面语言"); lang_t.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600; background: transparent; border: none;")
        lang_d = QLabel("保存后立即重建整套界面；首次启动时的选择会保存在这里"); lang_d.setWordWrap(True); lang_d.setMinimumWidth(0); lang_d.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred); lang_d.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; background: transparent; border: none;")
        lang_col.addWidget(lang_t); lang_col.addWidget(lang_d)
        self.lang_combo = QComboBox(); self.lang_combo.setFixedHeight(34); self.lang_combo.setMinimumWidth(156); self.lang_combo.setMaximumWidth(300); self.lang_combo.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.lang_combo.addItem("简体中文", "zh")
        self.lang_combo.addItem("English", "en")
        lang_row.addLayout(lang_col, 1); lang_row.addWidget(self.lang_combo, 0, Qt.AlignmentFlag.AlignVCenter)
        sl.addLayout(lang_row)

        sep = QFrame(); sep.setFixedHeight(1); sep.setStyleSheet(f"background: {theme.BORDER_SOFT}; border: none;"); sl.addWidget(sep)

        ad_row = QHBoxLayout(); ad_row.setSpacing(10)
        ad_col = QVBoxLayout(); ad_col.setSpacing(2)
        ad_t = QLabel("自适应偏好学习（默认关闭）"); ad_t.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600; background: transparent; border: none;")
        ad_d = QLabel("在本机记录常用主题、字号、行距、导出质量等信号，用于给出可一键采纳的调整建议；不记录文档内容，不上传");
        ad_d.setWordWrap(True); ad_d.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; background: transparent; border: none;")
        ad_col.addWidget(ad_t); ad_col.addWidget(ad_d)
        self.adaptive_toggle = ToggleSwitch()
        ad_row.addLayout(ad_col, 1); ad_row.addWidget(self.adaptive_toggle, 0, Qt.AlignmentFlag.AlignVCenter)
        sl.addLayout(ad_row)

        self.adaptive_status = QLabel(""); self.adaptive_status.setWordWrap(True)
        self.adaptive_status.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11.5px; background: {theme.rgba(0.03)}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 8px; padding: 9px 10px;")
        sl.addWidget(self.adaptive_status)

        ad_btns = QHBoxLayout(); ad_btns.setSpacing(8)
        ad_note = QLabel("改动会随「保存设置」一并生效"); ad_note.setWordWrap(True); ad_note.setMinimumWidth(0); ad_note.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; background: transparent; border: none;")
        ad_btns.addWidget(ad_note, 1)
        self.adaptive_apply_btn = QPushButton("应用建议"); self.adaptive_apply_btn.setProperty("variant", "secondary"); self.adaptive_apply_btn.setFixedHeight(32); self.adaptive_apply_btn.setMinimumWidth(124 if i18n.is_en() else 98); self.adaptive_apply_btn.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed); self.adaptive_apply_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.adaptive_clear_btn = QPushButton("清除记录"); self.adaptive_clear_btn.setProperty("variant", "ghost"); self.adaptive_clear_btn.setFixedHeight(32); self.adaptive_clear_btn.setMinimumWidth(104 if i18n.is_en() else 86); self.adaptive_clear_btn.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed); self.adaptive_clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.adaptive_apply_btn.clicked.connect(self._apply_adaptive_suggestions)
        self.adaptive_clear_btn.clicked.connect(self._clear_adaptive)
        self.adaptive_toggle.toggled.connect(lambda _c: self._refresh_adaptive())
        ad_btns.addWidget(self.adaptive_apply_btn); ad_btns.addWidget(self.adaptive_clear_btn)
        sl.addLayout(ad_btns)
        self.pv.addWidget(soft_card)

        # ---- Updates, feedback & preference backup
        self.pv.addWidget(self._section("更新、反馈与偏好备份", "版本更新只提示、由您决定；错误反馈在本地生成并可交给邮件程序；偏好可打包备份与恢复"))
        uf_card = QFrame(); uf_card.setObjectName("Card")
        ufl = QVBoxLayout(uf_card); ufl.setContentsMargins(14, 11, 14, 11); ufl.setSpacing(9)
        ur = QHBoxLayout(); ur.setSpacing(10)
        uc = QVBoxLayout(); uc.setSpacing(2)
        ut = QLabel("启动时自动检查更新"); ut.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600; background: transparent; border: none;")
        ud = QLabel("仅读取 GitHub Release 版本信息；发现新版本时只在标题栏显示提示，是否更新完全由您决定，绝不自动安装"); ud.setWordWrap(True); ud.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; background: transparent; border: none;")
        uc.addWidget(ut); uc.addWidget(ud)
        self.auto_update_toggle = ToggleSwitch()
        ur.addLayout(uc, 1); ur.addWidget(self.auto_update_toggle, 0, Qt.AlignmentFlag.AlignVCenter)
        ufl.addLayout(ur)
        usep = QFrame(); usep.setFixedHeight(1); usep.setStyleSheet(f"background: {theme.BORDER_SOFT}; border: none;"); ufl.addWidget(usep)
        br = QHBoxLayout(); br.setSpacing(10)
        bc = QVBoxLayout(); bc.setSpacing(2)
        bt = QLabel("自动捕获错误并生成反馈草稿"); bt.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600; background: transparent; border: none;")
        bd = QLabel("编译错误与未捕获异常会保存在 userdata/bug_reports 中；不会自动上传，由您决定是否发送至 chthollytex@163.com"); bd.setWordWrap(True); bd.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; background: transparent; border: none;")
        bc.addWidget(bt); bc.addWidget(bd)
        self.bug_capture_toggle = ToggleSwitch()
        br.addLayout(bc, 1); br.addWidget(self.bug_capture_toggle, 0, Qt.AlignmentFlag.AlignVCenter)
        ufl.addLayout(br)
        pbr = QHBoxLayout(); pbr.setSpacing(8)
        pn = QLabel("偏好备份包含 settings.json 与可选 usage_profile.json"); pn.setWordWrap(True); pn.setMinimumWidth(0); pn.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; background: transparent; border: none;")
        self.prefs_backup_btn = QPushButton("备份偏好…"); self.prefs_backup_btn.setProperty("variant", "secondary"); self.prefs_backup_btn.setFixedHeight(30); self.prefs_backup_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.prefs_restore_btn = QPushButton("恢复备份…"); self.prefs_restore_btn.setProperty("variant", "secondary"); self.prefs_restore_btn.setFixedHeight(30); self.prefs_restore_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.prefs_feedback_btn = QPushButton("问题反馈…"); self.prefs_feedback_btn.setProperty("variant", "ghost"); self.prefs_feedback_btn.setFixedHeight(30); self.prefs_feedback_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.prefs_backup_btn.clicked.connect(self._backup_prefs)
        self.prefs_restore_btn.clicked.connect(self._restore_prefs)
        self.prefs_feedback_btn.clicked.connect(self._feedback_from_settings)
        pbr.addWidget(pn, 1); pbr.addWidget(self.prefs_feedback_btn); pbr.addWidget(self.prefs_restore_btn); pbr.addWidget(self.prefs_backup_btn)
        ufl.addLayout(pbr)
        self.pv.addWidget(uf_card)

        # ---- Editor typography
        self.pv.addWidget(self._section("编辑器排版", "行距、字体与缩进决定了长时间写作的舒适度"))
        grid1 = QGridLayout(); grid1.setHorizontalSpacing(12); grid1.setVerticalSpacing(10)

        self.font_size_combo = QComboBox(); self.font_size_combo.setFixedHeight(34)
        for s in (11, 12, 13, 14, 15, 16, 17, 18, 20, 22, 24, 26, 28):
            self.font_size_combo.addItem(f"{s} px", s)
        self.spacing_combo = QComboBox(); self.spacing_combo.setFixedHeight(34)
        for label, val in (("1.15×  紧凑", 1.15), ("1.3×  清爽", 1.3), ("1.55×  舒适（推荐）", 1.55), ("1.75×  宽松", 1.75), ("2.0×  舒展", 2.0)):
            self.spacing_combo.addItem(label, val)
        self.family_combo = QComboBox(); self.family_combo.setFixedHeight(34)
        for fam in ("Consolas", "Cascadia Code", "JetBrains Mono", "Courier New"):
            self.family_combo.addItem(fam, fam)
        self.tab_combo = QComboBox(); self.tab_combo.setFixedHeight(34)
        for n in (2, 4, 8):
            self.tab_combo.addItem(f"{n} 个空格", n)
        grid1.addWidget(self._field("代码字号", "仅影响编辑区，界面比例保持稳定", self.font_size_combo), 0, 0)
        grid1.addWidget(self._field("行距", "文本之间的垂直呼吸感", self.spacing_combo), 0, 1)
        grid1.addWidget(self._field("等宽字体", "不可用时自动回退到 Consolas", self.family_combo), 1, 0)
        grid1.addWidget(self._field("缩进宽度", "Tab 与自动缩进使用的空格数", self.tab_combo), 1, 1)
        self.pv.addLayout(grid1)

        # ---- Editor toggles
        self.pv.addWidget(self._section("写作辅助", "决定源码编辑器的显示方式与智能输入行为"))
        toggle_card = QFrame(); toggle_card.setObjectName("Card")
        tg = QGridLayout(toggle_card); tg.setContentsMargins(14, 12, 14, 12); tg.setHorizontalSpacing(24); tg.setVerticalSpacing(9)
        self.line_toggle = self._toggle(tg, 0, 0, "显示行号", "左侧显示行号与当前行指示")
        self.wrap_toggle = self._toggle(tg, 0, 1, "自动换行", "长行在窗口边界折行显示")
        self.ws_toggle = self._toggle(tg, 1, 0, "显示空白字符", "用 · 与 → 标出空格和 Tab")
        self.cur_toggle = self._toggle(tg, 1, 1, "高亮当前行", "整行淡色底纹，便于定位光标")
        self.pair_toggle = self._toggle(tg, 2, 0, "自动配对括号", "输入 { [ ( 自动补全，成对退格")
        self.comp_toggle = self._toggle(tg, 2, 1, "自动补全", "命令、环境、标签与文献键提示")
        self.pv.addWidget(toggle_card)

        # ---- Build & preview
        self.pv.addWidget(self._section("构建、工程与预览", "控制编译时机、启动恢复、预览默认缩放与导出档位"))
        grid2 = QGridLayout(); grid2.setHorizontalSpacing(12); grid2.setVerticalSpacing(10)
        self.auto_group = QWidget(); al = QHBoxLayout(self.auto_group); al.setContentsMargins(0, 0, 0, 0); al.setSpacing(14)
        self.auto_toggle = ToggleSwitch(); al.addWidget(self.auto_toggle); al.addStretch(1)
        self.restore_group = QWidget(); rl = QHBoxLayout(self.restore_group); rl.setContentsMargins(0, 0, 0, 0); rl.setSpacing(14)
        self.restore_toggle = ToggleSwitch(); rl.addWidget(self.restore_toggle); rl.addStretch(1)
        self.tabs_group = QWidget(); tbl = QHBoxLayout(self.tabs_group); tbl.setContentsMargins(0, 0, 0, 0); tbl.setSpacing(14)
        self.tabs_toggle = ToggleSwitch(); tbl.addWidget(self.tabs_toggle); tbl.addStretch(1)
        self.fit_combo = QComboBox(); self.fit_combo.setFixedHeight(34)
        self.fit_combo.addItem("适合宽度（连续滚动）", "width")
        self.fit_combo.addItem("适合整页", "page")
        self.quality_combo = QComboBox(); self.quality_combo.setFixedHeight(34)
        for q in QUALITY_OPTIONS:
            self.quality_combo.addItem(f"{q['title']}  ·  {q['badge']}", q["key"])
        grid2.addWidget(self._field("自动编译（停止输入约 1 秒后）", "保存并调用 TinyTeX 后台排版", self.auto_group), 0, 0)
        grid2.addWidget(self._field("启动时恢复上次工程", "关闭后每次启动回到欢迎页", self.restore_group), 0, 1)
        grid2.addWidget(self._field("恢复上次打开的标签", "重新打开上次工程中未关闭的文件", self.tabs_group), 1, 0)
        grid2.addWidget(self._field("预览默认适配方式", "工程在首次预览 PDF 时的缩放", self.fit_combo), 1, 1)
        grid2.addWidget(self._field("导出默认质量档位", "打开导出面板时预选的 PDF 质量", self.quality_combo), 2, 0)
        self.pv.addLayout(grid2)
        self.pv.addStretch(1)

        # footer: left reset
        self.reset_btn = QPushButton("恢复默认")
        self.reset_btn.setProperty("variant", "ghost"); self.reset_btn.setFixedHeight(36); self.reset_btn.setMinimumWidth(92); self.reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_btn.setToolTip("重置外观、编辑器与构建偏好；保留最近工程与窗口位置")
        self.reset_btn.clicked.connect(self._reset)
        self.footer.insertWidget(0, self.reset_btn)
        self.cancel_btn = self.add_footer_button("取消", "ghost", 88); self.cancel_btn.clicked.connect(self.reject)
        self.ok_btn = self.add_footer_button("保存设置", "primary", 132); self.ok_btn.clicked.connect(self._save)
        self._load_from_settings()

    # ---- small builders ----------------------------------------------------
    @staticmethod
    def _section(title: str, desc: str) -> QWidget:
        w = QWidget(); w.setMinimumWidth(0); w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        lay = QVBoxLayout(w); lay.setContentsMargins(0, 4, 0, 0); lay.setSpacing(1)
        t = QLabel(title); t.setStyleSheet(f"color: {theme.TEXT}; font-size: 13px; font-weight: 700;"); t.setMinimumWidth(0)
        d = QLabel(desc); d.setWordWrap(True); d.setMinimumWidth(0); d.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred); d.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        lay.addWidget(t); lay.addWidget(d)
        return w

    @staticmethod
    def _field(title: str, desc: str, control: QWidget) -> QFrame:
        f = QFrame(); f.setObjectName("Card"); f.setMinimumWidth(0); f.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        lay = QHBoxLayout(f); lay.setContentsMargins(14, 9, 14, 9); lay.setSpacing(10)
        col = QVBoxLayout(); col.setSpacing(2)
        t = QLabel(title); t.setWordWrap(True); t.setMinimumWidth(0); t.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred); t.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600; background: transparent; border: none;")
        d = QLabel(desc); d.setWordWrap(True); d.setMinimumWidth(0); d.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred); d.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; background: transparent; border: none;")
        col.addWidget(t); col.addWidget(d)
        if isinstance(control, QComboBox):
            control.ensurePolished()
            want = max(156, min(340, control.sizeHint().width() + 10))
            control.setMinimumWidth(want)
            control.setMaximumWidth(340)
            control.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        lay.addLayout(col, 1); lay.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)
        return f

    @staticmethod
    def _toggle(grid: QGridLayout, row: int, col: int, title: str, desc: str) -> ToggleSwitch:
        cell = QWidget()
        lay = QHBoxLayout(cell); lay.setContentsMargins(0, 1, 0, 1); lay.setSpacing(10)
        col_lay = QVBoxLayout(); col_lay.setSpacing(1)
        t = QLabel(title); t.setWordWrap(True); t.setMinimumWidth(0); t.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred); t.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600;")
        d = QLabel(desc); d.setWordWrap(True); d.setMinimumWidth(0); d.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred); d.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        col_lay.addWidget(t); col_lay.addWidget(d)
        sw = ToggleSwitch()
        lay.addLayout(col_lay, 1); lay.addWidget(sw, 0, Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(cell, row, col)
        return sw

    # ---- state -------------------------------------------------------------
    def _select_theme(self, key: str):
        for k, card in self.theme_cards.items():
            card.set_selected(k == key)
        self._pending_theme = key

    def _load_from_settings(self):
        s = self.settings
        key = s.get("theme", "crimson")
        self._pending_theme = key
        for k, card in self.theme_cards.items():
            card.set_selected(k == key)
        idx = self.font_size_combo.findData(int(s.get("editor_font_size", 14)))
        self.font_size_combo.setCurrentIndex(max(0, idx))
        idx = self.spacing_combo.findData(float(s.get("editor_line_spacing", 1.55)))
        if idx < 0:
            idx = self.spacing_combo.findData(1.55)
        self.spacing_combo.setCurrentIndex(max(0, idx))
        idx = self.family_combo.findData(s.get("editor_font_family", "Consolas"))
        self.family_combo.setCurrentIndex(max(0, idx))
        idx = self.tab_combo.findData(int(s.get("tab_width", 4)))
        self.tab_combo.setCurrentIndex(max(0, idx))
        self.line_toggle.setChecked(bool(s.get("show_line_numbers", True)))
        self.wrap_toggle.setChecked(bool(s.get("editor_wrap", True)))
        self.ws_toggle.setChecked(bool(s.get("show_whitespace", False)))
        self.cur_toggle.setChecked(bool(s.get("highlight_current_line", True)))
        self.pair_toggle.setChecked(bool(s.get("auto_pair", True)))
        self.comp_toggle.setChecked(bool(s.get("auto_complete", True)))
        self.auto_toggle.setChecked(bool(s.get("auto_compile", False)))
        self.restore_toggle.setChecked(bool(s.get("restore_last_project", True)))
        self.tabs_toggle.setChecked(bool(s.get("restore_tabs", True)))
        idx = self.fit_combo.findData(s.get("preview_fit_mode", "width")); self.fit_combo.setCurrentIndex(max(0, idx))
        idx = self.quality_combo.findData(s.get("export_quality", "lossless")); self.quality_combo.setCurrentIndex(max(0, idx))
        idx = self.lang_combo.findData(str(s.get("language", "zh"))); self.lang_combo.setCurrentIndex(max(0, idx))
        self.adaptive_toggle.setChecked(bool(s.get("adaptive_prefs", False)))
        self.auto_update_toggle.setChecked(bool(s.get("auto_update_check", True)))
        self.bug_capture_toggle.setChecked(bool(s.get("auto_bug_capture", True)))
        self._refresh_adaptive()

    def _refresh_adaptive(self):
        profile = adaptive_mod.AdaptiveProfile(self.settings)
        enabled = self.adaptive_toggle.isChecked()
        self.adaptive_status.setText(profile.summary(self.settings, enabled=enabled))
        suggestions = profile.suggestions(self.settings, enabled=enabled)
        self.adaptive_apply_btn.setEnabled(bool(enabled and suggestions))
        self.adaptive_clear_btn.setEnabled(profile.total_signals() > 0)
        self.adaptive_apply_btn.setToolTip("\n".join(
            f"{i18n.tr('建议')}{': ' if i18n.is_en() else '：'}{adaptive_mod.AdaptiveProfile.display_value(sg['kind'], sg['value'])}" for sg in suggestions
        ) if suggestions else i18n.tr("暂无可应用的偏好建议"))

    def _apply_adaptive_suggestions(self):
        profile = adaptive_mod.AdaptiveProfile(self.settings)
        suggestions = profile.suggestions(self.settings, enabled=self.adaptive_toggle.isChecked())
        for sg in suggestions:
            kind, val = sg["kind"], sg["value"]
            try:
                if kind == "theme":
                    if val in self.theme_cards:
                        self._select_theme(val)
                elif kind == "editor_font_size":
                    idx = self.font_size_combo.findData(int(val)); self.font_size_combo.setCurrentIndex(max(0, idx))
                elif kind == "editor_line_spacing":
                    idx = self.spacing_combo.findData(float(val))
                    if idx < 0:
                        idx = self.spacing_combo.findData(1.55)
                    self.spacing_combo.setCurrentIndex(max(0, idx))
                elif kind == "tab_width":
                    idx = self.tab_combo.findData(int(val)); self.tab_combo.setCurrentIndex(max(0, idx))
                elif kind == "export_quality":
                    idx = self.quality_combo.findData(str(val)); self.quality_combo.setCurrentIndex(max(0, idx))
                elif kind == "preview_fit_mode":
                    idx = self.fit_combo.findData(str(val)); self.fit_combo.setCurrentIndex(max(0, idx))
                elif kind == "auto_compile":
                    self.auto_toggle.setChecked(bool(val))
            except Exception:
                continue
        self._refresh_adaptive()

    def _clear_adaptive(self):
        try:
            adaptive_mod.AdaptiveProfile(self.settings).clear()
        except Exception:
            pass
        self._refresh_adaptive()

    def _backup_prefs(self):
        default = str(Path.home() / f"ChthollyTeX-preferences-{time.strftime('%Y%m%d')}.zip")
        path, _ = QFileDialog.getSaveFileName(self, "备份偏好设置", default, "ChthollyTeX Preferences (*.zip)")
        if not path:
            return
        try:
            target = self.settings.backup_preferences(dest=path, tag="manual")
            MessageDialog.notify(self, "偏好已备份", f"偏好设置已保存为：\n{target}\n\n更新或重装软件前备份一份，可随时在此恢复。", "success", "好的", None)
        except Exception as exc:
            MessageDialog.notify(self, "备份失败", f"无法写入备份文件：\n{exc}", "error", "好的", None)

    def _restore_prefs(self):
        path, _ = QFileDialog.getOpenFileName(self, "恢复偏好备份", str(Path.home()), "ChthollyTeX Preferences (*.zip)")
        if not path:
            return
        try:
            self.settings.restore_preferences(path)
            self._load_from_settings()
            MessageDialog.notify(self, "偏好已恢复", "已从备份恢复偏好设置与可选学习记录。\n点击「保存设置」应用并关闭。", "success", "好的", None)
        except Exception as exc:
            MessageDialog.notify(self, "恢复失败", f"该备份文件无法恢复：\n{exc}", "error", "好的", None)

    def _feedback_from_settings(self):
        dlg = FeedbackDialog(self, feedback.build_report("manual", "用户手动反馈：请在下方补充问题描述", "（请描述复现步骤、期望结果与实际结果）"))
        dlg.exec()

    def _reset(self):
        self.settings.reset_defaults()
        try:
            adaptive_mod.AdaptiveProfile(self.settings).clear()
        except Exception:
            pass
        self._load_from_settings()

    def _save(self):
        s = self.settings
        watched = ("theme", "editor_font_size", "editor_line_spacing", "tab_width",
                   "export_quality", "preview_fit_mode", "auto_compile")
        old_vals = {k: s.get(k, None) for k in watched}
        s.set("theme", self._pending_theme, save=False)
        s.set("editor_font_size", int(self.font_size_combo.currentData()), save=False)
        s.set("editor_line_spacing", float(self.spacing_combo.currentData()), save=False)
        s.set("editor_font_family", str(self.family_combo.currentData()), save=False)
        s.set("tab_width", int(self.tab_combo.currentData()), save=False)
        s.set("show_line_numbers", self.line_toggle.isChecked(), save=False)
        s.set("editor_wrap", self.wrap_toggle.isChecked(), save=False)
        s.set("show_whitespace", self.ws_toggle.isChecked(), save=False)
        s.set("highlight_current_line", self.cur_toggle.isChecked(), save=False)
        s.set("auto_pair", self.pair_toggle.isChecked(), save=False)
        s.set("auto_complete", self.comp_toggle.isChecked(), save=False)
        s.set("auto_compile", self.auto_toggle.isChecked(), save=False)
        s.set("restore_last_project", self.restore_toggle.isChecked(), save=False)
        s.set("restore_tabs", self.tabs_toggle.isChecked(), save=False)
        s.set("preview_fit_mode", str(self.fit_combo.currentData()), save=False)
        s.set("export_quality", str(self.quality_combo.currentData()), save=False)
        s.set("language", str(self.lang_combo.currentData() or "zh"), save=False)
        s.set("adaptive_prefs", bool(self.adaptive_toggle.isChecked()), save=False)
        s.set("auto_update_check", bool(self.auto_update_toggle.isChecked()), save=False)
        s.set("auto_bug_capture", bool(self.bug_capture_toggle.isChecked()), save=False)
        s.save()
        try:
            profile = adaptive_mod.AdaptiveProfile(s)
            if not bool(s.get("adaptive_prefs", False)):
                profile.clear()
            else:
                for k in watched:
                    new_val = s.get(k, None)
                    if old_vals.get(k) != new_val:
                        profile.record(k, new_val)
        except Exception:
            pass
        self.accept()


# ---------------------------------------------------------------------------
# Quick open, command palette, project search
# ---------------------------------------------------------------------------
class _RowDelegate(QStyledItemDelegate):
    def __init__(self, parent=None, accent_key: str | None = None):
        super().__init__(parent)
        self.accent_key = accent_key

    def sizeHint(self, option, index):
        return QSize(480, 34)

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = option.rect.adjusted(5, 2, -5, -2)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hover = bool(option.state & QStyle.StateFlag.State_MouseOver)
        if selected:
            painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(QColor(theme.ACCENT)); painter.setOpacity(0.20); painter.drawRoundedRect(rect, 7, 7); painter.setOpacity(1.0)
        elif hover:
            painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(theme.overlay_qcolor(0.045)); painter.drawRoundedRect(rect, 7, 7)
        title = i18n.tr(index.data(Qt.ItemDataRole.UserRole + 1) or "")
        sub = i18n.tr(index.data(Qt.ItemDataRole.UserRole + 2) or "")
        hint = index.data(Qt.ItemDataRole.UserRole + 3) or ""
        painter.setFont(theme.ui_font(12, 600 if selected else 500))
        painter.setPen(QColor(theme.TEXT if selected else theme.TEXT2))
        painter.drawText(QRect(rect.left() + 10, rect.top(), rect.width() - 120, rect.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, title)
        if sub:
            painter.setFont(theme.ui_font(10))
            painter.setPen(QColor(theme.MUTED))
            painter.drawText(QRect(rect.left() + 10, rect.top(), rect.width() - 122, rect.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, sub)
        if hint:
            painter.setFont(theme.mono_font(10, 500))
            painter.setPen(QColor(theme.ACCENT_HOVER if selected else theme.MUTED))
            painter.drawText(QRect(rect.right() - 112, rect.top(), 102, rect.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, hint)
        painter.restore()


class _SearchListDialog(BaseDialog):
    def __init__(self, parent, title: str, subtitle: str, icon_name: str, placeholder: str, width: int = 600):
        super().__init__(parent, width=width, title=title, subtitle=subtitle, icon_name=icon_name)
        self.search = QLineEdit(); self.search.setPlaceholderText(placeholder); self.search.setFixedHeight(40)
        self.body.addWidget(self.search)
        self.list = QListWidget()
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setMouseTracking(True)
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setStyleSheet(f"QListWidget {{ background: {theme.INPUT_BG}; border: 1px solid {theme.BORDER}; border-radius: 10px; padding: 5px; outline: none; }} QListWidget::item {{ border: none; }}")
        self.list.setItemDelegate(_RowDelegate(self.list))
        self.list.setFixedHeight(326)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.body.addWidget(self.list)
        self.footer_container.hide()
        self.search.textChanged.connect(self._filter)
        self.search.returnPressed.connect(self._accept_current)
        self.search.installEventFilter(self)
        self.list.itemDoubleClicked.connect(lambda _i: self._accept_current())
        self._all: list[dict] = []
        self.selected: dict | None = None
        QTimer.singleShot(50, self.search.setFocus)

    def set_items(self, items: list[dict]):
        self._all = items
        self._filter(self.search.text())

    def _filter(self, text: str):
        q = text.strip().lower()
        self.list.clear()
        shown = 0
        for it in self._all:
            hay = " ".join(str(x) for x in (
                it.get("search") or "",
                it.get("title", ""), i18n.tr(it.get("title", "")),
                it.get("sub", ""), i18n.tr(it.get("sub", "")),
                it.get("keywords", ""),
            )).lower()
            if q and q not in hay:
                continue
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, it)
            item.setData(Qt.ItemDataRole.UserRole + 1, it.get("title", ""))
            item.setData(Qt.ItemDataRole.UserRole + 2, it.get("sub", ""))
            item.setData(Qt.ItemDataRole.UserRole + 3, it.get("hint", ""))
            self.list.addItem(item)
            shown += 1
            if shown >= 120:
                break
        if self.list.count():
            self.list.setCurrentRow(0)

    def _accept_current(self):
        item = self.list.currentItem()
        if item is None:
            return
        self.selected = item.data(Qt.ItemDataRole.UserRole)
        self.accept()

    def eventFilter(self, obj, event):
        if obj is self.search and event.type() == QEvent.Type.KeyPress:
            key = event.key()
            if key in (Qt.Key.Key_Down, Qt.Key.Key_Up):
                row = self.list.currentRow()
                row = row + 1 if key == Qt.Key.Key_Down else row - 1
                if 0 <= row < self.list.count():
                    self.list.setCurrentRow(row)
                    self.list.scrollToItem(self.list.currentItem())
                return True
            if key in (Qt.Key.Key_PageDown, Qt.Key.Key_PageUp):
                row = self.list.currentRow() + (7 if key == Qt.Key.Key_PageDown else -7)
                row = max(0, min(self.list.count() - 1, row))
                if row >= 0:
                    self.list.setCurrentRow(row)
                return True
        return super().eventFilter(obj, event)


class QuickOpenDialog(_SearchListDialog):
    def __init__(self, parent, project):
        super().__init__(parent, "快速打开", "输入文件名或路径片段，回车即可打开", "search", "筛选工程内的文本文件…")
        items = []
        for rel in project.list_text_files():
            name = Path(rel).name
            items.append({"title": name, "sub": rel if rel != name else "工程根目录", "search": rel, "rel": rel})
        self.set_items(items)


class CommandPalette(_SearchListDialog):
    def __init__(self, parent, commands: list[dict]):
        super().__init__(parent, "命令面板", "搜索并执行操作，像使用专业排版工具一样高效", "command", "输入命令名称，例如：编译、导出、主题、诊断…", width=620)
        items = []
        ordered = sorted(enumerate(commands), key=lambda pair: (-int(pair[1].get("adaptive_count", 0) or 0), pair[0]))
        for _idx, c in ordered:
            cnt = int(c.get("adaptive_count", 0) or 0)
            base_title = i18n.tr(c["title"]) if i18n.is_en() else c["title"]
            title = ("★ " if cnt > 0 else "") + base_title
            group = (("Common · " if i18n.is_en() else "常用 · ") + i18n.tr(c.get("group", ""))) if cnt > 0 else c.get("group", "")
            payload = dict(c.get("command") or {}) if isinstance(c.get("command"), dict) else {}
            payload.setdefault("key", c.get("key", ""))
            payload.setdefault("record", c.get("record", True))
            payload.setdefault("title", c["title"])
            items.append({"title": title, "sub": group, "hint": c.get("shortcut", ""),
                          "search": c["title"] + " " + base_title + " " + c.get("group", "") + " " + c.get("keywords", "") + (" 常用" if cnt > 0 else ""),
                          "keywords": c.get("keywords", ""), "command": payload})
        self.set_items(items)

    def _accept_current(self):
        item = self.list.currentItem()
        if item is None:
            return
        data = item.data(Qt.ItemDataRole.UserRole)
        self.selected = data
        self.accept()


class ProjectSearchDialog(BaseDialog):
    """Search all text files of the current project with jump-to-hit results."""

    def __init__(self, parent, project):
        super().__init__(parent, width=780, title="全工程搜索", subtitle="在所有 .tex / .bib / .sty / .cls / .txt 文件中检索；双击结果跳转并高亮", icon_name="search")
        self.project = project
        self.selected_match: dict | None = None
        self._matches: list[dict] = []

        row = QHBoxLayout(); row.setSpacing(8)
        self.search = QLineEdit(); self.search.setPlaceholderText("输入要搜索的文本，回车打开第一条结果…"); self.search.setFixedHeight(40)
        row.addWidget(self.search, 1)
        self.case_cb = QCheckBox("区分大小写"); row.addWidget(self.case_cb)
        self.regex_cb = QCheckBox("正则"); row.addWidget(self.regex_cb)
        self.body.addLayout(row)

        self.info = QLabel("输入关键词开始搜索整个工程（最多显示 500 条匹配）")
        self.info.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        self.body.addWidget(self.info)

        self.list = QListWidget()
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setFont(theme.mono_font(11))
        self.list.setStyleSheet(
            f"QListWidget {{ background: {theme.INPUT_BG}; border: 1px solid {theme.BORDER}; border-radius: 10px; padding: 6px; outline: none; }}"
            f"QListWidget::item {{ padding: 6px 8px; border-radius: 6px; color: {theme.TEXT2}; }}"
            f"QListWidget::item:hover {{ background: {theme.rgba(0.045)}; }}"
            f"QListWidget::item:selected {{ background: {_tint(theme.ACCENT, 0.16)}; color: {theme.TEXT}; }}"
        )
        self.list.setFixedHeight(360)
        self.list.itemDoubleClicked.connect(lambda _i: self._accept_current())
        self.body.addWidget(self.list)

        self.cancel_btn = self.add_footer_button("关闭", "ghost", 88); self.cancel_btn.clicked.connect(self.reject)
        self.search.textChanged.connect(self._schedule)
        self.search.returnPressed.connect(self._accept_current)
        self.case_cb.toggled.connect(lambda _v: self._schedule())
        self.regex_cb.toggled.connect(lambda _v: self._schedule())
        self._timer = QTimer(self); self._timer.setSingleShot(True); self._timer.setInterval(200)
        self._timer.timeout.connect(self._run_search)
        self.search.installEventFilter(self)
        QTimer.singleShot(60, self.search.setFocus)

    def eventFilter(self, obj, event):
        if obj is self.search and event.type() == QEvent.Type.KeyPress:
            key = event.key()
            if key in (Qt.Key.Key_Down, Qt.Key.Key_Up):
                row = self.list.currentRow()
                row = row + 1 if key == Qt.Key.Key_Down else row - 1
                if 0 <= row < self.list.count():
                    self.list.setCurrentRow(row)
                    self.list.scrollToItem(self.list.currentItem())
                return True
        return super().eventFilter(obj, event)

    def _schedule(self):
        self._timer.start()

    def _run_search(self):
        self._timer.stop()
        query = self.search.text().strip()
        self.list.clear()
        self._matches = []
        if not query:
            self.info.setText("输入关键词开始搜索整个工程（最多显示 500 条匹配）")
            return
        flags = 0 if self.case_cb.isChecked() else re.IGNORECASE
        pattern = query if self.regex_cb.isChecked() else re.escape(query)
        try:
            rx = re.compile(pattern, flags)
        except re.error as exc:
            self.info.setText(i18n.tr(f"正则表达式有误：{exc}"))
            return
        total = 0
        files_scanned = 0
        truncated = False
        for rel in self.project.list_text_files():
            p = self.project.root / rel
            try:
                if p.stat().st_size > 3 * 1024 * 1024:
                    continue
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            files_scanned += 1
            for lineno, line in enumerate(text.splitlines(), start=1):
                m = rx.search(line)
                if not m:
                    continue
                total += 1
                if len(self._matches) >= 500:
                    truncated = True
                    break
                match = {"file": str(p), "rel": rel, "line": lineno, "col": m.start() + 1, "length": max(1, m.end() - m.start()), "text": line.strip()[:120]}
                self._matches.append(match)
                prefix = f"{rel}:{lineno}"
                snippet = line.strip()
                if len(snippet) > 150:
                    snippet = snippet[:150] + "…"
                item = QListWidgetItem(f"{prefix}   │  {snippet}")
                item.setData(Qt.ItemDataRole.UserRole, match)
                item.setToolTip(f"{rel}:{lineno}:{m.start() + 1}\n{snippet}")
                self.list.addItem(item)
            if truncated:
                break
        if truncated:
            self.info.setText(i18n.tr(f"已显示前 500 条结果（匹配数超过上限）· 扫描 {files_scanned} 个文件"))
        elif total:
            self.info.setText(i18n.tr(f"共找到 {total} 处匹配 · 扫描 {files_scanned} 个文件 · 双击或回车跳转"))
            self.list.setCurrentRow(0)
        else:
            self.info.setText(i18n.tr(f"未找到匹配项 · 已扫描 {files_scanned} 个文件"))

    def _accept_current(self):
        self._run_search()
        item = self.list.currentItem()
        if item is None and self.list.count() > 0:
            self.list.setCurrentRow(0)
            item = self.list.currentItem()
        if item is None:
            return
        self.selected_match = item.data(Qt.ItemDataRole.UserRole)
        self.accept()


# ---------------------------------------------------------------------------
# Shortcuts
# ---------------------------------------------------------------------------
SHORTCUT_SECTIONS: list[tuple[str, list[tuple[str, str]]]] = [
    ("文件与工程", [
        ("新建工程", "Ctrl + N"), ("打开工程文件夹", "Ctrl + O"), ("打开 .tex 文件", "Ctrl + Shift + O"),
        ("保存当前文件", "Ctrl + S"), ("另存为", "Ctrl + Shift + S"), ("全部保存", "Ctrl + Alt + S"),
        ("关闭当前标签", "Ctrl + W"), ("快速打开文件", "Ctrl + P"), ("命令面板", "Ctrl + Shift + P"),
    ]),
    ("编辑与导航", [
        ("撤销 / 重做", "Ctrl + Z / Ctrl + Y"), ("查找", "Ctrl + F"), ("查找与替换", "Ctrl + H"),
        ("全工程搜索", "Ctrl + Shift + F"), ("跳转到行", "Ctrl + G"), ("切换行注释", "Ctrl + /"),
        ("加粗 / 斜体 / 下划线", "Ctrl + B / I / U"), ("自动补全", "Ctrl + Space"),
        ("缩进 / 反缩进", "Tab / Shift + Tab"), ("复制当前行", "Ctrl + D"), ("上移 / 下移行", "Alt + ↑ / ↓"),
        ("删除当前行", "Ctrl + Shift + K"), ("选中当前行", "Ctrl + L"),
        ("规则化全文 / 所选结构", "Ctrl + Shift + L / 右键菜单"),
    ]),
    ("构建与导出", [
        ("编译 PDF", "Ctrl + Enter"), ("编译 PDF（备用）", "F5"), ("导出 PDF", "Ctrl + Shift + E"),
        ("停止编译", "命令面板"), ("清理辅助文件", "命令面板"), ("切换自动编译", "预览工具栏「自动」"),
    ]),
    ("视图与预览", [
        ("切换侧栏", "Ctrl + 1"), ("切换预览", "Ctrl + 2"), ("切换编译日志", "Ctrl + J"),
        ("放大预览", "Ctrl + ="), ("缩小预览", "Ctrl + -"), ("重置预览缩放", "Ctrl + 0"),
    ]),
    ("帮助与应用", [
        ("快捷键与帮助中心", "F1"), ("功能说明搜索", "F1 或命令面板"), ("偏好设置", "Ctrl + ,"),
        ("关于 ChthollyTeX", "命令面板"), ("切换主题", "偏好设置 / 命令面板"), ("退出", "Alt + F4"),
    ]),
]


SHORTCUT_SECTIONS_EN: list[tuple[str, list[tuple[str, str]]]] = [
    ("File & Project", [
        ("New project", "Ctrl + N"), ("Open project folder", "Ctrl + O"), ("Open .tex file", "Ctrl + Shift + O"),
        ("Save current file", "Ctrl + S"), ("Save as", "Ctrl + Shift + S"), ("Save all", "Ctrl + Alt + S"),
        ("Close current tab", "Ctrl + W"), ("Quick open file", "Ctrl + P"), ("Command palette", "Ctrl + Shift + P"),
    ]),
    ("Editing & Navigation", [
        ("Undo / Redo", "Ctrl + Z / Ctrl + Y"), ("Find", "Ctrl + F"), ("Find & replace", "Ctrl + H"),
        ("Search project", "Ctrl + Shift + F"), ("Go to line", "Ctrl + G"), ("Toggle line comment", "Ctrl + /"),
        ("Bold / Italic / Underline", "Ctrl + B / I / U"), ("Trigger completion", "Ctrl + Space"),
        ("Indent / Unindent", "Tab / Shift + Tab"), ("Duplicate line", "Ctrl + D"), ("Move line up / down", "Alt + ↑ / ↓"),
        ("Delete line", "Ctrl + Shift + K"), ("Select line", "Ctrl + L"),
        ("Regularize document / selection", "Ctrl + Shift + L / context menu"),
    ]),
    ("Build & Export", [
        ("Compile PDF", "Ctrl + Enter"), ("Compile PDF (alternate)", "F5"), ("Export PDF", "Ctrl + Shift + E"),
        ("Stop build", "Command Palette"), ("Clean auxiliary files", "Command Palette"), ("Toggle auto compile", "Preview toolbar · Auto"),
    ]),
    ("View & Preview", [
        ("Toggle sidebar", "Ctrl + 1"), ("Toggle preview", "Ctrl + 2"), ("Toggle build log", "Ctrl + J"),
        ("Zoom in preview", "Ctrl + ="), ("Zoom out preview", "Ctrl + -"), ("Reset preview zoom", "Ctrl + 0"),
    ]),
    ("Help & Application", [
        ("Shortcuts & Help Centre", "F1"), ("Search feature guides", "F1 or Command Palette"), ("Preferences", "Ctrl + ,"),
        ("About ChthollyTeX", "Command Palette"), ("Switch theme", "Preferences / Command Palette"), ("Quit", "Alt + F4"),
    ]),
]


# ---------------------------------------------------------------------------
# Build failure popup
# ---------------------------------------------------------------------------
class BuildErrorDialog(BaseDialog):
    """Compact build-failure popup with one-click jump and fix hints."""

    def __init__(self, parent, issues: list[dict], diagnosis: list[dict] | None = None):
        super().__init__(parent, width=680, title="编译未通过", subtitle="错误已定位；点击任意条目即可跳转到源码并闪烁高亮，同时给出修正建议",
                         icon_name="x-circle", accent=theme.RED)
        self.selected_issue: dict | None = None
        self.action = ""
        errors = [i for i in issues if i.get("severity") == "error"]
        if not errors:
            errors = list(issues[:4])
        self._errors = errors[:6]

        summary = QLabel(f"共 {len(errors)} 个错误，以下列出前 {len(self._errors)} 条。")
        summary.setStyleSheet(f"color: {theme.TEXT2}; font-size: 12px;")
        self.body.addWidget(summary)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFixedHeight(min(330, 106 * len(self._errors) + 8))
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; } QScrollArea > QWidget > QWidget { background: transparent; }")
        panel = QWidget()
        pl = QVBoxLayout(panel); pl.setContentsMargins(0, 0, 6, 2); pl.setSpacing(8)
        for idx, issue in enumerate(self._errors):
            card = QFrame()
            card.setStyleSheet(
                f"QFrame {{ background: {theme.DANGER_BG}; border: 1px solid {_tint(theme.RED, 0.28)}; border-radius: 10px; }}"
                f"QLabel {{ background: transparent; border: none; }}"
            )
            cl = QVBoxLayout(card); cl.setContentsMargins(12, 9, 10, 10); cl.setSpacing(4)
            line = int(issue.get("line", 0) or 0)
            fname = Path(str(issue.get("file", "") or "")).name or "main.tex"
            head = QHBoxLayout(); head.setSpacing(8)
            where = QLabel(f"第 {line} 行 · {fname}" if line > 0 else f"{fname} · 未给出精确行号")
            where.setStyleSheet(f"color: {theme.RED}; font-size: 11px; font-weight: 700;")
            head.addWidget(where); head.addStretch(1)
            if line > 0:
                jump = QPushButton("跳转并高亮")
                jump.setProperty("variant", "secondary")
                jump.setFixedHeight(28); jump.setCursor(Qt.CursorShape.PointingHandCursor)
                jump.setStyleSheet(f"QPushButton {{ font-size: 11px; padding: 0 10px; color: {theme.RED}; border-color: {_tint(theme.RED, 0.35)}; }}")
                jump.clicked.connect(lambda _=False, it=issue: self._pick(it))
                head.addWidget(jump)
            cl.addLayout(head)
            title = QLabel(i18n.tr(str(issue.get("title") or issue.get("message") or "LaTeX 错误")))
            title.setWordWrap(True)
            title.setStyleSheet(f"color: {theme.TEXT}; font-size: 12.5px; font-weight: 600;")
            cl.addWidget(title)
            hint = str(issue.get("hint") or "").strip()
            if hint:
                hl = QLabel(i18n.tr("修正建议：") + i18n.tr(hint))
                hl.setWordWrap(True)
                hl.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11.5px;")
                cl.addWidget(hl)
            if line <= 0:
                cl.setEnabled(True)
            pl.addWidget(card)
        pl.addStretch(1)
        scroll.setWidget(panel)
        self.body.addWidget(scroll)

        if diagnosis:
            first = diagnosis[0]
            tip = QFrame()
            tip.setStyleSheet(f"QFrame {{ background: {theme.rgba(0.035)}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 10px; }} QLabel {{ background: transparent; border: none; }}")
            tl = QVBoxLayout(tip); tl.setContentsMargins(12, 8, 12, 9); tl.setSpacing(3)
            t1 = QLabel(i18n.tr("自动诊断") + " · " + i18n.tr(str(first.get("title", ""))))
            t1.setWordWrap(True)
            t1.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600;")
            t2 = QLabel(i18n.tr(str(first.get("detail", ""))))
            t2.setWordWrap(True)
            t2.setStyleSheet(f"color: {theme.MUTED}; font-size: 11.5px;")
            tl.addWidget(t1); tl.addWidget(t2)
            self.body.addWidget(tip)

        close_btn = self.add_footer_button("先关闭", "ghost", 82)
        close_btn.clicked.connect(self.reject)
        feedback_btn = self.add_footer_button("反馈此问题", "ghost", 104)
        feedback_btn.clicked.connect(self._show_feedback)
        log_btn = self.add_footer_button("查看完整诊断日志", "secondary", 142)
        log_btn.clicked.connect(self._show_log)
        self.ok_btn = self.add_footer_button("定位第一处错误", "primary", 138)
        self.ok_btn.setIcon(icon("search", theme.PRIMARY_TEXT, 15))
        self.ok_btn.setEnabled(bool(self._errors))
        self.ok_btn.clicked.connect(lambda: self._pick(self._errors[0]) if self._errors else None)

    def _show_feedback(self):
        self.action = "feedback"
        self.accept()

    def _pick(self, issue: dict):
        self.selected_issue = issue
        self.action = "locate"
        self.accept()

    def _show_log(self):
        self.action = "log"
        self.accept()


class ShortcutsDialog(BaseDialog):
    def __init__(self, parent):
        super().__init__(parent, width=760, title="快捷键与功能速查", subtitle="按分类检索全部键盘快捷键；F1 可随时打开功能说明与帮助中心", icon_name="command")
        self.search = QLineEdit(); self.search.setPlaceholderText("搜索功能名称或按键，例如：编译 / Ctrl + G / 导出…"); self.search.setFixedHeight(40)
        self.body.addWidget(self.search)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setFixedHeight(430)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("QScrollArea { background: transparent; border: none; } QScrollArea > QWidget > QWidget { background: transparent; }")
        self.content = QWidget()
        self.scroll.setWidget(self.content)
        self.body.addWidget(self.scroll)
        self.footer_container.hide()
        self.closed_btn = self.add_footer_button("关闭", "primary", 104); self.closed_btn.clicked.connect(self.accept)
        self.footer_container.show()
        self.count_label = QLabel("")
        self.count_label.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        self.search.textChanged.connect(self._rebuild)
        self._rebuild()
        QTimer.singleShot(60, self.search.setFocus)

    def _rebuild(self):
        while self.content.layout() is not None:
            old = self.content.layout()
            QWidget().setLayout(old)
            break
        lay = QVBoxLayout(self.content); lay.setContentsMargins(0, 0, 8, 0); lay.setSpacing(12)
        q = self.search.text().strip().lower()
        shown = 0
        zh_map = {cat: rows for cat, rows in SHORTCUT_SECTIONS}
        sections = SHORTCUT_SECTIONS_EN if i18n.is_en() else SHORTCUT_SECTIONS
        for cat, rows in sections:
            zh_rows = zh_map.get(cat, [])
            filtered = []
            for idx, (n, k) in enumerate(rows):
                zh_name = zh_rows[idx][0] if idx < len(zh_rows) else ""
                hay = f"{n} {zh_name} {cat} {k}".lower()
                if not q or q in hay:
                    filtered.append((n, k))
            if not filtered:
                continue
            sec = QLabel(cat); sec.setStyleSheet(f"color: {theme.ACCENT_HOVER}; font-size: 11px; font-weight: 700; letter-spacing: 1px;")
            lay.addWidget(sec)
            card = QFrame(); card.setObjectName("Card")
            grid = QGridLayout(card); grid.setContentsMargins(14, 10, 14, 10); grid.setHorizontalSpacing(16); grid.setVerticalSpacing(7)
            half = (len(filtered) + 1) // 2
            for i, (name, keys) in enumerate(filtered):
                col = 0 if i < half else 1
                row = i if i < half else i - half
                n = QLabel(name); n.setStyleSheet(f"color: {theme.TEXT2}; font-size: 12px; background: transparent;")
                k = QLabel(keys); k.setFont(theme.mono_font(10, 500)); k.setStyleSheet(f"color: {theme.TEXT}; background: {theme.rgba(0.045)}; border: 1px solid {theme.BORDER}; border-radius: 6px; padding: 3px 7px;")
                k.setAlignment(Qt.AlignmentFlag.AlignCenter)
                cell = QWidget(); cl = QHBoxLayout(cell); cl.setContentsMargins(0, 0, 0, 0); cl.setSpacing(8)
                cl.addWidget(n, 1); cl.addWidget(k, 0, Qt.AlignmentFlag.AlignRight)
                grid.addWidget(cell, row, col)
            grid.setColumnStretch(0, 1); grid.setColumnStretch(1, 1)
            lay.addWidget(card)
            shown += len(filtered)
        if shown == 0:
            empty = QLabel("没有找到匹配的快捷键。试试更短的关键词，或按 F1 打开功能说明与帮助中心。")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter); empty.setStyleSheet(f"color: {theme.MUTED}; font-size: 12px; padding: 40px;")
            lay.addWidget(empty)
        lay.addStretch(1)


# ---------------------------------------------------------------------------
# Help centre
# ---------------------------------------------------------------------------
class HelpCenterDialog(BaseDialog):
    def __init__(self, parent, initial_category: str = "", initial_query: str = ""):
        super().__init__(parent, width=980, title="功能说明与帮助中心", subtitle="离线搜索全部功能、快捷键与错误排查指南；选中条目可查看说明或直接执行", icon_name="book")
        self.selected_command: str | None = None
        self._current_topic: dict | None = None
        self._category = i18n.tr("全部主题")

        self.search = QLineEdit(); self.search.setPlaceholderText("搜索功能、快捷键或报错关键词，例如：报错 定位 / Ctrl + D / 导出无损 / 主题…")
        self.search.setFixedHeight(40)
        self.search.setClearButtonEnabled(True)
        self.body.addWidget(self.search)

        cols = QHBoxLayout(); cols.setSpacing(10)
        # categories
        self.cats = QListWidget()
        self.cats.setFixedWidth(142)
        self.cats.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.cats.setFrameShape(QFrame.Shape.NoFrame)
        self.cats.setStyleSheet(
            f"QListWidget {{ background: {theme.INPUT_BG}; border: 1px solid {theme.BORDER}; border-radius: 10px; padding: 6px; outline: none; }}"
            f"QListWidget::item {{ height: 32px; padding-left: 8px; border-radius: 6px; color: {theme.TEXT2}; font-size: 12px; }}"
            f"QListWidget::item:hover {{ background: {theme.rgba(0.045)}; }}"
            f"QListWidget::item:selected {{ background: {_tint(theme.ACCENT, 0.18)}; color: {theme.TEXT}; font-weight: 600; }}"
        )
        for name in [i18n.tr("全部主题")] + get_help_categories():
            self.cats.addItem(name)
        self.cats.setCurrentRow(0)
        cols.addWidget(self.cats)

        # topic list
        self.topics = QListWidget()
        self.topics.setFixedWidth(232)
        self.topics.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.topics.setFrameShape(QFrame.Shape.NoFrame)
        self.topics.setWordWrap(True)
        self.topics.setStyleSheet(
            f"QListWidget {{ background: {theme.INPUT_BG}; border: 1px solid {theme.BORDER}; border-radius: 10px; padding: 6px; outline: none; }}"
            f"QListWidget::item {{ padding: 7px 8px; border-radius: 6px; color: {theme.TEXT2}; font-size: 12px; }}"
            f"QListWidget::item:hover {{ background: {theme.rgba(0.045)}; }}"
            f"QListWidget::item:selected {{ background: {_tint(theme.ACCENT, 0.18)}; color: {theme.TEXT}; }}"
        )
        cols.addWidget(self.topics)

        # detail card
        card = QFrame(); card.setObjectName("Card")
        card.setStyleSheet(f"QFrame#Card {{ background: {theme.rgba(0.03)}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 12px; }}")
        dl = QVBoxLayout(card); dl.setContentsMargins(18, 14, 16, 12); dl.setSpacing(8)
        self.detail_cat = QLabel(""); self.detail_cat.setFont(theme.mono_font(9, 600)); self.detail_cat.setStyleSheet(f"color: {theme.ACCENT_HOVER}; background: transparent;")
        dl.addWidget(self.detail_cat)
        self.detail_title = QLabel("请选择一个主题"); self.detail_title.setWordWrap(True); self.detail_title.setStyleSheet(f"color: {theme.TEXT}; font-size: 17px; font-weight: 700; background: transparent;")
        dl.addWidget(self.detail_title)
        self.detail_browser = QTextBrowser()
        self.detail_browser.setFrameShape(QFrame.Shape.NoFrame)
        self.detail_browser.setOpenExternalLinks(False)
        self.detail_browser.setStyleSheet(f"QTextBrowser {{ background: transparent; border: none; color: {theme.TEXT2}; font-size: 13px; }}")
        dl.addWidget(self.detail_browser, 1)
        foot_row = QHBoxLayout(); foot_row.setSpacing(8)
        self.detail_hint = QLabel(""); self.detail_hint.setFont(theme.mono_font(10, 500)); self.detail_hint.setStyleSheet(f"color: {theme.MUTED}; background: transparent;")
        foot_row.addWidget(self.detail_hint, 1)
        self.run_btn = QPushButton("执行此操作"); self.run_btn.setProperty("variant", "primary"); self.run_btn.setFixedHeight(32); self.run_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_btn.setStyleSheet("padding: 0 14px; min-height: 32px;")
        self.run_btn.clicked.connect(self._run_current)
        foot_row.addWidget(self.run_btn)
        dl.addLayout(foot_row)
        cols.addWidget(card, 1)
        self.body.addLayout(cols, 1)

        self.cancel_btn = self.add_footer_button("关闭", "ghost", 88); self.cancel_btn.clicked.connect(self.reject)
        self.ok_btn = self.add_footer_button("快捷键速查", "secondary", 170 if i18n.is_en() else 132); self.ok_btn.clicked.connect(self._open_shortcuts)

        self.search.textChanged.connect(self._refresh_topics)
        self.cats.currentRowChanged.connect(self._on_cat)
        self.topics.currentRowChanged.connect(self._on_topic)
        if initial_category:
            for i in range(self.cats.count()):
                if self.cats.item(i).text() == initial_category:
                    self.cats.setCurrentRow(i)
                    break
        if initial_query:
            self.search.setText(initial_query)
        self._refresh_topics()
        QTimer.singleShot(60, self.search.setFocus)

    def _open_shortcuts(self):
        self.accept()
        self.selected_command = "shortcuts"

    def _on_cat(self, row: int):
        self._category = self.cats.item(row).text() if row >= 0 else i18n.tr("全部主题")
        self._refresh_topics()

    def _filtered_topics(self) -> list[dict]:
        q = self.search.text().strip().lower()
        out = []
        all_label = i18n.tr("全部主题")
        for t in get_help_topics():
            if self._category != all_label and t["cat"] != self._category:
                continue
            if q:
                hay = f"{t['title']} {t['cat']} {t.get('keywords', '')} {t.get('body', '')}".lower()
                if q not in hay:
                    continue
            out.append(t)
        return out

    def _refresh_topics(self, *_args):
        self.topics.blockSignals(True)
        self.topics.clear()
        for t in self._filtered_topics():
            item = QListWidgetItem(t["title"])
            item.setData(Qt.ItemDataRole.UserRole, t)
            item.setToolTip(f"{t['cat']} · {t['title']}")
            self.topics.addItem(item)
        self.topics.blockSignals(False)
        if self.topics.count():
            self.topics.setCurrentRow(0)
            self._show_topic(self.topics.item(0).data(Qt.ItemDataRole.UserRole))
        else:
            self._current_topic = None
            self.detail_cat.setText("NO RESULTS")
            self.detail_title.setText(i18n.tr("没有找到匹配的条目"))
            self.detail_browser.setHtml(f"<p style='color:{theme.MUTED}; font-size:13px;'>{html.escape(i18n.tr('请尝试更短的关键词，切换左侧分类为「全部主题」，或查阅快捷键速查。'))}</p>")
            self.detail_hint.setText("")
            self.run_btn.hide()

    def _on_topic(self, row: int):
        if row < 0:
            return
        item = self.topics.item(row)
        if item is not None:
            self._show_topic(item.data(Qt.ItemDataRole.UserRole))

    def _show_topic(self, topic: dict | None):
        self._current_topic = topic
        if not topic:
            return
        self.detail_cat.setText(topic["cat"].upper())
        self.detail_title.setText(topic["title"])
        paras = [p for p in topic.get("body", "").split("\n\n")]
        parts = []
        for p in paras:
            safe = html.escape(p).replace("\n", "<br>")
            parts.append(f"<p style='margin:0 0 10px 0; line-height:165%; color:{theme.TEXT2}; font-size:13px;'>{safe}</p>")
        self.detail_browser.setHtml("".join(parts))
        self.detail_browser.verticalScrollBar().setValue(0)
        cmd = topic.get("command", "")
        if cmd == "shortcuts":
            self.detail_hint.setText(i18n.tr("快捷键全表可在此页底部按钮打开"))
        elif cmd:
            self.detail_hint.setText(i18n.tr("可直接执行 · 也可以关闭帮助后在界面中操作"))
        else:
            self.detail_hint.setText("")
        self.run_btn.setVisible(bool(cmd))
        self.run_btn.setText(i18n.tr("打开快捷键速查") if cmd == "shortcuts" else i18n.tr("执行此操作"))

    def _run_current(self):
        if not self._current_topic:
            return
        cmd = self._current_topic.get("command")
        if not cmd:
            return
        self.selected_command = cmd
        self.accept()


# ---------------------------------------------------------------------------
# About
# ---------------------------------------------------------------------------
class FeedbackDialog(BaseDialog):
    """Preview a locally captured bug report and deliver it directly over HTTPS."""

    def __init__(self, parent=None, report: dict | None = None, pending: bool = False):
        data = dict(report) if isinstance(report, dict) else feedback.build_report(
            "manual", i18n.tr("用户反馈：请在下方补充问题描述"), i18n.tr("（请描述复现步骤、期望结果与实际结果）"))
        self.report = data
        self.pending = bool(pending)
        self._sending = False
        self._send_result = None
        self._send_started = 0.0
        en = i18n.is_en()
        title = "发现上次运行错误" if pending else "问题反馈"
        subtitle = ("检测到上次运行出现错误；请检查内容后点击「直接发送」——软件会直接投递至官方邮箱，不会自动上传" if pending else "自动整理当前错误与运行环境；可直接编辑内容，再点击「直接发送」直接投递至官方邮箱，无需打开本机邮箱")
        super().__init__(parent, width=760, title=i18n.tr(title), subtitle=i18n.tr(subtitle), icon_name="alert" if pending else "info")

        mail_row = QHBoxLayout(); mail_row.setSpacing(8)
        to_lbl = QLabel("官方邮箱"); to_lbl.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; background: transparent;")
        mail = QLabel(feedback.OFFICIAL_EMAIL); mail.setFont(theme.mono_font(10, 600)); mail.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        mail.setStyleSheet(f"color: {theme.TEXT}; background: {theme.rgba(0.04)}; border: 1px solid {theme.BORDER}; border-radius: 7px; padding: 5px 10px;")
        mail_row.addWidget(to_lbl); mail_row.addWidget(mail); mail_row.addStretch(1)
        self.body.addLayout(mail_row)

        self.subject_edit = QLineEdit()
        self.subject_edit.setText(f"[{APP_NAME} {APP_VERSION}] {data.get('summary') or i18n.tr('问题反馈')}")
        self.subject_edit.setFixedHeight(36)
        self.subject_edit.setPlaceholderText("邮件主题")
        self.body.addWidget(self.subject_edit)

        self.preview = QPlainTextEdit()
        self.preview.setPlainText(feedback.format_report(data))
        self.preview.setFont(theme.mono_font(10))
        self.preview.setMinimumHeight(310)
        self.preview.setStyleSheet(
            f"QPlainTextEdit {{ background: {theme.INPUT_BG}; color: {theme.TEXT2}; border: 1px solid {theme.BORDER}; border-radius: 9px; padding: 10px; selection-background-color: {theme.SELECT_BG}; }}")
        self.body.addWidget(self.preview)

        self.status_lbl = QLabel(("提示：请在发送前检查内容，可自行删改不想提供的信息。点击「直接发送」后，内容将经加密 HTTPS 中继直接送达官方邮箱，不会打开本机邮件程序。" if not en else "Tip: review the content before sending and remove anything you do not want to share. \"Send Directly\" delivers it to the official inbox over an encrypted HTTPS relay without opening your mail app."))
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; background: transparent;")
        self.body.addWidget(self.status_lbl)

        copy_btn = self.add_footer_button("复制反馈内容", "ghost", 144 if en else 122)
        copy_btn.clicked.connect(self._copy)
        save_btn = self.add_footer_button("保存报告…", "secondary", 124 if en else 108)
        save_btn.clicked.connect(self._save)
        self.later_btn = self.add_footer_button("暂不发送" if pending else "关闭", "ghost", 94 if en else 70)
        self.later_btn.clicked.connect(self.reject)
        self.mailto_btn = self.add_footer_button("改用本机邮箱", "ghost", 142 if en else 112)
        self.mailto_btn.setToolTip("如果直发通道暂时不可用，可改为打开本机邮件程序并填入反馈内容" if not en else "Fallback: open your local mail app with the report pre-filled")
        self.mailto_btn.clicked.connect(self._send)
        self.send_btn = self.add_footer_button("直接发送", "primary", 142 if en else 112)
        self.send_btn.setIcon(icon("arrow-right", theme.PRIMARY_TEXT, 15))
        self.send_btn.clicked.connect(self._send_direct)

    def _subject(self) -> str:
        return self.subject_edit.text().strip() or f"[{APP_NAME} {APP_VERSION}] {i18n.tr('问题反馈')}"

    def _copy(self):
        text = self._subject() + "\n\n" + self.preview.toPlainText()
        try:
            QApplication.clipboard().setText(text)
            self.status_lbl.setText("反馈内容已复制到剪贴板，可粘贴到任意邮件或反馈渠道。")
        except Exception as exc:
            self.status_lbl.setText(i18n.tr("复制失败：{error}").replace("{error}", str(exc)))

    def _save(self):
        default = str(Path.home() / f"ChthollyTeX-feedback-{time.strftime('%Y%m%d-%H%M%S')}.txt")
        path, _ = QFileDialog.getSaveFileName(self, i18n.tr("保存反馈报告"), default, "Text Report (*.txt)")
        if not path:
            return
        try:
            report = dict(self.report)
            report["summary"] = self._subject()
            report["body"] = self.preview.toPlainText()
            target = feedback.save_report(report, pending=False)
            # save_report stores in userdata; also honour the chosen destination.
            Path(path).write_text(report["body"], encoding="utf-8")
            self.status_lbl.setText(i18n.tr("反馈报告已保存：{path}").replace("{path}", str(path)))
        except Exception as exc:
            self.status_lbl.setText(i18n.tr("保存失败：{error}").replace("{error}", str(exc)))

    def _send_direct(self):
        if self._sending:
            return
        subject = self._subject()
        body = self.preview.toPlainText()
        report = dict(self.report)
        report["summary"] = subject
        report["body"] = body
        try:
            feedback.save_report(report, pending=False)
        except Exception:
            pass
        self._sending = True
        self._send_result = None
        self._send_started = time.time()
        self.send_btn.setEnabled(False)
        self.mailto_btn.setEnabled(False)
        self.later_btn.setEnabled(False)
        self.send_btn.setText(i18n.tr("正在发送…"))
        self.status_lbl.setText(i18n.tr("正在通过加密 HTTPS 中继直接发送至 {email}…").replace("{email}", feedback.OFFICIAL_EMAIL))
        threading.Thread(target=self._direct_worker, args=(subject, body, report), daemon=True).start()
        QTimer.singleShot(120, self._poll_direct_send)

    def _direct_worker(self, subject: str, body: str, report: dict):
        try:
            self._send_result = feedback.send_direct(subject, body, report=report)
        except Exception as exc:
            self._send_result = {"ok": False, "needs_activation": False, "message": "",
                                 "error": f"{type(exc).__name__}: {exc}"[:200], "status": 0}

    def _poll_direct_send(self):
        if not self._sending:
            return
        if self._send_result is None:
            if time.time() - self._send_started < 32:
                QTimer.singleShot(140, self._poll_direct_send)
                return
            self._send_result = {"ok": False, "needs_activation": False, "message": "", "error": "network timeout", "status": 0}
        self._finish_direct_send(self._send_result)

    def _finish_direct_send(self, res: dict):
        self._sending = False
        self.send_btn.setEnabled(True)
        self.mailto_btn.setEnabled(True)
        self.later_btn.setEnabled(True)
        self.send_btn.setText(i18n.tr("直接发送"))
        res = res if isinstance(res, dict) else {}
        if res.get("ok"):
            feedback.clear_pending()
            self.status_lbl.setText(i18n.tr("反馈已直接发送至 {email}，无需打开本机邮箱。").replace("{email}", feedback.OFFICIAL_EMAIL))
            MessageDialog.notify(
                self, "反馈已直接发送",
                i18n.tr("反馈内容已直接投递至官方邮箱 {email}。\n\n感谢您的反馈，无需打开本机邮箱程序。").replace("{email}", feedback.OFFICIAL_EMAIL),
                "success", "好的", None)
            self.accept()
            return
        if res.get("needs_activation"):
            self.status_lbl.setText(i18n.tr("直发通道需要一次性激活：请打开官方邮箱 {email} 中来自 FormSubmit 的激活邮件并点击「Activate Form」，然后再次点击「直接发送」；也可以点击「改用本机邮箱」。").replace("{email}", feedback.OFFICIAL_EMAIL))
            MessageDialog.notify(
                self, "直发通道需要一次性激活",
                i18n.tr("已向官方邮箱 {email} 发送一次性激活邮件。\n\n请在该邮箱中点击来自 FormSubmit 的「Activate Form」链接，激活后回到此处再点「直接发送」即可直接投递，无需打开本机邮箱。\n\n如暂时不方便激活，可点击「改用本机邮箱」或复制、保存反馈内容。").replace("{email}", feedback.OFFICIAL_EMAIL),
                "info", "知道了", None)
            return
        err = str(res.get("error") or res.get("message") or i18n.tr("未知错误"))[:180]
        self.status_lbl.setText(i18n.tr("直接发送失败：{error}。您可以稍后重试，或点击「改用本机邮箱」/复制反馈内容。").replace("{error}", err))
        MessageDialog.notify(
            self, "直接发送未成功",
            i18n.tr("未能通过直发通道发送反馈：{error}\n\n反馈草稿已保存在本地。您可以稍后重试、点击「改用本机邮箱」，或复制内容手动发送至 {email}。").replace("{error}", err).replace("{email}", feedback.OFFICIAL_EMAIL),
            "warning", "知道了", None)

    def reject(self):
        if getattr(self, "_sending", False):
            try:
                self.status_lbl.setText(i18n.tr("正在发送反馈，请稍候…"))
            except Exception:
                pass
            return
        super().reject()

    def _send(self):
        subject = self._subject()
        body = self.preview.toPlainText()
        report = dict(self.report)
        report["summary"] = subject
        report["body"] = body
        try:
            feedback.save_report(report, pending=False)
        except Exception:
            pass
        url = QUrl(feedback.mailto_url(subject, body))
        try:
            opened = QDesktopServices.openUrl(url)
        except Exception:
            opened = False
        if opened:
            feedback.clear_pending()
            MessageDialog.notify(self, "邮件已准备好", i18n.tr("已打开本机邮件程序并填入反馈内容。\n\n请在邮件程序中确认收件人为 {email} 后点击「发送」。").replace("{email}", feedback.OFFICIAL_EMAIL), "success", "好的", None)
            self.accept()
        else:
            try:
                QApplication.clipboard().setText(subject + "\n\n" + body)
            except Exception:
                pass
            self.status_lbl.setText(i18n.tr("未检测到可用的邮件程序。反馈内容已复制到剪贴板，请手动发送至 {email}。").replace("{email}", feedback.OFFICIAL_EMAIL))
            MessageDialog.notify(self, "未找到邮件程序",
                                 i18n.tr("系统没有可用的默认邮件程序，因此无法自动打开邮件。\n\n反馈内容已复制到剪贴板，您也可以点击「保存报告…」留存一份，然后手动发送到：\n{email}").replace("{email}", feedback.OFFICIAL_EMAIL),
                                 "warning", "知道了")


class UpdateDialog(BaseDialog):
    """Show release information; downloading only starts after explicit consent."""

    def __init__(self, parent, info: dict):
        self.info = dict(info or {})
        asset = self.info.get("asset") if isinstance(self.info.get("asset"), dict) else None
        ver = str(self.info.get("version") or self.info.get("tag") or "")
        super().__init__(parent, width=660, title=i18n.tr("发现新版本"),
                         subtitle=i18n.tr("当前版本 {cur}  ·  最新版本 {new}").replace("{cur}", APP_VERSION).replace("{new}", ver), icon_name="download", accent=theme.GOLD)
        self.action = "later"
        top = QFrame(); top.setObjectName("Card")
        tl = QVBoxLayout(top); tl.setContentsMargins(14, 11, 14, 11); tl.setSpacing(5)
        hl = QHBoxLayout(); hl.setSpacing(10)
        cur = QLabel(f"v{APP_VERSION}"); cur.setFont(theme.mono_font(11, 600)); cur.setStyleSheet(f"color: {theme.MUTED};")
        arrow = QLabel("→"); arrow.setStyleSheet(f"color: {theme.MUTED}; font-size: 14px;")
        new = QLabel(f"v{ver}"); new.setFont(theme.mono_font(13, 700)); new.setStyleSheet(f"color: {theme.GOLD};")
        hl.addWidget(cur); hl.addWidget(arrow); hl.addWidget(new); hl.addStretch(1)
        if self.info.get("published_at"):
            published = QLabel(str(self.info.get("published_at"))[:10]); published.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
            hl.addWidget(published)
        tl.addLayout(hl)
        rel_name = QLabel(str(self.info.get("name") or self.info.get("tag") or "")); rel_name.setWordWrap(True); rel_name.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600;")
        tl.addWidget(rel_name)
        if asset:
            size_txt = human_size(int(asset.get("size") or 0)) if int(asset.get("size") or 0) > 0 else i18n.tr("大小未知")
            asset_lbl = QLabel(i18n.tr("安装包：{name}  ·  {size}").replace("{name}", str(asset.get('name', ''))).replace("{size}", size_txt))
            asset_lbl.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11px;")
            asset_lbl.setWordWrap(True)
            tl.addWidget(asset_lbl)
        self.body.addWidget(top)

        notes_title = QLabel("更新说明"); notes_title.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600;")
        self.body.addWidget(notes_title)
        self.notes = QPlainTextEdit()
        self.notes.setReadOnly(True)
        notes_text = str(self.info.get("notes") or "").strip() or i18n.tr("该 Release 未提供更新说明。")
        self.notes.setPlainText(notes_text[:6000])
        self.notes.setFont(theme.ui_font(10))
        self.notes.setFixedHeight(176)
        self.notes.setStyleSheet(
            f"QPlainTextEdit {{ background: {theme.INPUT_BG}; color: {theme.TEXT2}; border: 1px solid {theme.BORDER}; border-radius: 9px; padding: 8px 10px; }}")
        self.body.addWidget(self.notes)

        warn = QLabel("更新只会在此处由您确认后下载对应的安装包，并静默替换当前程序以完成升级。\n您的偏好设置、学习记录、模板与日志（userdata）会被完整保留，不会因更新被删除。")
        warn.setWordWrap(True)
        warn.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11.5px; background: {theme.rgba(0.03)}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 8px; padding: 8px 10px;")
        self.body.addWidget(warn)

        page_btn = self.add_footer_button("前往 Release 页面", "ghost", 142)
        page_btn.clicked.connect(self._open_release)
        later_btn = self.add_footer_button("稍后", "secondary", 82)
        later_btn.clicked.connect(self.reject)
        self.update_btn = self.add_footer_button("立即更新", "primary", 140 if i18n.is_en() else 118)
        self.update_btn.setIcon(icon("download", theme.PRIMARY_TEXT, 15))
        self.update_btn.setEnabled(bool(asset and str(asset.get("url", "")).startswith("https://")))
        if not self.update_btn.isEnabled():
            self.update_btn.setToolTip("该 Release 未附带可下载的 .exe 安装包")
        self.update_btn.clicked.connect(self._start_update)

    def _open_release(self):
        url = str(self.info.get("html_url") or updater.RELEASES_URL)
        try:
            QDesktopServices.openUrl(QUrl(url))
        except Exception:
            pass

    def _start_update(self):
        asset = self.info.get("asset") if isinstance(self.info.get("asset"), dict) else None
        if not asset or not str(asset.get("url", "")).startswith("https://"):
            return
        self.action = "update"
        self.accept()


class UpdateDownloadDialog(BaseDialog):
    """Progress dialog for downloading the installer to a temporary folder."""

    def __init__(self, parent, info: dict, dest_dir: str | Path):
        self.info = dict(info or {})
        asset = self.info.get("asset") if isinstance(self.info.get("asset"), dict) else {}
        ver = str(self.info.get("version") or "")
        super().__init__(parent, width=540, title=i18n.tr("正在下载更新"), subtitle=i18n.tr("v{ver} · 下载完成后仍由您确认是否安装").replace("{ver}", ver), icon_name="download")
        self.path: str | None = None
        self.error = ""
        self._done = False
        self._cancelled = False

        self.file_lbl = QLabel(str(asset.get("name") or "ChthollyTeX-Setup.exe"))
        self.file_lbl.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600; background: transparent;")
        self.body.addWidget(self.file_lbl)
        self.bar = QProgressBar()
        self.bar.setRange(0, 0)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(10)
        self.bar.setStyleSheet(f"QProgressBar {{ background: {theme.BG0}; border: 1px solid {theme.BORDER}; border-radius: 5px; }} QProgressBar::chunk {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {theme.PRIMARY_GRAD_1},stop:1 {theme.PRIMARY_GRAD_2}); border-radius: 4px; }}")
        self.body.addWidget(self.bar)
        self.status_lbl = QLabel("正在连接更新服务器…")
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11.5px; background: transparent;")
        self.body.addWidget(self.status_lbl)
        self.cancel_btn = self.add_footer_button("取消下载", "ghost", 98)
        self.cancel_btn.clicked.connect(self.reject)

        self.worker = updater.UpdateDownloadWorker(asset, dest_dir, self)
        self.worker.progress.connect(self._on_progress)
        self.worker.downloaded.connect(self._on_done)
        self.worker.failed.connect(self._on_fail)
        self.worker.finished.connect(self._on_thread_finished)
        QTimer.singleShot(80, self.worker.start)

    def _on_progress(self, got: int, total: int):
        if self._cancelled:
            return
        if total > 0:
            pct = max(0, min(100, int(got * 100 / total)))
            self.bar.setRange(0, 100)
            self.bar.setValue(pct)
            self.status_lbl.setText(i18n.tr("已下载 {got} / {total}  ·  {pct}%").replace("{got}", human_size(got)).replace("{total}", human_size(total)).replace("{pct}", str(pct)))
        else:
            self.bar.setRange(0, 0)
            self.status_lbl.setText(i18n.tr("已下载 {got}…").replace("{got}", human_size(got)))

    def _on_done(self, path: str):
        if self._cancelled:
            try:
                Path(path).unlink(missing_ok=True)
            except Exception:
                pass
            return
        self._done = True
        self.path = path
        self.bar.setRange(0, 100); self.bar.setValue(100)
        self.status_lbl.setText("下载完成，准备校验并启动安装程序…")
        QTimer.singleShot(120, self.accept)

    def _on_fail(self, message: str):
        if self._cancelled:
            return
        self.error = str(message or "下载失败")
        self.bar.setRange(0, 100); self.bar.setValue(0)
        self.status_lbl.setText(self.error)
        self.cancel_btn.setText("关闭")

    def _on_thread_finished(self):
        try:
            self.worker.deleteLater()
        except Exception:
            pass

    def reject(self):
        if self.worker is not None and self.worker.isRunning():
            self._cancelled = True
            self.error = "已取消更新下载"
            self.worker.cancel()
            self.status_lbl.setText("正在取消更新下载…")
            self.worker.wait(2500)
        super().reject()


class JournalTemplateDialog(BaseDialog):
    """Choose the journal/publisher template associated with an existing project."""

    def __init__(self, parent, current: str = "", project_name: str = ""):
        super().__init__(parent, width=760, title="期刊 / 出版社模板",
                         subtitle="为工程指定所属期刊或出版社，检查必要模板文件并在线优先自动补全（离线回退本地完整模板）",
                         icon_name="book-open", accent=theme.GOLD)
        from . import journal_templates
        self.selected_tid = current if journal_templates.get_template(current) else ""
        self._tids: list[str] = journal_templates.template_ids()
        self._list = QListWidget()
        try:
            _avail_l = QGuiApplication.primaryScreen().availableGeometry().height() if QGuiApplication.primaryScreen() else 900
        except Exception:
            _avail_l = 900
        self._list.setFixedHeight(max(150, min(300, _avail_l - 520)))
        self._list.setStyleSheet(
            f"QListWidget {{ background: {theme.INPUT_BG}; color: {theme.TEXT}; border: 1px solid {theme.BORDER}; border-radius: 10px; padding: 4px 6px; outline: none; font-size: 11.5px; }}"
            f"QListWidget::item {{ padding: 4px 9px; border-radius: 7px; }}"
            f"QListWidget::item:selected {{ background: {_tint(theme.ACCENT, 0.16)}; color: {theme.TEXT}; }}"
            f"QListWidget::item:hover {{ background: {theme.rgba(0.05)}; }}"
        )
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list.setWordWrap(True)
        en = i18n.is_en()
        for tid in self._tids:
            meta = journal_templates.get_template(tid) or {}
            title = str(meta.get("title_en") if en and meta.get("title_en") else meta.get("title") or tid)
            pub = str(meta.get("publisher_en") if en and meta.get("publisher_en") else meta.get("publisher") or "")
            n = len(journal_templates.required_files(tid))
            text = f"{title}" + (f"   ·   {pub}" if pub else "") + f"   ·   {n} " + ("required files" if en else "个必需文件")
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, tid)
            item.setToolTip(str(meta.get("desc_en") if en and meta.get("desc_en") else meta.get("desc") or ""))
            self._list.addItem(item)
            if tid == self.selected_tid:
                self._list.setCurrentItem(item)
        if self._list.currentRow() < 0 and self._list.count():
            self._list.setCurrentRow(0)
        self.body.addWidget(self._list)

        self.detail = QLabel(""); self.detail.setWordWrap(True)
        self.detail.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11.5px; background: {theme.rgba(0.03)}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 8px; padding: 9px 10px;")
        self.body.addWidget(self.detail)
        self.state_label = QLabel(""); self.state_label.setWordWrap(True)
        self.state_label.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        self.body.addWidget(self.state_label)
        self._list.currentItemChanged.connect(self._refresh_detail)
        self._refresh_detail()

        self.clear_btn = self.add_footer_button("不指定模板", "ghost", 112)
        self.clear_btn.clicked.connect(self._clear)
        self.cancel_btn = self.add_footer_button("取消", "secondary", 88)
        self.cancel_btn.clicked.connect(self.reject)
        self.ok_btn = self.add_footer_button("保存并检查补全", "primary", 148)
        self.ok_btn.clicked.connect(self._accept)

    def _current_tid(self) -> str:
        it = self._list.currentItem()
        return str(it.data(Qt.ItemDataRole.UserRole) or "") if it is not None else ""

    def _refresh_detail(self, *_):
        from . import journal_templates
        tid = self._current_tid()
        self.selected_tid = tid
        meta = journal_templates.get_template(tid) or {}
        en = i18n.is_en()
        desc = str(meta.get("desc_en") if en and meta.get("desc_en") else meta.get("desc") or "")
        req = journal_templates.required_files(tid)
        preview = ", ".join(req[:8]) + (" …" if len(req) > 8 else "")
        self.detail.setText(f"{desc}\n" + (f"Required files ({len(req)}): {preview}" if en else f"必需文件（{len(req)} 个）：{preview}"))
        online = meta.get("online") or []
        src = "GitHub / 官方源" if online else ""
        self.state_label.setText(i18n.tr("定义后将先检查工程内的必需模板文件；缺失文件会优先从官方源下载最新版本，无法联网时自动使用本地内置完整模板补全。不会覆盖您的主文档与参考文献。"))

    def _clear(self):
        self.selected_tid = ""
        self.accept()

    def _accept(self):
        self.selected_tid = self._current_tid()
        self.accept()


def _format_release_notes(text: str) -> str:
    """Render GitHub-flavoured release notes as clean, readable plain text."""
    import re as _re
    raw = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    raw = _re.sub(r"<!--.*?-->", "", raw, flags=_re.S)
    lines: list[str] = []
    for line in raw.splitlines():
        s = line.rstrip()
        if not s.strip():
            if lines and lines[-1] != "":
                lines.append("")
            continue
        m = _re.match(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$", s)
        if m:
            title = m.group(2).strip()
            if lines and lines[-1] != "":
                lines.append("")
            lines.append("▍ " + title)
            lines.append("─" * min(52, max(12, len(title) + 6)))
            continue
        s = _re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
        s = _re.sub(r"__([^_]+)__", r"\1", s)
        s = _re.sub(r"`([^`]+)`", r"\1", s)
        s = _re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1 (\2)", s)
        s = _re.sub(r"^\s*[*+*-]\s+", "  •  ", s)
        lines.append(s)
    return "\n".join(lines).strip()


class UpdateNotesDialog(BaseDialog):
    """Release notes shown once after the app restarts into a new version."""

    def __init__(self, parent, info: dict):
        self.info = dict(info or {})
        ver = str(self.info.get("version") or self.info.get("tag") or APP_VERSION)
        cur = str(self.info.get("installed_from") or "")
        subtitle = f"v{cur}  →  v{ver}" if cur else f"v{ver}"
        super().__init__(parent, width=700, title="更新完成 · 新版本说明", subtitle=subtitle, icon_name="download", accent=theme.GOLD)
        self.release_url = str(self.info.get("html_url") or updater.RELEASES_URL)
        name = str(self.info.get("name") or self.info.get("tag") or f"ChthollyTeX v{ver}")
        head = QFrame(); head.setObjectName("Card")
        hl = QVBoxLayout(head); hl.setContentsMargins(14, 11, 14, 11); hl.setSpacing(4)
        t = QLabel(i18n.tr("已成功更新到新版本") + f"  v{ver}"); t.setStyleSheet(f"color: {theme.TEXT}; font-size: 13px; font-weight: 700; background: transparent; border: none;")
        hl.addWidget(t)
        n = QLabel(name); n.setWordWrap(True); n.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11.5px; background: transparent; border: none;")
        hl.addWidget(n)
        if self.info.get("published_at"):
            d = QLabel(str(self.info.get("published_at"))[:10]); d.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; background: transparent; border: none;")
            hl.addWidget(d)
        self.body.addWidget(head)
        lbl = QLabel(i18n.tr("本次更新内容")); lbl.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600;")
        self.body.addWidget(lbl)
        self.notes = QPlainTextEdit(); self.notes.setReadOnly(True)
        notes_text = _format_release_notes(str(self.info.get("notes") or "")) or i18n.tr("该版本未附带详细更新说明，请前往 Release 页面查看完整版本记录。")
        self.notes.setPlainText(notes_text[:12000])
        self.notes.setFont(theme.ui_font(11))
        try:
            _avail_h3 = QGuiApplication.primaryScreen().availableGeometry().height() if QGuiApplication.primaryScreen() else 900
        except Exception:
            _avail_h3 = 900
        self.notes.setFixedHeight(max(180, min(290, _avail_h3 - 500)))
        self.notes.setStyleSheet(f"QPlainTextEdit {{ background: {theme.INPUT_BG}; color: {theme.TEXT2}; border: 1px solid {theme.BORDER}; border-radius: 9px; padding: 9px 11px; }}")
        self.body.addWidget(self.notes)
        note = QLabel(i18n.tr("提示：您的偏好设置、学习记录、工程与模板均完整保留。后续可在「关于 → 检查更新」中随时查看版本信息。"))
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11px; background: {theme.rgba(0.03)}; border: 1px solid {theme.BORDER_SOFT}; border-radius: 8px; padding: 8px 10px;")
        self.body.addWidget(note)
        page_btn = self.add_footer_button("前往 Release 页面", "ghost", 142)
        page_btn.clicked.connect(self._open_release)
        ok_btn = self.add_footer_button("知道了", "primary", 104)
        ok_btn.clicked.connect(self.accept)

    def _open_release(self):
        try:
            QDesktopServices.openUrl(QUrl(self.release_url))
        except Exception:
            pass


class AboutDialog(BaseDialog):
    def __init__(self, parent):
        super().__init__(parent, width=720, title="关于", subtitle="", icon_name=None)
        self.check_update_requested = False
        self.title_label.hide()
        self.subtitle_label.hide()
        self.close_btn.hide()
        box = QVBoxLayout(); box.setSpacing(0); box.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        logo = QLabel()
        lp = QPixmap(str(assets_dir() / "logo_512.png"))
        logo.setPixmap(lp.scaled(92, 92, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box.addWidget(logo, 0, Qt.AlignmentFlag.AlignHCenter)
        box.addSpacing(8)
        name = QLabel(APP_NAME); name.setAlignment(Qt.AlignmentFlag.AlignCenter); name.setFont(theme.display_font(28, 600, 0.2)); name.setStyleSheet(f"color: {theme.TEXT}; font-size: 28px;")
        box.addWidget(name)
        version_row = QHBoxLayout(); version_row.setSpacing(9); version_row.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        ver = QLabel(f"v{APP_VERSION}"); ver.setFont(theme.mono_font(11, 600)); ver.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11px; background: {theme.rgba(0.05)}; border: 1px solid {theme.BORDER}; border-radius: 11px; padding: 3px 10px;")
        code = QLabel(APP_CODENAME); code.setFont(theme.display_font(24, 700, 0.5)); code.setStyleSheet(f"color: {theme.GOLD_SOFT}; font-size: 24px; background: transparent;")
        channel = QLabel(APP_CHANNEL.upper()); channel.setFont(theme.mono_font(8, 700)); channel.setStyleSheet(f"color: {theme.GREEN}; font-size: 8px; background: {_tint(theme.GREEN, 0.11)}; border: 1px solid {_tint(theme.GREEN, 0.36)}; border-radius: 9px; padding: 3px 8px;")
        version_row.addWidget(ver); version_row.addWidget(code); version_row.addWidget(channel)
        box.addLayout(version_row)
        box.addSpacing(2)
        build_meta = QLabel(f"Build {APP_BUILD} ({APP_BUILD_NUMBER})"); build_meta.setAlignment(Qt.AlignmentFlag.AlignCenter); build_meta.setFont(theme.mono_font(9, 500)); build_meta.setStyleSheet(f"color: {theme.MUTED}; font-size: 9px;")
        box.addWidget(build_meta)
        box.addSpacing(6)
        if i18n.is_en():
            tag_font = theme.display_font(14, 500, 0.2)
            tag_text = TAGLINE
        else:
            tag_font = theme.ui_font(15, 600); tag_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.6)
            tag_text = TAGLINE_ZH
        tag = QLabel(tag_text); tag.setAlignment(Qt.AlignmentFlag.AlignCenter); tag.setFont(tag_font); tag.setStyleSheet(f"color: {theme.HERO_GRAD_2}; font-size: {tag_font.pixelSize()}px;")
        box.addWidget(tag)
        box.addSpacing(10)
        if i18n.is_en():
            desc_text = (f"A lightweight LaTeX editor and compiler built for rigorous writing: about 1 GB with a bundled TinyTeX engine, "
                         f"{len(TEMPLATES)} templates spanning disciplines and publisher standards (IEEE, Elsevier, Nature/Springer, MDPI, Frontiers, Science), "
                         "completion hints, one-click structure normalization, an annotatable PDF workspace, six built-in themes, diagnostics and feedback — "
                         "zero configuration, fully portable and usable offline.")
        else:
            desc_text = (f"一款为严谨写作而设计的轻量化 LaTeX 编辑器与编译器：约 1 GB 一体集成精简 TinyTeX 排版内核，内置 {len(TEMPLATES)} 套跨学科与标准 LaTeX 模板"
                         "（含 IEEE、Elsevier、Nature/Springer、MDPI、Frontiers、Science 等期刊 / 出版社完整模板）、编辑补全提示与一键结构规则化、"
                         "可阅读可标注的 PDF 工作区、六套内置主题、期刊模板检查与补全、编译进度与诊断反馈，免配置、免安装、离线即用，相较数 GB 级完整 TeX Live 更轻便。")
        desc = QLabel(i18n.tr(desc_text))
        desc.setWordWrap(True); desc.setAlignment(Qt.AlignmentFlag.AlignCenter); desc.setStyleSheet(f"color: {theme.TEXT2}; font-size: 12px;")
        _desc_w = max(240, min(620, self._card_width - 80))
        desc.setFixedWidth(_desc_w); desc.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        box.addWidget(desc, 0, Qt.AlignmentFlag.AlignHCenter)
        box.addSpacing(12)
        chips = QHBoxLayout(); chips.setSpacing(7); chips.addStretch(1)
        for text in ("TinyTeX · TeX Live 2026", "PyMuPDF", "Qt 6 · PySide6"):
            c = QLabel(text); c.setFont(theme.mono_font(10, 500)); c.setStyleSheet(f"color: {theme.TEXT2}; font-size: 10px; background: {theme.rgba(0.04)}; border: 1px solid {theme.BORDER}; border-radius: 9px; padding: 4px 9px;")
            chips.addWidget(c)
        chips.addStretch(1)
        box.addLayout(chips)
        box.addSpacing(12)

        _info_w = max(300, min(580, self._card_width - 100))
        info = QFrame(); info.setObjectName("Card"); info.setFixedWidth(_info_w); info.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        ig = QGridLayout(info); ig.setContentsMargins(18, 10, 18, 10); ig.setHorizontalSpacing(16); ig.setVerticalSpacing(6)
        ig.setColumnMinimumWidth(0, 96); ig.setColumnStretch(1, 1)
        from PySide6.QtCore import qVersion
        if i18n.is_en():
            rows = [
                ("Author & maintainer", AUTHOR),
                ("Copyright", LICENSE_LINE),
                ("Runtime", f"Windows  ·  Qt {qVersion()}  ·  Python {sys.version_info.major}.{sys.version_info.minor}"),
                ("Data & privacy", "Local-first · update checks only read GitHub Releases · feedback is sent only after your confirmation"),
            ]
        else:
            rows = [
                ("作者与维护", AUTHOR),
                ("版权声明", LICENSE_LINE),
                ("运行环境", f"Windows  ·  Qt {qVersion()}  ·  Python {sys.version_info.major}.{sys.version_info.minor}"),
                ("数据与隐私", "本地优先运行 · 更新检查仅读取 GitHub Release · 反馈仅由您确认后发送"),
            ]
        for i, (k, v) in enumerate(rows):
            kl = QLabel(k); kl.setMinimumWidth(88); kl.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; background: transparent;"); kl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            vl = QLabel(v); vl.setWordWrap(True); vl.setMinimumWidth(0); vl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred); vl.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11px; background: transparent;")
            vl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            ig.addWidget(kl, i, 0); ig.addWidget(vl, i, 1)
        box.addWidget(info, 0, Qt.AlignmentFlag.AlignHCenter)
        box.addSpacing(12)
        rule = QFrame(); rule.setObjectName("HeaderRule"); box.addWidget(rule)
        box.addSpacing(10)
        copy = QLabel(COPYRIGHT); copy.setAlignment(Qt.AlignmentFlag.AlignCenter); copy.setStyleSheet(f"color: {theme.TEXT2}; font-size: 11px;")
        box.addWidget(copy)
        author = QLabel(i18n.tr("由 Error Chtholly 设计与开发")); author.setAlignment(Qt.AlignmentFlag.AlignCenter); author.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        box.addWidget(author)
        self.body.addLayout(box)

        fm = QFontMetrics(theme.ui_font(13, 600))
        def fit(label: str, minimum: int) -> int:
            return max(minimum, fm.horizontalAdvance(i18n.tr(label)) + 36)
        copy_btn = self.add_footer_button("复制版本信息", "ghost", fit("复制版本信息", 112))
        copy_btn.clicked.connect(self._copy_info)
        lic_btn = self.add_footer_button("第三方许可", "secondary", fit("第三方许可", 108))
        lic_btn.clicked.connect(self._open_notices)
        chk_btn = self.add_footer_button("检查更新…", "secondary", fit("检查更新…", 122))
        chk_btn.clicked.connect(self._request_update_check)
        close_btn = self.add_footer_button("关闭", "primary", fit("关闭", 96)); close_btn.clicked.connect(self.accept)

    def _request_update_check(self):
        self.check_update_requested = True
        self.accept()

    def _copy_info(self):
        text = f"{APP_NAME} {APP_VERSION} ({APP_CODENAME} · {APP_CHANNEL}) Build {APP_BUILD}\n{COPYRIGHT}\nAuthor: {AUTHOR}"
        try:
            QApplication.clipboard().setText(text)
        except Exception:
            pass

    def _open_notices(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        from .paths import exe_dir, resource_dir
        candidates = [resource_dir() / "THIRD_PARTY_NOTICES.txt", exe_dir() / "THIRD_PARTY_NOTICES.txt", Path(__file__).resolve().parent.parent / "THIRD_PARTY_NOTICES.txt"]
        for p in candidates:
            if p.exists():
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))
                return
        MessageDialog.notify(self, "第三方许可", "随程序附带的 THIRD_PARTY_NOTICES.txt 未找到。请检查程序目录是否完整。", "warning", "好的", None)