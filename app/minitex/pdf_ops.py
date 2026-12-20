"""PDF annotation primitives shared by the inline reader and its tests.

Coordinates in annotation operations use the *displayed* page space (points,
origin at the top-left corner of the rotated page).  PyMuPDF expects annotation
coordinates in unrotated page space, so the helpers convert automatically when
a page carries a /Rotate value.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pymupdf

ANNOT_TEXT_KINDS = ("highlight", "underline", "strikeout", "squiggly")
ANNOT_SHAPE_KINDS = ("rect", "ellipse", "line", "ink", "text", "note")
ANNOT_KINDS = ANNOT_TEXT_KINDS + ANNOT_SHAPE_KINDS

_CJK_FONT_CACHE: list[str] = []


def find_cjk_font() -> str | None:
    """Locate an embeddable CJK font for free-text boxes.

    PyMuPDF's built-in CJK FreeText path drops some simplified Chinese glyphs,
    so text boxes are written into the page with an explicitly embedded font.
    Windows system fonts are preferred, then the bundled Fandol font, then a
    built-in fallback handled by the caller.
    """
    if _CJK_FONT_CACHE:
        return _CJK_FONT_CACHE[0]
    candidates: list[Path] = []
    win = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    for name in ("msyh.ttc", "msyh.ttf", "simsun.ttc", "simhei.ttf", "Deng.ttf", "NotoSansCJKsc-Regular.otf"):
        candidates.append(win / name)
    here = Path(__file__).resolve()
    roots = [Path(sys.executable).resolve().parent, here.parents[2] if len(here.parents) > 2 else here.parent]
    for root in roots:
        t = root / "TinyTeX" / "texmf-dist" / "fonts" / "opentype" / "public" / "fandol" / "FandolHei-Regular.otf"
        candidates.append(t)
    candidates.extend([
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
    ])
    for c in candidates:
        try:
            if c.is_file():
                _CJK_FONT_CACHE.append(str(c))
                return str(c)
        except OSError:
            continue
    return None


def hex_to_rgb(value: str) -> tuple[float, float, float]:
    s = str(value or "").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        s = "FFD43B"
    try:
        return (int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0)
    except ValueError:
        return (1.0, 0.83, 0.23)


def tint_rgb(rgb: tuple[float, float, float], ratio: float = 0.18) -> tuple[float, float, float]:
    """Mix a colour with white; used for the free-text annotation fill."""
    return tuple(max(0.0, min(1.0, 1.0 - (1.0 - c) * ratio)) for c in rgb)


def _display_point(page, x: float, y: float) -> pymupdf.Point:
    p = pymupdf.Point(float(x), float(y))
    if page.rotation:
        p = p * page.derotation_matrix
    return p


def _display_rect(page, rect) -> pymupdf.Rect:
    x0, y0, x1, y1 = [float(v) for v in rect]
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    if not page.rotation:
        return pymupdf.Rect(x0, y0, x1, y1)
    pts = [_display_point(page, x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return pymupdf.Rect(min(p.x for p in pts), min(p.y for p in pts),
                        max(p.x for p in pts), max(p.y for p in pts))


def page_rect_to_display(page, rect) -> tuple[float, float, float, float]:
    """Convert an unrotated page rectangle to displayed page coordinates."""
    r = pymupdf.Rect(rect)
    if page.rotation:
        r = r * page.rotation_matrix
    return (float(r.x0), float(r.y0), float(r.x1), float(r.y1))


def _estimated_lines(text: str, width: float, fontsize: float) -> int:
    usable = max(fontsize * 2, width - 10.0)
    lines = 0
    unit = fontsize * 0.98
    for para in (text or "").split("\n"):
        acc = 0.0
        count = 1
        for ch in para:
            w = unit if ord(ch) >= 128 else unit * 0.56
            if acc + w > usable and acc > 0:
                count += 1
                acc = 0.0
            acc += w
        lines += count
    return max(1, lines)


def _draw_text_box(page, rect, text: str, rgb: tuple[float, float, float], opacity: float) -> None:
    """Draw a tinted text box with fully embedded CJK glyphs into page content.

    PyMuPDF's built-in FreeText + CJK path drops some simplified glyphs, so the
    box is painted with an embedded system/bundled font instead (verified by
    rendering and text extraction tests).
    """
    r = _display_rect(page, rect)
    page_rect = page.rect
    r.x0 = max(page_rect.x0 + 2, min(r.x0, page_rect.x1 - 20))
    r.x1 = max(r.x0 + 20, min(r.x1, page_rect.x1 - 2))
    r.y0 = max(page_rect.y0 + 2, min(r.y0, page_rect.y1 - 14))
    r.y1 = max(r.y0 + 16, min(r.y1, page_rect.y1 - 2))
    if r.width < 48:
        r.x1 = min(page_rect.x1 - 2, r.x0 + 48)
    # Reserve enough height for the whole note so it is never clipped.
    fontsize = 11.0
    need = 12.0 + _estimated_lines(text, r.width, fontsize) * (fontsize * 1.42)
    if need > r.height:
        r.y1 = min(page_rect.y1 - 2, r.y0 + need)
    if r.height < 24:
        r.y1 = min(page_rect.y1 - 2, r.y0 + 24)
    fontfile = find_cjk_font()
    tint = tint_rgb(rgb, 0.16)
    page.draw_rect(r, color=rgb, fill=tint, width=0.8, fill_opacity=min(0.95, opacity),
                   stroke_opacity=0.9)
    inner = pymupdf.Rect(r.x0 + 5, r.y0 + 4, r.x1 - 5, r.y1 - 3)
    if inner.width <= 8 or inner.height <= 8:
        return
    for fs in (fontsize, 10.0, 9.0, 8.2, 7.5):
        try:
            if fontfile:
                rc = page.insert_textbox(inner, text, fontsize=fs, fontname="ctcjk",
                                         fontfile=fontfile, color=(0.08, 0.09, 0.12),
                                         align=0, lineheight=1.28, rotate=page.rotation)
            else:
                rc = page.insert_textbox(inner, text, fontsize=fs, fontname="china-s",
                                         color=(0.08, 0.09, 0.12), align=0, lineheight=1.28,
                                         rotate=page.rotation)
        except Exception:
            rc = -1
        if rc >= 0:
            return


def apply_annotation_ops(doc: pymupdf.Document, ops: list[dict]) -> int:
    """Apply annotation operations to an open document and return the count."""
    count = 0
    for op in ops or []:
        try:
            kind = str(op.get("kind", ""))
            idx = int(op.get("page", 0))
            if kind not in ANNOT_KINDS or idx < 0 or idx >= doc.page_count:
                continue
            page = doc.load_page(idx)
            rgb = hex_to_rgb(op.get("color", "#FFD43B"))
            opacity = max(0.05, min(1.0, float(op.get("opacity", 0.55))))
            width = max(0.5, min(24.0, float(op.get("width", 2.0))))
            annot = None
            if kind in ANNOT_TEXT_KINDS:
                rects = [r for r in (op.get("rects") or []) if len(r) == 4]
                if not rects:
                    continue
                quads = [_display_rect(page, r) for r in rects]
                quads = [q for q in quads if q.width > 0.3 and q.height > 0.3]
                if not quads:
                    continue
                if kind == "highlight":
                    annot = page.add_highlight_annot(quads=quads)
                elif kind == "underline":
                    annot = page.add_underline_annot(quads=quads)
                elif kind == "strikeout":
                    annot = page.add_strikeout_annot(quads=quads)
                else:
                    annot = page.add_squiggly_annot(quads=quads)
                annot.set_colors(stroke=rgb)
                annot.set_opacity(opacity)
                annot.update()
            elif kind in ("rect", "ellipse"):
                r = _display_rect(page, op.get("rect", [0, 0, 0, 0]))
                if r.width < 1.0 and r.height < 1.0:
                    continue
                # PyMuPDF rejects zero-width/height rectangles for some annots.
                if r.width < 1.0:
                    r.x1 = r.x0 + 1.0
                if r.height < 1.0:
                    r.y1 = r.y0 + 1.0
                annot = page.add_rect_annot(r) if kind == "rect" else page.add_circle_annot(r)
                annot.set_colors(stroke=rgb)
                annot.set_border(width=width)
                annot.set_opacity(opacity)
                annot.update()
            elif kind == "line":
                p0 = op.get("p0") or [0, 0]
                p1 = op.get("p1") or [0, 0]
                a = _display_point(page, p0[0], p0[1])
                b = _display_point(page, p1[0], p1[1])
                if abs(a.x - b.x) + abs(a.y - b.y) < 1.0:
                    continue
                annot = page.add_line_annot(a, b)
                annot.set_colors(stroke=rgb)
                annot.set_border(width=width)
                annot.set_opacity(opacity)
                annot.update()
            elif kind == "ink":
                pts = [p for p in (op.get("points") or []) if len(p) == 2]
                if len(pts) < 2:
                    continue
                # add_ink_annot expects a sequence of sequences of float pairs.
                converted = [_display_point(page, p[0], p[1]) for p in pts]
                strokes = [[(p.x, p.y) for p in converted]]
                annot = page.add_ink_annot(strokes)
                annot.set_colors(stroke=rgb)
                annot.set_border(width=width)
                annot.set_opacity(opacity)
                annot.update()
            elif kind == "text":
                text = str(op.get("text", "") or "").strip()
                if not text:
                    continue
                rect = op.get("rect", [0, 0, 0, 0])
                if len(rect) != 4:
                    continue
                _draw_text_box(page, rect, text, rgb, opacity)
                count += 1
                continue
            elif kind == "note":
                pt = op.get("point") or [0, 0]
                text = str(op.get("text", "") or "").strip()
                if not text:
                    continue
                p = _display_point(page, pt[0], pt[1])
                annot = page.add_text_annot(p, text, icon="Note")
                annot.set_colors(stroke=rgb)
                annot.set_opacity(opacity)
                annot.update()
            if annot is not None:
                count += 1
        except Exception:
            # A malformed single operation must never abort the whole save.
            continue
    return count


def save_pdf_with_ops(src: str | Path, dst: str | Path, ops: list[dict], flatten: bool = False) -> int:
    """Write ``src`` with annotation operations applied to ``dst`` atomically."""
    src = Path(src)
    dst = Path(dst)
    target = dst
    tmp = target.with_name(target.name + ".cttmp")
    doc = None
    try:
        doc = pymupdf.open(str(src))
        if doc.needs_pass:
            raise RuntimeError("PDF 受密码保护，无法写入标注")
        applied = apply_annotation_ops(doc, ops)
        if flatten:
            doc.bake(annots=True, widgets=False)
        doc.save(str(tmp), garbage=3, deflate=True)
        doc.close()
        doc = None
        os.replace(str(tmp), str(target))
        return applied
    finally:
        if doc is not None:
            try:
                doc.close()
            except Exception:
                pass
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass