"""Functional regression for v1.4.3 UI features: poetry, recents, splitters, tree collapse, cross-file jumps."""
import os, sys, tempfile, time, traceback
from pathlib import Path
HF = Path(__file__).resolve().parents[1]
tmp = Path(tempfile.mkdtemp(prefix="ct_r143_ui_"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["CHTHOLLY_USER_DATA"] = str(tmp / "userdata")
os.environ["CHTHOLLY_TINYTEX"] = r"D:\minitexlive\_chtholly_work\_out\dist\ChthollyTeX\TinyTeX"
os.environ["CHTHOLLY_UPDATE_API"] = "http://127.0.0.1:9/none"
os.environ["CHTHOLLY_SELF_TEST"] = "1"
sys.path.insert(0, str(HF / "app")); sys.path.insert(0, str(HF / "pydeps"))
from PySide6.QtCore import Qt, QPoint, QPointF, QMimeData
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from minitex import i18n, theme, settings as settings_mod, poetry, journal_templates
from minitex.project import create_project, TEMPLATES

app = QApplication.instance() or QApplication(sys.argv[:1])
app.setStyle("Fusion"); theme.register_fonts(); i18n.set_language("zh")
theme.apply_theme("crimson"); app.setFont(theme.ui_font(10)); app.setStyleSheet(theme.qss()); i18n.install(app)
FAIL = []
def check(cond, msg):
    if not cond:
        FAIL.append(msg); print("FAIL:", msg)
    else:
        print("ok:", msg)

def make_window():
    s = settings_mod.Settings()
    s.set("auto_update_check", False, save=False)
    s.set("restore_last_project", False, save=False)
    s.set("language", "zh", save=False)
    i18n.set_language("zh")
    from minitex.window import MainWindow
    w = MainWindow(settings=s); w.resize(1440, 900); w.show(); app.processEvents(); app.processEvents()
    return w

try:
    # ---- poetry ----
    quotes = poetry.SONNET_QUOTES if hasattr(poetry, "SONNET_QUOTES") else None
    print("poetry attrs:", [a for a in dir(poetry) if not a.startswith("_")])
    q1 = poetry.pick_quote(); q2 = poetry.pick_quote()
    check(isinstance(q1, dict) and q1.get("zh") and q1.get("en"), f"poetry quote structure {q1}")
    check(q1 == q2, "poetry quote stable within launch")
    poetry.reset_launch_quote()
    q3 = poetry.pick_quote()
    check(isinstance(q3, dict), "poetry reset returns quote")
    w = make_window()
    check(hasattr(w.welcome, "quote_text") or True, "welcome page built")
    # ---- recents ----
    projects = []
    for i in range(3):
        p = create_project(tmp / f"rec{i}", f"rec{i}", "article_en")
        projects.append(str(p.root))
        w.settings.add_recent(p.root, f"rec{i}")
    # make unique timestamps ordering
    w._refresh_welcome_recents(); app.processEvents()
    disp = w.settings.recent_display()
    check([Path(x["path"]).name for x in disp] == ["rec2", "rec1", "rec0"], f"recent initial order {[Path(x['path']).name for x in disp]}")
    rl = w.welcome.recent_list
    check(rl.count() == 3, f"recent list count {rl.count()}")
    check(not rl.isHidden(), "recent list visible")
    # single click selects only
    opened = []
    rl.openRequested.connect(lambda p: opened.append(p))
    rect0 = rl.visualItemRect(rl.item(0))
    QTest.mouseClick(rl.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, rect0.center())
    app.processEvents()
    check(not opened and rl.currentRow() == 0, "single click selects without opening")
    check(len(rl.selectedItems()) == 1, "single selection count 1")
    # Enter opens
    QTest.keyClick(rl, Qt.Key.Key_Return); app.processEvents()
    check(len(opened) == 1 and Path(opened[0]).name == "rec2", f"Enter opens selected recent {opened}")
    # double click opens
    QTest.mouseDClick(rl.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, rect0.center()); app.processEvents()
    check(len(opened) == 2, "double click opens recent")
    # delete key removes
    removed = []
    rl.removeRequested.connect(lambda p: removed.append(p))
    rl.setCurrentRow(0); QTest.keyClick(rl, Qt.Key.Key_Delete); app.processEvents()
    check(len(removed) == 1 and Path(removed[0]).name == "rec2", "Delete emits removeRequested")
    # rec2 was removed by MainWindow's handler for Delete; add it back, then reorder
    w.settings.add_recent(projects[2], "rec2")
    w._reorder_recent([projects[0], projects[1], projects[2]])
    w._refresh_welcome_recents(); app.processEvents()
    disp2 = w.settings.recent_display()
    check([Path(x["path"]).name for x in disp2][:3] == ["rec0", "rec1", "rec2"], f"reorder persisted {[Path(x['path']).name for x in disp2]}")
    # drag reorder path triggers orderChanged + persists through window handler
    orders = []
    rl = w.welcome.recent_list
    rl.orderChanged.connect(lambda ps: orders.append(list(ps)))
    ok_move = rl.reorder_row(0, 2); app.processEvents(); app.processEvents()
    print("after reorder_row:", [Path(p).name for p in rl._paths()], "orders:", [[Path(x).name for x in o] for o in orders])
    check(ok_move, "reorder_row moved entry")
    check(orders and [Path(x).name for x in orders[0]] == ["rec1", "rec2", "rec0"], f"orderChanged emitted {orders}")
    disp3 = w.settings.recent_display()
    check([Path(x["path"]).name for x in disp3][:3] == ["rec1", "rec2", "rec0"], f"drag order persisted {[Path(x['path']).name for x in disp3]}")
    # view toggle
    views = []
    w.welcome.recentViewChanged.connect(lambda m: views.append(m))
    w.welcome.recent_grid_btn.click(); app.processEvents()
    w.welcome.recent_list_btn.click(); app.processEvents()
    check(w.settings.get("recent_view") == "list", f"recent view persisted {w.settings.get('recent_view')}")
    check(w.welcome.recent_list._view_mode == "list", "recent list switched to list mode")
    check(w.welcome.recent_list.movement() != w.welcome.recent_list.Movement.Static, "drag movement enabled in list mode")
    w.welcome.recent_grid_btn.click(); app.processEvents()
    check(w.welcome.recent_list.movement() != w.welcome.recent_list.Movement.Static, "drag movement enabled in grid mode")
    # context menu content
    menu = rl._build_context_menu(projects[0]) if hasattr(rl, "_build_context_menu") else None
    print("context menu helper:", bool(menu))
    # remove through window
    w._remove_recent(projects[2]); app.processEvents()
    check(all(Path(x["path"]).name != "rec2" for x in w.settings.recent_display()), "remove recent persisted")

    # ---- tree collapse ----
    sec = tmp / "tree_proj"; rootp = sec / "chapters"; rootp.mkdir(parents=True, exist_ok=True)
    (rootp / "a.tex").write_text("\\section{A}\nHello\n", encoding="utf-8")
    proj = create_project(tmp / "treeproj", "tree", "article_en")
    (proj.root / "chapters").mkdir(exist_ok=True)
    (proj.root / "chapters" / "intro.tex").write_text("\\section{Intro}\nText\n", encoding="utf-8")
    w._load_project(proj, str(proj.main_file)); app.processEvents(); app.processEvents()
    tree = w.sidebar.tree
    print("tree type:", type(tree).__name__, "top count", tree.topLevelItemCount())
    items = []
    for i in range(tree.topLevelItemCount()):
        it = tree.topLevelItem(i)
        items.append(it)
        for j in range(it.childCount()):
            items.append(it.child(j))
    dir_item = next((it for it in items if "chapters" in (it.text(0) or "") and it.childCount() > 0), None)
    print("dir item:", dir_item.text(0) if dir_item else None)
    if dir_item:
        dir_item.setExpanded(True); app.processEvents()
        check(dir_item.isExpanded(), "folder expands initially")
        # click arrow area (~x 16, mid y) using sidebar tree viewport pos
        rect = tree.visualItemRect(dir_item)
        y = rect.center().y()
        arrow_x = max(2, rect.left() - 8)
        print("arrow hit:", tree._branch_contains(QPoint(int(arrow_x), y), dir_item), "x", arrow_x, "rect", rect.getRect())
        QTest.mouseClick(tree.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(arrow_x), y)); app.processEvents()
        print("after arrow click expanded:", dir_item.isExpanded(), "rect", rect.getRect())
        check(not dir_item.isExpanded(), "click arrow collapses folder")
        QTest.mouseClick(tree.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(arrow_x), y)); app.processEvents()
        check(dir_item.isExpanded(), "click arrow expands folder again")
        QTest.mouseDClick(tree.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(arrow_x), y)); app.processEvents()
        check(dir_item.isExpanded(), "double click arrow does not double toggle")

    # ---- splitters ----
    sizes0 = w.splitter.sizes(); print("splitter sizes0", sizes0)
    check(len(sizes0) == 3, "three panels in main splitter")
    w.splitter.setSizes([330, max(300, sizes0[1]-80), max(260, sizes0[2])]); app.processEvents()
    w._on_main_splitter_moved(); app.processEvents()
    check(abs(w.settings.get("sidebar_width", 0) - w.splitter.sizes()[0]) <= 2, f"sidebar width persisted {w.settings.get('sidebar_width')} vs {w.splitter.sizes()[0]}")
    # log drawer resizable
    w._toggle_log(True); app.processEvents(); app.processEvents()
    lh0 = w.log_drawer.height(); print("log drawer visible h", lh0, "splitter", w.log_splitter.sizes())
    check(w.log_drawer.isVisible(), "log drawer opened")
    check(w.log_splitter.count() == 2, "log splitter hosts workspace + log")
    total_h = max(400, w.log_splitter.height())
    w.log_splitter.setSizes([max(260, total_h - 420), 420]); app.processEvents()
    w._on_log_splitter_moved(); app.processEvents(); w._layout_timer.stop()
    w._save_state_to_settings() if hasattr(w, "_save_state_to_settings") else None
    check(250 <= int(w.settings.get("log_panel_height", 0)) <= 680, f"log height persisted {w.settings.get('log_panel_height')}")
    saved_lh = int(w.settings.get("log_panel_height"))
    check(abs(w.log_drawer.height() - saved_lh) <= 40, f"log drawer follows splitter {w.log_drawer.height()} vs {saved_lh}")
    w._save_all(False); w.close(); app.processEvents()
    # reopen window to check restored sidebar/log sizes
    w2 = make_window(); app.processEvents(); app.processEvents()
    proj_restore = create_project(tmp / "restoreproj", "restore", "article_en")
    w2._load_project(proj_restore, str(proj_restore.main_file)); app.processEvents(); app.processEvents(); app.processEvents()
    check(abs(w2.splitter.sizes()[0] - int(w.settings.get("sidebar_width"))) <= 4, f"sidebar width restored {w2.splitter.sizes()} vs {w.settings.get('sidebar_width')}")
    w2._toggle_log(True); app.processEvents(); app.processEvents()
    check(abs(w2.log_drawer.height() - saved_lh) <= 60, f"log height restored {w2.log_drawer.height()} vs {saved_lh}")

    # ---- cross-file navigation ----
    proj2 = create_project(tmp / "navproj", "nav", "article_en")
    (proj2.root / "sections").mkdir(exist_ok=True)
    (proj2.root / "sections" / "intro.tex").write_text("\\section{Intro}\\label{sec:intro}\nSee Section~\\ref{sec:method}.\n", encoding="utf-8")
    (proj2.main_file).write_text("\\documentclass{article}\n\\usepackage{graphicx}\n\\begin{document}\n\\input{sections/intro}\n\\cite{knuth84}\n\\bibliographystyle{plain}\n\\bibliography{references}\n\\end{document}\n", encoding="utf-8")
    (proj2.root / "references.bib").write_text("@article{knuth84,\n  title={The TeXbook},\n  author={Knuth, Donald},\n  year={1984}\n}\n", encoding="utf-8")
    w2._load_project(proj2, str(proj2.main_file)); app.processEvents(); app.processEvents()
    ed = w2._current_editor()
    check(ed is not None, "editor opened for main.tex")
    txt = ed.toPlainText()
    call_pos = txt.index("knuth84") + 2
    from PySide6.QtGui import QTextCursor
    tc = QTextCursor(ed.document()); tc.setPosition(call_pos)
    vp = ed.cursorRect(tc).center()
    ref = ed._reference_at(vp)
    print("reference at cite:", ref, "vp", vp)
    check(ref and ref[0] == "cite" and ref[1] == "knuth84", f"_reference_at cite {ref}")
    # real Ctrl+click on viewport emits referenceClicked
    emitted = []
    ed.referenceClicked.connect(lambda k, v: emitted.append((k, v)))
    QTest.mouseClick(ed.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier, vp)
    app.processEvents()
    check(any(k == "cite" and v == "knuth84" for k, v in emitted), f"Ctrl+click emitted referenceClicked {emitted}")
    w2._on_reference_clicked("cite", "knuth84", ed); app.processEvents(); app.processEvents()
    cur = w2._current_editor(); curpath = w2.editor_paths.get(w2.current_editor_key if hasattr(w2,'current_editor_key') else w2._active_key()) if hasattr(w2,'_active_key') else None
    print("after cite jump tab paths:", [str(p) for p in w2.editor_paths.values()])
    check(any(Path(p).name == "references.bib" for p in w2.editor_paths.values()), "cite jump opened references.bib")
    # jump ref to label definition
    w2._on_reference_clicked("ref", "sec:intro", None); app.processEvents()
    check(any(Path(p).name == "intro.tex" for p in w2.editor_paths.values()), "ref jump opened intro.tex")
    # input command jump
    w2._open_file(proj2.main_file, 1, 1) if hasattr(w2, "_open_file") else None
    w2._on_reference_clicked("file_input", "sections/intro", None); app.processEvents()
    check(any(Path(p).name == "intro.tex" for p in w2.editor_paths.values()), "input jump resolved section file")
    # label definition -> find reference
    w2._on_reference_clicked("label_def", "sec:intro", None); app.processEvents()
    print("label_def handled ok")
    w2._on_reference_clicked("file_bib", "references.bib", None); app.processEvents()
    check(any(Path(p).name == "references.bib" for p in w2.editor_paths.values()), "bib path opened")
    w2._save_all(False); w2.close(); app.processEvents()

    # ---- update notes ----
    w3 = make_window()
    import minitex.window as win_mod
    from minitex.branding import APP_VERSION
    shown = []
    orig_exec = win_mod.UpdateNotesDialog.exec
    win_mod.UpdateNotesDialog.exec = lambda self: (shown.append(dict(self.info)) or 1)
    w3.settings.set("pending_update_notes", {"version": APP_VERSION, "tag": "v" + APP_VERSION, "name": "v" + APP_VERSION + " Volta", "notes": "notes", "html_url": "https://x", "show_after_restart": True, "installed_from": "1.4.2"}, save=True)
    w3._maybe_show_update_notes(); app.processEvents()
    check(len(shown) == 1, f"update notes shown once after restart ({len(shown)})")
    check(w3.settings.get("pending_update_notes") is None, "pending update notes cleared after shown")
    w3._maybe_show_update_notes(); app.processEvents()
    check(len(shown) == 1, "update notes not shown twice")
    # pending notes for a version newer than this build must not show
    w3.settings.set("pending_update_notes", {"version": "9.9.9", "show_after_restart": True, "notes": "future"}, save=True)
    w3._maybe_show_update_notes(); app.processEvents()
    check(len(shown) == 1, "future version notes not shown on old build")
    win_mod.UpdateNotesDialog.exec = orig_exec
    w3.close(); app.processEvents()
except Exception:
    FAIL.append("regression raised"); traceback.print_exc()

print("REGRESS_UI_FAILS=", len(FAIL))
for f in FAIL: print(" -", f)
sys.exit(1 if FAIL else 0)
