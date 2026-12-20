"""Runtime bilingual engine (Simplified Chinese / English) for ChthollyTeX.

The application is authored in Simplified Chinese.  English mode is produced by
an exact phrase catalogue plus a small set of dynamic-message patterns, applied
both to newly created widgets and to live updates through patched Qt setters.
No user document content is ever modified.
"""
from __future__ import annotations

import re
from typing import Any

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QAction

LANG_ORDER = ("zh", "en")
LANG_NATIVE = {"zh": "简体中文", "en": "English"}
CURRENT_LANG = "zh"

_PATCHED = False
_WATCHER: "I18nWatcher | None" = None
_BUSY = False
_CJK = re.compile(r"[\u3400-\u9fff]")


def normalize(lang: Any) -> str:
    s = str(lang or "").strip().lower()
    if s in ("en", "english", "en-us", "en_us", "en-gb"):
        return "en"
    return "zh" if s in ("zh", "cn", "chinese", "zh-cn", "zh_cn", "zh-hans") else "zh"


def get_language() -> str:
    return CURRENT_LANG


def is_en() -> bool:
    return CURRENT_LANG == "en"


def set_language(lang: Any) -> str:
    global CURRENT_LANG
    CURRENT_LANG = normalize(lang)
    return CURRENT_LANG


def language_label(lang: str) -> str:
    return LANG_NATIVE.get(normalize(lang), "简体中文")


def _dict():
    from .i18n_en import EN
    return EN


def tr(text: Any) -> Any:
    """Translate a UI string into the active language (exact match first)."""
    if not isinstance(text, str) or CURRENT_LANG != "en" or not text:
        return text
    if not _CJK.search(text):
        return text
    out = _translate(text)
    return out if out is not None else text


def _translate(text: str) -> str | None:
    en = _dict()
    hit = en.get(text)
    if hit is not None:
        return hit
    if "\t" in text:
        head, _sep, tail = text.partition("\t")
        h = _translate(head)
        if h is not None:
            return f"{h}\t{tail}"
    stripped = text.strip()
    if stripped != text:
        hit = en.get(stripped)
        if hit is not None:
            lead = text[: len(text) - len(text.lstrip())]
            trail = text[len(text.rstrip()):]
            return lead + hit + trail
    from .i18n_en import PATTERNS
    for rx, repl in PATTERNS:
        m = rx.match(text)
        if m:
            try:
                return repl(m)
            except Exception:
                return repl.sub(text) if hasattr(repl, "sub") else None
    # Combine translated segments separated by middle dots ("A · B").
    for sep in ("  ·  ", " · "):
        if sep in text and not _is_html(text):
            parts = text.split(sep)
            done = []
            changed = False
            for p in parts:
                pp = p.strip()
                h = en.get(pp)
                if h is None and len(parts) <= 5:
                    # try a trailing/leading number pattern via recursive call
                    sub = _translate(pp)
                    if sub is not None and sub != pp:
                        h = sub
                if h is None:
                    h = pp
                else:
                    changed = True
                done.append(h)
            if changed:
                return sep.join(done)
    return None


def _is_html(s: str) -> bool:
    return "<" in s and ">" in s


def translate_html(html: str) -> str:
    """Translate plain-text fragments inside tiny generated HTML blocks."""
    if CURRENT_LANG != "en" or not isinstance(html, str):
        return html
    m = re.match(r"^(<div[^>]*>)(.*?)(</div>)$", html, flags=re.S)
    if m:
        body = tr(m.group(2))
        return m.group(1) + body + m.group(3)
    return tr(html)


def _translate_obj(obj) -> None:
    """Translate a single widget's own visible text (no recursion into children)."""
    from PySide6.QtWidgets import (
        QAbstractButton, QComboBox, QGroupBox, QLabel, QLineEdit,
        QMenu, QPlainTextEdit, QTabWidget, QTextEdit, QToolButton, QWidget,
    )
    from PySide6.QtGui import QAction
    if isinstance(obj, QLabel):
        t = obj.text()
        nt = tr(t)
        if nt != t:
            _set_text_direct(obj, nt)
    elif isinstance(obj, QAbstractButton):
        t = obj.text()
        nt = tr(t)
        if nt != t:
            _set_text_direct(obj, nt)
    if isinstance(obj, QToolButton):
        act = obj.defaultAction()
        if act is not None:
            try:
                at = act.text()
                na = tr(at)
                if na != at:
                    act.setText(na)
                tip = act.toolTip()
                ntip = tr(tip)
                if ntip != tip:
                    act.setToolTip(ntip)
            except Exception:
                pass
    if isinstance(obj, QAction):
        try:
            at = obj.text(); na = tr(at)
            if na != at:
                obj.setText(na)
            tip = obj.toolTip(); ntip = tr(tip)
            if ntip != tip:
                obj.setToolTip(ntip)
        except Exception:
            pass
    if isinstance(obj, QGroupBox):
        t = obj.title(); nt = tr(t)
        if nt != t:
            obj.setTitle(nt)
    elif isinstance(obj, QMenu):
        t = obj.title(); nt = tr(t)
        if nt != t:
            obj.setTitle(nt)
        for act in obj.actions():
            at = act.text(); na = tr(at)
            if na != at:
                act.setText(na)
    elif isinstance(obj, QLineEdit):
        t = obj.placeholderText(); nt = tr(t)
        if nt != t:
            obj.setPlaceholderText(nt)
    elif isinstance(obj, QComboBox):
        try:
            obj.blockSignals(True)
            for i in range(obj.count()):
                t = obj.itemText(i); nt = tr(t)
                if nt != t:
                    obj.setItemText(i, nt)
        finally:
            try:
                obj.blockSignals(False)
            except Exception:
                pass
    elif isinstance(obj, QTabWidget):
        for i in range(obj.count()):
            t = obj.tabText(i); nt = tr(t)
            if nt != t:
                obj.setTabText(i, nt)
    if isinstance(obj, QWidget):
        if not isinstance(obj, (QPlainTextEdit, QTextEdit)):
            for getter, setter in ((obj.toolTip, obj.setToolTip), (obj.statusTip, obj.setStatusTip),
                                   (obj.windowTitle, obj.setWindowTitle)):
                try:
                    t = getter(); nt = tr(t)
                    if nt != t:
                        setter(nt)
                except Exception:
                    pass
            try:
                for act in obj.actions():
                    at = act.text(); na = tr(at)
                    if na != at:
                        act.setText(na)
            except Exception:
                pass


def _set_text_direct(widget, text: str) -> None:
    """Call the native setter without re-entering translation."""
    global _BUSY
    prev = _BUSY
    _BUSY = True
    try:
        widget.setText(text)
    except Exception:
        pass
    finally:
        _BUSY = prev


def translate_widget_tree(root) -> None:
    """Translate standard Qt widgets below *root* in place (idempotent)."""
    if CURRENT_LANG != "en" or root is None:
        return
    global _BUSY
    if _BUSY:
        return
    _BUSY = True
    try:
        from PySide6.QtWidgets import (
            QGroupBox, QListWidget, QMenu, QTableWidget,
        )
        from PySide6.QtGui import QAction
        objs: list[Any] = [root]
        try:
            objs.extend(root.findChildren(QObject))
        except Exception:
            pass
        for obj in objs:
            if isinstance(obj, QListWidget):
                for i in range(obj.count()):
                    it = obj.item(i)
                    t = it.text(); nt = tr(t)
                    if nt != t:
                        it.setText(nt)
                continue
            if isinstance(obj, QTableWidget):
                for c in range(obj.columnCount()):
                    it = obj.horizontalHeaderItem(c)
                    if it is not None and (nt := tr(it.text())) != it.text():
                        it.setText(nt)
                for r in range(obj.rowCount()):
                    it = obj.verticalHeaderItem(r)
                    if it is not None and (nt := tr(it.text())) != it.text():
                        it.setText(nt)
                continue
            _translate_obj(obj)
        for act in root.findChildren(QAction):
            try:
                t = act.text()
                nt = tr(t)
                if nt != t:
                    act.setText(nt)
            except Exception:
                pass
    finally:
        _BUSY = False


class I18nWatcher(QObject):
    def eventFilter(self, obj, event):
        if CURRENT_LANG == "en" and not _BUSY:
            et = event.type()
            if et in (QEvent.Type.Show, QEvent.Type.Polish):
                try:
                    from PySide6.QtWidgets import QWidget
                    if isinstance(obj, QWidget):
                        translate_widget_tree(obj)
                except Exception:
                    pass
            elif et == QEvent.Type.Paint:
                # Dynamic texts changed after the widget became visible (status
                # messages, tab titles, action text, etc.).
                try:
                    from PySide6.QtWidgets import QWidget
                    from PySide6.QtGui import QAction
                    if isinstance(obj, (QWidget, QAction)):
                        _translate_obj(obj)
                except Exception:
                    pass
        return False


def install(app) -> None:
    """Patch Qt text setters once and watch widget Show events."""
    global _PATCHED, _WATCHER
    if _PATCHED:
        return
    from PySide6.QtWidgets import (
        QAbstractButton, QComboBox, QGroupBox, QLabel,
        QLineEdit, QListWidgetItem, QMenu, QPushButton, QCheckBox, QRadioButton,
        QTableWidgetItem, QToolButton, QWidget,
    )
    from PySide6.QtGui import QAction as _QActionGui

    def _wrap_set(owner, name):
        orig = getattr(owner, name, None)
        if orig is None:
            return

        def patched(self, *args, **kwargs):
            if args and isinstance(args[0], str) and not _BUSY:
                try:
                    args = (tr(args[0]),) + args[1:]
                except Exception:
                    pass
            return orig(self, *args, **kwargs)

        try:
            setattr(owner, name, patched)
        except Exception:
            pass

    for cls in (QLabel,):
        _wrap_set(cls, "setText")
    for cls in (QAbstractButton, QPushButton, QCheckBox, QRadioButton, QToolButton):
        _wrap_set(cls, "setText")
    for cls in (_QActionGui,):
        _wrap_set(cls, "setText")
    for cls in (QGroupBox,):
        _wrap_set(cls, "setTitle")
    for cls in (QMenu,):
        _wrap_set(cls, "setTitle")
    for cls in (QWidget,):
        _wrap_set(cls, "setToolTip")
        _wrap_set(cls, "setWindowTitle")
        _wrap_set(cls, "setStatusTip")
    for cls in (QLineEdit,):
        _wrap_set(cls, "setPlaceholderText")
    for cls in (QListWidgetItem, QTableWidgetItem):
        _wrap_set(cls, "setText")

    orig_add = QComboBox.addItem

    def addItem(self, *args, **kwargs):
        if args and isinstance(args[0], str) and not _BUSY:
            args = (tr(args[0]),) + args[1:]
        return orig_add(self, *args, **kwargs)

    orig_insert = QComboBox.insertItem

    def insertItem(self, *args, **kwargs):
        if len(args) >= 2 and isinstance(args[1], str) and not _BUSY:
            args = (args[0], tr(args[1])) + args[2:]
        return orig_insert(self, *args, **kwargs)

    orig_add_items = QComboBox.addItems

    def addItems(self, items):
        return orig_add_items(self, [tr(x) if isinstance(x, str) else x for x in items])

    for fn, name in ((addItem, "addItem"), (insertItem, "insertItem"), (addItems, "addItems")):
        try:
            setattr(QComboBox, name, fn)
        except Exception:
            pass

    _WATCHER = I18nWatcher()
    app.installEventFilter(_WATCHER)
    _PATCHED = True


def retranslate_dialog(dialog) -> None:
    from PySide6.QtWidgets import QWidget
    if isinstance(dialog, QWidget):
        translate_widget_tree(dialog)
        dialog.update()