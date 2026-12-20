"""Inline PDF preview powered by PyMuPDF, with HiDPI page rendering and smooth virtual scrolling."""
from __future__ import annotations

import json
import math
import time
from collections import OrderedDict
from pathlib import Path

import pymupdf
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor, QFont, QImage, QKeySequence, QPainter, QPainterPath, QPen, QPixmap, QPolygonF,
)
from PySide6.QtWidgets import (
    QAbstractScrollArea,
    QApplication,
    QButtonGroup,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import i18n, pdf_ops, theme
from .icons import icon, pixmap
from .paths import user_data_dir
from .widgets import BaseDialog, ToggleSwitch

PT_TO_PX = 96.0 / 72.0
TEXT_MARKUP_TOOLS = ("highlight", "underline", "strikeout", "squiggly")
SHAPE_TOOLS = ("rect", "ellipse", "line", "ink", "text", "note")
ANNOT_TOOLS = ("select", "markup") + TEXT_MARKUP_TOOLS + SHAPE_TOOLS
ANNOT_COLORS = (
    ("#FFD43B", "琥珀黄"),
    ("#FF6B6B", "珊瑚红"),
    ("#4DABF7", "晴空蓝"),
    ("#51CF66", "青草绿"),
    ("#DA77F2", "紫藤紫"),
    ("#FF922B", "暖橙"),
    ("#212529", "墨黑"),
)
ANNOT_WIDTHS = ((1.5, "细线"), (2.5, "中等"), (4.0, "粗线"), (6.0, "特粗"))


# ---------------------------------------------------------------------------
# Saved-annotation bookkeeping
# ---------------------------------------------------------------------------
# Saving annotations into the current preview PDF clears the in-memory pending
# list, but the drawn marks (especially flattened text/strokes) must still be
# protected from a later rebuild that overwrites main.pdf.  A tiny sidecar in
# user data remembers which PDF file was annotated; the file signature makes
# the record expire automatically as soon as a fresh compile replaces it.
def _pdf_signature(path: str | Path) -> str:
    try:
        st = Path(path).stat()
        return f"{st.st_size}:{st.st_mtime_ns}"
    except OSError:
        return ""


def _annot_state_path() -> Path:
    return user_data_dir() / "pdf_annot_state.json"


def _load_annot_state() -> dict:
    try:
        p = _annot_state_path()
        if p.exists():
            raw = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return raw
    except Exception:
        pass
    return {}


def _save_annot_state(state: dict) -> None:
    try:
        p = _annot_state_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(p)
    except OSError:
        pass


def _mark_pdf_annotated(path: str | Path, count: int = 1) -> None:
    sig = _pdf_signature(path)
    if not sig:
        return
    try:
        key = str(Path(path).resolve())
    except OSError:
        key = str(path)
    state = _load_annot_state()
    state[key] = {"sig": sig, "count": max(1, int(count)), "saved_at": time.time()}
    # Drop stale records while we are here.
    for k in list(state):
        rec = state.get(k)
        if not isinstance(rec, dict) or not rec.get("sig"):
            state.pop(k, None)
            continue
        try:
            if _pdf_signature(k) != rec.get("sig"):
                state.pop(k, None)
        except Exception:
            pass
    _save_annot_state(state)


def _stored_annot_count(path: str | Path) -> int:
    sig = _pdf_signature(path)
    if not sig:
        return 0
    try:
        key = str(Path(path).resolve())
    except OSError:
        key = str(path)
    rec = _load_annot_state().get(key)
    if isinstance(rec, dict) and rec.get("sig") == sig:
        try:
            return max(1, int(rec.get("count", 1)))
        except Exception:
            return 1
    return 0


def _native_annot_count(doc) -> int:
    """Count PDF annotation objects already embedded in an open document."""
    if doc is None:
        return 0
    total = 0
    try:
        for page in doc:
            annots = page.annots()
            if annots is None:
                continue
            for _annot in annots:
                total += 1
    except Exception:
        pass
    return total


class PdfView(QAbstractScrollArea):
    pageChanged = Signal(int, int)
    zoomChanged = Signal(float)
    loadFailed = Signal(str)
    selectionChanged = Signal(bool)
    annotationsChanged = Signal(bool)
    notify = Signal(str, str)
    searchChanged = Signal(int, int, int)
    focusSearchRequested = Signal()
    toolChanged = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.doc: pymupdf.Document | None = None
        self.pdf_path: str | None = None
        self.page_sizes: list[tuple[float, float]] = []
        self.page_rects: list[tuple[float, float, float, float]] = []
        self.zoom = 1.0
        self.fit_mode = "width"
        self._base = PT_TO_PX
        self._mx = 34.0
        self._my = 26.0
        self._gap = 30.0
        self._cache: OrderedDict[tuple[int, int], QPixmap] = OrderedDict()
        self._cache_limit = 12
        self._render_scheduled = False
        self._content_w = 0.0
        self._content_h = 0.0
        self._last_page = -1
        # reader + annotation state
        self._tool = "select"
        self._annot_color = "#FFD43B"
        self._annot_opacity = 0.55
        self._annot_width = 2.5
        self._ops: list[dict] = []
        self._redo: list[dict] = []
        self._saved_annot_count = 0
        self._sel: dict | None = None
        self._drag: dict | None = None
        self._text_cache: dict[int, list[dict]] = {}
        self._search_query = ""
        self._search_hits: list[tuple[int, tuple[float, float, float, float]]] = []
        self._search_idx = -1
        self._hover_note: tuple[int, QRectF, str] | None = None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.viewport().setAutoFillBackground(False)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.verticalScrollBar().valueChanged.connect(self._on_scroll)
        self.horizontalScrollBar().valueChanged.connect(lambda _v: self.viewport().update())

    # ---- document lifecycle ------------------------------------------------
    def has_document(self) -> bool:
        return self.doc is not None

    def page_count(self) -> int:
        return len(self.page_sizes)

    def load_pdf(self, path: str | Path, preserve_view: bool = True) -> bool:
        path = str(path)
        prev_page, prev_ratio = self.current_page(), self.current_page_ratio()
        had_doc = self.doc is not None
        self._cache.clear()
        self._reset_interaction(clear_ops=True)
        if self.doc is not None:
            try:
                self.doc.close()
            except Exception:
                pass
            self.doc = None
        try:
            doc = pymupdf.open(path)
            if doc.needs_pass:
                doc.close()
                raise RuntimeError("PDF 受密码保护")
            self.doc = doc
            self.pdf_path = path
            self.page_sizes = [(float(p.rect.width), float(p.rect.height)) for p in doc]
            self._saved_annot_count = max(_native_annot_count(doc), _stored_annot_count(path))
        except Exception as exc:
            self.pdf_path = None
            self._saved_annot_count = 0
            self.page_sizes = []
            self.page_rects = []
            self._content_w = self._content_h = 0
            self.loadFailed.emit(str(exc))
            self.viewport().update()
            return False
        if not self.page_sizes:
            self.page_sizes = []
            return False
        self._last_page = -1
        self._relayout(anchor_page=prev_page if (preserve_view and had_doc) else 0, anchor_ratio=prev_ratio if (preserve_view and had_doc) else 0.0)
        return True

    def close_document(self):
        self._cache.clear()
        self._reset_interaction(clear_ops=True)
        if self.doc is not None:
            try:
                self.doc.close()
            except Exception:
                pass
        self.doc = None
        self.pdf_path = None
        self._saved_annot_count = 0
        self.page_sizes = []
        self.page_rects = []
        self._content_h = self._content_w = 0
        self.verticalScrollBar().setRange(0, 0)
        self.horizontalScrollBar().setRange(0, 0)
        self.viewport().update()

    def _reset_interaction(self, clear_ops: bool = False):
        self._sel = None
        self._drag = None
        self._hover_note = None
        self._text_cache.clear()
        self._search_query = ""
        self._search_hits = []
        self._search_idx = -1
        self.searchChanged.emit(0, 0, 0)
        self.selectionChanged.emit(False)
        if clear_ops:
            had = bool(self._ops)
            self._ops = []
            self._redo = []
            if had:
                self.annotationsChanged.emit(False)
        if self._tool in TEXT_MARKUP_TOOLS or self._tool in SHAPE_TOOLS:
            # keep the chosen annotation tool across page loads for convenience
            pass
        self._update_cursor()

    # ---- reader / annotation API ------------------------------------------
    def set_tool(self, tool: str):
        self._tool = tool if tool in ANNOT_TOOLS else "select"
        self._drag = None
        if self._tool != "select":
            self._clear_selection(emit=True)
        self._update_cursor()
        self.toolChanged.emit(self._tool)
        self.viewport().update()

    def tool(self) -> str:
        return self._tool

    def set_annot_style(self, color: str | None = None, width: float | None = None,
                        opacity: float | None = None):
        if color:
            self._annot_color = color
        if width is not None:
            self._annot_width = max(0.5, min(24.0, float(width)))
        if opacity is not None:
            self._annot_opacity = max(0.05, min(1.0, float(opacity)))

    def _update_cursor(self):
        vp = self.viewport()
        if self._tool == "select":
            vp.setCursor(Qt.CursorShape.IBeamCursor)
        elif self._tool in ("text", "note"):
            vp.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            vp.setCursor(Qt.CursorShape.CrossCursor)

    def has_pending_annotations(self) -> bool:
        return bool(self._ops)

    def pending_annotation_count(self) -> int:
        return len(self._ops)

    def saved_annotation_count(self) -> int:
        """Annotations already written into the currently previewed PDF."""
        return int(self._saved_annot_count or 0)

    def has_saved_annotations(self) -> bool:
        return self.saved_annotation_count() > 0

    def needs_annotation_protection(self) -> bool:
        return self.has_pending_annotations() or self.has_saved_annotations()

    def annotation_ops(self) -> list[dict]:
        return list(self._ops)

    def can_redo(self) -> bool:
        return bool(self._redo)

    def can_undo(self) -> bool:
        return bool(self._ops)

    def apply_markup_to_selection(self, kind: str) -> bool:
        if kind not in TEXT_MARKUP_TOOLS or not self._sel or self._sel.get("page") is None:
            return False
        rects = self._selection_rects()
        if not rects:
            return False
        op = {
            "kind": kind,
            "page": int(self._sel["page"]),
            "rects": [[round(v, 2) for v in r] for r in rects],
            "color": self._annot_color,
            "opacity": self._annot_opacity if kind != "highlight" else min(0.6, max(0.28, self._annot_opacity)),
        }
        self._push_op(op)
        self._clear_selection(emit=True)
        self.viewport().update()
        return True

    def _push_op(self, op: dict):
        self._ops.append(op)
        self._redo.clear()
        self.annotationsChanged.emit(True)
        self.viewport().update()

    def undo_annotation(self) -> bool:
        if not self._ops:
            self.notify.emit("没有可撤销的标注", "info")
            return False
        op = self._ops.pop()
        self._redo.append(op)
        self.annotationsChanged.emit(bool(self._ops))
        self.viewport().update()
        return True

    def redo_annotation(self) -> bool:
        if not self._redo:
            self.notify.emit("没有可重做的标注", "info")
            return False
        op = self._redo.pop()
        self._ops.append(op)
        self.annotationsChanged.emit(True)
        self.viewport().update()
        return True

    def clear_all_annotations(self):
        if not self._ops:
            return
        self._ops.clear()
        self._redo.clear()
        self.annotationsChanged.emit(False)
        self.viewport().update()

    def clear_page_annotations(self, page_idx: int) -> int:
        keep = [o for o in self._ops if int(o.get("page", -1)) != int(page_idx)]
        removed = len(self._ops) - len(keep)
        if removed:
            self._ops = keep
            self._redo.clear()
            self.annotationsChanged.emit(bool(self._ops))
            self.viewport().update()
        return removed

    def save_annotations(self, target: str | Path | None = None, flatten: bool = False) -> bool:
        """Save pending annotations.  ``target=None`` updates the current PDF in place."""
        if not self.doc or not self.pdf_path:
            self.notify.emit("请先打开或编译生成 PDF", "warning")
            return False
        if not self._ops and not flatten:
            self.notify.emit("当前没有需要保存的标注", "info")
            return True
        src = Path(self.pdf_path)
        dst = Path(target) if target is not None else src
        if dst.suffix.lower() != ".pdf":
            dst = dst.with_suffix(".pdf")
        try:
            same = dst.resolve() == src.resolve()
        except OSError:
            same = dst == src
        prev_page, prev_ratio = self.current_page(), self.current_page_ratio()
        ops_snapshot = list(self._ops)
        prior_saved = max(0, int(self._saved_annot_count or 0))
        if same:
            # Close our handle before replacing the file on Windows.
            try:
                if self.doc is not None:
                    self.doc.close()
            except Exception:
                pass
            self.doc = None
        try:
            applied = pdf_ops.save_pdf_with_ops(src, dst, ops_snapshot, flatten=flatten)
        except Exception as exc:
            if same:
                self._reopen_same(prev_page, prev_ratio, reset_ops=False)
            self.notify.emit(f"{i18n.tr('保存标注失败')}: {exc}", "error")
            return False
        if same:
            self._ops.clear()
            self._redo.clear()
            self._sel = None
            self._drag = None
            self.selectionChanged.emit(False)
            self.annotationsChanged.emit(False)
            new_count = max(prior_saved, int(applied or 0))
            if new_count > 0:
                _mark_pdf_annotated(dst, new_count)
            self._saved_annot_count = new_count
            self._reopen_same(prev_page, prev_ratio, reset_ops=False)
            label = i18n.tr("已导出扁平化 PDF") if flatten else i18n.tr("标注已保存到 PDF")
            self.notify.emit(f"{label} · {applied}", "success")
        else:
            verb = i18n.tr("已导出扁平化副本") if flatten else i18n.tr("已另存带标注的 PDF")
            self.notify.emit(f"{verb}: {dst.name} · {applied}", "success")
        return True

    def _reopen_same(self, page: int, ratio: float, reset_ops: bool = True):
        path = self.pdf_path
        if not path:
            return
        self._cache.clear()
        self._text_cache.clear()
        self._sel = None
        self._drag = None
        if reset_ops:
            self._reset_interaction(clear_ops=True)
        if self.doc is not None:
            try:
                self.doc.close()
            except Exception:
                pass
            self.doc = None
        try:
            doc = pymupdf.open(path)
            self.doc = doc
            self.page_sizes = [(float(p.rect.width), float(p.rect.height)) for p in doc]
        except Exception as exc:
            self.loadFailed.emit(str(exc))
            return
        self._last_page = -1
        self._clear_search_state()
        self._relayout(anchor_page=page, anchor_ratio=ratio)
        self._update_cursor()
        self._emit_current_page()

    def clear_pending_annotations(self):
        self.clear_all_annotations()

    # ---- layout & zoom -----------------------------------------------------
    def _logical_size(self, idx: int) -> tuple[float, float]:
        w, h = self.page_sizes[idx]
        return w * self._base * self.zoom, h * self._base * self.zoom

    def _compute_layout(self):
        self.page_rects = []
        y = self._my
        max_w = 0.0
        for i in range(len(self.page_sizes)):
            w, h = self._logical_size(i)
            max_w = max(max_w, w)
            self.page_rects.append((0.0, y, w, h))
            y += h + self._gap
        self._content_h = max(0.0, y - self._gap + self._my) if self.page_sizes else 0.0
        self._content_w = max_w + 2 * self._mx

    def _relayout(self, anchor_page: int = 0, anchor_ratio: float = 0.0):
        vp = self.viewport().size()
        vw, vh = max(1, vp.width()), max(1, vp.height())
        if self.page_sizes and self.fit_mode in ("width", "page"):
            max_w = max(w for w, _ in self.page_sizes) * self._base
            if self.fit_mode == "width":
                avail = max(120, vw - 2 * self._mx - 4)
                self.zoom = max(0.25, min(4.0, avail / max_w))
            else:
                idx = max(0, min(len(self.page_sizes) - 1, anchor_page))
                w, h = self.page_sizes[idx]
                avail_w = max(120, vw - 2 * self._mx - 4)
                avail_h = max(120, vh - 2 * self._my - 8)
                self.zoom = max(0.25, min(4.0, min(avail_w / (w * self._base), avail_h / (h * self._base))))
        self._compute_layout()
        content_w_px = max(self._content_w, vw)
        page_x = (content_w_px - (self.page_rects[0][2] if self.page_rects else 0.0)) / 2.0 if self.page_rects else 0.0
        page_x = (content_w_px - max((r[2] for r in self.page_rects), default=0.0)) / 2.0
        self.page_rects = [(page_x + (max((r[2] for r in self.page_rects), default=0.0) - r[2]) / 2.0, r[1], r[2], r[3]) for r in self.page_rects]
        hbar = self.horizontalScrollBar()
        vbar = self.verticalScrollBar()
        hbar.setPageStep(vw)
        hbar.setSingleStep(36)
        hbar.setRange(0, int(max(0.0, self._content_w - vw)))
        vbar.setPageStep(vh)
        vbar.setSingleStep(44)
        vbar.setRange(0, int(max(0.0, self._content_h - vh)))
        if self.page_rects:
            anchor_page = max(0, min(len(self.page_rects), anchor_page))
            if anchor_page >= len(self.page_rects):
                anchor_page = len(self.page_rects) - 1
                anchor_ratio = 1.0
            x, y, w, h = self.page_rects[anchor_page]
            target = max(0.0, y - 14.0 + anchor_ratio * h)
            vbar.setValue(int(round(target)))
        self.zoomChanged.emit(self.zoom)
        self._on_scroll(vbar.value())
        self.viewport().update()
        self._schedule_render()

    def set_fit_width(self):
        self.fit_mode = "width"
        self._relayout(anchor_page=self.current_page(), anchor_ratio=self.current_page_ratio())

    def fit_width(self):
        self.set_fit_width()

    def fit_page(self):
        self.fit_mode = "page"
        self._relayout(anchor_page=self.current_page(), anchor_ratio=0.0)

    def set_zoom(self, zoom: float, fit_mode: str = "custom"):
        self.fit_mode = fit_mode
        self.zoom = max(0.25, min(4.0, zoom))
        self._cache.clear()
        self._relayout(anchor_page=self.current_page(), anchor_ratio=self.current_page_ratio())

    def zoom_in(self):
        if not self.page_sizes:
            return
        self.fit_mode = "custom"
        self.set_zoom(min(4.0, round((self.zoom + 0.1) * 10) / 10))

    def zoom_out(self):
        if not self.page_sizes:
            return
        self.fit_mode = "custom"
        self.set_zoom(max(0.25, round((self.zoom - 0.1) * 10) / 10))

    def reset_zoom(self):
        if self.page_sizes:
            self.fit_mode = "custom"
            self.set_zoom(1.0)

    # ---- scrolling ---------------------------------------------------------
    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.page_sizes:
            QTimer.singleShot(0, lambda: self._relayout(anchor_page=self.current_page(), anchor_ratio=self.current_page_ratio()))

    def _on_scroll(self, value: int):
        if not self.page_rects:
            return
        vp_h = max(1, self.viewport().height())
        center = value + vp_h * 0.42
        page = 0
        for i, (_, y, _, h) in enumerate(self.page_rects):
            if center >= y:
                page = i
            if y <= center <= y + h:
                page = i
                break
        if page != self._last_page:
            self._last_page = page
            self.pageChanged.emit(page + 1, len(self.page_rects))
        self.viewport().update()
        self._schedule_render()

    def current_page(self) -> int:
        if not self.page_rects:
            return 0
        vp_h = max(1, self.viewport().height())
        center = self.verticalScrollBar().value() + vp_h * 0.42
        best = 0
        best_dist = 1e18
        for i, (_, y, _, h) in enumerate(self.page_rects):
            if y <= center <= y + h:
                return i
            d = abs(center - (y + h / 2.0))
            if d < best_dist:
                best_dist = d
                best = i
        return best

    def current_page_ratio(self) -> float:
        if not self.page_rects:
            return 0.0
        idx = self.current_page()
        _, y, _, h = self.page_rects[idx]
        offset = self.verticalScrollBar().value() - (y - 14.0)
        return max(0.0, min(1.0, offset / max(1.0, h)))

    def scroll_to_page(self, page_index: int, ratio: float = 0.0, center: bool = False):
        if not self.page_rects:
            return
        idx = max(0, min(len(self.page_rects) - 1, page_index))
        _, y, _, h = self.page_rects[idx]
        vp_h = self.viewport().height()
        if center:
            target = y + h / 2.0 - vp_h * 0.42
        else:
            target = y - 14.0 + ratio * max(0.0, h - vp_h * 0.7)
        self.verticalScrollBar().setValue(int(round(max(0.0, min(self.verticalScrollBar().maximum(), target)))))
        self.viewport().update()

    # ---- reader: text selection, search, coordinates ----------------------
    def _emit_current_page(self):
        if self.page_rects:
            p = max(0, min(len(self.page_rects) - 1, self.current_page()))
            self.pageChanged.emit(p + 1, len(self.page_rects))

    def _page_scale(self, idx: int) -> float:
        if idx < 0 or idx >= len(self.page_rects) or idx >= len(self.page_sizes):
            return 1.0
        return max(1e-5, self.page_rects[idx][2] / max(1e-5, self.page_sizes[idx][0]))

    def _page_at(self, pos: QPointF) -> tuple[int, float, float]:
        vx = self.horizontalScrollBar().value()
        vy = self.verticalScrollBar().value()
        x, y = float(pos.x()) + vx, float(pos.y()) + vy
        for idx in self._visible_page_indices():
            px, py, pw, ph = self.page_rects[idx]
            if px - 3 <= x <= px + pw + 3 and py - 3 <= y <= py + ph + 3:
                sc = self._page_scale(idx)
                return idx, (x - px) / sc, (y - py) / sc
        return -1, 0.0, 0.0

    def _view_rect_for(self, idx: int, disp_rect) -> QRectF:
        px, py, _, _ = self.page_rects[idx]
        sc = self._page_scale(idx)
        vx = self.horizontalScrollBar().value()
        vy = self.verticalScrollBar().value()
        x0, y0, x1, y1 = disp_rect
        return QRectF(px - vx + x0 * sc, py - vy + y0 * sc,
                      max(0.5, (x1 - x0) * sc), max(0.5, (y1 - y0) * sc))

    def _view_pt(self, idx: int, dx: float, dy: float) -> QPointF:
        px, py, _, _ = self.page_rects[idx]
        sc = self._page_scale(idx)
        vx = self.horizontalScrollBar().value()
        vy = self.verticalScrollBar().value()
        return QPointF(px - vx + dx * sc, py - vy + dy * sc)

    def _lines_for_page(self, idx: int) -> list[dict]:
        cached = self._text_cache.get(idx)
        if cached is not None:
            return cached
        lines: list[dict] = []
        if self.doc is not None and 0 <= idx < self.doc.page_count:
            try:
                page = self.doc.load_page(idx)
                raw = page.get_text("rawdict")
                for block in raw.get("blocks", []):
                    if block.get("type") not in (0, None):
                        continue
                    for line in block.get("lines", []):
                        chars = []
                        for span in line.get("spans", []):
                            for ch in span.get("chars", []):
                                c = ch.get("c", "")
                                if not c:
                                    continue
                                bbox = ch.get("bbox")
                                if not bbox:
                                    continue
                                r = pdf_ops.page_rect_to_display(page, bbox)
                                chars.append((r, c))
                        if chars:
                            x0 = min(r[0] for r, _ in chars)
                            y0 = min(r[1] for r, _ in chars)
                            x1 = max(r[2] for r, _ in chars)
                            y1 = max(r[3] for r, _ in chars)
                            lines.append({
                                "chars": chars,
                                "text": "".join(c for _, c in chars),
                                "rect": (x0, y0, x1, y1),
                            })
            except Exception:
                lines = []
        self._text_cache[idx] = lines
        return lines

    def _char_at(self, idx: int, dx: float, dy: float) -> tuple[int, int] | None:
        lines = self._lines_for_page(idx)
        if not lines:
            return None
        best_line = -1
        best_dy = 1e18
        for li, line in enumerate(lines):
            x0, y0, x1, y1 = line["rect"]
            if y0 - 2 <= dy <= y1 + 2:
                if x0 - 40 <= dx <= x1 + 40:
                    best_line = li
                    best_dy = 0.0
                    break
            cy = abs(dy - (y0 + y1) / 2.0)
            if cy < best_dy and x0 - 30 <= dx <= x1 + 30:
                best_dy = cy
                best_line = li
        if best_line < 0 or (best_dy > 9.0):
            return None
        chars = lines[best_line]["chars"]
        if not chars:
            return None
        # pick the nearest character by horizontal distance to its centre
        best_ci = 0
        best_d = 1e18
        for ci, (r, _c) in enumerate(chars):
            d = 0.0 if r[0] <= dx <= r[2] else min(abs(dx - r[0]), abs(dx - r[2]))
            if d < best_d:
                best_d = d
                best_ci = ci
        return (best_line, best_ci)

    def _set_selection(self, page: int, anchor: tuple[int, int], focus: tuple[int, int]):
        self._sel = {"page": page, "anchor": anchor, "focus": focus}
        self.selectionChanged.emit(True)
        self.viewport().update()

    def _clear_selection(self, emit: bool = True):
        had = self._sel is not None
        self._sel = None
        if emit and had:
            self.selectionChanged.emit(False)
        if had:
            self.viewport().update()

    def _selection_bounds(self) -> tuple[int, int, int, int, int] | None:
        if not self._sel:
            return None
        page = int(self._sel.get("page", -1))
        lines = self._lines_for_page(page)
        if not lines:
            return None
        a = tuple(self._sel.get("anchor", (0, 0)))
        b = tuple(self._sel.get("focus", (0, 0)))
        if a > b:
            a, b = b, a
        max_line = len(lines) - 1
        a = (max(0, min(max_line, a[0])), max(0, a[1]))
        b = (max(0, min(max_line, b[0])), max(0, b[1]))
        return page, a[0], min(a[1], max(0, len(lines[a[0]]["chars"]) - 1)), b[0], min(b[1], max(0, len(lines[b[0]]["chars"]) - 1))

    def _selection_rects(self) -> list[tuple[float, float, float, float]]:
        bounds = self._selection_bounds()
        if not bounds:
            return []
        page, la, ca, lb, cb = bounds
        lines = self._lines_for_page(page)
        out: list[tuple[float, float, float, float]] = []
        for li in range(la, lb + 1):
            chars = lines[li]["chars"]
            if not chars:
                continue
            c0 = ca if li == la else 0
            c1 = cb if li == lb else len(chars) - 1
            if c1 < c0:
                continue
            run = []
            for ci in range(max(0, c0), min(len(chars) - 1, c1) + 1):
                r, ch = chars[ci]
                if ch in ("\n", "\r"):
                    continue
                run.append((r, ch))
            if not run:
                continue
            # split into contiguous runs so spaces don't create gaps
            cur = [run[0]]
            for item in run[1:]:
                prev_r = cur[-1][0]
                if item[0][0] - prev_r[2] > 4.0 or abs(item[0][1] - prev_r[1]) > 3.0:
                    out.append(self._union_chars(cur))
                    cur = [item]
                else:
                    cur.append(item)
            out.append(self._union_chars(cur))
        return out

    @staticmethod
    def _union_chars(items) -> tuple[float, float, float, float]:
        return (min(r[0] for r, _ in items), min(r[1] for r, _ in items),
                max(r[2] for r, _ in items), max(r[3] for r, _ in items))

    def selected_text(self) -> str:
        bounds = self._selection_bounds()
        if not bounds:
            return ""
        page, la, ca, lb, cb = bounds
        lines = self._lines_for_page(page)
        parts: list[str] = []
        for li in range(la, lb + 1):
            chars = lines[li]["chars"]
            if not chars:
                continue
            c0 = ca if li == la else 0
            c1 = cb if li == lb else len(chars) - 1
            pieces = [ch for _r, ch in chars[max(0, c0):min(len(chars) - 1, c1) + 1]]
            parts.append("".join(pieces).rstrip())
        return "\n".join(parts).strip()

    def copy_selection(self) -> bool:
        text = self.selected_text()
        if not text:
            self.notify.emit("请先拖选要复制的 PDF 文字", "info")
            return False
        QApplication.clipboard().setText(text)
        self.notify.emit(i18n.tr("已复制所选文字"), "success")
        return True

    def select_all_page_text(self):
        idx = self.current_page() if self.page_rects else -1
        lines = self._lines_for_page(idx) if idx >= 0 else []
        if not lines:
            return
        last_ci = max(0, len(lines[-1]["chars"]) - 1)
        self._set_selection(idx, (0, 0), (len(lines) - 1, last_ci))

    def _word_at(self, idx: int, li: int, ci: int) -> tuple[tuple[int, int], tuple[int, int]]:
        lines = self._lines_for_page(idx)
        chars = lines[li]["chars"]
        if not chars:
            return (li, ci), (li, ci)

        def kind(ch: str) -> int:
            if ch.isalnum() and ord(ch) < 128:
                return 1
            if "\u4e00" <= ch <= "\u9fff":
                return 2
            return 0

        ci = max(0, min(len(chars) - 1, ci))
        k = kind(chars[ci][1])
        if k == 0:
            # double-click on punctuation/space: select the single glyph
            return (li, ci), (li, ci)
        a = ci
        while a > 0 and kind(chars[a - 1][1]) == k:
            a -= 1
        b = ci
        while b + 1 < len(chars) and kind(chars[b + 1][1]) == k:
            b += 1
        return (li, a), (li, b)

    # ---- search ------------------------------------------------------------
    def _clear_search_state(self):
        self._search_hits = []
        self._search_idx = -1
        self.searchChanged.emit(0, 0, 0)

    def set_search_query(self, query: str):
        query = (query or "").strip()
        self._search_query = query
        self._search_hits = []
        self._search_idx = -1
        if query and self.doc is not None and not self.doc.needs_pass:
            for idx in range(len(self.page_sizes)):
                try:
                    page = self.doc.load_page(idx)
                    for rect in page.search_for(query):
                        self._search_hits.append((idx, pdf_ops.page_rect_to_display(page, rect)))
                except Exception:
                    continue
        if self._search_hits:
            self._search_idx = 0
            self._scroll_to_hit(0)
        self.searchChanged.emit(len(self._search_hits), self._search_idx, len(self._search_hits))
        self.viewport().update()

    def search_next(self):
        if not self._search_hits:
            if self._search_query:
                self.notify.emit("未找到匹配内容", "info")
            return
        self._search_idx = (self._search_idx + 1) % len(self._search_hits)
        self._scroll_to_hit(self._search_idx)
        self.searchChanged.emit(len(self._search_hits), self._search_idx, len(self._search_hits))
        self.viewport().update()

    def search_prev(self):
        if not self._search_hits:
            if self._search_query:
                self.notify.emit("未找到匹配内容", "info")
            return
        self._search_idx = (self._search_idx - 1) % len(self._search_hits)
        self._scroll_to_hit(self._search_idx)
        self.searchChanged.emit(len(self._search_hits), self._search_idx, len(self._search_hits))
        self.viewport().update()

    def clear_search(self):
        self._search_query = ""
        self._search_hits = []
        self._search_idx = -1
        self.searchChanged.emit(0, 0, 0)
        self.viewport().update()

    def _scroll_to_hit(self, i: int):
        if not (0 <= i < len(self._search_hits)) or not self.page_rects:
            return
        idx, rect = self._search_hits[i]
        if idx < 0 or idx >= len(self.page_rects):
            return
        px, py, _pw, _ph = self.page_rects[idx]
        sc = self._page_scale(idx)
        cx = px + (rect[0] + rect[2]) / 2.0 * sc
        cy = py + (rect[1] + rect[3]) / 2.0 * sc
        vp_w = max(1, self.viewport().width())
        vp_h = max(1, self.viewport().height())
        ty = cy - vp_h * 0.36
        tx = cx - vp_w * 0.5
        vbar = self.verticalScrollBar()
        hbar = self.horizontalScrollBar()
        vbar.setValue(int(round(max(0.0, min(float(vbar.maximum()), ty)))))
        hbar.setValue(int(round(max(0.0, min(float(hbar.maximum()), tx)))))
        self.viewport().update()

    # ---- rendering ---------------------------------------------------------
    def _scale_key(self) -> int:
        dpr = self.devicePixelRatioF()
        return int(round(self.zoom * dpr * 1000))

    def _schedule_render(self):
        if self._render_scheduled or not self.doc or not self.page_rects:
            return
        self._render_scheduled = True
        QTimer.singleShot(8, self._render_visible_pages)

    def _visible_page_indices(self) -> list[int]:
        if not self.page_rects:
            return []
        top = self.verticalScrollBar().value()
        bottom = top + self.viewport().height()
        return [i for i, (_, y, _, h) in enumerate(self.page_rects) if y + h >= top - 20 and y <= bottom + 20]

    def _render_page(self, idx: int) -> QPixmap | None:
        if self.doc is None:
            return None
        key = (idx, self._scale_key())
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key]
        dpr = max(1.0, self.devicePixelRatioF())
        scale = self.zoom * self._base * dpr
        scale = min(scale, 6.5)
        try:
            page = self.doc.load_page(idx)
            pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False, colorspace=pymupdf.csRGB)
            img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888).copy()
            pm = QPixmap.fromImage(img)
            pm.setDevicePixelRatio(dpr)
        except Exception:
            return None
        self._cache[key] = pm
        self._cache.move_to_end(key)
        while len(self._cache) > self._cache_limit:
            self._cache.popitem(last=False)
        return pm

    def _render_visible_pages(self):
        self._render_scheduled = False
        if not self.doc or not self.page_rects:
            return
        rendered = 0
        missing = []
        key_scale = self._scale_key()
        for idx in self._visible_page_indices():
            if (idx, key_scale) in self._cache:
                continue
            if rendered < 2:
                self._render_page(idx)
                rendered += 1
            else:
                missing.append(idx)
        self.viewport().update()
        if missing:
            self._schedule_render()

    def paintEvent(self, event):
        painter = QPainter(self.viewport())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        rect = event.rect()
        painter.fillRect(rect, QColor(theme.PREVIEW_BG))

        # quiet dotted drafting grid
        grid = 26
        dot = theme.overlay_qcolor(0.06)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(dot)
        x0 = (rect.left() // grid) * grid
        y0 = (rect.top() // grid) * grid
        for y in range(y0, rect.bottom() + grid, grid):
            for x in range(x0, rect.right() + grid, grid):
                painter.drawEllipse(QPointF(x, y), 0.8, 0.8)

        if not self.doc or not self.page_rects:
            painter.setPen(QColor(theme.MUTED))
            painter.setFont(theme.ui_font(12))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "No PDF loaded")
            painter.end()
            return

        vx = self.horizontalScrollBar().value()
        vy = self.verticalScrollBar().value()
        dpr = max(1.0, self.devicePixelRatioF())
        key_scale = self._scale_key()
        missing = []
        current_idx = self.current_page()

        for idx in self._visible_page_indices():
            px, py, pw, ph = self.page_rects[idx]
            x = px - vx
            y = py - vy
            target = QRectF(x, y, pw, ph)

            # layered soft shadow
            painter.setPen(Qt.PenStyle.NoPen)
            for spread, alpha, dy in ((13, 16, 8), (8, 24, 5), (3, 42, 2)):
                painter.setBrush(QColor(2, 5, 14, alpha))
                painter.drawRoundedRect(target.adjusted(-spread / 2, -spread / 3 + dy, spread / 2, spread / 2 + dy), 5 + spread * 0.2, 5 + spread * 0.2)

            pm = self._cache.get((idx, key_scale))
            if pm is not None:
                self._cache.move_to_end((idx, key_scale))
                painter.drawPixmap(target, pm, QRectF(0, 0, pm.width(), pm.height()))
            else:
                painter.setBrush(QColor("#FFFFFF"))
                painter.setPen(QPen(QColor(255, 255, 255, 28), 1))
                painter.drawRoundedRect(target, 2, 2)
                # page skeleton
                sx, sy = x + pw * 0.13, y + ph * 0.11
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#E9EDF6"))
                painter.drawRoundedRect(QRectF(sx, sy, pw * 0.74, max(5.0, ph * 0.018)), 2, 2)
                painter.setBrush(QColor("#EEF1F7"))
                for k in range(7):
                    ww = pw * (0.72 if k not in (3, 6) else 0.48)
                    painter.drawRoundedRect(QRectF(sx, sy + 26 + k * max(8.0, ph * 0.024), ww, max(4.0, ph * 0.011)), 2, 2)
                painter.setPen(QColor("#8D99AF"))
                painter.setFont(theme.ui_font(10))
                painter.drawText(target.adjusted(0, ph * 0.5, 0, 0), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, i18n.tr("正在渲染…"))
                missing.append(idx)

            # page number beneath paper
            painter.setPen(QColor(theme.MUTED))
            painter.setFont(theme.display_font(10, 500, 0.6))
            painter.drawText(QRectF(x, y + ph + 7, pw, 16), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, f"{idx + 1:02d}  /  {len(self.page_rects):02d}")

        self._paint_overlays(painter, vx, vy)
        painter.end()
        if missing:
            self._schedule_render()

    # ---- overlay painting (annotations, selection, search, hover) ---------
    def _paint_overlays(self, painter: QPainter, vx: int, vy: int):
        if not self.doc or not self.page_rects:
            return
        visible = set(self._visible_page_indices())
        # 1) search matches
        for hi, (idx, rect) in enumerate(self._search_hits):
            if idx not in visible:
                continue
            r = self._view_rect_for(idx, rect).adjusted(-1, -1, 1, 1)
            if hi == self._search_idx:
                painter.setPen(QPen(QColor("#FF922B"), 1.4))
                painter.setBrush(QColor(255, 146, 43, 86))
            else:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(255, 212, 59, 92))
            painter.drawRoundedRect(r, 2, 2)
        # 2) selected text
        if self._sel and self._sel.get("page") in visible:
            idx = int(self._sel["page"])
            ac = QColor(theme.ACCENT)
            for rect in self._selection_rects():
                r = self._view_rect_for(idx, rect)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(ac.red(), ac.green(), ac.blue(), 86))
                painter.drawRoundedRect(r.adjusted(0, 0.5, 0, -0.5), 1.5, 1.5)
        # 3) committed annotation operations
        for op in self._ops:
            idx = int(op.get("page", -1))
            if idx in visible:
                self._paint_op(painter, op)
        # 4) live drag preview
        drag = self._drag
        if drag and drag.get("page") in visible and drag.get("kind") in SHAPE_TOOLS:
            self._paint_drag_preview(painter, drag)

    def _paint_op(self, painter: QPainter, op: dict, preview: bool = False):
        kind = op.get("kind", "")
        idx = int(op.get("page", -1))
        if idx < 0 or idx >= len(self.page_rects):
            return
        sc = self._page_scale(idx)
        base = QColor(op.get("color", "#FFD43B"))
        if not base.isValid():
            base = QColor("#FFD43B")
        alpha = float(op.get("opacity", 0.55))
        alpha = max(0.05, min(1.0, alpha))
        col = QColor(base.red(), base.green(), base.blue(), int(round(255 * alpha)))
        width = max(1.0, float(op.get("width", 2.5)) * sc)
        painter.save()
        if kind in TEXT_MARKUP_TOOLS:
            for rect in op.get("rects", []):
                r = self._view_rect_for(idx, rect)
                if r.width() < 0.5 or r.height() < 0.5:
                    continue
                if kind == "highlight":
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(col)
                    painter.drawRoundedRect(r, min(3.0, r.height() * 0.28), min(3.0, r.height() * 0.28))
                elif kind == "underline":
                    painter.setPen(QPen(col, max(1.2, 1.4 * sc)))
                    y = r.bottom() - 0.5
                    painter.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
                elif kind == "strikeout":
                    painter.setPen(QPen(col, max(1.1, 1.2 * sc)))
                    y = r.center().y() + 0.5
                    painter.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
                else:
                    self._draw_squiggle(painter, r, col, max(1.0, 1.05 * sc))
        elif kind in ("rect", "ellipse"):
            r = self._view_rect_for(idx, op.get("rect", [0, 0, 0, 0]))
            fill = QColor(base.red(), base.green(), base.blue(), 26 if not preview else 16)
            painter.setBrush(fill)
            painter.setPen(QPen(col, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            if kind == "rect":
                painter.drawRoundedRect(r, 2.5, 2.5)
            else:
                painter.drawEllipse(r)
        elif kind == "line":
            p0 = op.get("p0") or [0, 0]
            p1 = op.get("p1") or [0, 0]
            painter.setPen(QPen(col, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(self._view_pt(idx, p0[0], p0[1]), self._view_pt(idx, p1[0], p1[1]))
        elif kind == "ink":
            pts = op.get("points") or []
            if len(pts) >= 2:
                path = QPainterPath(self._view_pt(idx, pts[0][0], pts[0][1]))
                for x, y in pts[1:]:
                    path.lineTo(self._view_pt(idx, x, y))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(col, max(1.2, width), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                painter.drawPath(path)
        elif kind == "text":
            r = self._view_rect_for(idx, op.get("rect", [0, 0, 0, 0]))
            tint = QColor(int(255 - (255 - base.red()) * 0.16), int(255 - (255 - base.green()) * 0.16),
                          int(255 - (255 - base.blue()) * 0.16), int(255 * (min(0.95, alpha + 0.25) if not preview else 0.65)))
            painter.setBrush(tint)
            painter.setPen(QPen(col, max(1.0, 0.8 * sc), Qt.PenStyle.DashLine if preview else Qt.PenStyle.SolidLine))
            painter.drawRoundedRect(r, 2.5, 2.5)
            text = str(op.get("text", ""))
            if text:
                f = theme.ui_font(max(7, min(13, int(round(10 * sc + 2)))))
                painter.setFont(f)
                painter.setPen(QColor(24, 28, 36, 235))
                inner = r.adjusted(4 * max(0.7, sc), 3 * max(0.7, sc), -4 * max(0.7, sc), -2 * max(0.7, sc))
                painter.drawText(inner, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap), text)
        elif kind == "note":
            pt = op.get("point") or [0, 0]
            p = self._view_pt(idx, pt[0], pt[1])
            s = max(14.0, 15.0 * min(1.3, max(0.8, sc)))
            box = QRectF(p.x() - 1, p.y() - s / 2, s, s)
            painter.setPen(QPen(QColor(255, 255, 255, 210), 1.0))
            painter.setBrush(col)
            painter.drawRoundedRect(box, 2.5, 2.5)
            painter.setPen(QPen(QColor(40, 32, 12, 220), max(1.0, 1.1 * sc)))
            painter.drawLine(QPointF(box.left() + s * 0.24, box.top() + s * 0.35), QPointF(box.right() - s * 0.22, box.top() + s * 0.35))
            painter.drawLine(QPointF(box.left() + s * 0.24, box.top() + s * 0.56), QPointF(box.right() - s * 0.3, box.top() + s * 0.56))
            painter.drawLine(QPointF(box.left() + s * 0.24, box.top() + s * 0.77), QPointF(box.right() - s * 0.4, box.top() + s * 0.77))
        painter.restore()

    @staticmethod
    def _draw_squiggle(painter: QPainter, r: QRectF, color: QColor, width: float):
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        y = r.bottom() - 1.0
        path = QPainterPath(QPointF(r.left(), y))
        x = r.left()
        amp = max(1.0, min(2.4, r.height() * 0.10))
        step = max(3.0, amp * 2.6)
        up = True
        while x < r.right():
            x = min(r.right(), x + step)
            y2 = y - amp if up else y + amp
            path.lineTo(QPointF(x, y2))
            up = not up
        painter.drawPath(path)

    def _paint_drag_preview(self, painter: QPainter, drag: dict):
        kind = drag.get("kind", "")
        idx = int(drag.get("page", -1))
        sc = self._page_scale(idx)
        start = drag.get("start", (0.0, 0.0))
        cur = drag.get("current", start)
        base = QColor(self._annot_color)
        alpha = int(round(255 * max(0.15, min(0.9, self._annot_opacity))))
        col = QColor(base.red(), base.green(), base.blue(), alpha)
        painter.save()
        pen = QPen(col, max(1.0, self._annot_width * sc), Qt.PenStyle.DashLine,
                   Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(QColor(base.red(), base.green(), base.blue(), 24))
        if kind in ("rect", "ellipse"):
            p0 = self._view_pt(idx, start[0], start[1])
            p1 = self._view_pt(idx, cur[0], cur[1])
            r = QRectF(p0, p1).normalized()
            if kind == "rect":
                painter.drawRoundedRect(r, 2.5, 2.5)
            else:
                painter.drawEllipse(r)
        elif kind == "line":
            painter.drawLine(self._view_pt(idx, start[0], start[1]), self._view_pt(idx, cur[0], cur[1]))
        elif kind == "ink":
            pts = drag.get("points") or []
            if len(pts) >= 2:
                path = QPainterPath(self._view_pt(idx, pts[0][0], pts[0][1]))
                for x, y in pts[1:]:
                    path.lineTo(self._view_pt(idx, x, y))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(col, max(1.1, self._annot_width * sc), Qt.PenStyle.SolidLine,
                                    Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                painter.drawPath(path)
        elif kind == "text":
            p0 = self._view_pt(idx, start[0], start[1])
            p1 = self._view_pt(idx, cur[0], cur[1])
            r = QRectF(p0, p1).normalized()
            if r.width() < 24:
                r.setWidth(150)
            if r.height() < 18:
                r.setHeight(40)
            painter.drawRoundedRect(r, 2.5, 2.5)
        painter.restore()

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier and self.page_sizes:
            delta = event.angleDelta().y()
            if delta:
                vbar = self.verticalScrollBar()
                old_val = vbar.value()
                old_zoom = self.zoom
                factor = 1.1 if delta > 0 else 1 / 1.1
                self.fit_mode = "custom"
                new_zoom = max(0.25, min(4.0, old_zoom * factor))
                # keep point under cursor stable
                pos = event.position()
                vp_h = max(1, self.viewport().height())
                content_y = old_val + pos.y()
                frac = content_y / max(1.0, self._content_h)
                self.zoom = new_zoom
                self._cache.clear()
                self._compute_layout()
                vw, vh = self.viewport().width(), self.viewport().height()
                content_w_px = max(self._content_w, vw)
                max_w = max((r[2] for r in self.page_rects), default=0.0)
                px = (content_w_px - max_w) / 2.0
                self.page_rects = [(px + (max_w - r[2]) / 2.0, r[1], r[2], r[3]) for r in self.page_rects]
                self.horizontalScrollBar().setRange(0, int(max(0.0, self._content_w - vw)))
                self.verticalScrollBar().setRange(0, int(max(0.0, self._content_h - vh)))
                self.verticalScrollBar().setValue(int(round(frac * self._content_h - pos.y())))
                self.zoomChanged.emit(self.zoom)
                self._schedule_render()
                event.accept()
                return
        super().wheelEvent(event)

    # ---- mouse / keyboard annotation interaction ---------------------------
    def _clamped_page_point(self, idx: int, pos: QPointF) -> tuple[float, float]:
        if idx < 0 or idx >= len(self.page_rects):
            return 0.0, 0.0
        px, py, _, _ = self.page_rects[idx]
        sc = self._page_scale(idx)
        vx = self.horizontalScrollBar().value()
        vy = self.verticalScrollBar().value()
        w, h = self.page_sizes[idx]
        dx = (float(pos.x()) + vx - px) / sc
        dy = (float(pos.y()) + vy - py) / sc
        return max(0.0, min(w, dx)), max(0.0, min(h, dy))

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or not self.doc:
            super().mousePressEvent(event)
            return
        self.setFocus()
        pos = event.position()
        idx, dx, dy = self._page_at(pos)
        if idx < 0:
            if self._tool == "select":
                self._clear_selection()
            return
        tool = self._tool
        if tool == "select" or tool in TEXT_MARKUP_TOOLS:
            hit = self._char_at(idx, dx, dy)
            if hit is None:
                self._clear_selection()
                return
            self._drag = {"kind": "select", "page": idx, "start": (dx, dy), "current": (dx, dy)}
            self._set_selection(idx, hit, hit)
            return
        if tool == "note":
            text = self._prompt_text(i18n.tr("添加便签批注"), i18n.tr("便签内容"), "")
            if text and text.strip():
                self._push_op({
                    "kind": "note", "page": idx,
                    "point": [round(dx, 2), round(dy, 2)],
                    "text": text.strip(), "color": self._annot_color,
                    "opacity": max(0.78, self._annot_opacity),
                })
            return
        if tool in ("rect", "ellipse", "line", "ink", "text"):
            self._drag = {
                "kind": tool, "page": idx, "start": (dx, dy),
                "current": (dx, dy), "points": [(dx, dy)],
            }
            self.viewport().update()

    def mouseMoveEvent(self, event):
        drag = self._drag
        if drag:
            idx = int(drag.get("page", -1))
            if idx < 0 or idx >= len(self.page_rects):
                self._drag = None
                return
            pos = event.position()
            kind = drag.get("kind", "")
            if kind == "select":
                _, dx, dy = self._page_at(pos)
                if _ < 0:
                    dx, dy = self._clamped_page_point(idx, pos)
                hit = self._char_at(idx, dx, dy)
                if hit is not None and self._sel is not None:
                    if self._sel.get("focus") != hit:
                        self._sel["focus"] = hit
                        self.selectionChanged.emit(True)
                        self.viewport().update()
                drag["current"] = (dx, dy)
                return
            dx, dy = self._clamped_page_point(idx, pos)
            drag["current"] = (dx, dy)
            if kind == "ink":
                pts = drag["points"]
                lx, ly = pts[-1]
                if abs(dx - lx) + abs(dy - ly) >= 1.1:
                    pts.append((dx, dy))
            self.viewport().update()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        drag = self._drag
        if event.button() != Qt.MouseButton.LeftButton or not drag:
            super().mouseReleaseEvent(event)
            return
        self._drag = None
        kind = drag.get("kind", "")
        idx = int(drag.get("page", -1))
        if kind == "select":
            if self._tool in TEXT_MARKUP_TOOLS:
                if not self.apply_markup_to_selection(self._tool):
                    self.notify.emit(i18n.tr("请在页面文字上拖选后再标注"), "info")
            self.viewport().update()
            return
        if idx < 0 or idx >= len(self.page_rects):
            return
        sx, sy = drag.get("start", (0.0, 0.0))
        ex, ey = drag.get("current", (sx, sy))
        x0, x1 = sorted((sx, ex))
        y0, y1 = sorted((sy, ey))
        if kind in ("rect", "ellipse"):
            if x1 - x0 < 2.0 or y1 - y0 < 2.0:
                return
            self._push_op({
                "kind": kind, "page": idx, "rect": [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)],
                "color": self._annot_color, "opacity": self._annot_opacity, "width": self._annot_width,
            })
        elif kind == "line":
            if abs(ex - sx) + abs(ey - sy) < 2.5:
                return
            self._push_op({
                "kind": "line", "page": idx,
                "p0": [round(sx, 2), round(sy, 2)], "p1": [round(ex, 2), round(ey, 2)],
                "color": self._annot_color, "opacity": max(0.55, self._annot_opacity), "width": self._annot_width,
            })
        elif kind == "ink":
            pts = drag.get("points") or []
            if len(pts) < 2:
                return
            self._push_op({
                "kind": "ink", "page": idx,
                "points": [[round(x, 2), round(y, 2)] for x, y in pts],
                "color": self._annot_color, "opacity": max(0.55, self._annot_opacity),
                "width": self._annot_width,
            })
        elif kind == "text":
            w, h = self.page_sizes[idx]
            if x1 - x0 < 28.0:
                x1 = min(w - 2.0, x0 + 170.0)
            if y1 - y0 < 16.0:
                y1 = min(h - 2.0, y0 + 44.0)
            text = self._prompt_text(i18n.tr("添加文本框"), i18n.tr("输入要写入 PDF 的文字"), "")
            if text and text.strip():
                self._push_op({
                    "kind": "text", "page": idx,
                    "rect": [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)],
                    "text": text.strip(), "color": self._annot_color,
                    "opacity": max(0.55, self._annot_opacity),
                })
        self.viewport().update()

    def _prompt_text(self, title: str, label: str, initial: str = "") -> str | None:
        dlg = _TextPromptDialog(self.window(), title=title, label=label, initial=initial)
        if dlg.exec() == dlg.DialogCode.Accepted:
            return dlg.text_value()
        return None

    def contextMenuEvent(self, event):
        if not self.doc:
            return
        menu = QMenu(self)
        sel = self.selected_text()
        act_copy = menu.addAction(i18n.tr("复制所选文字"), self.copy_selection)
        act_copy.setEnabled(bool(sel))
        act_copy.setShortcut(QKeySequence.StandardKey.Copy)
        menu.addAction(i18n.tr("全选此页文字"), self.select_all_page_text)
        if sel:
            sub = menu.addMenu(i18n.tr("标注所选文字"))
            for kind, label, ic_name in (
                ("highlight", "高亮所选", "highlight"),
                ("underline", "下划线所选", "underline"),
                ("strikeout", "删除线所选", "strike"),
                ("squiggly", "波浪线所选", "squiggle"),
            ):
                act = sub.addAction(icon(ic_name, theme.TEXT2, 15), i18n.tr(label))
                act.triggered.connect(lambda _checked=False, k=kind: self._markup_from_menu(k))
            sub.addSeparator()
            for kind, label in (("rect", "框选标记"), ("ellipse", "椭圆圈注"), ("ink", "自由圈画")):
                act = sub.addAction(i18n.tr(label))
                act.triggered.connect(lambda _checked=False, k=kind: self.set_tool(k))
            menu.addSeparator()
        else:
            menu.addAction(icon("highlight", theme.TEXT2, 15), i18n.tr("高亮工具"),
                           lambda: self.set_tool("highlight"))
            menu.addAction(icon("pen", theme.TEXT2, 15), i18n.tr("自由圈画工具"),
                           lambda: self.set_tool("ink"))
        menu.addSeparator()
        undo = menu.addAction(icon("undo", theme.TEXT2, 15), i18n.tr("撤销标注"), self.undo_annotation)
        undo.setEnabled(bool(self._ops))
        redo = menu.addAction(icon("redo", theme.TEXT2, 15), i18n.tr("重做标注"), self.redo_annotation)
        redo.setEnabled(bool(self._redo))
        menu.addSeparator()
        save = menu.addAction(icon("save", theme.TEXT2, 15), i18n.tr("保存标注到 PDF"), lambda: self.save_annotations())
        save.setEnabled(bool(self._ops))
        menu.addAction(icon("export", theme.TEXT2, 15), i18n.tr("另存为带标注的 PDF…"), self._save_as_dialog)
        menu.addAction(i18n.tr("导出扁平化副本…"), lambda: self._export_dialog(flatten=True))
        if self._ops:
            page_idx = self.current_page()
            if any(int(o.get("page", -1)) == page_idx for o in self._ops):
                menu.addAction(i18n.tr("清除本页标注"), lambda: self._clear_page_dialog(page_idx))
            menu.addAction(icon("trash", theme.TEXT2, 15), i18n.tr("清空全部标注"), self._clear_all_dialog)
        menu.addSeparator()
        menu.addAction(icon("search", theme.TEXT2, 15), i18n.tr("在 PDF 中搜索"), self.focusSearchRequested.emit)
        menu.exec(event.globalPos())

    def _markup_from_menu(self, kind: str):
        if not self.apply_markup_to_selection(kind):
            self.set_tool(kind)
            self.notify.emit(i18n.tr("已切换到标记工具，请在文字上拖选"), "info")

    def _save_as_dialog(self):
        if not self.pdf_path:
            return
        src = Path(self.pdf_path)
        default = str(src.with_name(src.stem + "_annotated.pdf"))
        path, _ = QFileDialog.getSaveFileName(self, i18n.tr("另存为带标注的 PDF"), default, "PDF (*.pdf)")
        if path:
            self.save_annotations(path)

    def _export_dialog(self, flatten: bool = True):
        if not self.pdf_path:
            return
        src = Path(self.pdf_path)
        suffix = "_flattened.pdf" if flatten else "_annotated.pdf"
        default = str(src.with_name(src.stem + suffix))
        path, _ = QFileDialog.getSaveFileName(self, i18n.tr("导出 PDF 副本"), default, "PDF (*.pdf)")
        if path:
            self.save_annotations(path, flatten=flatten)

    def _confirm(self, title: str, message: str, ok_text: str = "确定", danger: bool = False) -> bool:
        dlg = _ConfirmDialog(self.window(), title=title, message=message, ok_text=ok_text, danger=danger)
        return dlg.exec() == dlg.DialogCode.Accepted

    def _clear_page_dialog(self, page_idx: int):
        if not self._ops:
            return
        if self._confirm(i18n.tr("清除本页标注"), i18n.tr("确定清除当前页上未保存的标注吗？"),
                         i18n.tr("清除本页")):
            n = self.clear_page_annotations(page_idx)
            if n:
                self.notify.emit(i18n.tr("已清除本页标注"), "info")

    def _clear_all_dialog(self):
        if not self._ops:
            return
        if self._confirm(i18n.tr("清空全部标注"), i18n.tr("确定清空全部未保存的标注吗？"),
                         i18n.tr("全部清空"), danger=True):
            self.clear_all_annotations()
            self.notify.emit(i18n.tr("已清空全部未保存的标注"), "info")

    def keyPressEvent(self, event):
        if self.doc:
            if event.matches(QKeySequence.StandardKey.Copy):
                if self._sel is not None:
                    self.copy_selection()
                    event.accept()
                    return
            if event.matches(QKeySequence.StandardKey.SelectAll):
                self.select_all_page_text()
                event.accept()
                return
            if event.key() == Qt.Key.Key_Escape:
                if self._drag:
                    self._drag = None
                    self.viewport().update()
                    event.accept()
                    return
                if self._sel is not None:
                    self._clear_selection()
                    event.accept()
                    return
            if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                key = event.key()
                if key == Qt.Key.Key_Z and not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
                    self.undo_annotation()
                    event.accept()
                    return
                if key == Qt.Key.Key_Y or (key == Qt.Key.Key_Z and (event.modifiers() & Qt.KeyboardModifier.ShiftModifier)):
                    self.redo_annotation()
                    event.accept()
                    return
        super().keyPressEvent(event)


# ---------------------------------------------------------------------------
# Small dialogs used by the reader / annotation layer
# ---------------------------------------------------------------------------
class _TextPromptDialog(BaseDialog):
    def __init__(self, parent, title: str, label: str, initial: str = ""):
        super().__init__(parent, width=440, title=title, icon_name="edit", accent=theme.ACCENT)
        lbl = QLabel(label)
        lbl.setWordWrap(True)
        lbl.setStyleSheet(f"color: {theme.TEXT2}; font-size: 13px;")
        self.body.addWidget(lbl)
        self.edit = QPlainTextEdit()
        self.edit.setPlainText(initial or "")
        self.edit.setFixedHeight(112)
        self.edit.setFont(theme.ui_font(13))
        self.edit.setStyleSheet(
            f"QPlainTextEdit {{ background: {theme.BG2}; color: {theme.TEXT}; border: 1px solid {theme.BORDER_STRONG};"
            f" border-radius: 9px; padding: 8px 10px; selection-background-color: {theme.ACCENT}; }}"
            f"QPlainTextEdit:focus {{ border: 1px solid {theme.ACCENT_HOVER}; }}"
        )
        self.body.addWidget(self.edit)
        cancel = self.add_footer_button(i18n.tr("取消"), "ghost", 88)
        cancel.clicked.connect(self.reject)
        self._ok = self.add_footer_button(i18n.tr("确定"), "primary", 96)
        self._ok.clicked.connect(self.accept)
        self._ok.setDefault(True)
        self.edit.textChanged.connect(lambda: self._ok.setEnabled(bool(self.edit.toPlainText().strip())))
        self._ok.setEnabled(bool((initial or "").strip()))

    def text_value(self) -> str:
        return self.edit.toPlainText().strip()

    def showEvent(self, event):
        super().showEvent(event)
        self.edit.setFocus()
        cur = self.edit.textCursor()
        cur.movePosition(cur.MoveOperation.End)
        self.edit.setTextCursor(cur)


class _ConfirmDialog(BaseDialog):
    def __init__(self, parent, title: str, message: str, ok_text: str = "确定", danger: bool = False):
        accent = theme.RED if danger else theme.ACCENT
        super().__init__(parent, width=430, title=title, icon_name="alert-triangle", accent=accent)
        lbl = QLabel(message)
        lbl.setWordWrap(True)
        lbl.setStyleSheet(f"color: {theme.TEXT2}; font-size: 13px;")
        self.body.addWidget(lbl)
        cancel = self.add_footer_button(i18n.tr("取消"), "ghost", 88)
        cancel.clicked.connect(self.reject)
        ok = self.add_footer_button(ok_text, "danger" if danger else "primary", 100)
        ok.clicked.connect(self.accept)
        ok.setDefault(True)


# ---------------------------------------------------------------------------
# Overlay widgets
# ---------------------------------------------------------------------------
class _EmptyArt(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(150, 124)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        cx = w / 2
        # halo
        for r, a in ((58, 12), (44, 20), (30, 24)):
            p.setPen(Qt.PenStyle.NoPen)
            ac = QColor(theme.ACCENT)
            p.setBrush(QColor(ac.red(), ac.green(), ac.blue(), a))
            p.drawEllipse(QPointF(cx, 64), r, r)
        # back sheet
        p.save()
        p.translate(cx, 64)
        p.rotate(8)
        p.setPen(QPen(QColor(theme.BORDER_STRONG), 1.2))
        p.setBrush(QColor(theme.BG3))
        p.drawRoundedRect(QRectF(-34, -44, 68, 88), 7, 7)
        p.restore()
        # front sheet
        p.save()
        p.translate(cx, 64)
        p.rotate(-4)
        p.setPen(QPen(QColor(theme.ACCENT_HOVER), 1.3))
        p.setBrush(QColor("#F7F9FF"))
        p.drawRoundedRect(QRectF(-35, -45, 70, 90), 7, 7)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(theme.ACCENT_PRESS))
        p.drawRoundedRect(QRectF(-22, -30, 28, 6), 3, 3)
        p.setBrush(QColor("#C2CADD"))
        for i in range(5):
            p.drawRoundedRect(QRectF(-22, -14 + i * 11, 44 if i != 4 else 28, 3.5), 1.7, 1.7)
        p.restore()
        # gold star
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(theme.GOLD))
        sx, sy, r1, r2 = cx + 33, 25, 13, 3.5
        star = []
        for i in range(8):
            ang = -math.pi / 2 + i * math.pi / 4
            rr = r1 if i % 2 == 0 else r2
            star.append(QPointF(sx + math.cos(ang) * rr, sy + math.sin(ang) * rr))
        from PySide6.QtGui import QPolygonF
        p.drawPolygon(QPolygonF(star))
        p.end()


class EmptyOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addStretch(1)
        art = _EmptyArt(self)
        lay.addWidget(art, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(10)
        self.title = QLabel("等待首次编译")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title.setFont(theme.ui_font(16, 700))
        self.title.setStyleSheet(f"color: {theme.TEXT};")
        lay.addWidget(self.title)
        lay.addSpacing(4)
        self.subtitle = QLabel("点击「编译 PDF」或按 Ctrl + Enter")
        self.subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle.setFont(theme.ui_font(12))
        self.subtitle.setStyleSheet(f"color: {theme.TEXT2};")
        lay.addWidget(self.subtitle)
        lay.addSpacing(14)
        chip = QLabel("TinyTeX · 本地离线排版")
        chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        chip.setFont(theme.ui_font(11, 600))
        chip.setStyleSheet(f"color: {theme.GOLD_SOFT}; background: rgba(232,194,138,0.09); border: 1px solid rgba(232,194,138,0.24); border-radius: 11px; padding: 5px 12px;")
        lay.addWidget(chip, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addStretch(1)

    def set_state(self, title: str, subtitle: str):
        self.title.setText(title)
        self.subtitle.setText(subtitle)

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(theme.PREVIEW_BG))
        # subtle grid to match PdfView
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 9))
        for y in range(0, self.height() + 26, 26):
            for x in range(0, self.width() + 26, 26):
                p.drawEllipse(QPointF(x, y), 0.8, 0.8)
        p.end()


class BusyOverlay(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"BusyOverlay {{ background: {theme.POPUP_BG}; border: 1px solid {theme.BORDER_STRONG}; border-radius: 12px; }}")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 10, 18, 10)
        lay.setSpacing(10)
        self.spinner = _Spinner(self)
        lay.addWidget(self.spinner)
        col = QVBoxLayout()
        col.setSpacing(1)
        self.title = QLabel("正在排版…")
        self.title.setStyleSheet(f"color: {theme.TEXT}; font-size: 12px; font-weight: 600; border: none; background: transparent;")
        self.detail = QLabel("TinyTeX")
        self.detail.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px; border: none; background: transparent;")
        col.addWidget(self.title); col.addWidget(self.detail)
        lay.addLayout(col)
        self.setFixedSize(246, 58)
        self.hide()

    def set_detail(self, text: str):
        self.detail.setText(text)

    def showEvent(self, event):
        self.spinner.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self.spinner.stop()
        super().hideEvent(event)


class _Spinner(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(24, 24)
        self.angle = 0
        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self._tick)

    def start(self):
        self.timer.start()

    def stop(self):
        self.timer.stop()

    def _tick(self):
        self.angle = (self.angle + 7) % 360
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = QPen(QColor(255, 255, 255, 34), 2.4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawArc(QRectF(3, 3, 18, 18), 0, 360 * 16)
        pen.setColor(QColor(theme.ACCENT_HOVER))
        p.setPen(pen)
        p.drawArc(QRectF(3, 3, 18, 18), (-self.angle) * 16, 112 * 16)
        p.end()


class ErrorBanner(QFrame):
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(f"ErrorBanner {{ background: {theme.DANGER_BG}; border: 1px solid rgba(255,124,147,0.42); border-radius: 10px; }}")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(13, 8, 12, 8)
        lay.setSpacing(8)
        ic = QLabel(); ic.setPixmap(pixmap("alert-triangle", theme.RED, 17)); ic.setStyleSheet("border: none; background: transparent;")
        lay.addWidget(ic)
        self.label = QLabel("编译未通过")
        self.label.setStyleSheet(f"color: {theme.DANGER_SOFT}; font-size: 12px; border: none; background: transparent;")
        lay.addWidget(self.label, 1)
        more = QLabel("查看诊断  →")
        more.setStyleSheet(f"color: {theme.RED}; font-size: 12px; font-weight: 600; border: none; background: transparent;")
        lay.addWidget(more)
        self.hide()

    def mousePressEvent(self, event):
        self.clicked.emit()
        super().mousePressEvent(event)


class _PreviewBody(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("PreviewBody")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.view = PdfView(self)
        lay.addWidget(self.view)
        self.empty = EmptyOverlay(self)
        self.empty.raise_()
        self.busy = BusyOverlay(self)
        self.error = ErrorBanner(self)
        self.error.raise_()
        self.busy.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        r = self.rect()
        self.empty.setGeometry(r)
        self.busy.move((r.width() - self.busy.width()) // 2, max(12, r.height() - self.busy.height() - 22))
        self.error.setGeometry(14, max(12, r.height() - 58), max(100, r.width() - 28), 44)
        if self.empty.isVisible():
            self.empty.raise_()
        if self.error.isVisible():
            self.error.raise_()
        if self.busy.isVisible():
            self.busy.raise_()


# ---------------------------------------------------------------------------
# Preview pane with header controls
# ---------------------------------------------------------------------------
class PreviewPane(QFrame):
    engineChanged = Signal(str)
    autoChanged = Signal(bool)
    showLogRequested = Signal()
    openExternalRequested = Signal()
    notify = Signal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("PreviewPane")
        self.setMinimumWidth(360)
        self._color = ANNOT_COLORS[0][0]
        self._width_val = 2.5
        self._search_query_last = ""
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame()
        header.setObjectName("PaneHeader")
        header.setFixedHeight(46)
        h = QHBoxLayout(header)
        h.setContentsMargins(12, 0, 8, 0)
        h.setSpacing(5)

        self.dot = _StatusDot(self)
        h.addWidget(self.dot)
        self.title_label = QLabel("PREVIEW")
        self.title_label.setFont(theme.display_font(11, 600, 1.3))
        self.title_label.setStyleSheet(f"color: {theme.TEXT2};")
        h.addWidget(self.title_label)
        h.addSpacing(4)

        self.prev_btn = QPushButton(); self.prev_btn.setIcon(icon("chevron-left", theme.TEXT2, 15)); self.prev_btn.setIconSize(QSize(15, 15)); self.prev_btn.setFixedSize(24, 24); self.prev_btn.setProperty("variant", "icon"); self.prev_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.prev_btn.setToolTip("上一页")
        self.page_label = QLabel("— / —")
        self.page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.page_label.setFont(theme.mono_font(11, 500))
        self.page_label.setStyleSheet(f"color: {theme.MUTED}; min-width: 48px;")
        self.next_btn = QPushButton(); self.next_btn.setIcon(icon("chevron-right", theme.TEXT2, 15)); self.next_btn.setIconSize(QSize(15, 15)); self.next_btn.setFixedSize(24, 24); self.next_btn.setProperty("variant", "icon"); self.next_btn.setCursor(Qt.CursorShape.PointingHandCursor); self.next_btn.setToolTip("下一页")
        h.addWidget(self.prev_btn); h.addWidget(self.page_label); h.addWidget(self.next_btn)
        h.addSpacing(6)

        self.engine_combo = QComboBox()
        self.engine_combo.setFixedHeight(30)
        self.engine_combo.setFixedWidth(112)
        self.engine_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.engine_combo.setToolTip("排版引擎")
        for label, key in (("pdfLaTeX", "pdflatex"), ("XeLaTeX", "xelatex"), ("LuaLaTeX", "lualatex")):
            self.engine_combo.addItem(label, key)
        h.addWidget(self.engine_combo)
        h.addSpacing(2)
        self.auto_switch = ToggleSwitch(self)
        self.auto_switch.setToolTip("自动编译：停止输入约 1 秒后自动保存并编译")
        h.addWidget(self.auto_switch)
        self.auto_label = QLabel("自动")
        self.auto_label.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        self.auto_label.setToolTip("自动保存并编译")
        h.addWidget(self.auto_label)
        self.search_btn = self._tool("search", i18n.tr("在 PDF 中搜索 (Ctrl + F)"))
        self.search_btn.setObjectName("PdfSearchOpen")
        self.search_btn.setEnabled(False)
        h.addWidget(self.search_btn)
        h.addSpacing(2)
        h.addStretch(1)

        self.zoom_out_btn = self._tool("zoom-out", "缩小预览 (Ctrl + -)")
        h.addWidget(self.zoom_out_btn)
        self.zoom_label = QPushButton("100%")
        self.zoom_label.setProperty("variant", "tool")
        self.zoom_label.setFixedWidth(56)
        self.zoom_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.zoom_label.setToolTip("重置为 100%")
        self.zoom_label.setFont(theme.mono_font(11, 500))
        h.addWidget(self.zoom_label)
        self.zoom_in_btn = self._tool("zoom-in", "放大预览 (Ctrl + +)")
        h.addWidget(self.zoom_in_btn)
        self.fit_width_btn = self._tool("fit-width", "适合宽度", checkable=True)
        self.fit_width_btn.setChecked(True)
        h.addWidget(self.fit_width_btn)
        self.fit_page_btn = self._tool("fit-page", "适合页面", checkable=True)
        h.addWidget(self.fit_page_btn)
        self.external_btn = self._tool("external", "用系统默认阅读器打开 PDF")
        h.addWidget(self.external_btn)

        root.addWidget(header)

        self.progress = QFrame()
        self.progress.setFixedHeight(2)
        self.progress.setStyleSheet(f"QFrame {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {theme.PROGRESS_GRAD_1}, stop:0.5 {theme.PROGRESS_GRAD_2}, stop:1 {theme.PROGRESS_GRAD_3}); border: none; }}")
        self.progress.hide()
        root.addWidget(self.progress)

        self.body = _PreviewBody(self)
        self.view = self.body.view
        root.addWidget(self.body, 1)
        self.annot_bar = self._build_annot_bar()
        self.annot_bar.hide()
        root.insertWidget(2, self.annot_bar)
        self.search_bar = self._build_search_bar()
        self.search_bar.hide()
        root.insertWidget(3, self.search_bar)

        self._fit_group = QButtonGroup(self)
        self._fit_group.setExclusive(False)
        self._fit_group.addButton(self.fit_width_btn)
        self._fit_group.addButton(self.fit_page_btn)

        # signals
        self.engine_combo.currentIndexChanged.connect(self._emit_engine)
        self.auto_switch.toggled.connect(self.autoChanged.emit)
        self.prev_btn.clicked.connect(lambda: self.goto_page(self.view.current_page() - 1))
        self.next_btn.clicked.connect(lambda: self.goto_page(self.view.current_page() + 1))
        self.zoom_out_btn.clicked.connect(self.view.zoom_out)
        self.zoom_in_btn.clicked.connect(self.view.zoom_in)
        self.zoom_label.clicked.connect(self.view.reset_zoom)
        self.fit_width_btn.clicked.connect(self.view.fit_width)
        self.fit_page_btn.clicked.connect(self.view.fit_page)
        self.external_btn.clicked.connect(self.openExternalRequested.emit)
        self.body.error.clicked.connect(self.showLogRequested.emit)
        self.view.pageChanged.connect(self._on_page_changed)
        self.view.zoomChanged.connect(self._on_zoom_changed)
        self.view.loadFailed.connect(self._on_load_failed)
        self.view.selectionChanged.connect(lambda _has: self._update_annot_ui())
        self.view.annotationsChanged.connect(self._on_annotations_changed)
        self.view.notify.connect(self._forward_notify)
        self.view.searchChanged.connect(self._on_search_results)
        self.view.focusSearchRequested.connect(self.open_search)
        self.view.toolChanged.connect(self._sync_tool_ui)
        self.search_btn.clicked.connect(self.open_search)
        self._update_annot_ui()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        w = self.width()
        self.title_label.setVisible(w >= 650)
        self.auto_label.setVisible(w >= 590)
        self.zoom_in_btn.setVisible(w >= 580)
        self.zoom_out_btn.setVisible(w >= 580)
        self.fit_page_btn.setVisible(w >= 480)
        self.external_btn.setVisible(w >= 480)

    def _tool(self, name: str, tip: str, checkable: bool = False) -> QPushButton:
        b = QPushButton()
        b.setIcon(icon(name, theme.TEXT2, 17))
        b.setIconSize(QSize(17, 17))
        b.setFixedSize(28, 28)
        b.setProperty("variant", "icon")
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setToolTip(tip)
        if checkable:
            b.setCheckable(True)
        return b

    # ---- annotation toolbar & search bar ----------------------------------
    def _build_annot_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("PdfAnnotBar")
        bar.setStyleSheet(
            f"#PdfAnnotBar {{ background: {theme.BG2}; border-bottom: 1px solid {theme.BORDER}; }}"
            f"#PdfAnnotBar QPushButton[variant='icon'] {{ border-radius: 6px; }}"
            f"#PdfAnnotBar QPushButton[variant='icon']:checked {{ background: {theme.ACCENT}; }}"
        )
        lay = QVBoxLayout(bar)
        lay.setContentsMargins(8, 4, 8, 5)
        lay.setSpacing(3)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(2)
        specs = (
            ("select", "cursor", "选择文字（拖动复制）"),
            ("highlight", "highlight", "高亮所选文字"),
            ("underline", "underline", "下划线标注"),
            ("strikeout", "strike", "删除线标注"),
            ("squiggly", "squiggle", "波浪线标注"),
            ("rect", "square", "矩形框标注"),
            ("ellipse", "circle", "椭圆圈注"),
            ("line", "line", "直线标注"),
            ("ink", "pen", "自由圈画"),
            ("text", "type", "插入文本框"),
            ("note", "note", "添加便签批注"),
        )
        self._tool_group = QButtonGroup(self)
        self._tool_group.setExclusive(True)
        self._tool_btns: dict[str, QPushButton] = {}
        for key, ic_name, tip in specs:
            b = self._tool(ic_name, i18n.tr(tip), checkable=True)
            b.setFixedSize(26, 26)
            b.setIconSize(QSize(15, 15))
            b.clicked.connect(lambda _checked=False, k=key: self._on_tool_clicked(k))
            self._tool_group.addButton(b)
            self._tool_btns[key] = b
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)

        row2 = QHBoxLayout()
        row2.setContentsMargins(0, 0, 0, 0)
        row2.setSpacing(4)
        self.color_btn = QPushButton()
        self.color_btn.setFixedSize(28, 26)
        self.color_btn.setIcon(icon("circle", self._color, 15))
        self.color_btn.setIconSize(QSize(15, 15))
        self.color_btn.setProperty("variant", "icon")
        self.color_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.color_btn.setToolTip(i18n.tr("标注颜色"))
        self.color_btn.clicked.connect(self._open_color_menu)
        row2.addWidget(self.color_btn)

        self.width_combo = QComboBox()
        self.width_combo.setFixedSize(64, 26)
        self.width_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.width_combo.setToolTip(i18n.tr("笔画粗细"))
        self.width_combo.setFont(theme.ui_font(11))
        for val, name in ANNOT_WIDTHS:
            self.width_combo.addItem(i18n.tr(name), val)
        self.width_combo.setCurrentIndex(1)
        self.width_combo.currentIndexChanged.connect(self._on_width_changed)
        row2.addWidget(self.width_combo)

        sep = QFrame()
        sep.setFixedSize(1, 18)
        sep.setStyleSheet(f"background: {theme.BORDER_STRONG};")
        row2.addSpacing(2)
        row2.addWidget(sep)
        row2.addSpacing(2)

        self.undo_btn = self._tool("undo", i18n.tr("撤销标注 (Ctrl + Z)"))
        self.undo_btn.setFixedSize(26, 26)
        self.undo_btn.setIconSize(QSize(15, 15))
        self.undo_btn.clicked.connect(self.view.undo_annotation)
        row2.addWidget(self.undo_btn)
        self.redo_btn = self._tool("redo", i18n.tr("重做标注 (Ctrl + Y)"))
        self.redo_btn.setFixedSize(26, 26)
        self.redo_btn.setIconSize(QSize(15, 15))
        self.redo_btn.clicked.connect(self.view.redo_annotation)
        row2.addWidget(self.redo_btn)
        self.save_annot_btn = self._tool("save", i18n.tr("保存标注到 PDF"))
        self.save_annot_btn.setFixedSize(26, 26)
        self.save_annot_btn.setIconSize(QSize(15, 15))
        self.save_annot_btn.clicked.connect(lambda: self.view.save_annotations())
        row2.addWidget(self.save_annot_btn)
        self.more_btn = self._tool("more", i18n.tr("更多标注操作"))
        self.more_btn.setFixedSize(26, 26)
        self.more_btn.setIconSize(QSize(15, 15))
        self.more_btn.clicked.connect(self._open_more_menu)
        row2.addWidget(self.more_btn)
        row2.addStretch(1)
        lay.addLayout(row2)
        return bar

    def _build_search_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("PdfSearchBar")
        bar.setFixedHeight(38)
        bar.setStyleSheet(f"#PdfSearchBar {{ background: {theme.BG2}; border-bottom: 1px solid {theme.BORDER}; }}")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(10, 4, 8, 4)
        lay.setSpacing(5)
        ic = QLabel()
        ic.setPixmap(pixmap("search", theme.MUTED, 14))
        ic.setStyleSheet("border: none; background: transparent;")
        lay.addWidget(ic)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(i18n.tr("在 PDF 中查找文字…"))
        self.search_edit.setFixedHeight(28)
        self.search_edit.setFont(theme.ui_font(12))
        self.search_edit.setStyleSheet(
            f"QLineEdit {{ background: {theme.BG0}; color: {theme.TEXT}; border: 1px solid {theme.BORDER_STRONG};"
            f" border-radius: 7px; padding: 2px 8px; selection-background-color: {theme.ACCENT}; }}"
            f"QLineEdit:focus {{ border: 1px solid {theme.ACCENT_HOVER}; }}"
        )
        self.search_edit.installEventFilter(self)
        lay.addWidget(self.search_edit, 1)
        self.search_count = QLabel("")
        self.search_count.setMinimumWidth(42)
        self.search_count.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.search_count.setFont(theme.mono_font(10, 500))
        self.search_count.setStyleSheet(f"color: {theme.MUTED}; border: none; background: transparent;")
        lay.addWidget(self.search_count)
        self.search_prev_btn = self._tool("chevron-up", i18n.tr("上一个匹配"))
        self.search_next_btn = self._tool("chevron-down", i18n.tr("下一个匹配"))
        for b in (self.search_prev_btn, self.search_next_btn):
            b.setFixedSize(24, 24)
            b.setIconSize(QSize(14, 14))
            lay.addWidget(b)
        self.search_close_btn = self._tool("close", i18n.tr("关闭搜索 (Esc)"))
        self.search_close_btn.setFixedSize(24, 24)
        self.search_close_btn.setIconSize(QSize(13, 13))
        lay.addWidget(self.search_close_btn)

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(220)
        self._search_timer.timeout.connect(self._run_search)
        self.search_edit.textChanged.connect(self._on_search_text_changed)
        self.search_prev_btn.clicked.connect(self.view.search_prev)
        self.search_next_btn.clicked.connect(self.view.search_next)
        self.search_close_btn.clicked.connect(self.close_search)
        return bar

    def eventFilter(self, obj, event):
        if obj is getattr(self, "search_edit", None) and event.type() == QEvent.Type.KeyPress:
            key = event.key()
            if key == Qt.Key.Key_Escape:
                self.close_search()
                return True
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self._on_search_return()
                return True
        return super().eventFilter(obj, event)

    def _on_search_text_changed(self, text: str):
        self._search_timer.stop()
        if not text.strip():
            self._search_query_last = ""
            self.view.clear_search()
            self.search_count.setText("")
            return
        self._search_timer.start()

    def _run_search(self):
        text = self.search_edit.text().strip()
        self._search_query_last = text
        self.view.set_search_query(text)

    def _on_search_return(self):
        text = self.search_edit.text().strip()
        if not text:
            return
        if text != self._search_query_last or not self.view._search_hits:
            self._run_search()
        else:
            self.view.search_next()

    def _on_search_results(self, total: int, idx: int, _total: int):
        if not hasattr(self, "search_count"):
            return
        if total > 0:
            self.search_count.setText(f"{idx + 1}/{total}")
        elif getattr(self, "search_edit", None) is not None and self.search_edit.text().strip():
            self.search_count.setText(i18n.tr("无匹配"))
        else:
            self.search_count.setText("")

    def open_search(self):
        if not self.view.has_document():
            self.notify.emit(i18n.tr("请先编译或打开 PDF"), "info")
            return
        if not self.search_bar.isVisible():
            self.search_bar.show()
        self.search_edit.setFocus()
        self.search_edit.selectAll()
        if self.search_edit.text().strip():
            self._run_search()

    def close_search(self):
        self._search_timer.stop()
        self.search_bar.hide()
        self._search_query_last = ""
        self.view.clear_search()
        self.search_count.setText("")
        self.view.setFocus()

    def _on_tool_clicked(self, tool: str):
        if tool in TEXT_MARKUP_TOOLS and self.view.apply_markup_to_selection(tool):
            self.view.set_tool("select")
            self._sync_tool_ui("select")
            return
        self.view.set_tool(tool)

    def _sync_tool_ui(self, tool: str):
        btn = getattr(self, "_tool_btns", {}).get(tool)
        if btn is not None and not btn.isChecked():
            btn.blockSignals(True)
            btn.setChecked(True)
            btn.blockSignals(False)

    def _open_color_menu(self):
        menu = QMenu(self)
        for hexv, name in ANNOT_COLORS:
            act = menu.addAction(icon("circle", hexv, 14), i18n.tr(name))
            act.setData(hexv)
            if hexv.lower() == self._color.lower():
                f = act.font()
                f.setBold(True)
                act.setFont(f)
        chosen = menu.exec(self.color_btn.mapToGlobal(QPoint(0, self.color_btn.height())))
        if chosen is not None and chosen.data():
            self._set_color(chosen.data())

    def _set_color(self, hexv: str):
        self._color = hexv
        self.color_btn.setIcon(icon("circle", hexv, 15))
        self.view.set_annot_style(color=hexv)

    def _on_width_changed(self, idx: int):
        val = self.width_combo.itemData(idx)
        if val is not None:
            self._width_val = float(val)
            self.view.set_annot_style(width=self._width_val)

    def _open_more_menu(self):
        menu = QMenu(self)
        menu.addAction(icon("export", theme.TEXT2, 15), i18n.tr("另存为带标注的 PDF…"), self.view._save_as_dialog)
        menu.addAction(i18n.tr("导出扁平化副本…"), lambda: self.view._export_dialog(flatten=True))
        menu.addSeparator()
        page_idx = self.view.current_page()
        page_ops = any(int(o.get("page", -1)) == page_idx for o in self.view._ops)
        act_clear_page = menu.addAction(i18n.tr("清除本页标注"), lambda: self.view._clear_page_dialog(page_idx))
        act_clear_page.setEnabled(page_ops)
        act_clear_all = menu.addAction(icon("trash", theme.TEXT2, 15), i18n.tr("清空全部标注"), self.view._clear_all_dialog)
        act_clear_all.setEnabled(self.view.has_pending_annotations())
        menu.exec(self.more_btn.mapToGlobal(QPoint(0, self.more_btn.height())))

    def _on_annotations_changed(self, has_pending: bool):
        self._update_annot_ui()

    def _forward_notify(self, message: str, level: str = "info"):
        self.notify.emit(message, level)

    def _update_annot_ui(self):
        if not hasattr(self, "save_annot_btn"):
            return
        doc_ok = self.view.has_document()
        for b in getattr(self, "_tool_btns", {}).values():
            b.setEnabled(doc_ok)
        for w in (getattr(self, "color_btn", None), getattr(self, "width_combo", None),
                  getattr(self, "more_btn", None)):
            if w is not None:
                w.setEnabled(doc_ok)
        if hasattr(self, "undo_btn"):
            self.undo_btn.setEnabled(doc_ok and self.view.can_undo())
            self.redo_btn.setEnabled(doc_ok and self.view.can_redo())
            self.save_annot_btn.setEnabled(doc_ok and self.view.has_pending_annotations())

    def confirm_pending_annotations(self, action_label: str = "继续") -> str:
        """Ask what to do with unsaved PDF annotations. Returns save/discard/cancel."""
        if not self.view.has_pending_annotations():
            return "continue"
        count = self.view.pending_annotation_count()
        dlg = BaseDialog(
            self.window(), width=480, title=i18n.tr("PDF 标注尚未保存"),
            subtitle=i18n.tr("这些标注尚未写入 PDF 文件，请选择处理方式。"),
            icon_name="alert-triangle", accent=theme.AMBER,
        )
        msg = QLabel(i18n.tr("当前有 {n} 处未保存的标注。{action}前要保存它们吗？").replace("{n}", str(count)).replace("{action}", i18n.tr(action_label)))
        msg.setWordWrap(True)
        msg.setStyleSheet(f"color: {theme.TEXT2}; font-size: 13px;")
        dlg.body.addWidget(msg)
        choice = {"v": "cancel"}
        cancel = dlg.add_footer_button(i18n.tr("取消"), "ghost", 86)
        cancel.clicked.connect(dlg.reject)
        discard = dlg.add_footer_button(i18n.tr("放弃标注"), "secondary", 108)
        discard.clicked.connect(lambda: (choice.__setitem__("v", "discard"), dlg.accept()))
        save = dlg.add_footer_button(i18n.tr("保存标注"), "primary", 108)
        save.clicked.connect(lambda: (choice.__setitem__("v", "save"), dlg.accept()))
        save.setDefault(True)
        dlg.exec()
        return choice["v"]

    def _resolve_pending_for(self, action_label: str) -> bool:
        if not self.view.has_pending_annotations():
            return True
        choice = self.confirm_pending_annotations(action_label)
        if choice == "cancel":
            return False
        if choice == "discard":
            self.view.clear_pending_annotations()
            return True
        if choice == "save":
            return self.view.save_annotations()
        return True

    def _emit_engine(self, idx: int):
        key = self.engine_combo.itemData(idx)
        if key:
            self.engineChanged.emit(key)
        self.view.setFocus()

    def set_engine(self, key: str):
        idx = self.engine_combo.findData(key)
        if idx >= 0:
            self.engine_combo.blockSignals(True)
            self.engine_combo.setCurrentIndex(idx)
            self.engine_combo.blockSignals(False)

    def engine(self) -> str:
        return self.engine_combo.currentData() or "pdflatex"

    def set_auto(self, enabled: bool):
        self.auto_switch.blockSignals(True)
        self.auto_switch.setChecked(enabled)
        self.auto_switch.blockSignals(False)

    def _on_page_changed(self, page: int, total: int):
        self.page_label.setText(f"{page} / {total}")
        self.prev_btn.setEnabled(page > 1)
        self.next_btn.setEnabled(page < total)

    def _on_zoom_changed(self, zoom: float):
        self.zoom_label.setText(f"{round(zoom * 100)}%")
        self.fit_width_btn.blockSignals(True)
        self.fit_page_btn.blockSignals(True)
        self.fit_width_btn.setChecked(self.view.fit_mode == "width")
        self.fit_page_btn.setChecked(self.view.fit_mode == "page")
        self.fit_width_btn.blockSignals(False)
        self.fit_page_btn.blockSignals(False)

    def _on_load_failed(self, message: str):
        self.show_empty("无法显示 PDF", message)

    def goto_page(self, idx: int):
        if self.view.page_count():
            idx = max(0, min(self.view.page_count() - 1, idx))
            self.view.scroll_to_page(idx, center=False)

    # ---- state helpers -----------------------------------------------------
    def load_pdf(self, path: str | Path, preserve_view: bool = True) -> bool:
        if not self._resolve_pending_for(i18n.tr("载入新的 PDF")):
            return False
        ok = self.view.load_pdf(path, preserve_view=preserve_view)
        if ok:
            self.body.empty.hide()
            self.body.error.hide()
            self.annot_bar.show()
            self.search_btn.setEnabled(True)
            self.search_bar.hide()
            self._search_query_last = ""
            if hasattr(self, "search_edit"):
                self.search_edit.blockSignals(True)
                self.search_edit.clear()
                self.search_edit.blockSignals(False)
            if hasattr(self, "search_count"):
                self.search_count.setText("")
            self.view.set_annot_style(color=self._color, width=self._width_val)
            self.view.set_tool("select")
            self._sync_tool_ui("select")
            self._on_page_changed(self.view.current_page() + 1, self.view.page_count())
            self.page_label.setText(f"{self.view.current_page() + 1} / {self.view.page_count()}")
            self._update_annot_ui()
        return ok

    def clear_document(self, empty_title: str = "等待首次编译", empty_subtitle: str = "点击「编译 PDF」或按 Ctrl + Enter") -> bool:
        if not self._resolve_pending_for(i18n.tr("关闭当前 PDF")):
            return False
        self._search_timer.stop()
        self.search_bar.hide()
        if hasattr(self, "search_edit"):
            self.search_edit.blockSignals(True)
            self.search_edit.clear()
            self.search_edit.blockSignals(False)
        if hasattr(self, "search_count"):
            self.search_count.setText("")
        self._search_query_last = ""
        self.view.close_document()
        self.annot_bar.hide()
        self.search_btn.setEnabled(False)
        self.page_label.setText("— / —")
        self.show_empty(empty_title, empty_subtitle)
        self._update_annot_ui()
        return True

    def show_empty(self, title: str, subtitle: str):
        self.body.empty.set_state(title, subtitle)
        self.body.empty.show()
        self.body.empty.raise_()

    def set_busy(self, busy: bool, detail: str = "TinyTeX"):
        if busy:
            self.body.busy.set_detail(detail)
            self.body.busy.move((self.body.width() - self.body.busy.width()) // 2, max(12, self.body.height() - self.body.busy.height() - 22))
            self.body.busy.show()
            self.body.busy.raise_()
            self.progress.show()
            self.dot.set_color(theme.GOLD)
        else:
            self.body.busy.hide()
            self.progress.hide()
            self.dot.set_color(theme.ACCENT)

    def show_error(self, count: int = 1):
        self.dot.set_color(theme.RED)
        self.body.error.label.setText(f"编译未通过 · {count} 个问题待查看" if count else "编译未通过 · 请查看日志")
        self.body.error.setGeometry(14, max(12, self.body.height() - 58), max(100, self.body.width() - 28), 44)
        if self.view.page_count() == 0 and self.body.empty.isVisible():
            detail = f"发现 {count} 个问题 · 在下方日志中定位并修正后重新编译" if count else "请查看下方日志后重新编译"
            self.body.empty.set_state("编译未通过", detail)
        self.body.error.show()
        self.body.error.raise_()
        self.set_busy(False)
        self.dot.set_color(theme.RED)

    def clear_error(self):
        self.body.error.hide()
        self.dot.set_color(theme.GREEN)

    def set_success(self):
        self.body.error.hide()
        self.set_busy(False)
        self.dot.set_color(theme.GREEN)

    def set_idle(self):
        self.body.error.hide()
        self.set_busy(False)
        self.dot.set_color(theme.ACCENT)


class _StatusDot(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(10, 10)
        self.c = QColor(theme.ACCENT)

    def set_color(self, c: str):
        self.c = QColor(c)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.PenStyle.NoPen)
        glow = QColor(self.c)
        glow.setAlpha(50)
        p.setBrush(glow)
        p.drawEllipse(QRectF(0, 0, 10, 10))
        p.setBrush(self.c)
        p.drawEllipse(QRectF(2.5, 2.5, 5, 5))
        p.end()