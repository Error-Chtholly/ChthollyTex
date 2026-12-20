"""Visual language and runtime theme engine for ChthollyTeX.

Six curated scholarly palettes are available (four dark, two light).
``apply_theme`` swaps every
module-level palette colour in place so the whole application (QSS, syntax
highlighter, preview chrome, welcome illustration and dialogs) can be rebuilt
in a new theme without restarting the process.
"""
from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtGui import QColor, QFont, QFontDatabase

from .paths import assets_dir

_FONTS_REGISTERED = False


def register_fonts():
    """Register bundled open fonts and, on Windows, the installed UI families."""
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return
    _FONTS_REGISTERED = True
    font_dir = assets_dir() / "fonts"
    if font_dir.exists():
        for p in sorted(font_dir.glob("*")):
            if p.suffix.lower() in (".ttf", ".otf", ".ttc"):
                try:
                    QFontDatabase.addApplicationFont(str(p))
                except Exception:
                    pass
    win_fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    for name in ("msyh.ttc", "msyhbd.ttc", "msyhl.ttc", "bahnschrift.ttf", "consola.ttf", "consolab.ttf", "segoeui.ttf", "segoeuib.ttf"):
        p = win_fonts / name
        if p.exists():
            try:
                QFontDatabase.addApplicationFont(str(p))
            except Exception:
                pass


# ---------------------------------------------------------------------------
# Theme palettes
# ---------------------------------------------------------------------------
def _palette(**kw) -> dict[str, str]:
    return kw


PALETTES: dict[str, dict[str, str]] = {
    # Default — muted oxblood / dusk rose melting into midnight indigo.
    "crimson": _palette(
        name="绯蓝夜幕", en="Crimson Nocturne", desc="淡暗酒红 × 午夜靛蓝",
        tag="DEFAULT",
        BG0="#0B0915", BG1="#12101F", BG2="#1A152B", BG3="#241C38", BG4="#30254A",
        PANEL="#100D1D", EDITOR_BG="#0D0B18", EDITOR_GUTTER="#0B0915", PREVIEW_BG="#171223",
        BORDER="#2A203F", BORDER_SOFT="#1F1831", BORDER_STRONG="#4A3866",
        TEXT="#F5EEF8", TEXT2="#C1B3D1", MUTED="#8C7EA1", FAINT="#625578", INK="#0B0915",
        ACCENT="#E56B84", ACCENT_HOVER="#F4869B", ACCENT_PRESS="#CC566F",
        VIOLET="#8F86FF", GOLD="#E8C28A", GOLD_SOFT="#F2D6AA",
        GREEN="#6FD3B0", RED="#FF7C93", AMBER="#F1B36B", CYAN="#70C9D8", PINK="#F0A3BD",
        OVERLAY="255, 255, 255",
        SELECT_BG="#4B2E52", SELECT_TEXT="#FFFFFF",
        PRIMARY_GRAD_1="#E56B84", PRIMARY_GRAD_2="#8784FF",
        PRIMARY_GRAD_HOVER_1="#F4869B", PRIMARY_GRAD_HOVER_2="#9C98FF",
        PRIMARY_GRAD_PRESS_1="#CB566F", PRIMARY_GRAD_PRESS_2="#716FE8",
        PRIMARY_TEXT="#170C17", PRIMARY_DISABLED_BG="#33273F", PRIMARY_DISABLED_TEXT="#877A98",
        ACCENT_GRAD_1="#E56B84", ACCENT_GRAD_2="#B78BE0", ACCENT_GRAD_3="#7E8EFF",
        PROGRESS_GRAD_1="#E56B84", PROGRESS_GRAD_2="#B78BE0", PROGRESS_GRAD_3="#7E8EFF",
        HERO_GRAD_1="#F1A3B4", HERO_GRAD_2="#DCA4DF", HERO_GRAD_3="#9DA8FF",
        WELCOME_GRAD_1="#221631", WELCOME_GRAD_2="#120F21", WELCOME_GRAD_3="#090813",
        SPLASH_GRAD_1="#20162F", SPLASH_GRAD_2="#0D0A18", SPLASH_GRAD_3="#07060E",
        CARD_BG="#151124", CARD_HOVER="#1C1730", DIALOG_BG="#120F1F", POPUP_BG="#171226",
        LOG_BG="#0C0A16", FIND_BG="#110E1E", MENU_BG="#171226", TOOLTIP_BG="#1C1630",
        INPUT_BG="#0E0B19", INPUT_HOVER="#120F20", INPUT_FOCUS="#151127",
        SECONDARY_BG="#1B152A", SECONDARY_BORDER="#352A4D", SECONDARY_HOVER="#241C38", SECONDARY_PRESS="#171224",
        DANGER_SOFT="#FF9FB0", DANGER_BG="#2B1826",
        CURRENT_LINE_BG="#FFFFFF", LINE_NUM="#6A5C80", GUTTER_LINE="#221B34",
        SEARCH_BG="#E8C28A", SEARCH_CUR_BG="#F2D6AA", SEARCH_TEXT="#1A1226",
        MATCH_BG="#8F86FF", BRACKET_BG="#8F86FF", BRACKET_TEXT="#FFFFFF",
        SYN_COMMAND="#F5A8B8", SYN_COMMAND_DIM="#C990A0", SYN_ENV="#F0C98D",
        SYN_MATH="#8ED9CF", SYN_BRACE="#E8DCF0", SYN_OPTION="#D1C0DD",
        SYN_NUMBER="#F6B17C", SYN_COMMENT="#756389", SYN_SPECIAL="#EA8C9C",
        SYN_KEY="#B9A3FF", SYN_STRING="#E8CC98",
    ),
    # Original midnight ink, periwinkle light, quiet gold.
    "midnight": _palette(
        name="午夜墨蓝", en="Midnight Ink", desc="深邃墨蓝 × 长春花蓝",
        tag="CLASSIC",
        BG0="#070C18", BG1="#0B1222", BG2="#10192E", BG3="#15213B", BG4="#1B2947",
        PANEL="#0D1629", EDITOR_BG="#090F1D", EDITOR_GUTTER="#080E1B", PREVIEW_BG="#141C30",
        BORDER="#1B2842", BORDER_SOFT="#152036", BORDER_STRONG="#2A3A5C",
        TEXT="#EDF2FF", TEXT2="#A3B0CC", MUTED="#6C7B99", FAINT="#4B5975", INK="#081021",
        ACCENT="#7E8EFF", ACCENT_HOVER="#94A2FF", ACCENT_PRESS="#6B7BE8",
        VIOLET="#B195FF", GOLD="#E5C17D", GOLD_SOFT="#F0D5A2",
        GREEN="#62D6A7", RED="#FF778E", AMBER="#F3B562", CYAN="#5FD1C8", PINK="#F1A5C1",
        OVERLAY="255, 255, 255",
        SELECT_BG="#31437B", SELECT_TEXT="#FFFFFF",
        PRIMARY_GRAD_1="#8090FF", PRIMARY_GRAD_2="#A98BFF",
        PRIMARY_GRAD_HOVER_1="#93A1FF", PRIMARY_GRAD_HOVER_2="#B79CFF",
        PRIMARY_GRAD_PRESS_1="#7080EE", PRIMARY_GRAD_PRESS_2="#977BEA",
        PRIMARY_TEXT="#081022", PRIMARY_DISABLED_BG="#2A3554", PRIMARY_DISABLED_TEXT="#7482A1",
        ACCENT_GRAD_1="#7E8EFF", ACCENT_GRAD_2="#B195FF", ACCENT_GRAD_3="#5FD1C8",
        PROGRESS_GRAD_1="#7E8EFF", PROGRESS_GRAD_2="#A988FF", PROGRESS_GRAD_3="#5FD1C8",
        HERO_GRAD_1="#AEB9FF", HERO_GRAD_2="#C5B0FF", HERO_GRAD_3="#E7C789",
        WELCOME_GRAD_1="#131F3F", WELCOME_GRAD_2="#0B1225", WELCOME_GRAD_3="#070C18",
        SPLASH_GRAD_1="#131F3F", SPLASH_GRAD_2="#0A1122", SPLASH_GRAD_3="#070C18",
        CARD_BG="#101A32", CARD_HOVER="#15223D", DIALOG_BG="#0E172B", POPUP_BG="#111B31",
        LOG_BG="#080F1D", FIND_BG="#0B1426", MENU_BG="#111B31", TOOLTIP_BG="#14203A",
        INPUT_BG="#0A1122", INPUT_HOVER="#0B1326", INPUT_FOCUS="#0B1326",
        SECONDARY_BG="#0F1A31", SECONDARY_BORDER="#253556", SECONDARY_HOVER="#182541", SECONDARY_PRESS="#111C33",
        DANGER_SOFT="#FF98AA", DANGER_BG="#2A1826",
        CURRENT_LINE_BG="#FFFFFF", LINE_NUM="#445573", GUTTER_LINE="#121D33",
        SEARCH_BG="#E5C17D", SEARCH_CUR_BG="#F0D5A2", SEARCH_TEXT="#101521",
        MATCH_BG="#7E8EFF", BRACKET_BG="#7E8EFF", BRACKET_TEXT="#FFFFFF",
        SYN_COMMAND="#9DB6FF", SYN_COMMAND_DIM="#8090C2", SYN_ENV="#E9C98C",
        SYN_MATH="#8EDBCC", SYN_BRACE="#C9D4EC", SYN_OPTION="#B5C0DA",
        SYN_NUMBER="#F2A9BC", SYN_COMMENT="#5F6F8D", SYN_SPECIAL="#E7A47C",
        SYN_KEY="#C9A9FF", SYN_STRING="#D9C68F",
    ),
    # Deep forest jade with muted brass and steel-blue.
    "jade": _palette(
        name="黛青鎏金", en="Jade & Gilt", desc="黛青玉石 × 静金铜绿",
        tag="CALM",
        BG0="#06110F", BG1="#0A1A17", BG2="#0F2420", BG3="#15302B", BG4="#1C3E37",
        PANEL="#091815", EDITOR_BG="#081411", EDITOR_GUTTER="#06100E", PREVIEW_BG="#0D211D",
        BORDER="#1B342E", BORDER_SOFT="#132722", BORDER_STRONG="#2F584D",
        TEXT="#EEF6F2", TEXT2="#A9C4BA", MUTED="#739288", FAINT="#506E65", INK="#07110F",
        ACCENT="#58C8A5", ACCENT_HOVER="#76DDBB", ACCENT_PRESS="#40AD8C",
        VIOLET="#A3B8FF", GOLD="#E6C180", GOLD_SOFT="#F2D6A4",
        GREEN="#7CE2BA", RED="#F47F8E", AMBER="#EDB56A", CYAN="#77D4D0", PINK="#E9AAC1",
        OVERLAY="255, 255, 255",
        SELECT_BG="#1F4A40", SELECT_TEXT="#FFFFFF",
        PRIMARY_GRAD_1="#58C8A5", PRIMARY_GRAD_2="#7FA8FF",
        PRIMARY_GRAD_HOVER_1="#76DDBB", PRIMARY_GRAD_HOVER_2="#98BAFF",
        PRIMARY_GRAD_PRESS_1="#40AD8C", PRIMARY_GRAD_PRESS_2="#6A93EC",
        PRIMARY_TEXT="#071714", PRIMARY_DISABLED_BG="#223A35", PRIMARY_DISABLED_TEXT="#78958C",
        ACCENT_GRAD_1="#58C8A5", ACCENT_GRAD_2="#78C4C6", ACCENT_GRAD_3="#86A4FF",
        PROGRESS_GRAD_1="#58C8A5", PROGRESS_GRAD_2="#78C4C6", PROGRESS_GRAD_3="#86A4FF",
        HERO_GRAD_1="#9BE6CE", HERO_GRAD_2="#C3D6B0", HERO_GRAD_3="#F0D39A",
        WELCOME_GRAD_1="#11322C", WELCOME_GRAD_2="#0A1C19", WELCOME_GRAD_3="#06110F",
        SPLASH_GRAD_1="#11322C", SPLASH_GRAD_2="#091917", SPLASH_GRAD_3="#06110F",
        CARD_BG="#0E2420", CARD_HOVER="#14302A", DIALOG_BG="#0C201C", POPUP_BG="#0F2824",
        LOG_BG="#071412", FIND_BG="#0A1C19", MENU_BG="#0F2824", TOOLTIP_BG="#123029",
        INPUT_BG="#081714", INPUT_HOVER="#0B1E1A", INPUT_FOCUS="#0C211D",
        SECONDARY_BG="#0F2621", SECONDARY_BORDER="#25483F", SECONDARY_HOVER="#17352E", SECONDARY_PRESS="#0D201C",
        DANGER_SOFT="#FFA3AC", DANGER_BG="#2B1A1F",
        CURRENT_LINE_BG="#FFFFFF", LINE_NUM="#4C6A61", GUTTER_LINE="#16302A",
        SEARCH_BG="#E6C180", SEARCH_CUR_BG="#F2D6A4", SEARCH_TEXT="#0E1B16",
        MATCH_BG="#58C8A5", BRACKET_BG="#58C8A5", BRACKET_TEXT="#071714",
        SYN_COMMAND="#8FD7C2", SYN_COMMAND_DIM="#6DA898", SYN_ENV="#EBC98F",
        SYN_MATH="#8ECBD7", SYN_BRACE="#D5E7E0", SYN_OPTION="#B2CCC2",
        SYN_NUMBER="#F1ADB2", SYN_COMMENT="#5B7B72", SYN_SPECIAL="#E6A885",
        SYN_KEY="#B6B4FF", SYN_STRING="#DDC68F",
    ),
    # Nocturnal plum and nebula violet with coral highlights.
    "plum": _palette(
        name="绛紫星河", en="Plum Nebula", desc="绛紫夜幕 × 星云玫光",
        tag="DREAM",
        BG0="#0A0917", BG1="#110F22", BG2="#1A1532", BG3="#241C44", BG4="#2F2558",
        PANEL="#0F0D1E", EDITOR_BG="#0C0A1A", EDITOR_GUTTER="#0A0815", PREVIEW_BG="#161229",
        BORDER="#292247", BORDER_SOFT="#1E1937", BORDER_STRONG="#473B73",
        TEXT="#F4F0FF", TEXT2="#BCB4DB", MUTED="#877FAA", FAINT="#5F587E", INK="#0A0815",
        ACCENT="#9C8CFF", ACCENT_HOVER="#B3A5FF", ACCENT_PRESS="#8371EE",
        VIOLET="#D79BFF", GOLD="#ECC590", GOLD_SOFT="#F4D8AC",
        GREEN="#70D8B3", RED="#FE809A", AMBER="#F4B46D", CYAN="#75CCE0", PINK="#F0A9C8",
        OVERLAY="255, 255, 255",
        SELECT_BG="#3A2D6E", SELECT_TEXT="#FFFFFF",
        PRIMARY_GRAD_1="#A487FF", PRIMARY_GRAD_2="#E39BC8",
        PRIMARY_GRAD_HOVER_1="#B79DFF", PRIMARY_GRAD_HOVER_2="#F0B2D8",
        PRIMARY_GRAD_PRESS_1="#8F72EE", PRIMARY_GRAD_PRESS_2="#CC84B2",
        PRIMARY_TEXT="#100A1F", PRIMARY_DISABLED_BG="#2F2850", PRIMARY_DISABLED_TEXT="#837BA6",
        ACCENT_GRAD_1="#A487FF", ACCENT_GRAD_2="#E39BC8", ACCENT_GRAD_3="#7FA5FF",
        PROGRESS_GRAD_1="#A487FF", PROGRESS_GRAD_2="#E39BC8", PROGRESS_GRAD_3="#7FA5FF",
        HERO_GRAD_1="#C5B4FF", HERO_GRAD_2="#F0B2D8", HERO_GRAD_3="#9FB4FF",
        WELCOME_GRAD_1="#1F1840", WELCOME_GRAD_2="#100D22", WELCOME_GRAD_3="#090814",
        SPLASH_GRAD_1="#1F1840", SPLASH_GRAD_2="#0E0C1E", SPLASH_GRAD_3="#090814",
        CARD_BG="#17132B", CARD_HOVER="#1F1A38", DIALOG_BG="#131024", POPUP_BG="#191531",
        LOG_BG="#0A0817", FIND_BG="#0F0D20", MENU_BG="#191531", TOOLTIP_BG="#1E1938",
        INPUT_BG="#0E0B1F", INPUT_HOVER="#120F26", INPUT_FOCUS="#14112B",
        SECONDARY_BG="#1C1734", SECONDARY_BORDER="#382F5E", SECONDARY_HOVER="#272045", SECONDARY_PRESS="#171328",
        DANGER_SOFT="#FFA4BA", DANGER_BG="#2C1828",
        CURRENT_LINE_BG="#FFFFFF", LINE_NUM="#5F5682", GUTTER_LINE="#211B3A",
        SEARCH_BG="#ECC590", SEARCH_CUR_BG="#F4D8AC", SEARCH_TEXT="#161126",
        MATCH_BG="#9C8CFF", BRACKET_BG="#9C8CFF", BRACKET_TEXT="#FFFFFF",
        SYN_COMMAND="#C9B6FF", SYN_COMMAND_DIM="#9B8CC8", SYN_ENV="#F0CC97",
        SYN_MATH="#8FD8DE", SYN_BRACE="#E4DCF6", SYN_OPTION="#CBBFDA",
        SYN_NUMBER="#F5B2C4", SYN_COMMENT="#6C6390", SYN_SPECIAL="#EFA48F",
        SYN_KEY="#E4A6FF", SYN_STRING="#E5CD9A",
    ),
    # Light — porcelain paper, faded rose ink and quiet periwinkle.
    "porcelain": _palette(
        name="霁雪绯蓝", en="Porcelain Blush", desc="月白宣纸 × 绯红靛蓝",
        tag="LIGHT",
        BG0="#F3EFF5", BG1="#FAF7FC", BG2="#F0EBF5", BG3="#E8E1F0", BG4="#DDD3EA",
        PANEL="#F7F3FA", EDITOR_BG="#FDFBFE", EDITOR_GUTTER="#F5F1F9", PREVIEW_BG="#EAE5F1",
        BORDER="#DCD3E6", BORDER_SOFT="#E9E2F0", BORDER_STRONG="#C2B4D6",
        TEXT="#2A2037", TEXT2="#514263", MUTED="#77688B", FAINT="#A092B0", INK="#FFFFFF",
        ACCENT="#B84A67", ACCENT_HOVER="#A43C59", ACCENT_PRESS="#8F304B",
        VIOLET="#5D62C8", GOLD="#A5742A", GOLD_SOFT="#80561A",
        GREEN="#237A63", RED="#B8374F", AMBER="#93601A", CYAN="#2A7387", PINK="#AE4B73",
        OVERLAY="46, 32, 62",
        SELECT_BG="#DCC9E8", SELECT_TEXT="#24172F",
        PRIMARY_GRAD_1="#B84A67", PRIMARY_GRAD_2="#5D62C8",
        PRIMARY_GRAD_HOVER_1="#C55B78", PRIMARY_GRAD_HOVER_2="#6E73D8",
        PRIMARY_GRAD_PRESS_1="#A23F5C", PRIMARY_GRAD_PRESS_2="#4E53B8",
        PRIMARY_TEXT="#FFFFFF", PRIMARY_DISABLED_BG="#E4DDEB", PRIMARY_DISABLED_TEXT="#9C90AF",
        ACCENT_GRAD_1="#B84A67", ACCENT_GRAD_2="#9459B7", ACCENT_GRAD_3="#5D62C8",
        PROGRESS_GRAD_1="#B84A67", PROGRESS_GRAD_2="#9459B7", PROGRESS_GRAD_3="#5D62C8",
        HERO_GRAD_1="#B84A67", HERO_GRAD_2="#875CBE", HERO_GRAD_3="#5360BE",
        WELCOME_GRAD_1="#FBF3F8", WELCOME_GRAD_2="#F5F2FA", WELCOME_GRAD_3="#EDF0FA",
        SPLASH_GRAD_1="#FAF1F6", SPLASH_GRAD_2="#F3F0F9", SPLASH_GRAD_3="#EAEDF9",
        CARD_BG="#FBF9FD", CARD_HOVER="#F4EFF9", DIALOG_BG="#FCFAFD", POPUP_BG="#FFFFFF",
        LOG_BG="#F8F5FB", FIND_BG="#F8F4FB", MENU_BG="#FFFFFF", TOOLTIP_BG="#FFFFFF",
        INPUT_BG="#FFFFFF", INPUT_HOVER="#FAF7FC", INPUT_FOCUS="#FFFFFF",
        SECONDARY_BG="#F0EAF6", SECONDARY_BORDER="#D5C8E3", SECONDARY_HOVER="#E8E0F1", SECONDARY_PRESS="#DFD5EA",
        DANGER_SOFT="#A02E46", DANGER_BG="#FBE8ED",
        CURRENT_LINE_BG="#F4EFF8", LINE_NUM="#9B8DAE", GUTTER_LINE="#E5DDEB",
        SEARCH_BG="#F0D58F", SEARCH_CUR_BG="#E7BF66", SEARCH_TEXT="#2A1F0A",
        MATCH_BG="#5D62C8", BRACKET_BG="#5D62C8", BRACKET_TEXT="#2B1B3A",
        SYN_COMMAND="#A02C50", SYN_COMMAND_DIM="#B56A83", SYN_ENV="#8A5A12",
        SYN_MATH="#1F6B76", SYN_BRACE="#43335A", SYN_OPTION="#6A5880",
        SYN_NUMBER="#A4521C", SYN_COMMENT="#90839E", SYN_SPECIAL="#A23052",
        SYN_KEY="#5447BC", SYN_STRING="#855716",
    ),
    # Light — warm rice paper, forest celadon ink and slate blue accents.
    "celadon": _palette(
        name="青瓷素笺", en="Celadon Paper", desc="暖宣米白 × 青瓷松墨",
        tag="LIGHT · WARM",
        BG0="#F1F0EA", BG1="#F8F7F2", BG2="#EEEEE6", BG3="#E5E7DD", BG4="#D9DDD0",
        PANEL="#F4F4EE", EDITOR_BG="#FCFBF7", EDITOR_GUTTER="#F2F2EB", PREVIEW_BG="#E8E9E1",
        BORDER="#D5D8CC", BORDER_SOFT="#E5E7DD", BORDER_STRONG="#B4BCAD",
        TEXT="#222B27", TEXT2="#43514A", MUTED="#697970", FAINT="#92A097", INK="#FFFFFF",
        ACCENT="#2E6F63", ACCENT_HOVER="#245E54", ACCENT_PRESS="#1D4F46",
        VIOLET="#5C62AA", GOLD="#8C6A2A", GOLD_SOFT="#75561B",
        GREEN="#2C7A56", RED="#A93A45", AMBER="#875B16", CYAN="#2B6F7E", PINK="#A6506E",
        OVERLAY="34, 44, 38",
        SELECT_BG="#CFE0DB", SELECT_TEXT="#17231E",
        PRIMARY_GRAD_1="#2E6F63", PRIMARY_GRAD_2="#5A60A8",
        PRIMARY_GRAD_HOVER_1="#378071", PRIMARY_GRAD_HOVER_2="#6A70BA",
        PRIMARY_GRAD_PRESS_1="#255E54", PRIMARY_GRAD_PRESS_2="#4D5296",
        PRIMARY_TEXT="#FFFFFF", PRIMARY_DISABLED_BG="#DCE0D6", PRIMARY_DISABLED_TEXT="#909B93",
        ACCENT_GRAD_1="#2E6F63", ACCENT_GRAD_2="#4F8F86", ACCENT_GRAD_3="#6A72B8",
        PROGRESS_GRAD_1="#2E6F63", PROGRESS_GRAD_2="#4F8F86", PROGRESS_GRAD_3="#6A72B8",
        HERO_GRAD_1="#2E6F63", HERO_GRAD_2="#4A7C86", HERO_GRAD_3="#5C62AA",
        WELCOME_GRAD_1="#F6F7F0", WELCOME_GRAD_2="#F0F2EA", WELCOME_GRAD_3="#E8EEF2",
        SPLASH_GRAD_1="#F5F6EF", SPLASH_GRAD_2="#EEF1E9", SPLASH_GRAD_3="#E6EDF0",
        CARD_BG="#FBFBF7", CARD_HOVER="#F1F3EC", DIALOG_BG="#FAFAF5", POPUP_BG="#FFFFFF",
        LOG_BG="#F4F5EE", FIND_BG="#F4F5EE", MENU_BG="#FFFFFF", TOOLTIP_BG="#FFFFFF",
        INPUT_BG="#FFFFFF", INPUT_HOVER="#F7F8F3", INPUT_FOCUS="#FFFFFF",
        SECONDARY_BG="#EAEDE4", SECONDARY_BORDER="#CED4C6", SECONDARY_HOVER="#E1E6DB", SECONDARY_PRESS="#D7DDD0",
        DANGER_SOFT="#96313C", DANGER_BG="#F7E8E7",
        CURRENT_LINE_BG="#EEF2E9", LINE_NUM="#96A49B", GUTTER_LINE="#DFE4DA",
        SEARCH_BG="#E8D28B", SEARCH_CUR_BG="#DCBC62", SEARCH_TEXT="#271E0B",
        MATCH_BG="#5C62AA", BRACKET_BG="#2E6F63", BRACKET_TEXT="#1B2A25",
        SYN_COMMAND="#8A3E57", SYN_COMMAND_DIM="#A66E80", SYN_ENV="#8A651E",
        SYN_MATH="#1F6B72", SYN_BRACE="#2D3A35", SYN_OPTION="#56655D",
        SYN_NUMBER="#9A5320", SYN_COMMENT="#8D9A92", SYN_SPECIAL="#8D3B52",
        SYN_KEY="#4E559E", SYN_STRING="#80601D",
    ),
}

THEME_ORDER = ["crimson", "midnight", "jade", "plum", "porcelain", "celadon"]
DEFAULT_THEME = "crimson"
CURRENT_THEME = DEFAULT_THEME

# Palette keys that are exported as module-level constants.
_PALETTE_KEYS = list(PALETTES[DEFAULT_THEME].keys())


def apply_theme(key: str | None) -> str:
    """Activate a palette, updating module globals used across all widgets."""
    global CURRENT_THEME
    if key not in PALETTES:
        key = DEFAULT_THEME
    CURRENT_THEME = key
    pal = PALETTES[key]
    for k, v in pal.items():
        globals()[k.upper()] = v
    return key


def theme_meta(key: str) -> dict:
    base = PALETTES.get(key, PALETTES[DEFAULT_THEME])
    try:
        from . import i18n
        if i18n.is_en():
            m = dict(base)
            m["name"] = base.get("en", base.get("name", key))
            m["desc"] = i18n.tr(base.get("desc", ""))
            return m
    except Exception:
        pass
    return base


def rgba(alpha: float) -> str:
    """White (or theme overlay) rgba string for QSS stylesheets."""
    return f"rgba({globals().get('OVERLAY', '255, 255, 255')}, {alpha})"


def overlay_qcolor(alpha: float) -> QColor:
    """QColor for subtle card/line overlays — works on every theme."""
    r, g, b = [int(x.strip()) for x in globals().get("OVERLAY", "255, 255, 255").split(",")]
    c = QColor(r, g, b)
    c.setAlphaF(max(0.0, min(1.0, alpha)))
    return c


apply_theme(DEFAULT_THEME)

UI_FAMILY = "Microsoft YaHei UI"
DISPLAY_FAMILY = "Bahnschrift"
MONO_FAMILY = "Cascadia Code"


def _available(families: list[str], fallback: str) -> str:
    installed = set(QFontDatabase.families())
    for f in families:
        if f in installed:
            return f
    return fallback


def ui_font(size: int = 10, weight: int = 400) -> QFont:
    register_fonts()
    f = QFont(_available(["Noto Sans SC", "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI"], "Microsoft YaHei UI"))
    f.setPixelSize(size)
    f.setWeight(QFont.Weight(weight) if weight >= 100 else QFont.Weight.Normal)
    return f


def display_font(size: int = 28, weight: int = 600, spacing: float = 0.0) -> QFont:
    register_fonts()
    f = QFont(_available(["Manrope", "Bahnschrift", "Segoe UI Semibold", "Segoe UI"], "Segoe UI"))
    f.setPixelSize(size)
    f.setWeight(QFont.Weight(weight))
    if spacing:
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    return f


def mono_font(size: int = 14, weight: int = 400, family: str | None = None) -> QFont:
    register_fonts()
    f = QFont(_available([family] if family else [], "Consolas") if family else _available(["JetBrains Mono", "Cascadia Code", "Consolas"], "Consolas"))
    f.setPixelSize(size)
    f.setWeight(QFont.Weight(weight))
    f.setStyleHint(QFont.StyleHint.Monospace)
    f.setFixedPitch(True)
    return f


def color(hex_or_name: str, alpha: float | None = None) -> QColor:
    c = QColor(hex_or_name)
    if alpha is not None:
        c.setAlphaF(max(0.0, min(1.0, alpha)))
    return c


def qss() -> str:
    icons = (assets_dir() / "icons").as_posix()
    return f"""
* {{
    font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 13px;
    color: {TEXT};
    outline: none;
}}
QWidget {{
    selection-background-color: {SELECT_BG};
    selection-color: {SELECT_TEXT};
}}
QMainWindow, QDialog {{
    background: transparent;
}}
QToolTip {{
    background: {TOOLTIP_BG};
    color: {TEXT};
    border: 1px solid {BORDER_STRONG};
    border-radius: 7px;
    padding: 6px 9px;
    font-size: 12px;
}}
#RootFrame {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {WELCOME_GRAD_1}, stop:0.45 {WELCOME_GRAD_2}, stop:1 {WELCOME_GRAD_3});
    border: 1px solid {BORDER_STRONG};
}}
#TitleBar {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {BG1}, stop:0.55 {BG1}, stop:1 {BG2});
    border-bottom: 1px solid {BORDER_SOFT};
}}
#BrandLabel {{
    color: {TEXT};
    font-family: "Bahnschrift", "Segoe UI";
    font-size: 17px;
    font-weight: 600;
}}
#BrandLabel QToolTip {{ font-family: "Microsoft YaHei UI"; }}
#ProjectPill {{
    background: {rgba(0.04)};
    border: 1px solid {BORDER_SOFT};
    border-radius: 8px;
    color: {TEXT2};
    font-size: 12px;
    padding: 0 10px;
}}
#UpdatePill {{
    background: rgba(232, 194, 138, 0.12);
    border: 1px solid rgba(232, 194, 138, 0.42);
    border-radius: 8px;
    color: {GOLD_SOFT};
    font-size: 11px;
    font-weight: 600;
    padding: 0 10px;
}}
#UpdatePill:hover {{
    background: rgba(232, 194, 138, 0.22);
    border-color: {GOLD};
}}
#UpdatePill[state="latest"] {{
    background: rgba(111, 211, 176, 0.13);
    border-color: rgba(111, 211, 176, 0.44);
    color: {GREEN};
}}
#UpdatePill[state="latest"]:hover {{
    background: rgba(111, 211, 176, 0.22);
    border-color: {GREEN};
}}
#UpdatePill[state="offline"] {{
    background: rgba(255, 124, 147, 0.12);
    border-color: rgba(255, 124, 147, 0.42);
    color: {RED};
}}
#UpdatePill[state="offline"]:hover {{
    background: rgba(255, 124, 147, 0.22);
    border-color: {RED};
}}
QPushButton {{
    background: transparent;
    border: none;
    color: {TEXT};
    font-size: 13px;
    padding: 0;
}}
QPushButton[variant="primary"] {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {PRIMARY_GRAD_1}, stop:1 {PRIMARY_GRAD_2});
    color: {PRIMARY_TEXT};
    border: 1px solid {rgba(0.18)};
    border-radius: 9px;
    padding: 0 16px;
    min-height: 34px;
    font-weight: 700;
}}
QPushButton[variant="primary"]:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {PRIMARY_GRAD_HOVER_1}, stop:1 {PRIMARY_GRAD_HOVER_2});
}}
QPushButton[variant="primary"]:pressed {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {PRIMARY_GRAD_PRESS_1}, stop:1 {PRIMARY_GRAD_PRESS_2});
}}
QPushButton[variant="primary"]:disabled {{
    background: {PRIMARY_DISABLED_BG};
    color: {PRIMARY_DISABLED_TEXT};
    border-color: transparent;
}}
QPushButton[variant="secondary"] {{
    background: {SECONDARY_BG};
    border: 1px solid {SECONDARY_BORDER};
    border-radius: 9px;
    padding: 0 14px;
    min-height: 34px;
    color: {TEXT};
    font-weight: 600;
}}
QPushButton[variant="secondary"]:hover {{
    background: {SECONDARY_HOVER};
    border-color: {BORDER_STRONG};
}}
QPushButton[variant="secondary"]:pressed {{
    background: {SECONDARY_PRESS};
}}
QPushButton[variant="secondary"]:disabled {{
    color: {MUTED};
    background: {rgba(0.025)};
    border-color: {BORDER_SOFT};
}}
QPushButton[variant="ghost"] {{
    color: {TEXT2};
    border-radius: 8px;
    padding: 0 10px;
    min-height: 32px;
}}
QPushButton[variant="ghost"]:hover {{
    background: {rgba(0.055)};
    color: {TEXT};
}}
QPushButton[variant="ghost"]:pressed {{
    background: {rgba(0.03)};
}}
QPushButton[variant="gold"] {{
    background: rgba(232, 194, 138, 0.12);
    border: 1px solid rgba(232, 194, 138, 0.28);
    color: {GOLD_SOFT};
    border-radius: 9px;
    padding: 0 14px;
    min-height: 34px;
    font-weight: 600;
}}
QPushButton[variant="gold"]:hover {{
    background: rgba(232, 194, 138, 0.19);
}}
QPushButton[variant="danger"] {{
    background: rgba(255, 119, 142, 0.10);
    border: 1px solid rgba(255, 119, 142, 0.25);
    color: {DANGER_SOFT};
    border-radius: 9px;
    padding: 0 14px;
    min-height: 34px;
}}
QPushButton[variant="danger"]:hover {{
    background: rgba(255, 119, 142, 0.18);
}}
QPushButton[variant="icon"] {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 0;
}}
QPushButton[variant="icon"]:hover {{
    background: {rgba(0.06)};
    border-color: {rgba(0.05)};
}}
QPushButton[variant="icon"]:pressed {{
    background: {rgba(0.03)};
}}
QPushButton[variant="icon"]:checked {{
    background: {rgba(0.11)};
    border-color: {rgba(0.26)};
}}
QPushButton[variant="tool"] {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 0 7px;
    color: {TEXT2};
    font-size: 12px;
    min-height: 28px;
}}
QPushButton[variant="tool"]:hover {{
    background: {rgba(0.055)};
    color: {TEXT};
}}
QPushButton[variant="tool"]:checked {{
    background: {rgba(0.12)};
    color: {TEXT};
}}
QPushButton[variant="win"] {{
    background: transparent;
    border-radius: 6px;
    padding: 0;
}}
QPushButton[variant="win"]:hover {{
    background: {rgba(0.07)};
}}
QPushButton[variant="win-close"] {{
    background: transparent;
    border-radius: 6px;
    padding: 0;
}}
QPushButton[variant="win-close"]:hover {{
    background: #D94B62;
}}
QLineEdit {{
    background: {INPUT_BG};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 0 11px;
    min-height: 34px;
    color: {TEXT};
    selection-background-color: {SELECT_BG};
}}
QLineEdit:hover {{
    border-color: {BORDER_STRONG};
}}
QLineEdit:focus {{
    border: 1px solid {ACCENT};
    background: {INPUT_FOCUS};
}}
QLineEdit:disabled {{
    color: {MUTED};
}}
QComboBox {{
    background: {INPUT_BG};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 0 4px 0 10px;
    min-height: 30px;
    color: {TEXT};
    font-size: 12px;
}}
QComboBox:hover {{
    border-color: {BORDER_STRONG};
    background: {INPUT_HOVER};
}}
QComboBox:focus {{
    border-color: {ACCENT};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
    subcontrol-origin: padding;
    subcontrol-position: top right;
}}
QComboBox::down-arrow {{
    image: url({icons}/qss_chevron.svg);
    width: 12px;
    height: 12px;
}}
QComboBox QAbstractItemView {{
    background: {POPUP_BG};
    border: 1px solid {BORDER_STRONG};
    border-radius: 8px;
    padding: 5px;
    color: {TEXT};
    outline: none;
    selection-background-color: {rgba(0.10)};
    selection-color: {TEXT};
}}
QComboBox QAbstractItemView::item {{
    min-height: 28px;
    padding: 0 8px;
    border-radius: 5px;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px 1px;
}}
QScrollBar::handle:vertical {{
    background: {BORDER_STRONG};
    min-height: 34px;
    border-radius: 4px;
    margin: 0 2px;
}}
QScrollBar::handle:vertical:hover {{
    background: {MUTED};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0; background: transparent; border: none;
}}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 1px 2px;
}}
QScrollBar::handle:horizontal {{
    background: {BORDER_STRONG};
    min-width: 34px;
    border-radius: 4px;
    margin: 2px 0;
}}
QScrollBar::handle:horizontal:hover {{
    background: {MUTED};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0; background: transparent; border: none;
}}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    background: transparent;
}}
QSplitter::handle {{
    background: {BG0};
}}
QMenu {{
    background: {MENU_BG};
    border: 1px solid {BORDER_STRONG};
    border-radius: 10px;
    padding: 6px;
}}
QMenu::item {{
    padding: 7px 28px 7px 12px;
    border-radius: 6px;
    color: {TEXT2};
    font-size: 12px;
}}
QMenu::item:selected {{
    background: {rgba(0.08)};
    color: {TEXT};
}}
QMenu::item:disabled {{
    color: {FAINT};
}}
QMenu::separator {{
    height: 1px;
    background: {BORDER};
    margin: 5px 8px;
}}
QMenu::indicator {{
    width: 14px; height: 14px; margin-left: 5px;
}}
QTabBar {{
    background: transparent;
}}
QTabWidget#EditorTabs::pane {{
    border: none;
    background: {EDITOR_BG};
    top: -1px;
}}
QTabWidget#EditorTabs > QTabBar {{
    background: {BG1};
}}
QTabBar::tab {{
    background: transparent;
    color: {MUTED};
    border: none;
    border-bottom: 2px solid transparent;
    padding: 0 12px 0 12px;
    height: 40px;
    font-size: 12px;
    margin-right: 1px;
}}
QTabBar::tab:hover {{
    color: {TEXT};
    background: {rgba(0.028)};
}}
QTabBar::tab:selected {{
    color: {TEXT};
    border-bottom: 2px solid {ACCENT};
    background: {EDITOR_BG};
    font-weight: 600;
}}
QTabBar::close-button {{
    image: url({icons}/qss_close.svg);
    subcontrol-position: right;
    width: 14px;
    height: 14px;
    margin-left: 6px;
    border-radius: 4px;
}}
QTabBar::close-button:hover {{
    image: url({icons}/qss_close_hover.svg);
    background: {rgba(0.08)};
}}
QTreeWidget, QListWidget {{
    background: transparent;
    border: none;
    outline: none;
    color: {TEXT2};
}}
QTreeWidget::item {{
    height: 30px;
    border-radius: 6px;
    padding-left: 3px;
    color: {TEXT2};
}}
QTreeWidget::item:hover {{
    background: {rgba(0.045)};
}}
QTreeWidget::item:selected {{
    background: {rgba(0.11)};
    color: {TEXT};
}}
QTreeWidget::branch {{
    background: transparent;
}}
QTreeWidget::branch:has-children:!has-siblings:closed,
QTreeWidget::branch:closed:has-children:has-siblings {{
    image: url({icons}/qss_branch_closed.svg);
}}
QTreeWidget::branch:open:has-children:!has-siblings,
QTreeWidget::branch:open:has-children:has-siblings {{
    image: url({icons}/qss_branch_open.svg);
}}
QListWidget {{
    padding: 0;
}}
QListWidget::item {{
    border-radius: 6px;
    color: {TEXT2};
}}
QListWidget::item:hover {{
    background: {rgba(0.045)};
}}
QListWidget::item:selected {{
    background: {rgba(0.12)};
    color: {TEXT};
}}
QPlainTextEdit, QTextEdit {{
    background: {EDITOR_BG};
    color: {TEXT};
    border: none;
    selection-background-color: {SELECT_BG};
    selection-color: {SELECT_TEXT};
}}
QProgressBar {{
    background: {rgba(0.05)};
    border: none;
    border-radius: 1px;
    max-height: 2px;
    min-height: 2px;
    text-align: center;
}}
QProgressBar::chunk {{
    border-radius: 1px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {PROGRESS_GRAD_1}, stop:0.5 {PROGRESS_GRAD_2}, stop:1 {PROGRESS_GRAD_3});
}}
QCheckBox {{
    color: {TEXT2};
    spacing: 8px;
    font-size: 12px;
}}
QCheckBox::indicator {{
    width: 16px; height: 16px;
    border: 1px solid {BORDER_STRONG};
    border-radius: 4px;
    background: {INPUT_BG};
}}
QCheckBox::indicator:hover {{
    border-color: {ACCENT};
}}
QCheckBox::indicator:checked {{
    background: {ACCENT};
    border-color: {ACCENT};
    image: url({icons}/qss_check.svg);
}}
QFrame#DialogCard {{
    background: {DIALOG_BG};
    border: 1px solid {BORDER_STRONG};
    border-radius: 16px;
}}
QFrame#Card {{
    background: {rgba(0.03)};
    border: 1px solid {BORDER_SOFT};
    border-radius: 12px;
}}
QFrame#HeaderRule {{
    background: {BORDER_SOFT};
    max-height: 1px;
    min-height: 1px;
}}
#DialogTitle {{
    font-size: 20px;
    font-weight: 700;
    color: {TEXT};
}}
#DialogSubtitle {{
    font-size: 12px;
    color: {TEXT2};
}}
#SectionLabel {{
    color: {MUTED};
    font-size: 11px;
    font-weight: 700;
}}
#FieldLabel {{
    color: {TEXT2};
    font-size: 12px;
}}
#StatusBar {{
    background: {BG1};
    border-top: 1px solid {BORDER_SOFT};
}}
#StatusBar QLabel {{
    color: {MUTED};
    font-size: 11px;
}}
#Sidebar {{
    background: {BG1};
    border-right: 1px solid {BORDER_SOFT};
}}
#EditorPane {{
    background: {EDITOR_BG};
}}
#PreviewPane {{
    background: {PREVIEW_BG};
}}
#PaneHeader {{
    background: {BG1};
    border-bottom: 1px solid {BORDER_SOFT};
}}
#EditorToolbar {{
    background: {BG1};
    border-bottom: 1px solid {BORDER_SOFT};
}}
#Breadcrumb {{
    color: {MUTED};
    font-size: 12px;
}}
#Breadcrumb strong {{
    color: {TEXT2};
}}
#OutlineTitle {{
    color: {MUTED};
    font-size: 11px;
}}
#LogDrawer {{
    background: {LOG_BG};
    border-top: 1px solid {BORDER};
}}
#Toast {{
    background: {TOOLTIP_BG};
    border: 1px solid {BORDER_STRONG};
    border-radius: 11px;
}}
#Toast QLabel {{
    color: {TEXT};
    font-size: 12px;
}}
"""


def standalone_qss_icon_files() -> dict[str, str]:
    """Small monochrome SVG files referenced from QSS pseudo-elements."""
    return {
        "qss_close.svg": '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16"><path d="M4.2 4.2l7.6 7.6M11.8 4.2l-7.6 7.6" fill="none" stroke="#8797B5" stroke-width="1.6" stroke-linecap="round"/></svg>',
        "qss_close_hover.svg": '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16"><path d="M4.2 4.2l7.6 7.6M11.8 4.2l-7.6 7.6" fill="none" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round"/></svg>',
        "qss_chevron.svg": '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16"><path d="M4.3 6.2 8 9.9l3.7-3.7" fill="none" stroke="#9DABC9" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        "qss_branch_closed.svg": '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16"><path d="M6.2 4.2 10.2 8l-4 3.8" fill="none" stroke="#6E7F9F" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        "qss_branch_open.svg": '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16"><path d="M4.2 6.2 8 10l3.8-3.8" fill="none" stroke="#9FB0D2" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        "qss_check.svg": '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 14 14"><path d="M3 7.3 5.7 10 11 4.6" fill="none" stroke="#071021" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    }