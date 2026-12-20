"""v1.4.3 polish regression: saved-annotation compile guard, resizable OUTLINE, spacious home, sonnet anthology."""
import os
import sys
import tempfile
import traceback
from pathlib import Path

HF = Path(__file__).resolve().parents[1]
tmp = Path(tempfile.mkdtemp(prefix="ct_r143_polish_"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["CHTHOLLY_USER_DATA"] = str(tmp / "userdata")
os.environ["CHTHOLLY_TINYTEX"] = r"D:\minitexlive\_chtholly_work\_out\dist\ChthollyTeX\TinyTeX"
os.environ["CHTHOLLY_UPDATE_API"] = "http://127.0.0.1:9/none"
os.environ["CHTHOLLY_SELF_TEST"] = "1"
sys.path.insert(0, str(HF / "app"))
sys.path.insert(0, str(HF / "pydeps"))

import pymupdf
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (QApplication, QPushButton, QAbstractButton, QLabel,
                               QScrollArea, QScrollBar, QWidget)

from minitex import i18n, poetry, theme
from minitex import settings as settings_mod
from minitex.preview import PdfView
from minitex.project import create_project

app = QApplication.instance() or QApplication(sys.argv[:1])
app.setStyle("Fusion")
theme.register_fonts()
FAIL = []
SHOTS = HF / "cache" / "home_shots"
SHOTS.mkdir(parents=True, exist_ok=True)


def check(cond, msg):
    if not cond:
        FAIL.append(msg)
        print("FAIL:", msg)
    else:
        print("ok:", msg)


def process(ms=0):
    app.processEvents()
    if ms:
        QTest.qWait(ms)
        app.processEvents()


def make_window(lang="zh", w=1100, h=700, settings=None):
    i18n.set_language(lang)
    theme.apply_theme("crimson")
    app.setFont(theme.ui_font(10))
    app.setStyleSheet(theme.qss())
    i18n.install(app)
    s = settings or settings_mod.Settings()
    s.set("language", lang, save=False)
    s.set("auto_update_check", False, save=False)
    s.set("restore_last_project", False, save=False)
    from minitex.window import MainWindow
    win = MainWindow(settings=s)
    win.resize(w, h)
    win.show()
    process(40)
    return win


def make_pdf(path: Path, text="annotation test") -> Path:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=14)
    doc.save(str(path))
    doc.close()
    return path


def push_ink(view: PdfView):
    view._push_op({
        "kind": "ink", "page": 0,
        "points": [[80, 90], [120, 110], [160, 90]],
        "color": "#FFD43B", "width": 2.5, "opacity": 0.9,
    })


def click_modal(button_text, expected_title=None):
    """Click a button inside the currently active modal dialog."""
    dlg = QApplication.activeModalWidget()
    if dlg is None:
        return False
    if expected_title is not None and expected_title not in getattr(dlg, "windowTitle", lambda: "")():
        # BaseDialog title is a QLabel child, not the window title; inspect labels too.
        labels = [x.text() for x in dlg.findChildren(QLabel)]
        if not any(expected_title in t for t in labels):
            return False
    for b in dlg.findChildren(QPushButton):
        if b.text().strip() == button_text:
            b.click()
            return True
    return False


def resolve_with_click(win, button_text, expected_title, timeout=1500):
    state = {"clicked": False}
    guard = QTimer()
    guard.setSingleShot(True)
    guard.timeout.connect(_force_close_modal)

    def shoot():
        state["clicked"] = click_modal(button_text, expected_title)

    QTimer.singleShot(160, shoot)
    guard.start(timeout)
    try:
        result = win._resolve_pdf_annotations_for_compile()
    finally:
        guard.stop()
    return result, state["clicked"]


def _force_close_modal():
    dlg = QApplication.activeModalWidget()
    if dlg is not None:
        dlg.reject()


try:
    # =====================================================================
    # 1) Poetry anthology is richer and well-formed
    # =====================================================================
    qs = poetry.SONNET_QUOTES
    check(len(qs) == 41, f"poetry anthology expanded to 41 entries ({len(qs)} entries)")
    check(all(q.get("en") and q.get("zh") and q.get("src_en") and q.get("src_zh") for q in qs),
          "every sonnet entry has en/zh/source")
    keys = [(q["en"], q["zh"], q["src_en"]) for q in qs]
    check(len(set(keys)) == len(keys), "sonnet entries are unique")
    poetry.reset_launch_quote()
    a = poetry.pick_quote(); b = poetry.pick_quote()
    check(a == b, "poetry quote stable within one launch")

    # =====================================================================
    # 2) Home spacing audit + recent header buttons + screenshots
    # =====================================================================
    for lang in ("zh", "en"):
        home_settings = settings_mod.Settings()
        home_settings.set("recent_view", "grid", save=False)
        win = make_window(lang, 1100, 700, home_settings)
        w = win.welcome
        process(30)
        check(len(w.findChildren(QScrollArea)) == 0, f"[home/{lang}] no scroll area")
        check(not [b for b in w.findChildren(QScrollBar) if b.isVisible()], f"[home/{lang}] no visible scrollbar")
        check(w.template_grid.horizontalSpacing() >= 8, f"[home/{lang}] template h-spacing airy ({w.template_grid.horizontalSpacing()})")
        check(w.template_grid.verticalSpacing() >= 7, f"[home/{lang}] template v-spacing airy ({w.template_grid.verticalSpacing()})")
        heights = {b.height() for b in w.template_buttons.values()}
        check(heights == {34}, f"[home/{lang}] all template buttons 34px tall ({heights})")
        cols = {w.template_grid.getItemPosition(i)[1] for i in range(w.template_grid.count())}
        rows = {w.template_grid.getItemPosition(i)[0] for i in range(w.template_grid.count())}
        check(cols == {0, 1, 2, 3} and len(rows) == 10, f"[home/{lang}] 4x10 roomy template grid (cols={cols}, rows={len(rows)})")
        for name, b in (("remove", w.recent_remove_btn), ("grid", w.recent_grid_btn),
                        ("list", w.recent_list_btn), ("more", w.recent_more_btn)):
            check(b.height() >= 28, f"[home/{lang}] recent {name} button height >=28 ({b.height()})")
            check(not b.isVisible() or b.width() + 1 >= b.sizeHint().width(),
                  f"[home/{lang}] recent {name} button not clipped ({b.width()}/{b.sizeHint().width()})")
        # 6 recent projects grid + list at minimum size, plus screenshots
        for i in range(8):
            p = create_project(tmp / f"home_{lang}_{i}", f"proj{i}", "article_en")
            win.settings.add_recent(p.root, f"proj{i}")
        win._refresh_welcome_recents(); process(50)
        check(w.recent_list.count() == 6, f"[home/{lang}] 6 recents in grid")
        wr = w.rect()
        for b in w.findChildren(QAbstractButton):
            if not b.isVisible():
                continue
            tl = b.mapTo(w, b.rect().topLeft()); br = b.mapTo(w, b.rect().bottomRight())
            if tl.x() < 0 or tl.y() < 0 or br.x() > wr.width() or br.y() > wr.height():
                FAIL.append(f"[home/{lang}] button outside page: {b.text()[:30]!r}")
        qt = w.quote_text
        tl = qt.mapTo(w, qt.rect().topLeft()); br = qt.mapTo(w, qt.rect().bottomRight())
        check(tl.y() >= 0 and br.y() <= w.height(), f"[home/{lang}] quote inside page ({br.y()}/{w.height()})")
        win.grab().save(str(SHOTS / f"polish_grid_{lang}_1100x700.png"))
        w.recent_list_btn.click(); process(60)
        check(w.recent_list.count() == 3, f"[home/{lang}] 3 recents in list")
        win.grab().save(str(SHOTS / f"polish_list_{lang}_1100x700.png"))
        win.close(); win.deleteLater(); process(20)

    # =====================================================================
    # 3) PROJECT / OUTLINE vertical splitter is draggable + persisted
    # =====================================================================
    settings = settings_mod.Settings()
    win = make_window("zh", 1200, 800, settings)
    proj = create_project(tmp / "outline_proj", "outline_demo", "ieee_journal")
    win._load_project(proj, str(proj.main_file)); process(80)
    sp = win.sidebar.outline_splitter
    check(sp.orientation() == Qt.Orientation.Vertical, "outline splitter is vertical")
    check(sp.handleWidth() >= 7, f"outline splitter handle is easy to grab ({sp.handleWidth()}px)")
    check(not sp.childrenCollapsible(), "outline panes cannot collapse accidentally")
    s0 = sp.sizes()
    check(len(s0) == 2 and all(x > 100 for x in s0), f"outline splitter initial sizes {s0}")
    handle = sp.handle(1)
    check(handle is not None and handle.isVisible(), "outline splitter handle visible")
    check(handle.cursor().shape() == Qt.CursorShape.SplitVCursor, "outline handle shows vertical resize cursor")
    check(handle.height() >= 6, f"outline handle hit target height ({handle.height()})")
    # Real mouse drag on the handle
    start = handle.mapTo(sp, handle.rect().center())
    QTest.mousePress(handle, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, handle.rect().center())
    QTest.mouseMove(handle, QPoint(handle.rect().center().x(), handle.rect().center().y() + 36))
    QTest.mouseRelease(handle, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                       QPoint(handle.rect().center().x(), handle.rect().center().y() + 36))
    process(80)
    s_drag = sp.sizes()
    if abs(s_drag[0] - s0[0]) < 4:
        # Fallback deterministic move (some offscreen platforms don't synthesize drag)
        sp.moveSplitter(s0[0] + 48, 1); process(80)
        s_drag = sp.sizes()
    check(abs(s_drag[0] - s0[0]) >= 4, f"outline splitter drag changes tree height {s0} -> {s_drag}")
    saved = win.settings.get("sidebar_outline_sizes", [])
    check(len(saved) == 2 and abs(saved[0] - s_drag[0]) <= 2, f"outline sizes persisted to settings {saved}")
    sizes_before_close = sp.sizes()
    win._save_all(False); win.close(); win.deleteLater(); process(40)
    win2 = make_window("zh", 1200, 800, settings_mod.Settings())
    win2.resize(1200, 800); process(80)
    win2._load_project(proj, str(proj.main_file)); process(140)
    s_restored = win2.sidebar.outline_splitter.sizes()
    check(len(s_restored) == 2 and abs(s_restored[0] - sizes_before_close[0]) <= 6,
          f"outline sizes restored after reopen {s_restored} vs {sizes_before_close}")
    win2.close(); win2.deleteLater(); process(20)

    # =====================================================================
    # 4) Saved annotations are protected before rebuild
    # =====================================================================
    for lang in ("zh", "en"):
        label = f"annot/{lang}"
        pdf = make_pdf(tmp / f"annot_{lang}.pdf")
        win = make_window(lang, 1100, 700)
        view = win.preview.view
        check(view.load_pdf(pdf), f"[{label}] pdf loaded")
        push_ink(view)
        check(view.has_pending_annotations() and view.pending_annotation_count() == 1, f"[{label}] pending ink present")
        check(view.save_annotations(), f"[{label}] saved in place")
        process(40)
        check(not view.has_pending_annotations(), f"[{label}] pending cleared after save")
        check(view.saved_annotation_count() >= 1, f"[{label}] saved annotation tracked ({view.saved_annotation_count()})")
        # A fresh PdfView must also know this PDF is annotated (persisted marker).
        v2 = PdfView(); v2.load_pdf(pdf); process(20)
        check(v2.has_saved_annotations(), f"[{label}] saved annotation survives a fresh view")
        v2.deleteLater()
        # Auto build must pause for saved annotations too
        win.project = create_project(tmp / f"auto_{lang}", "auto_demo", "article_en")
        called = {"n": 0}
        orig_compile = win._compile
        win._compile = lambda *a, **k: called.__setitem__("n", called["n"] + 1)
        win.settings.set("auto_compile", True, save=False)
        win._auto_tick(); process(20)
        check(called["n"] == 0 and getattr(win, "_auto_annot_paused", False),
              f"[{label}] auto build paused by saved annotations")
        win._compile = orig_compile
        win.settings.set("auto_compile", False, save=False)
        # Cancel keeps the annotations and aborts build
        res, clicked = resolve_with_click(win, "取消" if lang == "zh" else "Cancel",
                                          "已保存的标注" if lang == "zh" else "saved annotations")
        check(clicked and not res and view.has_saved_annotations(), f"[{label}] cancel aborts and keeps annotations")
        # Save copy & build: copy exists and source stays annotated
        btn = "另存副本并编译" if lang == "zh" else "Save copy & Build"
        res, clicked = resolve_with_click(win, btn, "已保存的标注" if lang == "zh" else "saved annotations")
        copy = pdf.with_name(pdf.stem + "_annotated.pdf")
        check(clicked and res and copy.exists() and copy.stat().st_size > 0,
              f"[{label}] save-copy path creates annotated copy ({copy.name})")
        check(view.has_saved_annotations(), f"[{label}] source still annotated before actual rebuild")
        # Saved + pending: save copy combines and uses a non-clobbering name
        push_ink(view)
        title_both = "PDF 含有标注" if lang == "zh" else "PDF contains annotations"
        res, clicked = resolve_with_click(win, btn, title_both)
        copy2 = pdf.with_name(pdf.stem + "_annotated_2.pdf")
        check(clicked and res and copy2.exists(), f"[{label}] combined saved+pending copy created ({copy2.name})")
        check(not view.has_pending_annotations(), f"[{label}] pending cleared after save copy")
        # Build without copy is allowed after explicit confirmation
        btn2 = "不另存并编译" if lang == "zh" else "Build without copy"
        res, clicked = resolve_with_click(win, btn2, "已保存的标注" if lang == "zh" else "saved annotations")
        check(clicked and res, f"[{label}] explicit build-without-copy allowed")
        win.close(); win.deleteLater(); process(20)

    # Pending-only dialog still defaults to saving a copy
    pdf3 = make_pdf(tmp / "pending_only.pdf")
    win = make_window("zh", 1100, 700)
    view = win.preview.view; view.load_pdf(pdf3); push_ink(view)
    res, clicked = resolve_with_click(win, "放弃标注并编译", "尚未保存")
    check(clicked and res and not view.has_pending_annotations(), "pending-only discard clears pending and continues")
    win.close(); win.deleteLater(); process(20)

    # Simulated successful rebuild replaces the PDF; stale marker must expire.
    pdf4 = make_pdf(tmp / "rebuild_target.pdf", "v1")
    view = PdfView(); view.load_pdf(pdf4); push_ink(view); view.save_annotations(); process(20)
    check(view.has_saved_annotations(), "rebuild target starts annotated")
    view.close_document(); process(20)
    make_pdf(pdf4, "v2 rebuilt")
    v_new = PdfView(); v_new.load_pdf(pdf4); process(20)
    check(not v_new.has_saved_annotations(), "fresh rebuild expires saved-annotation marker")
    v_new.deleteLater(); view.deleteLater()

except Exception:
    FAIL.append("regression raised exception")
    traceback.print_exc()

print("POLISH_FAILS=", len(FAIL))
for f in FAIL[:80]:
    print(" -", f)
sys.exit(1 if FAIL else 0)