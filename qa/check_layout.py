"""Layout audit: detect visibly clipped buttons/labels/combos in ZH and EN at multiple window sizes."""
import os, re, sys, tempfile, traceback
from pathlib import Path
HF = Path(__file__).resolve().parents[1]
tmp_root = Path(tempfile.mkdtemp(prefix="ct_layout_"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["CHTHOLLY_USER_DATA"] = str(tmp_root / "userdata")
os.environ["CHTHOLLY_TINYTEX"] = r"D:\minitexlive\_chtholly_work\_out\dist\ChthollyTeX\TinyTeX"
os.environ["CHTHOLLY_UPDATE_API"] = "http://127.0.0.1:9/none"
os.environ["CHTHOLLY_SELF_TEST"] = "1"
sys.path.insert(0, str(HF / "app")); sys.path.insert(0, str(HF / "pydeps"))
from PySide6.QtWidgets import (QApplication, QLabel, QAbstractButton, QComboBox, QWidget, QTabWidget, QLineEdit, QScrollArea, QAbstractScrollArea, QScrollBar)
from PySide6.QtCore import Qt
from minitex import i18n, theme, settings as settings_mod
from minitex.project import create_project

app = QApplication.instance() or QApplication(sys.argv[:1])
app.setStyle("Fusion")
theme.register_fonts()
FAIL = []

def scan(root, label, skip_internal=True):
    root.show(); app.processEvents(); app.processEvents()
    for w in [root] + root.findChildren(QWidget):
        if not w.isVisible():
            continue
        cls = type(w).__name__
        if isinstance(w, QAbstractButton):
            txt = w.text().strip()
            if txt and w.width() + 1 < w.sizeHint().width():
                FAIL.append(f"[{label}] button clipped ({w.width()} < {w.sizeHint().width()}): {txt[:70]!r}")
        elif isinstance(w, QLabel):
            txt = w.text().strip()
            if txt and not txt.startswith("<") and not w.wordWrap() and not w.pixmap():
                if w.width() + 2 < w.sizeHint().width():
                    FAIL.append(f"[{label}] label clipped ({w.width()} < {w.sizeHint().width()}): {txt[:70]!r}")
        elif isinstance(w, QComboBox):
            txt = w.currentText().strip()
            if txt and w.width() + 2 < w.sizeHint().width():
                FAIL.append(f"[{label}] combo clipped ({w.width()} < {w.sizeHint().width()}): {txt[:70]!r}")
    if isinstance(root, QTabWidget):
        pass

def audit_welcome(win, label):
    """Welcome page must be a single page: no scrolling area, all 40 templates and chrome fully inside."""
    w = win.welcome
    app.processEvents(); app.processEvents()
    scrolls = [s for s in w.findChildren(QScrollArea)]
    if scrolls:
        FAIL.append(f"[{label}] welcome still contains QScrollArea x{len(scrolls)}")
    for sb in w.findChildren(QScrollBar):
        if sb.isVisible():
            FAIL.append(f"[{label}] welcome shows a scrollbar ({sb.orientation()})")
    btns = getattr(w, "template_buttons", {}) or {}
    if len(btns) != 40:
        FAIL.append(f"[{label}] welcome shows {len(btns)} template buttons, expected 40")
    wr = w.rect()
    for key, b in btns.items():
        if not b.isVisible():
            FAIL.append(f"[{label}] template button hidden: {key}")
            continue
        tl = b.mapTo(w, b.rect().topLeft())
        br = b.mapTo(w, b.rect().bottomRight())
        if tl.x() < 0 or tl.y() < 0 or br.x() > wr.width() or br.y() > wr.height():
            FAIL.append(f"[{label}] template button outside welcome: {key} tl={tl.x()},{tl.y()} br={br.x()},{br.y()} page={wr.width()}x{wr.height()}")
    for b in w.findChildren(QAbstractButton):
        if not b.isVisible():
            continue
        tl = b.mapTo(w, b.rect().topLeft()); br = b.mapTo(w, b.rect().bottomRight())
        if tl.x() < 0 or tl.y() < 0 or br.x() > wr.width() or br.y() > wr.height():
            FAIL.append(f"[{label}] welcome button outside page: {b.text()[:24]!r} br={br.x()},{br.y()} page={wr.width()}x{wr.height()}")
    for name in ("quote_text",):
        c = getattr(w, name, None)
        if c is None or not c.isVisible():
            FAIL.append(f"[{label}] welcome widget missing/hidden: {name}")
            continue
        tl = c.mapTo(w, c.rect().topLeft()); br = c.mapTo(w, c.rect().bottomRight())
        if tl.x() < -1 or tl.y() < -1 or br.x() > wr.width() + 1 or br.y() > wr.height() + 1:
            FAIL.append(f"[{label}] welcome widget outside page: {name} tl={tl.x()},{tl.y()} br={br.x()},{br.y()} page={wr.width()}x{wr.height()}")
    if not w.recent_list.isVisible() and not w.recent_empty.isVisible():
        FAIL.append(f"[{label}] welcome recent area has neither list nor empty placeholder")

def make(lang, w=1440, h=900):
    i18n.set_language(lang)
    theme.apply_theme("crimson")
    app.setFont(theme.ui_font(10)); app.setStyleSheet(theme.qss())
    i18n.install(app)
    s = settings_mod.Settings()
    s.set("language", lang, save=False); s.set("auto_update_check", False, save=False)
    from minitex.window import MainWindow
    win = MainWindow(settings=s); win.resize(w, h); win.show(); app.processEvents()
    return win

for lang in ("zh", "en"):
    try:
        for w, h in ((1440, 900), (1100, 700), (960, 680)):
            win = make(lang, w, h)
            scan(win, f"{lang}/{w}x{h}/welcome")
            audit_welcome(win, f"{lang}/{w}x{h}/welcome")
            if w == 1100:
                win.grab().save(str(tmp_root / f"welcome_{lang}_1100x700.png"))
            from minitex.dialogs import NewProjectDialog, SettingsDialog, AboutDialog, JournalTemplateDialog, UpdateNotesDialog, FeedbackDialog
            for cls, args, nm in [
                (NewProjectDialog, (win, win.settings), "new"),
                (SettingsDialog, (win, win.settings), "settings"),
                (AboutDialog, (win,), "about"),
                (JournalTemplateDialog, (win, "ieee_journal", "demo"), "journal"),
                (UpdateNotesDialog, (win, {"version":"1.4.3","name":"v1.4.3 Volta","notes":"notes","installed_from":"1.4.2"}), "notes"),
                (FeedbackDialog, (win, {"kind":"manual","title":"用户反馈","summary":"demo","details":"demo","app_version":"1.4.3","build":"20261220.12","system":"Windows","meta":{}}, False), "feedback"),
            ]:
                d = cls(*args); d.show(); app.processEvents()
                scan(d, f"{lang}/{w}x{h}/{nm}")
                if w == 1440 and lang == "zh":
                    d.grab().save(str(tmp_root / f"{nm}_zh.png"))
                elif w == 1440 and lang == "en":
                    d.grab().save(str(tmp_root / f"{nm}_en.png"))
                d.close(); d.deleteLater()
            if w == 1440:
                win.grab().save(str(tmp_root / f"welcome_{lang}.png"))
            proj = create_project(tmp_root / f"proj_{lang}_{w}", "demo", "ieee_journal")
            win._load_project(proj, str(proj.main_file)); app.processEvents()
            scan(win, f"{lang}/{w}x{h}/project")
            if w == 1440:
                win.grab().save(str(tmp_root / f"project_{lang}.png"))
            win._save_all(False); win.close(); win.deleteLater(); app.processEvents()
    except Exception:
        FAIL.append(f"{lang} audit raised"); traceback.print_exc()

print("SHOTDIR=", tmp_root)
uniq = []
for f in FAIL:
    if f not in uniq: uniq.append(f)
print("LAYOUT_FAILS=", len(uniq))
for f in uniq[:80]:
    print(" -", f)
sys.exit(1 if uniq else 0)
