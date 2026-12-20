"""Report Chinese UI literals in Python sources that have no English translation.

Usage: python qa/check_i18n.py [module ...]
"""
import ast
import io
import re
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
sys.path.insert(0, str(APP))
sys.path.insert(0, str(ROOT / "pydeps"))

from minitex import i18n  # noqa: E402
from minitex.i18n_en import EN, PATTERNS  # noqa: E402

CJK = re.compile(r"[\u3400-\u9fff]")
DEFAULT_MODULES = [
    "minitex/preview.py", "minitex/window.py", "minitex/editor.py",
    "minitex/dialogs.py", "minitex/widgets.py", "minitex/sidebar.py",
    "minitex/feedback.py", "minitex/updater.py", "minitex/project.py",
    "minitex/template_pack_std.py", "minitex/template_pack_zh.py",
]
WS = re.compile(r"\s+")


def literals(path: Path):
    text = path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        print(f"SYNTAX ERROR {path}: {exc}")
        return
    seen = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            s = node.value
            if CJK.search(s) and s not in seen:
                seen.add(s)
                yield node.lineno, s


def main():
    mods = sys.argv[1:] or DEFAULT_MODULES
    i18n.set_language("en")
    total = 0
    for rel in mods:
        path = APP / rel
        if not path.exists():
            continue
        missing = []
        for line, s in literals(path):
            if s.strip() in EN:
                continue
            if i18n.tr(s) != s:
                continue
            missing.append((line, s))
        if missing:
            print(f"== {rel}: {len(missing)} untranslated literal(s)")
            for line, s in sorted(missing):
                one = WS.sub(" ", s.replace("\n", "\\n"))
                if len(one) > 140:
                    one = one[:137] + "..."
                print(f"  L{line}: {one}")
            total += len(missing)
    print(f"TOTAL_MISSING={total}")
    return 0 if total == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())