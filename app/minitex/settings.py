"""Portable JSON settings and recent-project history."""
from __future__ import annotations

import json
import time
import zipfile
from datetime import datetime
from pathlib import Path

from .paths import user_data_dir

DEFAULTS = {
    "language": "zh",
    "first_run_done": False,
    "adaptive_prompt_done": False,
    "adaptive_prefs": False,
    "auto_update_check": True,
    "auto_bug_capture": True,
    "theme": "crimson",
    "editor_font_size": 14,
    "editor_font_family": "Consolas",
    "editor_line_spacing": 1.55,
    "tab_width": 4,
    "show_line_numbers": True,
    "editor_wrap": True,
    "editor_wrap_v2_default": True,
    "show_whitespace": False,
    "highlight_current_line": True,
    "auto_pair": True,
    "auto_complete": True,
    "auto_compile": False,
    "restore_last_project": True,
    "restore_tabs": True,
    "preview_fit_mode": "width",
    "export_quality": "lossless",
    "recent": [],
    "open_tabs": [],
    "last_active_file": "",
    "last_project": "",
    "last_new_parent": "",
    "last_open_dir": "",
    "window_geometry": "",
    "sidebar_visible": True,
    "preview_visible": True,
    "log_visible": False,
    "splitter_sizes": [],
    "sidebar_outline_sizes": [],
    "recent_view": "grid",
    "log_panel_height": 300,
    "sidebar_width": 252,
    "welcome_dialog_widths": {},
}

THEME_KEYS = ("crimson", "midnight", "jade", "plum", "porcelain", "celadon")
FONT_FAMILIES = ("Consolas", "Cascadia Code", "JetBrains Mono", "Courier New")
FIT_MODES = ("width", "page")
QUALITY_KEYS = ("lossless", "print", "balanced", "compact")


class Settings:
    def __init__(self):
        self.path = user_data_dir() / "settings.json"
        self.data = dict(DEFAULTS)
        self.load()

    def load(self):
        try:
            if self.path.exists():
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    for k in DEFAULTS:
                        if k in raw:
                            self.data[k] = raw[k]
                    if not raw.get("editor_wrap_v2_default"):
                        self.data["editor_wrap"] = True
                        self.data["editor_wrap_v2_default"] = True
        except Exception:
            pass
        self._sanitize()

    def _sanitize(self):
        if self.data.get("language") not in ("zh", "en"):
            self.data["language"] = "zh"
        for key in ("first_run_done", "adaptive_prompt_done", "adaptive_prefs",
                    "auto_update_check", "auto_bug_capture"):
            self.data[key] = bool(self.data.get(key, DEFAULTS[key]))
        if self.data.get("theme") not in THEME_KEYS:
            self.data["theme"] = DEFAULTS["theme"]
        try:
            self.data["editor_font_size"] = max(11, min(28, int(self.data.get("editor_font_size", 14))))
        except Exception:
            self.data["editor_font_size"] = 14
        if self.data.get("editor_font_family") not in FONT_FAMILIES:
            self.data["editor_font_family"] = DEFAULTS["editor_font_family"]
        try:
            sp = float(self.data.get("editor_line_spacing", 1.55))
            self.data["editor_line_spacing"] = max(1.15, min(2.4, round(sp, 2)))
        except Exception:
            self.data["editor_line_spacing"] = 1.55
        try:
            self.data["tab_width"] = 4 if int(self.data.get("tab_width", 4)) not in (2, 4, 8) else int(self.data.get("tab_width", 4))
        except Exception:
            self.data["tab_width"] = 4
        for key in ("show_line_numbers", "editor_wrap", "show_whitespace", "highlight_current_line",
                    "auto_pair", "auto_complete", "auto_compile", "restore_last_project",
                    "restore_tabs", "sidebar_visible", "preview_visible", "log_visible"):
            self.data[key] = bool(self.data.get(key, DEFAULTS[key]))
        sizes = self.data.get("splitter_sizes", [])
        try:
            sizes = [int(s) for s in sizes if int(s) > 0][:3] if isinstance(sizes, list) else []
        except Exception:
            sizes = []
        self.data["splitter_sizes"] = sizes if len(sizes) == 3 else []
        outline_sizes = self.data.get("sidebar_outline_sizes", [])
        try:
            outline_sizes = [int(s) for s in outline_sizes if int(s) > 0][:2] if isinstance(outline_sizes, list) else []
        except Exception:
            outline_sizes = []
        self.data["sidebar_outline_sizes"] = outline_sizes if len(outline_sizes) == 2 else []
        if self.data.get("recent_view") not in ("grid", "list"):
            self.data["recent_view"] = "grid"
        try:
            self.data["log_panel_height"] = max(140, min(720, int(self.data.get("log_panel_height", 300))))
        except Exception:
            self.data["log_panel_height"] = 300
        try:
            self.data["sidebar_width"] = max(180, min(520, int(self.data.get("sidebar_width", 252))))
        except Exception:
            self.data["sidebar_width"] = 252
        if not isinstance(self.data.get("welcome_dialog_widths"), dict):
            self.data["welcome_dialog_widths"] = {}
        if self.data.get("preview_fit_mode") not in FIT_MODES:
            self.data["preview_fit_mode"] = "width"
        if self.data.get("export_quality") not in QUALITY_KEYS:
            self.data["export_quality"] = "lossless"
        rec = self.data.get("recent", [])
        self.data["recent"] = [r for r in rec if isinstance(r, dict) and r.get("path")][:10] if isinstance(rec, list) else []
        tabs = self.data.get("open_tabs", [])
        self.data["open_tabs"] = [str(t) for t in tabs if isinstance(t, str) and t][:24] if isinstance(tabs, list) else []
        for key in ("last_project", "last_active_file", "last_new_parent", "window_geometry", "last_open_dir"):
            if not isinstance(self.data.get(key), str):
                self.data[key] = ""

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass

    def reset_defaults(self):
        """Reset preference values while keeping history and window layout."""
        keep = {k: self.data.get(k) for k in ("recent", "last_project", "last_new_parent", "last_open_dir",
                                              "window_geometry", "open_tabs", "last_active_file", "splitter_sizes",
                                              "sidebar_outline_sizes",
                                              "language", "first_run_done", "adaptive_prompt_done", "adaptive_prefs",
                                              "recent_view", "log_panel_height", "sidebar_width", "welcome_dialog_widths")}
        self.data = dict(DEFAULTS)
        self.data.update({k: v for k, v in keep.items() if v is not None})

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value, save: bool = True):
        self.data[key] = value
        if save:
            self.save()

    def backup_preferences(self, dest: str | Path | None = None, tag: str = "manual") -> Path:
        """Save settings and the optional learned profile as a portable zip backup."""
        stamp = time.strftime("%Y%m%d-%H%M%S")
        if dest is None:
            target = user_data_dir() / "backups" / f"ChthollyTeX-preferences-{tag}-{stamp}.zip"
        else:
            target = Path(dest)
            if target.suffix.lower() != ".zip":
                target = target.with_suffix(".zip")
        target.parent.mkdir(parents=True, exist_ok=True)
        self.save()
        profile = user_data_dir() / "usage_profile.json"
        meta = {"app": "ChthollyTeX", "tag": tag, "created": stamp,
                "has_settings": self.path.exists(), "has_profile": profile.exists()}
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
            if self.path.exists():
                zf.write(self.path, "settings.json")
            if profile.exists():
                zf.write(profile, "usage_profile.json")
            zf.writestr("backup_meta.json", json.dumps(meta, ensure_ascii=False, indent=2))
        if dest is None:
            try:
                old = sorted(target.parent.glob("ChthollyTeX-preferences-*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
                for stale in old[8:]:
                    stale.unlink(missing_ok=True)
            except OSError:
                pass
        return target

    def restore_preferences(self, src: str | Path) -> bool:
        """Restore settings (and learned profile if present) from a backup zip."""
        src = Path(src)
        with zipfile.ZipFile(src, "r") as zf:
            names = set(zf.namelist())
            if "settings.json" not in names:
                raise ValueError("备份文件中缺少 settings.json")
            raw = json.loads(zf.read("settings.json").decode("utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("备份中的设置格式无效")
            use_data = {k: raw[k] for k in DEFAULTS if k in raw}
            pdata = None
            if "usage_profile.json" in names:
                parsed = json.loads(zf.read("usage_profile.json").decode("utf-8"))
                if isinstance(parsed, dict):
                    pdata = parsed
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".tmp")
        tmp.write_text(json.dumps(use_data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)
        profile = user_data_dir() / "usage_profile.json"
        try:
            if pdata is not None and bool(use_data.get("adaptive_prefs", self.data.get("adaptive_prefs", False))):
                profile.write_text(json.dumps(pdata, ensure_ascii=False, indent=2), encoding="utf-8")
            elif profile.exists():
                profile.unlink()
        except OSError:
            pass
        self.data = dict(DEFAULTS)
        self.load()
        if not bool(self.data.get("adaptive_prefs", False)) and profile.exists():
            try:
                profile.unlink()
            except OSError:
                pass
        return True

    def add_recent(self, path: str | Path, name: str | None = None):
        path_s = str(Path(path).resolve())
        entry = {"path": path_s, "name": name or Path(path_s).name, "time": time.time()}
        rec = [r for r in self.data.get("recent", []) if Path(r.get("path", "")) != Path(path_s)]
        rec.insert(0, entry)
        self.data["recent"] = rec[:8]
        self.data["last_project"] = path_s
        self.save()

    def remove_recent(self, path: str):
        self.data["recent"] = [r for r in self.data.get("recent", []) if Path(r.get("path", "")) != Path(path)]
        self.save()

    def reorder_recent(self, paths: list[str]):
        """Persist the user's drag-reordered recent-project sequence."""
        by_path = {str(Path(r.get("path", ""))): r for r in self.data.get("recent", []) if r.get("path")}
        ordered: list[dict] = []
        seen: set[str] = set()
        for raw in paths or []:
            key = str(Path(str(raw)))
            if key in seen:
                continue
            seen.add(key)
            if key in by_path:
                ordered.append(dict(by_path[key]))
        for key, r in by_path.items():
            if key not in seen:
                ordered.append(dict(r))
        self.data["recent"] = ordered[:8]
        self.save()

    def recent_display(self) -> list[dict]:
        out = []
        now = time.time()
        en = self.data.get("language") == "en"
        for r in self.data.get("recent", []):
            p = Path(r.get("path", ""))
            if not p.exists():
                continue
            ts = float(r.get("time", 0) or 0)
            age = max(0.0, now - ts)
            if age < 90:
                ago = "just now" if en else "刚刚"
            elif age < 3600:
                mins = int(age // 60)
                ago = f"{mins} min ago" if en else f"{mins} 分钟前"
            elif age < 86400:
                hrs = int(age // 3600)
                ago = f"{hrs} h ago" if en else f"{hrs} 小时前"
            elif age < 172800:
                ago = "yesterday" if en else "昨天"
            else:
                ago = datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
            parent = str(p.parent)
            out.append({"path": str(p), "name": r.get("name") or p.name, "meta": f"{parent}  ·  {ago}"})
        return out
