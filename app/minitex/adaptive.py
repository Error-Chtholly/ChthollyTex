"""Opt-in, on-device adaptive preference profile.

Nothing is recorded unless the user explicitly enables ``adaptive_prefs`` in
Settings (off by default).  The profile lives beside settings.json in the
portable userdata folder and never stores document text or leaves the machine.

Besides settings signals, the profile learns frequently used LaTeX commands /
environments (so completion can surface them first) and frequently used menu
actions.  Turning learning off or pressing Clear removes these records too.
"""
from __future__ import annotations

import json
import re
import time
from typing import Any

from .paths import user_data_dir
from . import i18n

SUGGESTABLE = ("theme", "editor_font_size", "editor_line_spacing", "tab_width",
               "export_quality", "preview_fit_mode", "auto_compile")
TYPE_OF = {
    "editor_font_size": int, "editor_line_spacing": float, "tab_width": int, "auto_compile": bool,
}


def _clean_counter(raw: Any, limit: int = 400) -> dict[str, int]:
    out: dict[str, int] = {}
    if not isinstance(raw, dict):
        return out
    for k, v in raw.items():
        try:
            key = str(k).strip()
            n = int(v)
        except (TypeError, ValueError):
            continue
        if key and n > 0:
            out[key] = min(n, 1000000)
    if len(out) > limit:
        out = dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0]))[:limit])
    return out


class AdaptiveProfile:
    def __init__(self, settings):
        self.settings = settings
        self.path = user_data_dir() / "usage_profile.json"
        self.data: dict[str, Any] = {
            "stats": {}, "last": {}, "tokens": {}, "actions": {},
            "updated": 0.0, "created": time.time(),
        }
        self.load()

    # ---- persistence ----------------------------------------------------
    def load(self):
        try:
            if self.path.exists():
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    stats = raw.get("stats", {})
                    self.data["stats"] = {str(k): {str(vk): int(vv) for vk, vv in v.items() if int(vv) > 0}
                                          for k, v in stats.items() if isinstance(v, dict)} if isinstance(stats, dict) else {}
                    last = raw.get("last", {})
                    self.data["last"] = dict(last) if isinstance(last, dict) else {}
                    self.data["tokens"] = _clean_counter(raw.get("tokens", {}))
                    self.data["actions"] = _clean_counter(raw.get("actions", {}))
                    self.data["updated"] = float(raw.get("updated", 0) or 0)
                    self.data["created"] = float(raw.get("created", time.time()) or time.time())
        except Exception:
            pass

    def save(self):
        if not self.settings.get("adaptive_prefs", False):
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.data["updated"] = time.time()
            self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass

    # ---- recording ------------------------------------------------------
    def record(self, kind: str, value: Any) -> None:
        if not self.settings.get("adaptive_prefs", False) or value is None:
            return
        try:
            key = str(value)
            bucket = self.data.setdefault("stats", {}).setdefault(str(kind), {})
            bucket[key] = int(bucket.get(key, 0)) + 1
            self.data.setdefault("last", {})[str(kind)] = key
            self.save()
        except Exception:
            pass

    def record_setting_change(self, key: str, old: Any, new: Any) -> None:
        if not self.settings.get("adaptive_prefs", False):
            return
        if old != new:
            self.record(key, new)

    def record_compile(self, engine: str = "") -> None:
        self.record("compile", "count")
        if engine:
            self.record("engine", engine)

    def record_token(self, token: str, count: int = 1) -> None:
        """Learn a LaTeX command (``\\section``) or environment (``figure``)."""
        if not self.settings.get("adaptive_prefs", False):
            return
        try:
            key = str(token or "").strip()
            if not key or len(key) > 80 or not re_valid_token(key):
                return
            bucket = self.data.setdefault("tokens", {})
            bucket[key] = min(1000000, int(bucket.get(key, 0)) + max(1, int(count)))
            self.save()
        except Exception:
            pass

    def record_tokens(self, tokens: list[str] | set[str]) -> None:
        if not self.settings.get("adaptive_prefs", False):
            return
        changed = False
        try:
            bucket = self.data.setdefault("tokens", {})
            for token in set(str(t or "").strip() for t in tokens if str(t or "").strip()):
                if len(token) <= 80 and re_valid_token(token):
                    bucket[token] = min(1000000, int(bucket.get(token, 0)) + 1)
                    changed = True
            if changed:
                self.save()
        except Exception:
            pass

    def record_action(self, action: str) -> None:
        """Learn a menu / toolbar / palette action identified by a stable key."""
        if not self.settings.get("adaptive_prefs", False):
            return
        try:
            key = str(action or "").strip()
            if not key or len(key) > 120:
                return
            bucket = self.data.setdefault("actions", {})
            bucket[key] = min(1000000, int(bucket.get(key, 0)) + 1)
            self.save()
        except Exception:
            pass

    def is_enabled(self) -> bool:
        return bool(self.settings.get("adaptive_prefs", False))

    def total_signals(self) -> int:
        stats = sum(sum(v.values()) for v in self.data.get("stats", {}).values() if isinstance(v, dict))
        return stats + sum(int(v) for v in self.data.get("tokens", {}).values()) + sum(int(v) for v in self.data.get("actions", {}).values())

    def token_counts(self) -> dict[str, int]:
        if not self.is_enabled():
            return {}
        return dict(self.data.get("tokens", {}) or {})

    def action_counts(self) -> dict[str, int]:
        if not self.is_enabled():
            return {}
        return dict(self.data.get("actions", {}) or {})

    # ---- backup / restore ------------------------------------------------
    def snapshot(self) -> dict[str, Any]:
        if not self.is_enabled():
            return {}
        return {
            "stats": self.data.get("stats", {}),
            "last": self.data.get("last", {}),
            "tokens": self.data.get("tokens", {}),
            "actions": self.data.get("actions", {}),
            "updated": self.data.get("updated", 0.0),
            "created": self.data.get("created", time.time()),
        }

    def restore_snapshot(self, payload: Any) -> bool:
        if not isinstance(payload, dict):
            return False
        try:
            stats = payload.get("stats", {})
            last = payload.get("last", {})
            self.data["stats"] = {str(k): {str(vk): int(vv) for vk, vv in v.items() if int(vv) > 0}
                                  for k, v in stats.items() if isinstance(v, dict)} if isinstance(stats, dict) else {}
            self.data["last"] = dict(last) if isinstance(last, dict) else {}
            self.data["tokens"] = _clean_counter(payload.get("tokens", {}))
            self.data["actions"] = _clean_counter(payload.get("actions", {}))
            self.data["updated"] = float(payload.get("updated", time.time()) or time.time())
            self.data["created"] = float(payload.get("created", time.time()) or time.time())
            if self.is_enabled():
                self.save()
            else:
                self.clear()
            return True
        except Exception:
            return False

    # ---- inference ------------------------------------------------------
    @staticmethod
    def _coerce(kind: str, raw: str) -> Any:
        typ = TYPE_OF.get(kind)
        try:
            if typ is bool:
                return str(raw).lower() in ("1", "true", "yes", "on")
            if typ is not None:
                return typ(float(raw)) if typ is int else typ(raw)
        except Exception:
            return raw
        return raw

    def top(self, kind: str) -> tuple[Any, int] | tuple[None, int]:
        bucket = self.data.get("stats", {}).get(kind, {})
        if not isinstance(bucket, dict) or not bucket:
            return None, 0
        key, count = max(bucket.items(), key=lambda kv: (int(kv[1]), kv[0] == str(self.data.get("last", {}).get(kind, ""))))
        return self._coerce(kind, key), int(count)

    def preferred(self, kind: str, default: Any = None, min_count: int = 2) -> Any:
        if not self.is_enabled():
            return default
        val, count = self.top(kind)
        if val is None or count < min_count:
            return default
        return val

    @staticmethod
    def display_value(kind: str, value: Any) -> str:
        if kind == "theme":
            from . import theme
            meta = theme.theme_meta(str(value))
            return str(meta.get("en", value)) if i18n.is_en() else str(meta.get("name", value))
        if kind == "export_quality":
            labels = {"lossless": "无损原稿", "print": "高清印刷", "balanced": "均衡分享", "compact": "轻巧归档"}
            lab = labels.get(str(value), str(value))
            return i18n.tr(lab)
        if kind == "preview_fit_mode":
            return i18n.tr("适合宽度（连续滚动）" if value == "width" else "适合整页")
        if kind == "auto_compile":
            if i18n.is_en():
                return "On" if bool(value) else "Off"
            return "开启" if bool(value) else "关闭"
        if kind == "editor_line_spacing":
            return f"{float(value):g}×"
        if kind == "editor_font_size":
            return f"{value} px"
        if kind == "tab_width":
            return i18n.tr(f"{value} 个空格")
        return str(value)

    def suggestions(self, settings, enabled: bool | None = None) -> list[dict]:
        if not (self.is_enabled() if enabled is None else enabled):
            return []
        out: list[dict] = []
        for kind in SUGGESTABLE:
            val, count = self.top(kind)
            if val is None or count < 2:
                continue
            cur = settings.get(kind, None)
            if str(cur) == str(val) or (TYPE_OF.get(kind) is not None and cur == val):
                continue
            out.append({"kind": kind, "value": val, "count": count,
                        "display": self.display_value(kind, val), "current": cur})
        out.sort(key=lambda d: -d["count"])
        return out[:4]

    def summary(self, settings, enabled: bool | None = None) -> str:
        if not (self.is_enabled() if enabled is None else enabled):
            return i18n.tr("开启偏好学习后，这里会根据您的使用习惯显示可一键采纳的建议。记录仅保存在本机，不会上传。")
        total = self.total_signals()
        if total == 0:
            return i18n.tr("尚无可用的偏好建议，继续使用后会自动整理。")
        en = i18n.is_en()
        parts = []
        val, cnt = self.top("theme")
        if val:
            parts.append(f"{'Most-used theme' if en else '常用主题'}: {self.display_value('theme', val)} ×{cnt}")
        val, cnt = self.top("export_quality")
        if val:
            parts.append(f"{'Preferred export quality' if en else '常用导出质量'}: {self.display_value('export_quality', val)} ×{cnt}")
        val, cnt = self.top("compile")
        if val:
            parts.append(f"{'Compile count' if en else '编译次数'}: {cnt}")
        token_total = sum(int(v) for v in self.data.get("tokens", {}).values())
        if token_total:
            if en:
                parts.append(f"Favourite LaTeX tokens: {len(self.data.get('tokens', {}))} kinds ({token_total} uses)")
            else:
                parts.append(f"常用标识语: {len(self.data.get('tokens', {}))} 种（{token_total} 次）")
        action_total = sum(int(v) for v in self.data.get("actions", {}).values())
        if action_total:
            if en:
                parts.append(f"Menu & toolbar actions: {action_total} uses")
            else:
                parts.append(f"常用菜单工具: {action_total} 次")
        head = f"Recorded {total} preference signals" if en else f"已记录 {total} 次偏好信号"
        return head + ("\n" + "  ·  ".join(parts) if parts else "")

    def clear(self) -> None:
        self.data = {"stats": {}, "last": {}, "tokens": {}, "actions": {},
                     "updated": time.time(), "created": time.time()}
        try:
            if self.path.exists():
                self.path.unlink()
        except OSError:
            pass


_TOKEN_RE = re.compile(r"^(?:\\[A-Za-z@]+\*?|[A-Za-z][A-Za-z0-9*_-]{0,40})$")


def re_valid_token(token: str) -> bool:
    """Accept command tokens such as ``\\section`` and environment names."""
    return bool(_TOKEN_RE.match(token or ""))