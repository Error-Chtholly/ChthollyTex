"""Path resolution for source runs and the frozen portable application."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from .branding import APP_NAME


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def exe_dir() -> Path:
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resource_dir() -> Path:
    base = Path(getattr(sys, "_MEIPASS", exe_dir()))
    return base


def resource_path(*parts: str) -> Path:
    return resource_dir().joinpath(*parts)


def assets_dir() -> Path:
    candidates = [resource_dir() / "assets", exe_dir() / "assets", Path(__file__).resolve().parent.parent / "assets"]
    for c in candidates:
        if c.exists():
            return c
    return candidates[0]


def find_tinytex() -> Path | None:
    env = os.environ.get("CHTHOLLY_TINYTEX")
    candidates: list[Path] = []
    if env:
        candidates.append(Path(env))
    if is_frozen():
        ed = exe_dir()
        candidates += [
            ed / "TinyTeX",
            ed / "runtime" / "TinyTeX",
            ed / "_internal" / "runtime" / "TinyTeX",
            ed.parent / "TinyTeX",
        ]
    else:
        candidates += [
            Path(__file__).resolve().parent.parent / "runtime" / "TinyTeX",
            exe_dir() / "runtime" / "TinyTeX",
        ]
    for c in candidates:
        if (c / "bin" / "windows" / "latexmk.exe").exists():
            return c
    return None


def user_data_dir() -> Path:
    """Portable settings first, falling back to a per-user directory."""
    env = os.environ.get("CHTHOLLY_USER_DATA")
    if env:
        p = Path(env)
        p.mkdir(parents=True, exist_ok=True)
        return p
    if is_frozen():
        preferred = exe_dir() / "userdata"
        try:
            preferred.mkdir(exist_ok=True)
            probe = preferred / ".write_probe"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
            return preferred
        except OSError:
            pass
    fallback = Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / APP_NAME
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback