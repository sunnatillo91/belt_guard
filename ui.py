"""
BeltGuard UI qatlami — mavzu tokenlari, severity ranglari, CSS va HTML render.

Dizayn: "vehicle dashboard" — asbob paneli qorasi × amber LED. Chiroq semantikasi:
qizil = KRITIK, amber = JIDDIY, neytral = KUZATUV, yashil = tizim ishlayapti.
Spec: docs/superpowers/specs/2026-09-10-ui-redesign-design.md
"""

import html

import streamlit as st

# ---------------------------------------------------------------- tokenlar

THEME_TOKENS = {
    "dark": {
        "bg": "#0f1011", "panel": "#17191b", "hairline": "#2a2d31",
        "text": "#e7e5df", "text_strong": "#ffffff", "muted": "#8b8f96",
        "amber": "#ffb000", "red": "#ff4438", "green": "#3ddc84",
        "crit_bg": "#2a0d0f", "high_bg": "#2a2008", "video_bg": "#26262a",
    },
    "light": {
        "bg": "#ffffff", "panel": "#f3f3f1", "hairline": "#dcdcd8",
        "text": "#141516", "text_strong": "#000000", "muted": "#5f636a",
        "amber": "#a86400", "red": "#c8102e", "green": "#1a7f37",
        "crit_bg": "#fdecea", "high_bg": "#fff4d6", "video_bg": "#e9e9e6",
    },
}

SEVERITY_ORDER = {"CRITICAL": 3, "HIGH": 2, "MEDIUM": 1, "INFO": 0, "IGNORE": -1}
SEVERITY_LABEL = {"CRITICAL": "KRITIK", "HIGH": "JIDDIY", "MEDIUM": "KUZATUV", "INFO": "MA'LUMOT"}
# severity -> THEME_TOKENS kaliti (CSS: var(--bg-<token>))
SEVERITY_TOKEN = {"CRITICAL": "red", "HIGH": "amber", "MEDIUM": "text", "INFO": "muted"}
# OpenCV (BGR!) — mavzuga bog'liq emas, video ustiga chiziladi
SEVERITY_BGR = {
    "CRITICAL": (56, 68, 255),      # #ff4438
    "HIGH": (0, 176, 255),          # #ffb000
    "MEDIUM": (223, 229, 231),      # #e7e5df
    "INFO": (150, 143, 139),        # #8b8f96
}
SEVERITY_TEXT_BGR = {               # label matni rangi (neytral fonda qora)
    "CRITICAL": (255, 255, 255), "HIGH": (17, 16, 15),
    "MEDIUM": (17, 16, 15), "INFO": (255, 255, 255),
}

STATUS_TEXT = {
    "OFF": "MONITORING O'CHIQ",
    "NORMAL": "LENTA NORMAL",
    "MEDIUM": "KUZATUV: YUZA NUQSON",
    "HIGH": "JIDDIY SHIKAST",
    "CRITICAL": "KRITIK SHIKAST — LENTANI TO'XTATING",
}
# OpenCV banner (Hershey shrifti faqat ASCII)
OVERLAY_TEXT = {
    "CRITICAL": "KRITIK SHIKAST - LENTANI TO'XTATING",
    "HIGH": "JIDDIY SHIKAST ANIQLANDI",
    "MEDIUM": "KUZATUV: YUZA NUQSON",
    "INFO": "MA'LUMOT",
}


def active_theme() -> str:
    """Streamlit sozlamalaridagi mavzu (Settings -> Appearance). Default: dark."""
    try:
        return "light" if st.context.theme.type == "light" else "dark"
    except Exception:
        return "dark"


def status_key(running: bool, last_sev, last_sev_ts: float, now: float,
               hold_s: float = 5.0) -> str:
    """Global holat: OFF / NORMAL / MEDIUM / HIGH / CRITICAL.

    Oxirgi kadrdagi eng yomon daraja `hold_s` soniya ushlab turiladi — shunda
    holat chizig'i har kadrda lipillamaydi.
    """
    if not running:
        return "OFF"
    if last_sev in ("CRITICAL", "HIGH", "MEDIUM") and now - last_sev_ts < hold_s:
        return last_sev
    return "NORMAL"
