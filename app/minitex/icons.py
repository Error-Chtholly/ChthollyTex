"""Original line icon set, rendered as vectors through Qt SVG for crisp HiDPI output."""
from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

# Each icon is an original 24x24 line drawing.
_PATHS: dict[str, str] = {
    "menu": '<path d="M4 7h16M4 12h16M4 17h10"/>',
    "folder": '<path d="M3.5 7.2A2.2 2.2 0 0 1 5.7 5h3.6l2 2.2h7A2.2 2.2 0 0 1 20.5 9.4v7.4a2.2 2.2 0 0 1-2.2 2.2H5.7a2.2 2.2 0 0 1-2.2-2.2V7.2Z"/>',
    "folder-open": '<path d="M3.5 8V6.7A2.2 2.2 0 0 1 5.7 4.5h3.4l2 2.1h6.6a2 2 0 0 1 2 2V10"/><path d="M4.2 10h16.2a1 1 0 0 1 .96 1.28l-2 6.4A2 2 0 0 1 17.27 19H5.3a2 2 0 0 1-2-2v-7Z"/>',
    "folder-plus": '<path d="M3.5 7.2A2.2 2.2 0 0 1 5.7 5h3.6l2 2.2h7A2.2 2.2 0 0 1 20.5 9.4v7.4a2.2 2.2 0 0 1-2.2 2.2H5.7a2.2 2.2 0 0 1-2.2-2.2V7.2Z"/><path d="M12 11v5M9.5 13.5h5"/>',
    "file": '<path d="M6 3.5h7l5 5v12H6z"/><path d="M13 3.5v5h5"/>',
    "file-text": '<path d="M6 3.5h7l5 5v12H6z"/><path d="M13 3.5v5h5M9 12h6M9 15.2h6M9 18h3.6"/>',
    "file-tex": '<path d="M6 3.5h7l5 5v12H6z"/><path d="M13 3.5v5h5"/><path d="M9 12.2c1.6-.7 3.2-.2 3.8.8.5.9-.2 1.7-1.1 1.5-1-.2-1.5-1.3-1.2-2.6.2-.8.8-1.4 1.5-1.4M13.5 12.4l2.5 4.4M16 12.4l-2.5 4.4"/>',
    "file-plus": '<path d="M6 3.5h7l5 5v12H6z"/><path d="M13 3.5v5h5M12 11.5v5M9.5 14h5"/>',
    "image": '<rect x="3.5" y="4.5" width="17" height="15" rx="2.2"/><circle cx="8.5" cy="9.4" r="1.6"/><path d="m4.5 17 4.7-4.5 3.3 3 2.5-2.2 4.5 4"/>',
    "bib": '<path d="M5 5.2c2.4-1.2 4.8-1.1 7 .2 2.2-1.3 4.6-1.4 7-.2v13c-2.4-1.2-4.8-1.1-7 .2-2.2-1.3-4.6-1.4-7-.2v-13Z"/><path d="M12 5.4v13M8 9h1.8M14.2 9H16M8 12h1.8M14.2 12H16"/>',
    "save": '<path d="M5 4.5h11.5l2.5 2.5v12.5H5z"/><path d="M8 4.5v5h7v-5M8 19.5V14h8v5.5"/>',
    "search": '<circle cx="10.8" cy="10.8" r="6.3"/><path d="m15.6 15.6 4.4 4.4"/>',
    "cursor": '<path d="M5.5 3.8 18.6 11l-5.6 1.6-2.6 5.7z"/><path d="m12.8 13.4 4.8 5.2"/>',
    "highlight": '<path d="m8.6 14.6-3.2 3.2a1.7 1.7 0 0 0 2.4 2.4l3.2-3.2"/><path d="m8.4 13.4 7-7.9a1.7 1.7 0 0 1 2.4-.1l1.4 1.3a1.7 1.7 0 0 1 .1 2.4l-6.9 7.2z"/><path d="M4 21.2h16"/>',
    "strike": '<path d="M5 12h14"/><path d="M7.6 8.3c.4-2 2.2-3.3 4.7-3.3 2.2 0 3.8 1 4.5 2.5M16.4 15.7c-.5 2-2.3 3.3-4.9 3.3-2.4 0-4.1-1.1-4.7-2.9"/>',
    "squiggle": '<path d="M4 8.4c1.4-2.2 2.8-2.2 4.2 0s2.8 2.2 4.2 0 2.8-2.2 4.2 0 2.8 2.2 4.2 0M4 15.6c1.4-2.2 2.8-2.2 4.2 0s2.8 2.2 4.2 0 2.8-2.2 4.2 0 2.8 2.2 4.2 0"/>',
    "square": '<rect x="4.5" y="5.5" width="15" height="13" rx="1.6"/>',
    "line": '<path d="M5 18.5 19 5.5"/><circle cx="5" cy="18.5" r="1.4"/><circle cx="19" cy="5.5" r="1.4"/>',
    "pen": '<path d="m4.5 19.5 1-4.4L16.2 4.4a1.8 1.8 0 0 1 2.5 0l.9.9a1.8 1.8 0 0 1 0 2.5L8.9 18.5z"/><path d="m14.8 5.8 3.4 3.4M5.6 15.1l3.3 3.3"/>',
    "note": '<path d="M5 4.5h14v11.2l-3.3 3.8H5z"/><path d="M15.7 19.5v-3.8H19M8.5 9h7M8.5 12.2h4.8"/>',
    "replace": '<path d="M5 8.5a7.2 7.2 0 0 1 12.5-3L19 7M19 3.8V7h-3.2M19 15.5a7.2 7.2 0 0 1-12.5 3L5 17M5 20.2V17h3.2"/>',
    "play": '<path d="M8 5.4v13.2a.8.8 0 0 0 1.2.7l10.2-6.6a.8.8 0 0 0 0-1.4L9.2 4.7A.8.8 0 0 0 8 5.4Z" fill="{color}" stroke="none"/>',
    "stop": '<rect x="6.3" y="6.3" width="11.4" height="11.4" rx="2" fill="{color}" stroke="none"/>',
    "download": '<path d="M12 4v11M7.8 11.2 12 15.4l4.2-4.2M5 19.5h14"/>',
    "export": '<path d="M12 15V4M8 7.8 12 3.8l4 4"/><path d="M5 13v5.5a1.5 1.5 0 0 0 1.5 1.5h11a1.5 1.5 0 0 0 1.5-1.5V13"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M19.2 13.6a1.7 1.7 0 0 0 .34 1.87l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.7 1.7 0 0 0-1.87-.34 1.7 1.7 0 0 0-1.03 1.56V20a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.56 1.7 1.7 0 0 0-1.87.34l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.7 1.7 0 0 0 .34-1.87 1.7 1.7 0 0 0-1.56-1.03H4a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.56-1.1 1.7 1.7 0 0 0-.34-1.87l-.06-.06A2 2 0 1 1 8.09 3.9l.06.06a1.7 1.7 0 0 0 1.87.34h.08A1.7 1.7 0 0 0 11.13 2.8V2.7a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1.03 1.56 1.7 1.7 0 0 0 1.87-.34l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.7 1.7 0 0 0-.34 1.87v.08a1.7 1.7 0 0 0 1.56 1.03h.12a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.56 1.03Z"/>',
    "chevron-down": '<path d="m6.5 9.2 5.5 5.5 5.5-5.5"/>',
    "chevron-right": '<path d="m9.2 6.5 5.5 5.5-5.5 5.5"/>',
    "chevron-left": '<path d="m14.8 6.5-5.5 5.5 5.5 5.5"/>',
    "chevron-up": '<path d="m6.5 14.8 5.5-5.5 5.5 5.5"/>',
    "close": '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
    "minimize": '<path d="M6 12h12"/>',
    "maximize": '<rect x="5.5" y="5.5" width="13" height="13" rx="1.4"/>',
    "restore": '<rect x="7.5" y="7.5" width="11" height="11" rx="1.3"/><path d="M5.5 15.5V6.8A1.3 1.3 0 0 1 6.8 5.5h8.7"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "minus": '<path d="M5 12h14"/>',
    "refresh": '<path d="M20 7v5h-5M4 17v-5h5"/><path d="M6.2 8.2A7 7 0 0 1 18.8 10L20 12M4 12l1.2 2A7 7 0 0 0 17.8 15.8"/>',
    "trash": '<path d="M4.5 7h15M9 7V4.8h6V7M7 7l.8 12h8.4L17 7M10 10.5v5M14 10.5v5"/>',
    "edit": '<path d="M4.5 19.5 5.2 15 16 4.2a1.6 1.6 0 0 1 2.3 0l1.5 1.5a1.6 1.6 0 0 1 0 2.3L9 18.8l-4.5.7Z"/><path d="m14.4 5.8 3.8 3.8"/>',
    "terminal": '<rect x="3.5" y="4.5" width="17" height="15" rx="2.2"/><path d="m7.2 9 3 3-3 3M12.7 15h4"/>',
    "alert": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.6v5.3M12 16.2h.01"/>',
    "alert-triangle": '<path d="M10.3 4.7 2.9 17.2a1.9 1.9 0 0 0 1.65 2.8h14.9a1.9 1.9 0 0 0 1.65-2.8L13.7 4.7a1.95 1.95 0 0 0-3.4 0Z"/><path d="M12 9v4.2M12 16.5h.01"/>',
    "check": '<path d="m5 12.5 4.3 4.3L19 7.2"/>',
    "check-circle": '<circle cx="12" cy="12" r="8.5"/><path d="m8.2 12.2 2.6 2.6 5-5.3"/>',
    "info": '<circle cx="12" cy="12" r="8.5"/><path d="M12 10.7v5.4M12 7.8h.01"/>',
    "x-circle": '<circle cx="12" cy="12" r="8.5"/><path d="m9 9 6 6M15 9l-6 6"/>',
    "panel-left": '<rect x="3.5" y="4.5" width="17" height="15" rx="2.2"/><path d="M9 4.8v14.4"/>',
    "eye": '<path d="M2.8 12S6.1 5.8 12 5.8 21.2 12 21.2 12 17.9 18.2 12 18.2 2.8 12 2.8 12Z"/><circle cx="12" cy="12" r="2.7"/>',
    "book": '<path d="M4 5.5c2.6-1.2 5.3-1.1 8 .4 2.7-1.5 5.4-1.6 8-.4v12.8c-2.6-1.2-5.3-1.1-8 .4-2.7-1.5-5.4-1.6-8-.4V5.5Z"/><path d="M12 5.9v12.8"/>',
    "zap": '<path d="M13.2 2.8 4.5 13.4h6l-.7 7.8 8.7-10.6h-6l.7-7.8Z"/>',
    "fit-width": '<path d="M4 6v12M20 6v12M7.5 12h9M9.5 9.5 7 12l2.5 2.5M14.5 9.5 17 12l-2.5 2.5"/>',
    "fit-page": '<path d="M8 3.8H5.8A2 2 0 0 0 3.8 5.8V8M16 3.8h2.2a2 2 0 0 1 2 2V8M8 20.2H5.8a2 2 0 0 1-2-2V16M16 20.2h2.2a2 2 0 0 0 2-2V16"/><rect x="8.3" y="7.8" width="7.4" height="8.4" rx="1"/>',
    "zoom-in": '<circle cx="10.8" cy="10.8" r="6.3"/><path d="m15.6 15.6 4.4 4.4M10.8 8.2v5.2M8.2 10.8h5.2"/>',
    "zoom-out": '<circle cx="10.8" cy="10.8" r="6.3"/><path d="m15.6 15.6 4.4 4.4M8.2 10.8h5.2"/>',
    "external": '<path d="M13 4.5h6.5V11M19.5 4.5l-9 9"/><path d="M18 14v4.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 18.5v-11A1.5 1.5 0 0 1 5.5 6H10"/>',
    "wrap": '<path d="M4 6.5h16M4 11.5h13a3.2 3.2 0 0 1 0 6.4h-4M4 17.9h4M14.5 15.8l-2.3 2.1 2.3 2.1"/>',
    "command": '<path d="M9 6.5V17.5M15 6.5V17.5M6.5 9H17.5M6.5 15H17.5"/><path d="M9 17.5A2.5 2.5 0 1 1 6.5 15M9 6.5A2.5 2.5 0 1 0 6.5 9M15 17.5A2.5 2.5 0 1 0 17.5 15M15 6.5A2.5 2.5 0 1 1 17.5 9"/>',
    "sparkles": '<path d="M12 3.5c.6 3.6 2.1 5.1 5.7 5.7-3.6.6-5.1 2.1-5.7 5.7-.6-3.6-2.1-5.1-5.7-5.7 3.6-.6 5.1-2.1 5.7-5.7ZM18.3 14.2c.3 1.9 1.1 2.7 3 3-1.9.3-2.7 1.1-3 3-.3-1.9-1.1-2.7-3-3 1.9-.3 2.7-1.1 3-3ZM5 14.5c.2 1.5.8 2.1 2.3 2.3-1.5.2-2.1.8-2.3 2.3-.2-1.5-.8-2.1-2.3-2.3 1.5-.2 2.1-.8 2.3-2.3Z"/>',
    "braces": '<path d="M8.5 4.5C6.8 4.5 6 5.4 6 7v3.1c0 1.1-.5 1.8-1.6 1.9 1.1.1 1.6.8 1.6 1.9V17c0 1.6.8 2.5 2.5 2.5M15.5 4.5c1.7 0 2.5.9 2.5 2.5v3.1c0 1.1.5 1.8 1.6 1.9-1.1.1-1.6.8-1.6 1.9V17c0 1.6-.8 2.5-2.5 2.5"/>',
    "bold": '<path d="M7.5 4.8h5.2a3.5 3.5 0 0 1 0 7H7.5zM7.5 11.8h6a3.7 3.7 0 0 1 0 7.4h-6z"/>',
    "italic": '<path d="M10 4.8h7M7 19.2h7M14.2 4.8 9.8 19.2"/>',
    "underline": '<path d="M7 4.5v6.8a5 5 0 0 0 10 0V4.5M5.5 20h13"/>',
    "list": '<path d="M8.5 6.5h11M8.5 12h11M8.5 17.5h11"/><circle cx="4.5" cy="6.5" r="1" fill="{color}"/><circle cx="4.5" cy="12" r="1" fill="{color}"/><circle cx="4.5" cy="17.5" r="1" fill="{color}"/>',
    "undo": '<path d="M8.5 6 4.5 10l4 4"/><path d="M5 10h9a5 5 0 0 1 0 10h-2"/>',
    "redo": '<path d="m15.5 6 4 4-4 4"/><path d="M19 10h-9a5 5 0 0 0 0 10h2"/>',
    "palette": '<path d="M12 3.6a8.4 8.4 0 0 0 0 16.8c1.4 0 2.2-.8 2.2-1.9 0-1.5-1.1-1.7-1.1-2.9 0-.9.8-1.6 1.8-1.6h2.1a3.5 3.5 0 0 0 3.4-3.6c0-3.9-3.7-6.8-8.4-6.8Z"/><circle cx="7.8" cy="10" r="1" fill="{color}"/><circle cx="10.7" cy="7.3" r="1" fill="{color}"/><circle cx="14.5" cy="7.8" r="1" fill="{color}"/><circle cx="7.9" cy="14" r="1" fill="{color}"/>',
    "globe": '<circle cx="12" cy="12" r="8.5"/><path d="M3.7 12h16.6M12 3.5c2.3 2.4 3.4 5.2 3.4 8.5s-1.1 6.1-3.4 8.5c-2.3-2.4-3.4-5.2-3.4-8.5S9.7 5.9 12 3.5Z"/>',
    "more": '<circle cx="5" cy="12" r="1.4" fill="{color}" stroke="none"/><circle cx="12" cy="12" r="1.4" fill="{color}" stroke="none"/><circle cx="19" cy="12" r="1.4" fill="{color}" stroke="none"/>',
    "arrow-right": '<path d="M4.5 12h15M13.5 6l6 6-6 6"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3.2 2"/>',
    "layers": '<path d="m12 3.8 8.6 4.6L12 13 3.4 8.4 12 3.8Z"/><path d="m3.8 12.2 8.2 4.4 8.2-4.4M3.8 16l8.2 4.4 8.2-4.4"/>',
    "type": '<path d="M5 6.5V4.8h14v1.7M12 4.8v14.4M8.8 19.2h6.4"/>',
    "lock": '<rect x="5" y="10" width="14" height="10.5" rx="2.2"/><path d="M8.2 10V7.4a3.8 3.8 0 0 1 7.6 0V10"/>',
    "circle": '<circle cx="12" cy="12" r="8.5"/>',
    "dot": '<circle cx="12" cy="12" r="4.5" fill="{color}" stroke="none"/>',
    "cpu": '<rect x="6.5" y="6.5" width="11" height="11" rx="2"/><path d="M9.5 3.5v3M14.5 3.5v3M9.5 17.5v3M14.5 17.5v3M3.5 9.5h3M3.5 14.5h3M17.5 9.5h3M17.5 14.5h3"/><rect x="9.5" y="9.5" width="5" height="5" rx=".6"/>',
    "rocket": '<path d="M13 4.2c2.8-.8 5.5-.4 6.8.9 1.3 1.3 1.7 4 .9 6.8l-5.6 5.6-1.4-1.4-4.9-4.9-1.4-1.4L13 4.2Z"/><circle cx="15.2" cy="8.8" r="1.8"/><path d="m8.8 8.8-3.5 1.2-1.2 3.5 4.2-.7M15.2 15.2l-1.2 3.5-3.5 1.2.7-4.2M7.8 16.2c-1.7.5-2.5 1.6-2.8 3.3 1.7-.3 2.8-1.1 3.3-2.8"/>',
    "layout": '<rect x="3.5" y="4.5" width="17" height="15" rx="2.2"/><path d="M3.8 9.5h16.4M10 9.8v9.4"/>',
    "link": '<path d="M10.2 13.8a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1.4 1.4"/><path d="M13.8 10.2a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1.4-1.4"/>',
    "quote": '<path d="M9.2 6.5H4.8v5.2h4.4v1.7c0 1.6-.8 2.6-2.4 3.1M19.2 6.5h-4.4v5.2h4.4v1.7c0 1.6-.8 2.6-2.4 3.1"/>',
    "sigma": '<path d="M18 5H6l5.5 7L6 19h12"/>',
}

_TEMPLATE = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
    'fill="none" stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" '
    'stroke-linejoin="round">{body}</svg>'
)


def svg_bytes(name: str, color: str = "#DCE5F7", stroke: float = 1.75) -> bytes:
    body = _PATHS.get(name, _PATHS["file"])
    body = body.replace("{color}", color)
    return _TEMPLATE.format(color=color, stroke=stroke, body=body).encode("utf-8")


@lru_cache(maxsize=512)
def pixmap(name: str, color: str = "#DCE5F7", size: int = 20, dpr: float = 1.0, stroke: float = 1.75) -> QPixmap:
    px = max(1, int(round(size * dpr)))
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)
    renderer = QSvgRenderer(QByteArray(svg_bytes(name, color, stroke)))
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    renderer.render(painter, QRectF(0, 0, px, px))
    painter.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def icon(name: str, color: str = "#DCE5F7", size: int = 20, stroke: float = 1.75, active: str | None = None) -> QIcon:
    ic = QIcon()
    for s in (size,):
        for dpr in (1.0, 1.5, 2.0, 3.0):
            ic.addPixmap(pixmap(name, color, s, dpr, stroke))
    if active:
        ic.addPixmap(pixmap(name, active, size, 2.0, stroke), QIcon.Mode.Active)
        ic.addPixmap(pixmap(name, active, size, 2.0, stroke), QIcon.Mode.Selected)
    return ic


def icon_names() -> list[str]:
    return sorted(_PATHS)