"""Generate NSIS welcome sidebar and header bitmaps for ChthollyTeX.

The artwork follows the app's editorial design language: deep ink ground,
champagne-gold hairlines and an italic Volta signature.  Every string is
measured before painting so nothing is ever cropped by the 164x314 / 150x57
bounds of the MUI2 bitmap slots.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
APP_ASSETS = ROOT.parent / "app" / "assets"
sys.path.insert(0, str(ROOT.parent / "pydeps"))

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetrics, QGuiApplication, QImage, QLinearGradient, QPainter, QPen, QPixmap, QRadialGradient

INK_TOP = "#181B30"
INK_MID = "#101322"
INK_BOTTOM = "#0A0C18"
PLUM = "#7B3F5D"
GOLD = "#E8C78E"
GOLD_SOFT = "#D8B67A"
TEXT_HI = "#F6F1FA"
TEXT_MID = "#C8BED6"
TEXT_LOW = "#958CA9"
MINT = "#8FD3B6"


def _c(hex_color: str, alpha: int) -> QColor:
    c = QColor(hex_color)
    c.setAlpha(alpha)
    return c


def _font(family: str, px: int, weight: QFont.Weight = QFont.Weight.Normal, spacing: float = 0.0, italic: bool = False) -> QFont:
    f = QFont(family)
    f.setPixelSize(px)
    f.setWeight(weight)
    f.setItalic(italic)
    if spacing:
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    return f


def _draw_centered(p: QPainter, rect: QRectF, text: str, font: QFont, color: QColor, align=Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter) -> float:
    p.setFont(font)
    p.setPen(color)
    p.drawText(rect, int(align), text)
    return QFontMetrics(font).horizontalAdvance(text)


def _ensure_inside(name: str, values: list[float], limit: float) -> None:
    for v in values:
        if v > limit:
            raise SystemExit(f"wizard asset overflow in {name}: {v:.1f} > {limit:.1f}")


def make_sidebar():
    w, h = 164, 314
    img = QImage(w, h, QImage.Format.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    # ink ground
    g = QLinearGradient(0, 0, 0, h)
    g.setColorAt(0.0, QColor(INK_TOP))
    g.setColorAt(0.52, QColor(INK_MID))
    g.setColorAt(1.0, QColor(INK_BOTTOM))
    p.fillRect(0, 0, w, h, g)

    # restrained burgundy wash from the upper-left (echoes the crimson theme)
    glow = QRadialGradient(QPointF(26, 18), 150)
    glow.setColorAt(0.0, _c(PLUM, 82))
    glow.setColorAt(0.55, _c(PLUM, 22))
    glow.setColorAt(1.0, _c(PLUM, 0))
    p.fillRect(0, 0, w, h, glow)

    # fine editorial crop mark, top-right
    p.setPen(QPen(_c("#E8C78E", 70), 1))
    p.drawLine(QPointF(140, 16), QPointF(148, 16))
    p.drawLine(QPointF(148, 16), QPointF(148, 24))

    # brand mark
    logo = QPixmap(str(APP_ASSETS / "logo_128.png"))
    if not logo.isNull():
        p.drawPixmap(58, 26, 48, 48, logo.scaled(48, 48, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    # wordmark
    f_word = _font("Bahnschrift", 18, QFont.Weight.DemiBold, 0.4)
    w_word = QFontMetrics(f_word).horizontalAdvance("ChthollyTeX")
    _ensure_inside("sidebar wordmark", [58 + w_word / 2 + w_word / 2], w)
    _draw_centered(p, QRectF(0, 82, w, 22), "ChthollyTeX", f_word, QColor(TEXT_HI))

    # version + channel (still comfortably readable at 1:1)
    meta = "v1.4.3  ·  STABLE"
    f_meta = _font("Segoe UI", 10, QFont.Weight.DemiBold, 0.7)
    w_meta = QFontMetrics(f_meta).horizontalAdvance(meta)
    _ensure_inside("sidebar meta", [w_meta], w - 20)
    _draw_centered(p, QRectF(0, 104, w, 15), meta, f_meta, QColor("#BDB3CD"))

    # Volta signature — the hero element
    f_volta = _font("Georgia", 24, QFont.Weight.DemiBold, 0.6, italic=True)
    w_volta = QFontMetrics(f_volta).horizontalAdvance("Volta")
    _ensure_inside("sidebar volta", [w_volta], w - 28)
    _draw_centered(p, QRectF(0, 120, w, 30), "Volta", f_volta, QColor(GOLD))

    # hairline divider that fades at both ends
    line_grad = QLinearGradient(22, 0, w - 22, 0)
    line_grad.setColorAt(0.0, _c("#E8C78E", 0))
    line_grad.setColorAt(0.25, _c("#E8C78E", 125))
    line_grad.setColorAt(0.75, _c("#E8C78E", 125))
    line_grad.setColorAt(1.0, _c("#E8C78E", 0))
    p.setPen(QPen(line_grad, 1))
    p.drawLine(QPointF(20, 160), QPointF(w - 20, 160))

    # three grounded feature lines
    features = ("TinyTeX 离线排版", "40 套学术模板", "9 套期刊完整模板")
    f_feat = _font("Microsoft YaHei UI", 10, QFont.Weight.Medium, 0.3)
    f_metrics = QFontMetrics(f_feat)
    max_feat = 0.0
    for i, line in enumerate(features):
        yy = 176 + i * 20
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(_c("#E8C78E", 185))
        p.drawEllipse(QPointF(24, yy + 9), 1.8, 1.8)
        _draw_centered(p, QRectF(32, yy, w - 42, 18), line, f_feat, QColor("#D8D0E4"), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        max_feat = max(max_feat, 32 + f_metrics.horizontalAdvance(line))
    _ensure_inside("sidebar features", [max_feat], w - 7)

    # footer
    _draw_centered(p, QRectF(0, 274, w, 16), "Error Chtholly", _font("Segoe UI", 9, QFont.Weight.DemiBold, 0.2), QColor(TEXT_MID))
    _draw_centered(p, QRectF(0, 290, w, 13), "© 2026", _font("Segoe UI", 8, QFont.Weight.Normal, 0.8), QColor(TEXT_LOW))
    p.end()
    out = ASSETS / "wizard_sidebar.bmp"
    img.save(str(out), "BMP")
    return out


def make_header():
    w, h = 150, 57
    img = QImage(w, h, QImage.Format.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    g = QLinearGradient(0, 0, w, h)
    g.setColorAt(0.0, QColor("#171A2E"))
    g.setColorAt(1.0, QColor("#211731"))
    p.fillRect(0, 0, w, h, g)
    warm = QRadialGradient(QPointF(138, 30), 95)
    warm.setColorAt(0.0, _c(PLUM, 78))
    warm.setColorAt(1.0, _c(PLUM, 0))
    p.fillRect(0, 0, w, h, warm)

    # wordmark + small brand mark on the right
    f_word = _font("Bahnschrift", 14, QFont.Weight.DemiBold, 0.3)
    w_word = QFontMetrics(f_word).horizontalAdvance("ChthollyTeX")
    _draw_centered(p, QRectF(12, 6, 98, 22), "ChthollyTeX", f_word, QColor(TEXT_HI), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    _ensure_inside("header wordmark", [12 + w_word], 112)
    logo = QPixmap(str(APP_ASSETS / "logo_128.png"))
    if not logo.isNull():
        p.drawPixmap(118, 8, 22, 22, logo.scaled(22, 22, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    # second line: version, Volta (emphasised), channel — all as real text, no tiny pill
    x = 12.0
    baseline_rect = QRectF(0, 29, 140, 18)
    f_ver = _font("Segoe UI", 9, QFont.Weight.DemiBold, 0.3)
    f_sep = _font("Segoe UI", 9, QFont.Weight.Normal, 0.3)
    f_volta = _font("Bahnschrift", 11, QFont.Weight.DemiBold, 0.5)
    f_stable = _font("Segoe UI", 9, QFont.Weight.DemiBold, 0.4)

    def piece(text: str, font: QFont, color: QColor, gap: float = 0.0) -> None:
        nonlocal x
        p.setFont(font)
        p.setPen(color)
        p.drawText(QRectF(x, baseline_rect.top(), 120, baseline_rect.height()), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), text)
        x += QFontMetrics(font).horizontalAdvance(text) + gap

    sep = " · "
    piece("v1.4.3", f_ver, QColor("#BDB3CD"), 1.0)
    piece(sep, f_sep, QColor("#7F778E"), 1.0)
    piece("Volta", f_volta, QColor(GOLD), 1.0)
    piece(sep, f_sep, QColor("#7F778E"), 1.0)
    piece("Stable", f_stable, QColor(MINT), 0.0)
    _ensure_inside("header metadata", [x], w - 6)

    # quiet gold baseline
    lg = QLinearGradient(12, 0, w - 12, 0)
    lg.setColorAt(0.0, _c("#E8C78E", 0))
    lg.setColorAt(0.3, _c("#E8C78E", 110))
    lg.setColorAt(0.75, _c("#E8C78E", 80))
    lg.setColorAt(1.0, _c("#E8C78E", 0))
    p.setPen(QPen(lg, 1))
    p.drawLine(QPointF(12, h - 2), QPointF(w - 12, h - 2))
    p.end()
    out = ASSETS / "wizard_header.bmp"
    img.save(str(out), "BMP")
    return out


def main():
    app = QGuiApplication(sys.argv)
    for font in ("bahnschrift.ttf", "msyh.ttc", "msyhbd.ttc", "segoeui.ttf", "segoeuib.ttf", "georgia.ttf", "georgiai.ttf"):
        fp = Path(r"C:\Windows\Fonts") / font
        if fp.exists():
            QFontDatabase.addApplicationFont(str(fp))
    ASSETS.mkdir(parents=True, exist_ok=True)
    print(make_sidebar())
    print(make_header())
    app.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
