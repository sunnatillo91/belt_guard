# BeltGuard UI Redesign — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Streamlit dashboardni "vehicle dashboard" dizayniga o'tkazish: global holat chizig'i, emoji'siz tipografik UI, yassi alert jurnali, sidebar tartibi (Boshlash tepada), yangi palitra — model sikli va ma'lumot mantiqiga tegmasdan.

**Architecture:** Prezentatsiya qatlami yangi `ui.py` moduliga chiqadi (tokenlar, severity ranglari, CSS, HTML render funksiyalari, sof holat funksiyasi). `beltguard_dashboard.py` faqat sozlamalar, model, sikl va session state'ni ushlaydi va `ui` funksiyalarini chaqiradi. Holat chizig'i `st.empty()` placeholder'da faqat holat o'zgarganda qayta chiziladi.

**Tech Stack:** Python 3.11 (`.venv/`), Streamlit ≥1.36 (venv'da 1.63), pandas, OpenCV, pytest (faqat dev, `.venv` ga o'rnatiladi), Playwright (faqat smoke-test).

**Spec:** `docs/superpowers/specs/2026-09-10-ui-redesign-design.md` (mockup: `docs/superpowers/specs/redesign_dark.png`, as-is: `asis_dark.png`)

## Global Constraints

- Yangi runtime dependency yo'q: `requirements.txt` va `packages.txt` o'zgarmaydi.
- `while run:` sikli ichidagi predict / maska / `escalate` / cooldown, `CLASS_SEVERITY`, `SIZE_ESCALATION_MM`, `SessionState`, `DefectEvent` maydonlari, `cap.read()` loop-reset, `render_table(with_download=...)` semantikasi o'zgarmaydi.
- UI matnlarida emoji yo'q (faqat `st.set_page_config(page_icon="🛡️")` qoladi — brauzer tab ikonkasi).
- Dark va light ikkalasi ishlaydi; ranglar faqat CSS o'zgaruvchilardan, HTML ichida hardcode hex yo'q.
- Tokenlar (spec §2): dark bg `#0f1011` panel `#17191b` hairline `#2a2d31` text `#e7e5df` muted `#8b8f96` amber `#ffb000` red `#ff4438` green `#3ddc84` crit_bg `#2a0d0f` high_bg `#2a2008`; light bg `#ffffff` panel `#f3f3f1` hairline `#dcdcd8` text `#141516` muted `#5f636a` amber `#a86400` red `#c8102e` green `#1a7f37` crit_bg `#fdecea` high_bg `#fff4d6`.
- Severity: CRITICAL = red, HIGH = amber, MEDIUM = text, INFO = muted. OpenCV BGR: CRITICAL (56,68,255), HIGH (0,176,255), MEDIUM (223,229,231), INFO (150,143,139).
- Fontlar: Google Fonts `@import` (Inter, Inter Tight, JetBrains Mono) + system fallback.
- Matn o'zbek tilida. OpenCV `putText` (Hershey) faqat ASCII: `—` o'rniga `-`, `·` o'rniga `|`.
- Tekshiruv: `.venv/bin/python -m pytest tests -q`, `.venv/bin/python -m py_compile beltguard_dashboard.py ui.py`, `.venv/bin/python tools_ui_smoke.py <out>` (dark + light idle screenshot; `st.exception` bo'lsa exit 1).
- Commit har task oxirida (`git add` + conventional commit, o'zbekcha xabar bo'lsa ham bo'ladi).

## Xavfli joylar (Plan-agent + architect-agent xulosasi)

1. **Widget ID / holat yo'qolishi.** Streamlit widget ID'si label hash'idan — label o'zgarsa (emoji olib tashlansa) widget holati tiklanadi. Shu sababli sidebar'dagi HAR widgetga `key=` beriladi. `key="bg"` BAND (`st.session_state.bg` — SessionState). `download_button` faqat sikl tashqarisida (`with_download=True`), aks holda `DuplicateWidgetID`.
2. **`st.markdown(unsafe_allow_html=True)` Markdown tuzoqlari.** 4 bo'sh joy indent → kod bloki; HTML ichidagi bo'sh qator → HTML blok tugaydi. Shuning uchun `ui.*_html()` funksiyalari HTML'ni BIR QATORLI f-string/`"".join` bilan qaytaradi; `<style>` bloki ichida bo'sh qator bo'lishi mumkin (CSS), lekin 4+ indent qilinmaydi (2 bo'sh joy).
3. **Sikl ichida qayta chizish.** Sikl ichida faqat placeholder'lar (`status_ph`, `video_ph`, `alerts_ph`, `table_ph`) chaqiriladi; `render_status` imzo (`sig`) o'zgarganda chizadi — flicker yo'q.
4. **`cv2.putText` Hershey — faqat ASCII.** `—`, `×`, `·` OpenCV'da `?` bo'ladi → `OVERLAY_TEXT` da `-`, label'da `|`. Em dash faqat HTML'da.
5. **Kontrast.** Amber `#ffb000` va neytral `#e7e5df` fonda oq matn o'qilmaydi → `SEVERITY_TEXT_BGR` (HIGH/MEDIUM uchun qora matn). Holat chizig'ida CRITICAL fon `crit_bg` (to'q qizil tus), matn `text_strong`.
6. **`st.context.theme`** faqat skript boshida o'qiladi; Playwright'da mavzu `new_context(color_scheme=...)` orqali (smoke-test shunday qiladi).
7. **`data-testid` selektorlar** (`stSidebar`, `stExpander`, `stDataFrame`, `stDownloadButton`, `stImage`, `stHeader`) Streamlit 1.63 da tekshirilgan; chuqur ichki selektorlar yozilmaydi.
8. **`@import`** `<style>` ichida birinchi qoida bo'lishi shart; Google Fonts bloklangan bo'lsa fallback stack ishlaydi.
9. **config.toml** `borderColor`/`dataframeBorderColor` eski Streamlit'da faqat warning beradi, crash emas.
10. **CSV.** `Daraja` ustuni CSV'da endi `KRITIK/JIDDIY/KUZATUV` (avval emoji bilan edi) — mexanizm o'zgarmaydi.

---

## File Structure

| Fayl | Mas'uliyat |
|---|---|
| `ui.py` (yangi) | `THEME_TOKENS`, `SEVERITY_*`, `STATUS_TEXT`, `active_theme()`, `status_key()` (sof), `inject_css()`, `status_html()`, `stream_header_html()`, `alerts_html()`, `idle_html()`, `empty_html()`, `journal_header_html()`, `log_styler()`, `sidebar_run_html()` |
| `tests/test_ui.py` (yangi) | `ui` sof funksiyalari uchun pytest |
| `beltguard_dashboard.py` | sozlamalar (sidebar), model, sikl, session state; `ui` ni chaqiradi |
| `.streamlit/config.toml` | Streamlit tema ranglari yangi palitraga |
| `README.md` | UI bo'limi yangilanadi |
| `tools_ui_smoke.py` (mavjud) | Playwright idle screenshot — o'zgarmaydi |

---

### Task 1: `ui.py` — tokenlar, severity, holat funksiyasi (sof qism) + testlar

**Files:**
- Create: `ui.py`
- Create: `tests/test_ui.py`
- Create: `tests/__init__.py` (bo'sh)

**Interfaces:**
- Produces:
  - `THEME_TOKENS: dict[str, dict[str, str]]` — kalitlar `bg, panel, hairline, text, text_strong, muted, amber, red, green, crit_bg, high_bg, video_bg`
  - `SEVERITY_LABEL: dict[str, str]`, `SEVERITY_TOKEN: dict[str, str]` (severity → token nomi), `SEVERITY_BGR: dict[str, tuple]`, `SEVERITY_TEXT_BGR: dict[str, tuple]`, `SEVERITY_ORDER: dict[str, int]`
  - `STATUS_TEXT: dict[str, str]`, `OVERLAY_TEXT: dict[str, str]`
  - `active_theme() -> str` ("dark" | "light")
  - `status_key(running: bool, last_sev: str | None, last_sev_ts: float, now: float, hold_s: float = 5.0) -> str` → `"OFF" | "NORMAL" | "MEDIUM" | "HIGH" | "CRITICAL"`

- [ ] **Step 1: pytest'ni dev muhitga o'rnat**

```bash
uv pip install -q --python .venv/bin/python pytest
```

- [ ] **Step 2: Yiqiladigan testni yoz** — `tests/__init__.py` bo'sh, `tests/test_ui.py`:

```python
import ui


def test_tokens_dark_light_same_keys():
    assert set(ui.THEME_TOKENS["dark"]) == set(ui.THEME_TOKENS["light"])
    for k in ("bg", "panel", "hairline", "text", "muted", "amber", "red", "green",
              "crit_bg", "high_bg", "video_bg"):
        assert k in ui.THEME_TOKENS["dark"]


def test_severity_maps_cover_all_levels():
    for sev in ("CRITICAL", "HIGH", "MEDIUM", "INFO"):
        assert sev in ui.SEVERITY_LABEL
        assert ui.SEVERITY_TOKEN[sev] in ui.THEME_TOKENS["dark"]
        assert len(ui.SEVERITY_BGR[sev]) == 3
        assert len(ui.SEVERITY_TEXT_BGR[sev]) == 3


def test_status_key_off_when_not_running():
    assert ui.status_key(False, "CRITICAL", 100.0, 101.0) == "OFF"


def test_status_key_normal_without_events():
    assert ui.status_key(True, None, 0.0, 50.0) == "NORMAL"


def test_status_key_holds_worst_for_window():
    assert ui.status_key(True, "CRITICAL", 100.0, 103.0) == "CRITICAL"
    assert ui.status_key(True, "HIGH", 100.0, 104.9) == "HIGH"
    assert ui.status_key(True, "MEDIUM", 100.0, 101.0) == "MEDIUM"


def test_status_key_returns_normal_after_window():
    assert ui.status_key(True, "CRITICAL", 100.0, 106.0) == "NORMAL"
    assert ui.status_key(True, "CRITICAL", 100.0, 103.0, hold_s=2.0) == "NORMAL"


def test_status_key_info_is_normal():
    assert ui.status_key(True, "INFO", 100.0, 101.0) == "NORMAL"
```

- [ ] **Step 3: Testni ishga tushir — yiqilishi kerak**

Run: `.venv/bin/python -m pytest tests -q`
Expected: `ModuleNotFoundError: No module named 'ui'`

- [ ] **Step 4: `ui.py` ning sof qismini yoz**

```python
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
```

- [ ] **Step 5: Testni ishga tushir — o'tishi kerak**

Run: `.venv/bin/python -m pytest tests -q`
Expected: `7 passed`

- [ ] **Step 6: Commit**

```bash
git add ui.py tests/__init__.py tests/test_ui.py
git commit -m "feat(ui): ui.py — mavzu tokenlari, severity ranglari, status_key"
```

---

### Task 2: `ui.py` — CSS va HTML render funksiyalari + testlar

**Files:**
- Modify: `ui.py` (Task 1 dan davom)
- Modify: `tests/test_ui.py`

**Interfaces:**
- Consumes: Task 1 dagi `THEME_TOKENS`, `SEVERITY_*`, `STATUS_TEXT`, `active_theme()`
- Produces:
  - `inject_css(theme: str) -> None` — `st.markdown` orqali `<style>` yozadi
  - `status_html(key: str, n_total: int, n_crit: int, fps: float) -> str`
  - `stream_header_html(source: str, imgsz: int, conf: float) -> str`
  - `alerts_html(events, limit: int = 7) -> str` — `events` elementlari `.severity, .cls, .length_mm, .width_mm, .ts` ga ega
  - `idle_html(source: str) -> str`
  - `empty_html(text: str) -> str`
  - `journal_header_html(n: int) -> str`
  - `sidebar_run_html(running: bool) -> str`
  - `log_styler(df)` — pandas Styler (Daraja ustuni rangli)

- [ ] **Step 1: Yiqiladigan testlarni qo'sh** (`tests/test_ui.py` oxiriga):

```python
from dataclasses import dataclass


@dataclass
class _Ev:
    ts: str
    cls: str
    severity: str
    conf: float
    length_mm: float | None
    width_mm: float | None
    frame_idx: int


EMOJI = "🛡️📹🚨📋⚙️📏⛔⚠️👁ℹ️✅📷⬇️▶️⏸"


def _no_emoji(s: str) -> bool:
    return not any(ch in s for ch in EMOJI)


def test_status_html_texts_and_numbers():
    h = ui.status_html("CRITICAL", n_total=12, n_crit=2, fps=14.23)
    assert "KRITIK SHIKAST" in h and "bg-status crit" in h
    assert ">2<" in h and ">12<" in h and "14.2" in h
    assert _no_emoji(h)
    assert "bg-status off" in ui.status_html("OFF", 0, 0, 0.0)
    assert "LENTA NORMAL" in ui.status_html("NORMAL", 0, 0, 0.0)


def test_alerts_html_rows_and_empty():
    evs = [_Ev("14:32:07", "tear", "CRITICAL", 0.87, 182.0, 40.0, 1842),
           _Ev("14:30:12", "impact damage", "HIGH", 0.71, 95.0, 60.0, 1312),
           _Ev("14:28:40", "scratch", "MEDIUM", 0.62, None, None, 900)]
    h = ui.alerts_html(evs)
    assert h.count("bg-alert-row") == 3
    assert "KRITIK" in h and "JIDDIY" in h and "KUZATUV" in h
    assert "182×40 mm" in h and "14:32:07" in h
    assert "--sv:var(--bg-red)" in h
    assert _no_emoji(h)
    # eng yangisi birinchi
    assert h.index("14:32:07") < h.index("14:28:40")
    assert "Alert yo'q" in ui.alerts_html([])


def test_alerts_html_limits_and_escapes():
    evs = [_Ev("00:00:0%d" % i, "<b>x</b>", "INFO", 0.5, None, None, i) for i in range(10)]
    h = ui.alerts_html(evs, limit=7)
    assert h.count("bg-alert-row") == 7
    assert "<b>x</b>" not in h and "&lt;b&gt;" in h


def test_idle_and_headers_have_no_emoji():
    assert "demo/demo.mp4" in ui.idle_html("demo/demo.mp4")
    assert _no_emoji(ui.idle_html("0"))
    assert "JONLI OQIM" in ui.stream_header_html("0", 960, 0.5).upper()
    assert "12" in ui.journal_header_html(12)
    assert "ISHLAYAPTI" in ui.sidebar_run_html(True)
    assert "O'CHIQ" in ui.sidebar_run_html(False)


def test_log_styler_colors_daraja(monkeypatch):
    import pandas as pd
    df = pd.DataFrame({"Daraja": ["KRITIK", "JIDDIY", "KUZATUV"], "Klass": ["a", "b", "c"]})
    styler = ui.log_styler(df, theme="dark")
    rendered = styler.to_html()
    assert ui.THEME_TOKENS["dark"]["red"] in rendered
    assert ui.THEME_TOKENS["dark"]["amber"] in rendered


def test_inject_css_writes_style(monkeypatch):
    captured = {}
    monkeypatch.setattr(ui.st, "markdown", lambda s, **kw: captured.setdefault("css", s))
    ui.inject_css("light")
    css = captured["css"]
    assert "<style>" in css and "--bg-red: #c8102e" in css
    assert "fonts.googleapis.com" in css and "JetBrains Mono" in css
```

- [ ] **Step 2: Testni ishga tushir — yiqilishi kerak**

Run: `.venv/bin/python -m pytest tests -q`
Expected: `AttributeError: module 'ui' has no attribute 'status_html'` (va boshqalar)

- [ ] **Step 3: CSS va render funksiyalarini `ui.py` ga qo'sh** (fayl oxiriga):

```python
# ---------------------------------------------------------------- CSS

FONT_IMPORT = ("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700"
               "&family=Inter+Tight:wght@700&family=JetBrains+Mono:wght@400;500&display=swap")


def inject_css(theme: str) -> None:
    T = THEME_TOKENS[theme]
    vars_css = "\n".join(f"  --bg-{k.replace('_', '-')}: {v};" for k, v in T.items())
    st.markdown(f"""
<style>
@import url('{FONT_IMPORT}');
:root {{
{vars_css}
  --bg-font: "Inter", -apple-system, "Segoe UI", system-ui, sans-serif;
  --bg-font-display: "Inter Tight", "Inter", -apple-system, system-ui, sans-serif;
  --bg-mono: "JetBrains Mono", ui-monospace, Menlo, Consolas, monospace;
}}

/* ---- Streamlit karkasi ---- */
.stApp {{ background: var(--bg-bg); color: var(--bg-text); font-family: var(--bg-font); }}
header[data-testid="stHeader"] {{ background: var(--bg-bg); }}
footer {{ visibility: hidden; height: 0; }}
.block-container {{ padding-top: 3.6rem; padding-bottom: 2rem; max-width: 1500px; }}
.stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button,
.stApp [data-testid="stMarkdownContainer"] {{ font-family: var(--bg-font); }}
.stApp input, .stApp [data-testid="stNumberInput"] input {{ font-family: var(--bg-mono); }}
div[data-testid="stImage"] img {{ border-radius: 4px; }}

/* ---- sidebar ---- */
section[data-testid="stSidebar"] {{ background: var(--bg-panel); border-right: 1px solid var(--bg-hairline); }}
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
.bg-status .left {{ display: flex; align-items: center; gap: 20px; min-width: 0; }}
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
.bg-alert-row {{ display: flex; align-items: center; gap: 12px; height: 44px; border-top: 1px solid var(--bg-hairline);
  font-size: 14px; color: var(--bg-text); }}
.bg-alert-row:last-child {{ border-bottom: 1px solid var(--bg-hairline); }}
.bg-alert-row .sv {{ width: 76px; flex-shrink: 0; font-size: 11px; font-weight: 700; text-transform: uppercase;
  letter-spacing: .06em; color: var(--sv); }}
.bg-alert-row .c {{ flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.bg-alert-row .c .mm {{ color: var(--bg-muted); }}
.bg-alert-row .t {{ width: 64px; flex-shrink: 0; text-align: right; font-family: var(--bg-mono); font-size: 12px;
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


def status_html(key: str, n_total: int, n_crit: int, fps: float) -> str:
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
        f'</div></div>')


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
    T = THEME_TOKENS[theme or active_theme()]
    color_of = {SEVERITY_LABEL[s]: T[SEVERITY_TOKEN[s]] for s in SEVERITY_LABEL}

    def _style(v):
        c = color_of.get(str(v))
        return f"color: {c}; font-weight: 700" if c else ""

    styler = df.style
    apply = getattr(styler, "map", None) or styler.applymap   # pandas < 2.1 fallback
    return apply(_style, subset=["Daraja"])
```

- [ ] **Step 4: Testni ishga tushir — o'tishi kerak**

Run: `.venv/bin/python -m pytest tests -q`
Expected: `13 passed`

- [ ] **Step 5: Commit**

```bash
git add ui.py tests/test_ui.py
git commit -m "feat(ui): CSS, holat chizig'i, alert jurnali va idle render funksiyalari"
```

---

### Task 3: `beltguard_dashboard.py` — `ui` ga o'tish, sidebar tartibi, holat chizig'i, sikl

**Files:**
- Modify: `beltguard_dashboard.py` (butun UI qismi; sikl mantiqi o'zgarmaydi)
- Modify: `.streamlit/config.toml`

**Interfaces:**
- Consumes: Task 1–2 dagi barcha `ui.*` funksiyalari va konstantalar
- Produces: ishlaydigan dashboard (idle holat brauzerda, sikl `py_compile` bilan)

- [ ] **Step 1: Konstantalar va eski CSS'ni olib tashla**

`beltguard_dashboard.py` da:
- `import streamlit as st` dan keyin `import ui` qo'sh.
- `SEVERITY_ORDER`, `SEVERITY_HEX_DARK`, `SEVERITY_HEX_LIGHT`, `SEVERITY_BGR`, `SEVERITY_LABEL`, `SEVERITY_ICON`, `THEME_TOKENS`, `active_theme()` ta'riflarini o'chir. `CLASS_SEVERITY` va `SIZE_ESCALATION_MM` qoladi.
- `SEVERITY_ORDER` ishlatilgan joyda `ui.SEVERITY_ORDER`, `SEVERITY_BGR` → `ui.SEVERITY_BGR`.
- "UI: mavzu/CSS" bo'limini (`THEME = active_theme()` dan `</style>` gacha) quyidagiga almashtir:

```python
# ---------------------------------------------------------------- UI: mavzu/CSS

st.set_page_config(page_title="BeltGuard", page_icon="🛡️", layout="wide",
                   initial_sidebar_state="expanded")
THEME = ui.active_theme()
ui.inject_css(THEME)
```

- `topbar()`, `kpi_html()`, `alerts_html()` funksiyalarini o'chir (ular `ui` da).

- [ ] **Step 2: Sidebar'ni qayta tartibla** — `with st.sidebar:` blokini to'liq almashtir:

```python
with st.sidebar:
    run = st.toggle("Monitoring", value=False, key="run")
    st.markdown(ui.sidebar_run_html(run), unsafe_allow_html=True)

    st.markdown('<div class="bg-label">Manba</div>', unsafe_allow_html=True)
    source = st.text_input("Manba", "demo/demo.mp4", key="source", label_visibility="collapsed",
                           help="0 = veb-kamera · video fayl yo'li · IP kamera URL")

    st.markdown('<div class="bg-label">Kalibratsiya · px → mm</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    belt_px = c1.number_input("Kadrda, px", 0, 4000, 640, key="belt_px")
    belt_mm = c2.number_input("Real, mm", 0, 3000, 421, key="belt_mm")
    mm_per_px = (belt_mm / belt_px) if belt_px > 0 and belt_mm > 0 else None
    st.markdown(f'<div class="bg-mono">{"1 px = %.3f mm" % mm_per_px if mm_per_px else "kalibratsiya kiritilmagan"}</div>',
                unsafe_allow_html=True)

    with st.expander("Kengaytirilgan sozlamalar", expanded=False):
        model_path = st.text_input("Model fayli", MODEL_PATH_DEFAULT, key="model_path")
        conf_th = st.slider("Confidence chegarasi", 0.10, 0.90, 0.50, 0.05, key="conf",
                            help="F1-Confidence egri chizig'i bo'yicha optimal ≈ 0.40")
        imgsz = st.select_slider("Inference o'lchami", [480, 640, 960], value=960, key="imgsz",
                                 help="Model qaysi o'lchamda o'qitilgan bo'lsa, o'shani tanlang")
        min_area_pct = st.slider("Minimal nuqson o'lchami (kadr %)", 0.0, 2.0, 0.0, 0.05, key="min_area",
                                 help="Bundan kichik maskalar chang/dog' deb hisoblanadi. "
                                      "Chang ko'p bo'lsa 0.3–0.5 qiling.")
        alert_cooldown = st.number_input("Bir klass uchun alert oralig'i (s)", 1, 120, 10, key="cooldown")

    st.markdown('<div class="bg-foot">BeltGuard v1.0<br>Hackathon 2026 · YOLO11-seg</div>',
                unsafe_allow_html=True)
```

- [ ] **Step 3: Layout blokini almashtir** — `topbar(run)` dan `dl_ph = st.empty()` gacha:

```python
if "bg" not in st.session_state:
    st.session_state.bg = SessionState()
S: SessionState = st.session_state.bg

status_ph = st.empty()

col_video, col_side = st.columns([2.2, 1], gap="large")
with col_video:
    st.markdown(ui.stream_header_html(source.strip(), imgsz, conf_th), unsafe_allow_html=True)
    video_ph = st.empty()
with col_side:
    st.markdown(ui.alerts_header_html(), unsafe_allow_html=True)
    alerts_ph = st.empty()

st.markdown('<div class="bg-journal"></div>', unsafe_allow_html=True)
jh_col, dl_col = st.columns([4, 1])
journal_ph = jh_col.empty()
dl_ph = dl_col.empty()
table_ph = st.empty()


def render_status(running: bool, force: bool = False):
    """Holat chizig'i faqat holat/raqamlar o'zgarganda qayta chiziladi (flicker yo'q)."""
    key = ui.status_key(running, S.last_sev, S.last_sev_ts, time.time())
    fps = sum(S.fps_hist) / len(S.fps_hist) if S.fps_hist else 0.0
    n_crit = sum(1 for e in S.events if e.severity == "CRITICAL")
    sig = (key, len(S.events), n_crit, round(fps))
    if force or sig != S.last_status_sig:
        S.last_status_sig = sig
        status_ph.markdown(ui.status_html(key, len(S.events), n_crit, fps), unsafe_allow_html=True)
```

`SessionState` dataclass'ga uchta maydon qo'sh (DefectEvent o'zgarmaydi):

```python
@dataclass
class SessionState:
    events: list = field(default_factory=list)
    last_alert_key: dict = field(default_factory=dict)
    fps_hist: deque = field(default_factory=lambda: deque(maxlen=30))
    last_sev: str | None = None      # oxirgi kadrdagi eng yomon daraja
    last_sev_ts: float = 0.0         # uning vaqti (epoch)
    last_status_sig: tuple = ()      # holat chizig'i oxirgi chizilgan imzo
```

- [ ] **Step 4: `render_table` va `render_idle` ni yangila**

```python
def render_table(with_download=False):
    # CSV tugmasi faqat sikl tashqarisida chiziladi — bitta ishga tushishda
    # ikki marta chizilsa Streamlit ID to'qnashuvi beradi.
    df = pd.DataFrame([e.__dict__ for e in S.events])
    journal_ph.markdown(ui.journal_header_html(len(df)), unsafe_allow_html=True)
    if df.empty:
        table_ph.markdown(ui.empty_html("Hozircha nuqson qayd etilmagan"), unsafe_allow_html=True)
        return
    df = df.rename(columns={"ts": "Vaqt", "cls": "Klass", "severity": "Daraja",
                            "conf": "Ishonch", "length_mm": "Uzunlik (mm)",
                            "width_mm": "Kenglik (mm)", "frame_idx": "Kadr"})
    df["Daraja"] = df["Daraja"].map(lambda s: ui.SEVERITY_LABEL.get(s, s))
    table_ph.dataframe(ui.log_styler(df.iloc[::-1], THEME), width="stretch", height=290,
                       hide_index=True,
                       column_config={
                           "Ishonch": st.column_config.NumberColumn(format="%.2f"),
                           "Uzunlik (mm)": st.column_config.NumberColumn(format="%.0f"),
                           "Kenglik (mm)": st.column_config.NumberColumn(format="%.0f"),
                       })
    if with_download:
        dl_ph.download_button("CSV yuklab olish", df.to_csv(index=False).encode(),
                              "beltguard_defects.csv", "text/csv", key="csv_dl")


def render_idle():
    render_status(False, force=True)
    video_ph.markdown(ui.idle_html(source.strip()), unsafe_allow_html=True)
    alerts_ph.markdown(ui.alerts_html(S.events), unsafe_allow_html=True)
    render_table(with_download=True)
```

- [ ] **Step 5: Sikl ichidagi UI chaqiruvlarini yangila** (predict/maska/escalate mantiqi o'zgarmaydi)

`model = load_model(model_path)` dan oldin `render_status(True, force=True)` qo'sh.

Label chizish qismida rang va matn:

```python
            color = ui.SEVERITY_BGR.get(sev, (255, 255, 255))
            ...
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            cv2.rectangle(annotated, (x1, max(0, y1 - th - 14)),
                          (x1 + tw + 8, max(th + 4, y1 - 2)), color, -1)
            cv2.putText(annotated, label, (x1 + 4, max(th, y1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, ui.SEVERITY_TEXT_BGR.get(sev, (255, 255, 255)), 2)
```

Banner blokini almashtir:

```python
    if frame_severities:
        worst = max(frame_severities, key=lambda s: ui.SEVERITY_ORDER[s])
        S.last_sev, S.last_sev_ts = worst, time.time()
        bc = ui.SEVERITY_BGR.get(worst, (255, 255, 255))
        cv2.rectangle(annotated, (0, 0), (annotated.shape[1], 40), bc, -1)
        cv2.putText(annotated, ui.OVERLAY_TEXT[worst], (16, 28), cv2.FONT_HERSHEY_SIMPLEX,
                    0.75, ui.SEVERITY_TEXT_BGR.get(worst, (255, 255, 255)), 2)
```

Kadr chizilgandan keyingi KPI/alert bloki:

```python
    video_ph.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB),
                   channels="RGB", width="stretch")
    render_status(True)
    alerts_ph.markdown(ui.alerts_html(S.events), unsafe_allow_html=True)
```

(`fps_now`/`n_crit` hisoblari `render_status` ichida — eski qatorlar o'chiriladi.)

- [ ] **Step 6: `.streamlit/config.toml` ni yangila**

```toml
# BeltGuard Streamlit mavzusi — "vehicle dashboard" palitra (spec: docs/superpowers/specs)
# Mavzu almashtirish: yuqori o'ng burchakdagi ☰ menyu -> Settings -> Appearance

[theme]
primaryColor = "#ffb000"
font = "sans serif"

[theme.light]
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f3f3f1"
textColor = "#141516"
primaryColor = "#a86400"
borderColor = "#dcdcd8"
dataframeBorderColor = "#dcdcd8"

[theme.dark]
backgroundColor = "#0f1011"
secondaryBackgroundColor = "#17191b"
textColor = "#e7e5df"
primaryColor = "#ffb000"
borderColor = "#2a2d31"
dataframeBorderColor = "#2a2d31"

[server]
maxUploadSize = 500

[browser]
gatherUsageStats = false
```

- [ ] **Step 7: Kompilyatsiya va test**

Run: `.venv/bin/python -m py_compile beltguard_dashboard.py ui.py && .venv/bin/python -m pytest tests -q`
Expected: xatosiz, `13 passed`

Run: `grep -nE "🛡️|📹|🚨|📋|⚙️|📏|⛔|⚠️|👁|ℹ️|✅|📷|⬇️|▶️|⏸" beltguard_dashboard.py ui.py`
Expected: faqat `page_icon="🛡️"` qatori

- [ ] **Step 8: Smoke-test (idle, dark + light)**

Run: `.venv/bin/python tools_ui_smoke.py /tmp/bg_smoke && echo SMOKE_OK`
Expected: `SMOKE_OK`; `/tmp/bg_smoke/idle_dark.png` va `idle_light.png` ni Read bilan ko'r va tekshir:
  - holat chizig'i "MONITORING O'CHIQ" tepada, header ostida kesilmagan;
  - sidebar tepasida Monitoring toggle + "O'CHIQ", Manba, Kalibratsiya, yig'ilgan "Kengaytirilgan sozlamalar";
  - hech qanday emoji yo'q; light'da barcha matn o'qiladi (kalibratsiya qatori ham);
  - `st.exception` yo'q.
  Kesilish/ko'rinmaslik bo'lsa `ui.inject_css` dagi `.block-container` padding yoki ranglarni to'g'rila va qayta ishga tushir.

- [ ] **Step 9: Commit**

```bash
git add beltguard_dashboard.py .streamlit/config.toml
git commit -m "feat(ui): dashboard yangi dizaynga o'tdi — holat chizig'i, sidebar tartibi, emoji'siz UI"
```

---

### Task 4: README va yakuniy tekshiruv

**Files:**
- Modify: `README.md` ("Ishga tushirish" bo'limidagi mavzu izohi va "Loyiha tarkibi")
- Modify: `.gitignore` (`ui_smoke_out/` qo'sh)

- [ ] **Step 1: README ni yangila**

"Loyiha tarkibi" jadvaliga qo'sh:

```
ui.py                            UI qatlami: mavzu tokenlari, CSS, HTML render (spec: docs/superpowers/specs)
tools_ui_smoke.py                UI smoke-test: idle holat screenshot (dark/light), .venv + playwright
tests/test_ui.py                 ui.py testlari (pytest)
```

"Ishga tushirish" ostidagi mavzu qatorini almashtir:

```
Mavzu (light/dark): yuqori o'ng burchakdagi ☰ menyu → Settings → Appearance.
Dizayn: "vehicle dashboard" — tepadagi holat chizig'i lentaning hozirgi holatini
(NORMAL / JIDDIY / KRITIK) bir qarashda ko'rsatadi; sozlamalar chap panelda,
kengaytirilganlari "Kengaytirilgan sozlamalar" ostida.
```

- [ ] **Step 2: `.gitignore` ga qo'sh**

```
# UI smoke-test natijalari
ui_smoke_out/
```

- [ ] **Step 3: Yakuniy tekshiruv**

Run: `.venv/bin/python -m pytest tests -q && .venv/bin/python -m py_compile beltguard_dashboard.py ui.py && .venv/bin/python tools_ui_smoke.py /tmp/bg_smoke_final && echo ALL_OK`
Expected: `ALL_OK`

- [ ] **Step 4: Commit**

```bash
git add README.md .gitignore
git commit -m "docs: README — yangi UI va smoke-test izohi"
```
