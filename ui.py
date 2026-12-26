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

# Jurnal jadvali (st.dataframe) mavzu almashganda qayta chizilmaydi — shuning uchun
# ikkala fonda ham o'qiladigan ranglar.
TABLE_SEVERITY_COLOR = {"CRITICAL": "#e0352b", "HIGH": "#d18b00", "MEDIUM": "#8b8f96", "INFO": "#8b8f96"}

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


_THEME_SYNC_JS = """
<script>
(function () {
  const d = window.parent.document;
  function lum(c) {
    const m = (c || "").match(/[\\d.]+/g);
    if (!m || m.length < 3) return null;
    return (0.299 * +m[0] + 0.587 * +m[1] + 0.114 * +m[2]) / 255;
  }
  function sync() {
    const app = d.querySelector(".stApp");
    if (!app) return;
    const l = lum(getComputedStyle(app).backgroundColor);
    if (l === null) return;
    const t = l > 0.5 ? "light" : "dark";
    if (d.documentElement.dataset.bgTheme !== t) d.documentElement.dataset.bgTheme = t;
  }
  sync();
  if (!window.parent.__bgThemeSync) {
    window.parent.__bgThemeSync = window.parent.setInterval(sync, 400);
  }
})();
</script>
"""


def theme_sync() -> None:
    """Settings -> mavzu almashganda CSS tokenlarini darhol moslaydi (rerun shart emas)."""
    import streamlit.components.v1 as components
    components.html(_THEME_SYNC_JS, height=0)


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


# ---------------------------------------------------------------- CSS

FONT_IMPORT = ("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700"
               "&family=Inter+Tight:wght@700&family=JetBrains+Mono:wght@400;500&display=swap")


def _vars(theme: str) -> str:
    return "\n".join(f"  --bg-{k.replace('_', '-')}: {v};" for k, v in THEME_TOKENS[theme].items())


def inject_css(theme: str) -> None:
    """CSS ikkala mavzu tokenlari bilan.

    `theme` — birinchi chizishdagi mavzu. Foydalanuvchi Settings'da mavzuni
    almashtirsa, Streamlit skriptni qayta ishga tushirmaydi; shuning uchun
    `theme_sync()` brauzerda <html data-bg-theme="..."> ni yangilaydi va
    tokenlar CSS orqali darhol almashadi.
    """
    st.markdown(f"""
<style>
@import url('{FONT_IMPORT}');
:root {{
{_vars(theme)}
}}
:root[data-bg-theme="dark"] {{
{_vars("dark")}
}}
:root[data-bg-theme="light"] {{
{_vars("light")}
}}
:root {{
  --bg-font: "Inter", -apple-system, "Segoe UI", system-ui, sans-serif;
  --bg-font-display: "Inter Tight", "Inter", -apple-system, system-ui, sans-serif;
  --bg-mono: "JetBrains Mono", ui-monospace, Menlo, Consolas, monospace;
}}

/* ---- Streamlit karkasi ---- */
/* Fon/matn rangi Streamlit mavzusidan keladi (.streamlit/config.toml tokenlar bilan bir xil) —
   shunda mavzu almashganda Streamlit vidjetlari va bizning bloklar bir xil o'zgaradi. */
.stApp {{ font-family: var(--bg-font); }}
footer {{ visibility: hidden; height: 0; }}
.block-container {{ padding-top: 3.6rem; padding-bottom: 2rem; max-width: 1500px; }}
.stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button,
.stApp [data-testid="stMarkdownContainer"] {{ font-family: var(--bg-font); }}
.stApp input, .stApp [data-testid="stNumberInput"] input {{ font-family: var(--bg-mono); }}
div[data-testid="stImage"] img {{ border-radius: 4px; }}

/* ---- sidebar ---- */
section[data-testid="stSidebar"] {{ border-right: 1px solid var(--bg-hairline); }}
section[data-testid="stSidebar"] [data-testid="stExpander"] details {{
  border: none; border-top: 1px solid var(--bg-hairline); border-bottom: 1px solid var(--bg-hairline);
  border-radius: 0; background: transparent; }}
section[data-testid="stSidebar"] hr {{ margin: 8px 0; border-color: var(--bg-hairline); }}
.bg-label {{ font-size: 12px; font-weight: 500; color: var(--bg-muted); text-transform: uppercase;
  letter-spacing: .08em; margin: 6px 0 4px; }}
.bg-run {{ display: flex; align-items: center; gap: 10px; font-family: var(--bg-mono); font-size: 12px;
  letter-spacing: .06em; margin: -6px 0 10px; }}
.bg-run .dot {{ width: 8px; height: 8px; border-radius: 50%; background: currentColor; }}
.bg-run.on {{ color: var(--bg-green); }}
.bg-run.off {{ color: var(--bg-muted); }}
.bg-run.on .dot {{ animation: bgpulse 1.6s ease-in-out infinite; }}
@keyframes bgpulse {{ 50% {{ opacity: .3; }} }}
@media (prefers-reduced-motion: reduce) {{ .bg-run.on .dot {{ animation: none; }} }}
.bg-mono {{ font-family: var(--bg-mono); font-size: 12px; color: var(--bg-text); }}
.bg-foot {{ font-size: 12px; color: var(--bg-muted); line-height: 18px; margin-top: 16px; }}

/* ---- holat chizig'i ---- */
.bg-status {{ display: flex; align-items: center; justify-content: space-between; gap: 24px;
  min-height: 96px; padding: 16px 32px; border-radius: 4px; background: var(--bg-panel);
  border-bottom: 1px solid var(--bg-hairline); margin-bottom: 20px; transition: background .25s; }}
.bg-status .lamp {{ width: 14px; height: 14px; flex-shrink: 0; border-radius: 50%; background: var(--bg-muted); }}
.bg-status {{ flex-wrap: wrap; }}
.bg-status .left {{ display: flex; align-items: center; gap: 20px; min-width: 0; flex: 1 1 320px; }}
.bg-status .left > div:last-child {{ min-width: 0; }}
.bg-status .kicker {{ font-size: 11px; font-weight: 500; color: var(--bg-muted); text-transform: uppercase;
  letter-spacing: .1em; margin-bottom: 2px; }}
.bg-status .title {{ font-family: var(--bg-font-display); font-size: 36px; font-weight: 700; line-height: 40px;
  letter-spacing: -.02em; color: var(--bg-text-strong); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.bg-status .stats {{ display: flex; gap: 32px; align-items: flex-end; flex-shrink: 0; }}
.bg-status .stat {{ display: flex; flex-direction: column; align-items: flex-end; gap: 2px; }}
.bg-status .stat .v {{ font-family: var(--bg-font-display); font-size: 28px; font-weight: 700; line-height: 30px;
  letter-spacing: -.02em; color: var(--bg-text); font-variant-numeric: tabular-nums; }}
.bg-status .stat .v.mono {{ font-family: var(--bg-mono); font-weight: 500; color: var(--bg-muted); }}
.bg-status .stat .l {{ font-size: 11px; color: var(--bg-muted); text-transform: uppercase; letter-spacing: .08em; }}
.bg-status.off .title {{ color: var(--bg-muted); }}
.bg-status.normal .lamp {{ background: var(--bg-green); }}
.bg-status.normal .kicker {{ color: var(--bg-green); }}
.bg-status.medium .lamp {{ background: var(--bg-text); }}
.bg-status.high {{ background: var(--bg-high-bg); border-bottom-color: var(--bg-amber); }}
.bg-status.high .lamp {{ background: var(--bg-amber); }}
.bg-status.high .kicker {{ color: var(--bg-amber); }}
.bg-status.crit {{ background: var(--bg-crit-bg); border-bottom-color: var(--bg-red); }}
.bg-status.crit .lamp {{ background: var(--bg-red); }}
.bg-status.crit .kicker {{ color: var(--bg-red); }}
.bg-status .stat .v.crit {{ color: var(--bg-red); }}

/* ---- mobil (tor ekran) ---- */
@media (max-width: 640px) {{
  .block-container {{ padding-top: 3.2rem; padding-left: 1rem; padding-right: 1rem; }}
  .bg-status {{ flex-direction: column; align-items: stretch; gap: 12px; min-height: 0;
    padding: 14px 16px; margin-bottom: 16px; }}
  .bg-status .left {{ flex: 0 0 auto; gap: 12px; }}
  .bg-status .lamp {{ width: 12px; height: 12px; }}
  .bg-status .kicker {{ font-size: 10px; }}
  .bg-status .title {{ font-size: 22px; line-height: 26px; white-space: normal; }}
  .bg-status .stats {{ gap: 8px; padding-top: 10px; border-top: 1px solid var(--bg-hairline); }}
  .bg-status .stat {{ flex: 1 1 0; min-width: 0; align-items: flex-start; }}
  .bg-status .stat .v {{ font-size: 20px; line-height: 24px; }}
  .bg-status .stat .l {{ font-size: 10px; letter-spacing: .06em; white-space: nowrap; }}
  .bg-ph {{ flex-wrap: wrap; gap: 2px 12px; }}
  .bg-ph .m {{ min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 100%; }}
  .bg-idle {{ min-height: 240px; padding: 16px; text-align: center; }}
}}

/* ---- panel sarlavhalari ---- */
.bg-ph {{ display: flex; align-items: center; justify-content: space-between; margin: 0 0 10px; }}
.bg-ph .t {{ font-size: 12px; font-weight: 500; color: var(--bg-muted); text-transform: uppercase; letter-spacing: .08em; }}
.bg-ph .m {{ font-family: var(--bg-mono); font-size: 12px; color: var(--bg-muted); }}

/* ---- idle / bo'sh holat ---- */
.bg-idle {{ display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px;
  min-height: 420px; border-radius: 4px; background: var(--bg-panel); color: var(--bg-muted); font-size: 14px; }}
.bg-idle .src {{ font-family: var(--bg-mono); font-size: 13px; color: var(--bg-text); }}
.bg-empty {{ padding: 14px 0; border-top: 1px solid var(--bg-hairline); border-bottom: 1px solid var(--bg-hairline);
  color: var(--bg-muted); font-size: 14px; }}

/* ---- alert jurnali ---- */
.bg-alerts {{ display: flex; flex-direction: column; }}
.bg-alert-row {{ display: flex; align-items: center; gap: 10px; height: 44px; border-top: 1px solid var(--bg-hairline);
  font-size: 13px; color: var(--bg-text); }}
.bg-alert-row:last-child {{ border-bottom: 1px solid var(--bg-hairline); }}
.bg-alert-row .sv {{ width: 62px; flex-shrink: 0; font-size: 11px; font-weight: 700; text-transform: uppercase;
  letter-spacing: .06em; color: var(--sv); }}
.bg-alert-row .c {{ flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.bg-alert-row .c .mm {{ color: var(--bg-muted); }}
.bg-alert-row .t {{ width: 58px; flex-shrink: 0; text-align: right; font-family: var(--bg-mono); font-size: 11px;
  color: var(--bg-muted); font-variant-numeric: tabular-nums; }}

/* ---- jurnal ---- */
.bg-journal {{ margin-top: 20px; padding-top: 18px; border-top: 1px solid var(--bg-hairline); }}
div[data-testid="stDataFrame"] {{ border: 1px solid var(--bg-hairline); border-radius: 4px; }}
div[data-testid="stDownloadButton"] button {{ background: transparent; border: none; padding: 0; color: var(--bg-text);
  text-decoration: underline; text-underline-offset: 3px; font-size: 12px; font-weight: 500; }}
div[data-testid="stDownloadButton"] button:hover {{ color: var(--bg-amber); border: none; background: transparent; }}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------- HTML render

_STATUS_CLASS = {"OFF": "off", "NORMAL": "normal", "MEDIUM": "medium", "HIGH": "high", "CRITICAL": "crit"}


def status_html(key: str, n_total: int, n_crit: int, fps: float,
                infer_ms: float | None = None) -> str:
    cls = _STATUS_CLASS.get(key, "off")
    return (
        f'<div class="bg-status {cls}">'
        f'<div class="left"><div class="lamp"></div><div>'
        f'<div class="kicker">BeltGuard · Lenta holati</div>'
        f'<div class="title">{html.escape(STATUS_TEXT.get(key, STATUS_TEXT["OFF"]))}</div></div></div>'
        f'<div class="stats">'
        f'<div class="stat"><span class="v {"crit" if n_crit else ""}">{n_crit}</span><span class="l">Kritik</span></div>'
        f'<div class="stat"><span class="v">{n_total}</span><span class="l">Jami</span></div>'
        f'<div class="stat"><span class="v mono">{fps:.1f}</span><span class="l">FPS</span></div>'
        + (f'<div class="stat"><span class="v mono">{infer_ms:.0f}</span><span class="l">Model, ms</span></div>'
           if infer_ms else '')
        + '</div></div>')


def stream_header_html(source: str, imgsz: int, conf: float) -> str:
    meta = f"{html.escape(source)} · {imgsz}px · conf {conf:.2f}"
    return f'<div class="bg-ph"><span class="t">Jonli oqim</span><span class="m">{meta}</span></div>'


def journal_header_html(n: int) -> str:
    return f'<div class="bg-ph" style="margin:0"><span class="t">Nuqsonlar jurnali · {n}</span></div>'


def alerts_header_html(limit: int = 7) -> str:
    return f'<div class="bg-ph"><span class="t">Alertlar</span><span class="m">oxirgi {limit}</span></div>'


def alerts_html(events, limit: int = 7) -> str:
    if not events:
        return '<div class="bg-empty">Alert yo\'q — lenta holati normal</div>'
    rows = []
    for e in list(events)[-limit:][::-1]:
        token = SEVERITY_TOKEN.get(e.severity, "muted")
        size = (f' <span class="mm">{e.length_mm:.0f}×{e.width_mm:.0f} mm</span>'
                if e.length_mm and e.width_mm else "")
        rows.append(
            f'<div class="bg-alert-row" style="--sv:var(--bg-{token})">'
            f'<span class="sv">{SEVERITY_LABEL.get(e.severity, e.severity)}</span>'
            f'<span class="c">{html.escape(e.cls)}{size}</span>'
            f'<span class="t">{html.escape(e.ts)}</span></div>')
    return '<div class="bg-alerts">' + "".join(rows) + "</div>"


def idle_html(source: str) -> str:
    return (f'<div class="bg-idle"><span class="src">Manba: {html.escape(source)}</span>'
            f'<span>Boshlash uchun chap paneldagi Monitoring tugmasini yoqing</span></div>')


def empty_html(text: str) -> str:
    return f'<div class="bg-empty">{html.escape(text)}</div>'


def sidebar_run_html(running: bool) -> str:
    if running:
        return '<div class="bg-run on"><span class="dot"></span>ISHLAYAPTI</div>'
    return '<div class="bg-run off"><span class="dot"></span>O\'CHIQ</div>'


def log_styler(df, theme: str | None = None):
    """st.dataframe uchun pandas Styler: 'Daraja' ustuni severity rangida."""
    # Jadval mavzu almashganda qayta chizilmaydi — ikkala fonda o'qiladigan ranglar.
    # (`theme` argumenti moslik uchun qoldirilgan.)
    color_of = {SEVERITY_LABEL[k]: v for k, v in TABLE_SEVERITY_COLOR.items()}

    def _style(v):
        c = color_of.get(str(v))
        return f"color: {c}; font-weight: 700" if c else ""

    styler = df.style
    fmt = {c: f for c, f in {"Ishonch": "{:.2f}", "Uzunlik (mm)": "{:.0f}",
                             "Kenglik (mm)": "{:.0f}"}.items() if c in df.columns}
    if fmt:
        styler = styler.format(fmt, na_rep="")
    apply = getattr(styler, "map", None) or styler.applymap   # pandas < 2.1 fallback
    return apply(_style, subset=["Daraja"])
