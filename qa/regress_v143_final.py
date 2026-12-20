"""Final v1.4.3 regression: single-page home, bottom build progress, direct feedback, publisher templates."""
import json
import os
import re
import sys
import tempfile
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HF = Path(__file__).resolve().parents[1]
tmp = Path(tempfile.mkdtemp(prefix="ct_r143_final_"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["CHTHOLLY_USER_DATA"] = str(tmp / "userdata")
os.environ["CHTHOLLY_TINYTEX"] = r"D:\minitexlive\_chtholly_work\_out\dist\ChthollyTeX\TinyTeX"
os.environ["CHTHOLLY_UPDATE_API"] = "http://127.0.0.1:9/none"
os.environ["CHTHOLLY_SELF_TEST"] = "1"
sys.path.insert(0, str(HF / "app"))
sys.path.insert(0, str(HF / "pydeps"))

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (QApplication, QAbstractButton, QComboBox, QLabel, QScrollArea,
                               QScrollBar, QWidget)

from minitex import feedback, i18n, journal_templates, poetry, theme
from minitex import settings as settings_mod
from minitex.project import TEMPLATES, create_project

app = QApplication.instance() or QApplication(sys.argv[:1])
app.setStyle("Fusion")
theme.register_fonts()

FAIL = []
CJK = re.compile(r"[\u3400-\u9fff]+")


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


def make_window(lang, w=1100, h=700, settings=None):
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
    process(30)
    return win


def clip_scan(root, label, allow_cjk=False):
    process()
    for w in [root] + root.findChildren(QWidget):
        if not w.isVisible():
            continue
        if isinstance(w, QAbstractButton):
            txt = w.text().strip()
            if txt and w.width() + 1 < w.sizeHint().width():
                FAIL.append(f"[{label}] button clipped {w.width()}<{w.sizeHint().width()}: {txt[:60]!r}")
        elif isinstance(w, QLabel):
            txt = w.text().strip()
            if txt and not txt.startswith("<") and not w.wordWrap() and not w.pixmap():
                if w.width() + 2 < w.sizeHint().width():
                    FAIL.append(f"[{label}] label clipped {w.width()}<{w.sizeHint().width()}: {txt[:60]!r}")
        elif isinstance(w, QComboBox):
            txt = w.currentText().strip()
            if txt and w.width() + 2 < w.sizeHint().width():
                FAIL.append(f"[{label}] combo clipped {w.width()}<{w.sizeHint().width()}: {txt[:60]!r}")
        if not allow_cjk:
            txt = ""
            if isinstance(w, (QAbstractButton, QLabel)):
                txt = w.text() or ""
            elif isinstance(w, QComboBox):
                txt = w.currentText() or ""
            if txt and CJK.search(txt):
                FAIL.append(f"[{label}] Chinese residue: {txt[:70]!r}")


def audit_home(win, label, expect_buttons=40):
    w = win.welcome
    process(20)
    check(len(w.findChildren(QScrollArea)) == 0, f"[{label}] no QScrollArea on home")
    vis_bars = [b for b in w.findChildren(QScrollBar) if b.isVisible()]
    check(not vis_bars, f"[{label}] no visible scrollbar on home ({len(vis_bars)})")
    check(len(w.template_buttons) == expect_buttons, f"[{label}] {expect_buttons} template buttons ({len(w.template_buttons)})")
    wr = w.rect()
    out = []
    for key, b in w.template_buttons.items():
        if not b.isVisible():
            out.append(f"hidden:{key}")
            continue
        tl = b.mapTo(w, b.rect().topLeft()); br = b.mapTo(w, b.rect().bottomRight())
        if tl.x() < 0 or tl.y() < 0 or br.x() > wr.width() or br.y() > wr.height():
            out.append(f"outside:{key}:{br.x()},{br.y()}>{wr.width()}x{wr.height()}")
    check(not out, f"[{label}] all template buttons visible inside page {out[:3]}")
    for b in w.findChildren(QAbstractButton):
        if not b.isVisible():
            continue
        tl = b.mapTo(w, b.rect().topLeft()); br = b.mapTo(w, b.rect().bottomRight())
        if tl.x() < 0 or tl.y() < 0 or br.x() > wr.width() or br.y() > wr.height():
            FAIL.append(f"[{label}] home button outside page: {b.text()[:30]!r} br={br.x()},{br.y()} page={wr.width()}x{wr.height()}")
    q = getattr(w, "quote_text", None)
    check(q is not None and q.isVisible() and bool(q.text().strip()), f"[{label}] sonnet quote visible")


# ---------------------------------------------------------------------------
# 1) Home page in ZH/EN at several sizes, all 40 templates, no scroll/clipping
# ---------------------------------------------------------------------------
for lang in ("zh", "en"):
    for ww, hh in ((1100, 700), (1280, 800), (1440, 900), (1920, 1080)):
        label = f"home/{lang}/{ww}x{hh}"
        win = make_window(lang, ww, hh)
        audit_home(win, label, 40)
        clip_scan(win, label, allow_cjk=(lang == "zh"))
        # category filter counts
        w = win.welcome
        counts = {}
        for cid in ("all", "journal", "zh", "en", "slides", "other"):
            acts = w._tpl_filter_menu.actions()
            act = next(a for a in acts if a.text() == (dict((c, e) for c, z, e in w._tpl_categories)[cid] if lang == "en" else dict((c, z) for c, z, e in w._tpl_categories)[cid]))
            act.trigger(); process(25)
            counts[cid] = len(w.template_buttons)
            audit_home(win, f"{label}/cat-{cid}", counts[cid])
            clip_scan(win, f"{label}/cat-{cid}", allow_cjk=(lang == "zh"))
        check(counts["all"] == 40 and counts["journal"] == 9 and sum(counts.values()) == 40 + counts["all"],
              f"[{label}] category counts {counts}")
        check(all(counts[k] > 0 for k in counts), f"[{label}] every category non-empty {counts}")
        if lang == "en":
            # filter button and category labels must have no Chinese
            check(not CJK.search(w.template_filter.text()), f"[{label}] template filter English: {w.template_filter.text()!r}")
            for a in w._tpl_filter_menu.actions():
                check(not CJK.search(a.text()), f"[{label}] category menu English: {a.text()!r}")
        win._save_all(False) if win.project else None
        win.close(); win.deleteLater(); process(20)

# ---------------------------------------------------------------------------
# 2) Recents: 8 entries -> 6 grid / 3 list + "all" menu, drag reorder merges hidden
# ---------------------------------------------------------------------------
for lang in ("zh", "en"):
    label = f"recents/{lang}"
    settings = settings_mod.Settings()
    settings.set("recent_view", "grid", save=False)
    win = make_window(lang, 1100, 700, settings)
    paths = []
    for i in range(8):
        p = create_project(tmp / f"rec_{lang}_{i}", f"rec{i}", "article_en")
        paths.append(str(p.root))
        win.settings.add_recent(p.root, f"rec{i}")
    win._refresh_welcome_recents(); process(40)
    w = win.welcome
    audit_home(win, f"{label}/grid", 40)
    clip_scan(win, f"{label}/grid", allow_cjk=(lang == "zh"))
    rl = w.recent_list
    check(rl.isVisible() and rl.count() == 6 and len(rl._paths()) == 6, f"[{label}] grid shows 6 of 8 ({rl.count()})")
    check(w.recent_more_btn.isVisible() and str(len(w.recent_more_btn.menu().actions())) == "8", f"[{label}] all-menu lists 8")
    # no overlapping cards
    rects = [rl.visualItemRect(rl.item(i)) for i in range(rl.count())]
    overlap = any(rects[i].intersects(rects[j]) for i in range(len(rects)) for j in range(i + 1, len(rects)))
    check(not overlap, f"[{label}] grid cards do not overlap")
    # order merge: reverse visible 6 while hidden 2 stay after
    all_paths = [x["path"] for x in win.settings.recent_display()]
    vis_before = rl._paths()
    new_vis = list(reversed(vis_before))
    emitted = []
    w.recentOrderChanged.connect(lambda ps: emitted.append(list(ps)))
    w._on_visible_recent_order(new_vis); process(30)
    merged = emitted[-1] if emitted else []
    check(len(merged) == 8 and len(set(merged)) == 8, f"[{label}] merged order keeps all 8 ({len(merged)})")
    check(merged[:6] == new_vis and set(merged[6:]) == set(all_paths) - set(vis_before), f"[{label}] hidden recents preserved after visible")
    # list view
    w.recent_list_btn.click(); process(50)
    check(win.settings.get("recent_view") == "list" and rl._view_mode == "list", f"[{label}] switched to list")
    check(rl.isVisible() and rl.count() == 3 and len(rl._paths()) == 3, f"[{label}] list shows 3 of 8 ({rl.count()})")
    rects = [rl.visualItemRect(rl.item(i)) for i in range(rl.count())]
    overlap = any(rects[i].intersects(rects[j]) for i in range(len(rects)) for j in range(i + 1, len(rects)))
    check(not overlap and len({r.center().y() for r in rects}) == 3, f"[{label}] list rows stacked without overlap {[(r.x(), r.y(), r.width(), r.height()) for r in rects]}")
    audit_home(win, f"{label}/list", 40)
    clip_scan(win, f"{label}/list", allow_cjk=(lang == "zh"))
    # reorder in list mode moves selected 0 -> 2 and keeps all 8
    list_before = rl._paths()
    ok = rl.reorder_row(0, 2); process(30)
    check(ok and len(rl._paths()) == 3 and rl._paths()[2] == list_before[0], f"[{label}] list reorder row 0->2 {list_before}->{rl._paths()}")
    # delete selected in list mode removes only that entry
    before_n = len(win.settings.recent_display())
    rl.setCurrentRow(0)
    QTest.keyClick(rl, Qt.Key.Key_Delete); process(40)
    check(len(win.settings.recent_display()) == before_n - 1, f"[{label}] delete removes one recent")
    win._save_all(False); win.close(); win.deleteLater(); process(20)

# ---------------------------------------------------------------------------
# 3) Build progress lives in the bottom status bar and never expands layout
# ---------------------------------------------------------------------------
for lang in ("zh", "en"):
    label = f"progress/{lang}"
    win = make_window(lang, 1100, 700)
    sb = win.statusbar_frame
    wrap = win.build_status_wrap
    check(not hasattr(win, "build_banner"), f"[{label}] no top build_banner")
    check(not win.workspace.isAncestorOf(wrap), f"[{label}] progress not inside workspace")
    check(wrap.parent() is sb or sb.isAncestorOf(wrap), f"[{label}] progress lives in bottom status bar")
    check(sb.height() == 27, f"[{label}] statusbar fixed 27 before ({sb.height()})")
    check(wrap.height() == 23 and wrap.width() == 260, f"[{label}] progress slot 260x23 ({wrap.width()}x{wrap.height()})")
    ws_geo = win.workspace.geometry()
    stack_geo = win.stack.geometry() if hasattr(win, "stack") else None
    win._build_progress_token += 1
    wrap.show()
    win._on_build_progress(42, "正在编译参考文献…" if lang == "zh" else "Building bibliography…", 1.2)
    process(40)
    check(sb.height() == 27, f"[{label}] statusbar stays 27 while progress shown ({sb.height()})")
    check(win.workspace.geometry() == ws_geo, f"[{label}] workspace geometry unchanged {win.workspace.geometry()} vs {ws_geo}")
    if stack_geo is not None:
        check(win.stack.geometry() == stack_geo, f"[{label}] stack geometry unchanged")
    check(wrap.isVisible() and win.build_progress.isVisible(), f"[{label}] progress visible")
    check(win.build_progress.value() == 42 and win.build_pct_label.text() == "42%", f"[{label}] progress values 42%")
    check(win.build_elapsed_label.text().strip() == "1.2 s", f"[{label}] elapsed 1.2 s ({win.build_elapsed_label.text()!r})")
    check(win.build_cancel_btn.isVisible() and 16 <= win.build_cancel_btn.height() <= 23, f"[{label}] cancel button fits bar ({win.build_cancel_btn.height()})")
    # all children stay inside the 27px bar
    bad = []
    for c in (win.build_progress, win.build_pct_label, win.build_elapsed_label, win.build_cancel_btn):
        tl = c.mapTo(sb, c.rect().topLeft()); br = c.mapTo(sb, c.rect().bottomRight())
        if tl.y() < 0 or br.y() >= sb.height() or tl.x() < 0 or br.x() > sb.width():
            bad.append((c.objectName() or type(c).__name__, tl.x(), tl.y(), br.x(), br.y()))
    check(not bad, f"[{label}] progress children fit inside statusbar {bad}")
    if lang == "en":
        check(not CJK.search(win.build_cancel_btn.text()), f"[{label}] cancel button English {win.build_cancel_btn.text()!r}")
    clip_scan(win, label, allow_cjk=(lang == "zh"))
    win._hide_build_banner(win._build_progress_token); process(30)
    check(not wrap.isVisible() and sb.height() == 27, f"[{label}] progress hides and bar stays 27")
    check(win.workspace.geometry() == ws_geo, f"[{label}] workspace unchanged after hide")
    win.close(); win.deleteLater(); process(20)

# ---------------------------------------------------------------------------
# 4) Direct feedback transport against a local HTTP relay mock
# ---------------------------------------------------------------------------
seen = []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n).decode("utf-8", "replace")
        seen.append({"path": self.path, "headers": dict(self.headers), "body": body})
        if self.path == "/ok":
            out = {"success": "true", "message": "Email sent successfully"}
            code = 200
        elif self.path == "/activate":
            out = {"success": "false", "message": "This form needs Activation. We've sent you an email containing an 'Activate Form' link."}
            code = 200
        else:
            out = {"success": "false", "message": "boom"}
            code = 500
        raw = json.dumps(out).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
port = server.server_address[1]
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{port}"
try:
    r1 = feedback.send_direct("Test Subject", "Hello body", report={"kind": "bug", "software_bug": True}, endpoint=base + "/ok", timeout=5)
    check(r1.get("ok") is True and r1.get("status") == 200, f"direct ok {r1}")
    check(bool(seen), "relay received request")
    if seen:
        req = seen[-1]
        payload = json.loads(req["body"])
        check(payload.get("_subject") == "Test Subject", "payload subject")
        check(payload.get("_captcha") in (False, "false"), f"payload captcha {payload.get('_captcha')!r}")
        check(payload.get("_template") == "box", "payload template box")
        check("Hello body" in str(payload.get("message")), "payload body")
        check(payload.get("software_bug") == "yes" and payload.get("kind") == "bug", f"payload classification {payload.get('software_bug')}/{payload.get('kind')}")
        check("errorchtholly.github.io" in str(req["headers"].get("Origin", "")) or "errorchtholly.github.io" in str(req["headers"].get("origin", "")), "payload Origin header")
        check("ChthollyTeX" in str(req["headers"].get("User-Agent", "")) or "ChthollyTeX" in str(req["headers"].get("user-agent", "")), "payload UA header")
    r2 = feedback.send_direct("Activation", "body", endpoint=base + "/activate", timeout=5)
    check(r2.get("ok") is False and r2.get("needs_activation") is True, f"direct activation branch {r2}")
    r3 = feedback.send_direct("Fail", "body", endpoint=base + "/err", timeout=5)
    check(r3.get("ok") is False and r3.get("needs_activation") is False and r3.get("status") == 500, f"direct failure branch {r3}")
    r4 = feedback.send_direct("Down", "body", endpoint="http://127.0.0.1:9/none", timeout=5)
    check(r4.get("ok") is False and r4.get("error"), f"direct unreachable branch {r4}")
finally:
    server.shutdown(); server.server_close()

# FeedbackDialog UI flows (mock transport + non-blocking MessageDialog.notify)
import minitex.dialogs as dialogs_mod
from minitex.dialogs import FeedbackDialog

notes = []
orig_notify = dialogs_mod.MessageDialog.notify
dialogs_mod.MessageDialog.notify = staticmethod(lambda parent, title, msg, kind="info", ok_text="好的", cancel_text=None: notes.append((title, msg, kind)) or True)


def wait_until(cond, timeout=4.0):
    end = time.time() + timeout
    while time.time() < end:
        app.processEvents(); QTest.qWait(20)
        if cond():
            return True
    return cond()


for lang in ("zh", "en"):
    label = f"feedback/{lang}"
    i18n.set_language(lang)
    theme.apply_theme("crimson"); app.setFont(theme.ui_font(10)); app.setStyleSheet(theme.qss()); i18n.install(app)
    win = make_window(lang, 1100, 700)
    report = {"kind": "manual", "summary": "Demo", "body": "Demo body", "details": "Demo body",
              "app_version": "1.4.3", "build": "20261220.12", "system": "Windows", "meta": {}}
    # success
    feedback.save_report(report, pending=True)
    notes.clear()
    feedback.send_direct = lambda *a, **k: {"ok": True, "needs_activation": False, "message": "sent", "error": "", "status": 200}
    d = FeedbackDialog(win, report, pending=True); d.show(); process(30)
    clip_scan(d, f"{label}/dialog", allow_cjk=(lang == "zh"))
    check(740 <= d.width() <= 800, f"[{label}] dialog width compact ({d.width()})")
    check(d.send_btn.isEnabled() and d.mailto_btn.isEnabled() and d.later_btn.isEnabled(), f"[{label}] buttons enabled before send")
    d._send_direct(); process(20)
    check(not d.send_btn.isEnabled() and not d.later_btn.isEnabled(), f"[{label}] send in progress disables buttons")
    d.reject(); process(20)
    check(d.isVisible(), f"[{label}] cannot dismiss while sending")
    ok_closed = wait_until(lambda: not d.isVisible(), 5)
    check(ok_closed and d.result() == 1, f"[{label}] success closes dialog accepted ({d.result()})")
    check(feedback.load_pending() is None, f"[{label}] pending report cleared after direct send")
    check(notes and ("反馈已直接发送" in notes[-1][0] or "Feedback Sent" in notes[-1][0]), f"[{label}] success notification {notes[-1][0] if notes else None!r}")
    # activation
    notes.clear()
    feedback.send_direct = lambda *a, **k: {"ok": False, "needs_activation": True, "message": "needs activation", "error": "relay needs one-time activation", "status": 200}
    d2 = FeedbackDialog(win, report, pending=False); d2.show(); process(30)
    d2._send_direct()
    wait_until(lambda: not d2._sending, 4)
    process(30)
    check(d2.isVisible(), f"[{label}] activation keeps dialog open")
    check(("Activate Form" in d2.status_lbl.text()) and d2.send_btn.isEnabled() and d2.mailto_btn.isEnabled(), f"[{label}] activation guidance + buttons restored")
    if lang == "en":
        check(not CJK.search(d2.status_lbl.text()) and "Activate Form" in d2.status_lbl.text(), f"[{label}] activation guidance English")
    clip_scan(d2, f"{label}/activation-dialog", allow_cjk=(lang == "zh"))
    d2.reject(); process(20)
    # failure
    notes.clear()
    feedback.send_direct = lambda *a, **k: {"ok": False, "needs_activation": False, "message": "", "error": "HTTP 500", "status": 500}
    d3 = FeedbackDialog(win, report, pending=False); d3.show(); process(30)
    d3._send_direct()
    wait_until(lambda: not d3._sending, 4)
    process(30)
    check(d3.isVisible() and "HTTP 500" in d3.status_lbl.text() and d3.send_btn.isEnabled(), f"[{label}] failure keeps draft + shows error")
    if lang == "en":
        check(not CJK.search(d3.status_lbl.text()), f"[{label}] failure guidance English: {d3.status_lbl.text()!r}")
    d3.reject(); process(20)
    win.close(); win.deleteLater(); process(20)

dialogs_mod.MessageDialog.notify = orig_notify

# ---------------------------------------------------------------------------
# 5) Publisher templates: complete local packages, metadata and offline repair
# ---------------------------------------------------------------------------
keep = feedback.send_direct
meta_all = journal_templates.list_templates()
check(len(meta_all) == 9, f"9 publisher templates ({len(meta_all)})")
ids = [m["id"] for m in meta_all]
check(ids == ["ieee_journal", "ieee_conference", "elsevier_elsarticle", "elsevier_cas_dc", "elsevier_cas_sc",
              "nature_sn", "mdpi", "frontiers", "science"], f"publisher ids {ids}")
for m in meta_all:
    tid = m["id"]
    req = journal_templates.required_files(tid)
    check(bool(req) and "orcidlink.sty" in req and "main.tex" in req and "references.bib" in req,
          f"[{tid}] required files include ORCID + starters ({len(req)})")
    check(bool(m.get("version")) and m.get("verified_at") == "2026-12-20", f"[{tid}] version/verified_at {m.get('version')} / {m.get('verified_at')}")
    check(bool(m.get("online")) or bool(m.get("mirror_base")), f"[{tid}] has online/mirror source")
    proj = create_project(tmp / f"j_{tid}", f"Paper {tid}", tid)
    miss = journal_templates.missing_required(proj.root, tid)
    check(not miss, f"[{tid}] new project complete (missing {miss[:4]})")
    # idempotent repair keeps user main.tex, repairs missing required files
    main_p = proj.root / "main.tex"
    main_p.write_text("% user paper\n", encoding="utf-8")
    (proj.root / "orcidlink.sty").unlink(missing_ok=True)
    (proj.root / "README").unlink(missing_ok=True)
    miss2 = journal_templates.missing_required(proj.root, tid)
    check("orcidlink.sty" in miss2, f"[{tid}] detects removed ORCID file {miss2[:4]}")
    orig_dl = journal_templates._download_sources
    journal_templates._download_sources = lambda *a, **k: (_ for _ in ()).throw(OSError("offline"))
    try:
        res = journal_templates.sync_project_template(proj.root, tid, timeout=2)
    finally:
        journal_templates._download_sources = orig_dl
    check(res.get("fallback") is True and res.get("ok") is True and "bundled_supplemented" in res,
          f"[{tid}] offline/fallback repair ok {res.get('fallback')}/{res.get('ok')}")
    check(main_p.read_text(encoding="utf-8") == "% user paper\n", f"[{tid}] repair preserves main.tex")
    check(not journal_templates.missing_required(proj.root, tid), f"[{tid}] all required files restored after repair")
    # inference from missing file / main text
    check(journal_templates.infer_from_missing_files(["IEEEtran.bst"]) in ("ieee_journal", "ieee_conference"), f"[{tid}] infer IEEEtran.bst")

feedback.send_direct = keep


# ---------------------------------------------------------------------------
# 6) Journal template UI flows: define -> sync, open -> sync, undefined build error -> confirm
# ---------------------------------------------------------------------------
try:
    os.environ.pop("CHTHOLLY_SELF_TEST", None)
    lang = "zh"; i18n.set_language(lang)
    theme.apply_theme("crimson"); app.setFont(theme.ui_font(10)); app.setStyleSheet(theme.qss()); i18n.install(app)
    wj = make_window(lang, 1100, 700)
    orig_ask = dialogs_mod.MessageDialog.ask
    # (a) define template on project lacking publisher files -> background sync context=define
    pj = create_project(tmp / "flow_define", "flow", "article_en")
    (pj.root / "main.tex").write_text("\\documentclass[journal]{IEEEtran}\n\\begin{document}\nHi\n\\end{document}\n", encoding="utf-8")
    wj._load_project(pj, str(pj.main_file)); process(60)
    sync_calls = []
    wj._start_template_sync = lambda tid, context="new", recompile=False: sync_calls.append((tid, context, recompile))
    wj._define_journal_template("ieee_journal", False); process(40)
    check(wj.project.config.get("journal_template") == "ieee_journal", "define saves journal_template")
    check(sync_calls and sync_calls[-1][0] == "ieee_journal" and sync_calls[-1][1] == "define",
          f"define missing files triggers online-first sync {sync_calls}")
    # (b) reopen declared project missing files -> automatic sync context=open
    sync_calls.clear()
    wj._load_project(pj, str(pj.main_file)); process(350)
    check(any(c[0] == "ieee_journal" and c[1] == "open" and c[2] is False for c in sync_calls),
          f"open declared incomplete project auto-repairs {sync_calls}")
    # (c) complete project: defining does not call sync
    pj_ok = create_project(tmp / "flow_complete", "flowok", "ieee_journal")
    wj._load_project(pj_ok, str(pj_ok.main_file)); process(60)
    sync_calls.clear()
    wj._define_journal_template("ieee_journal", False); process(30)
    check(not sync_calls, f"complete template does not trigger sync {sync_calls}")
    # (d) undefined project + missing-template build error -> ask first, no silent modification
    pu = create_project(tmp / "flow_undef", "flowundef", "article_en")
    (pu.root / "main.tex").write_text("\\documentclass[journal]{IEEEtran}\n\\begin{document}\nHi\n\\end{document}\n", encoding="utf-8")
    wj._load_project(pu, str(pu.main_file)); process(60)
    wj._missing_template_declined.clear()
    define_calls = []
    orig_define = wj._define_journal_template
    wj._define_journal_template = lambda tid=None, after_success_recompile=False: define_calls.append((tid, after_success_recompile))
    err = {"root_cause": {"code": "missing_template", "missing_files": ["IEEEtran.cls", "IEEEtran.bst"]},
           "missing_template_files": ["IEEEtran.cls", "IEEEtran.bst"]}
    dialogs_mod.MessageDialog.ask = staticmethod(lambda *a, **k: False)
    wj._maybe_confirm_missing_template(err); process(30)
    check(not define_calls and wj._missing_template_declined, "declining missing-template prompt leaves project untouched")
    dialogs_mod.MessageDialog.ask = staticmethod(lambda *a, **k: True)
    wj._missing_template_declined.clear()
    wj._maybe_confirm_missing_template(err); process(30)
    check(define_calls and define_calls[-1][0] == "ieee_journal" and define_calls[-1][1] is True,
          f"confirming missing-template prompt infers IEEE and repairs {define_calls}")
    wj._define_journal_template = orig_define
    dialogs_mod.MessageDialog.ask = orig_ask
    wj.close(); wj.deleteLater(); process(20)
except Exception:
    FAIL.append("journal UI flow raised:\n" + traceback.format_exc())

print("FINAL_REGRESS_FAILS=", len(FAIL))
for f in FAIL[:80]:
    print(" -", f)
sys.exit(1 if FAIL else 0)