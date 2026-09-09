# BeltGuard UI redesign — dizayn spetsifikatsiyasi

Sana: 2026-09-10 · Manba: Paper MCP review (fayl "BeltGuard UI", artboardlar
"As-is · Dark" va "Redesign · Dark") · Prompt: `docs/ui_review_prompt.md`

## 1. Review hukmi

| Qism | Hukm | Ustuvorlik | Muammo | Taklif |
|---|---|---|---|---|
| Topbar (gradient karta, 🛡️, status pill) | Redesign | P0 | Generik SaaS shablon; "xavf bormi?" savoliga javob bermaydi | Global holat chizig'i |
| KPI qatori (4 bir xil karta) | Redesign | P0 | FPS va kalibratsiya KPI emas; Kritik 26px kichik; hammasi teng og'irlikda | Kartalar olib tashlanadi, 3 raqam holat chizig'iga |
| Global holat | Yo'q | P0 | Ekran yaxlit holatni bildirmaydi | NORMAL / JIDDIY / KRITIK chizig'i |
| Sidebar (9 sozlama teng, Boshlash pastda) | Redesign | P0 | Operator uchun muhim tugma eng pastda | Boshlash + Manba tepada, qolgani expander'da |
| Emoji ikonlar | Redesign | P1 | Professional emas, tema bilan mos emas | Tipografik labellar, emoji yo'q |
| Alert chiplar (karta ichida karta) | Sayqalla | P1 | Chiziqlar tekislanmagan, vaqt o'raladi | Yassi jurnal, fixed lane'lar |
| Severity ranglari (HIGH vs MEDIUM yaqin) | Sayqalla | P1 | 4 daraja farqlanmaydi | Qizil / amber / neytral / muted |
| Idle holat (dashed box + 📷) | Sayqalla | P1 | Bo'sh, hakamlarga hech narsa demaydi | Yassi panel, manba + ko'rsatma matni |
| Video overlay banner (`!!! ... !!!`) | Sayqalla | P1 | Shovqinli | Matn soddalanadi, yangi ranglar |
| `st.dataframe` jurnali | Sayqalla | P2 | Emoji, default ko'rinish | Styler bilan rangli daraja, hairline CSS |
| Font | Sayqalla | P2 | Streamlit default | Inter / Inter Tight / JetBrains Mono + fallback |

## 2. Design brief

- **Mood:** vehicle dashboard — asbob paneli qorasi × amber LED. Chiroq semantikasi:
  qizil = KRITIK, amber = JIDDIY, neytral = KUZATUV, yashil = tizim ishlayapti.
- **Yo'nalish:** tepada bitta katta holat chizig'i, video hero, alertlar yassi jurnal,
  kartochka o'rniga hairline'lar. Bitta kuchli rang lahzasi — holat chizig'i.

### Tokenlar

| Rol | Dark | Light |
|---|---|---|
| bg | `#0f1011` | `#ffffff` |
| panel | `#17191b` | `#f3f3f1` |
| hairline | `#2a2d31` | `#dcdcd8` |
| text | `#e7e5df` | `#141516` |
| text_strong | `#ffffff` | `#000000` |
| muted | `#8b8f96` | `#5f636a` |
| amber (primary, HIGH) | `#ffb000` | `#a86400` |
| red (CRITICAL) | `#ff4438` | `#c8102e` |
| green (running) | `#3ddc84` | `#1a7f37` |
| crit_bg (holat chizig'i foni) | `#2a0d0f` | `#fdecea` |
| high_bg | `#2a2008` | `#fff4d6` |

Severity: CRITICAL = red, HIGH = amber, MEDIUM = text (neytral), INFO = muted.
OpenCV BGR: CRITICAL (56,68,255), HIGH (0,176,255), MEDIUM (223,229,231), INFO (150,143,139).

### Tipografiya

| Rol | Font | O'lcham / og'irlik |
|---|---|---|
| Holat matni | Inter Tight 700, tracking −0.02em | 36px / 40px line |
| Holat raqamlari | Inter Tight 700 | 28px |
| Body | Inter 400 | 14px |
| Panel sarlavha | Inter 500, uppercase, tracking .08em | 12px |
| Severity teg | Inter 700, uppercase, tracking .06em | 11px |
| Vaqt, mm, FPS, manba | JetBrains Mono 400/500 | 12–13px |

Fallback: `Inter, -apple-system, "Segoe UI", system-ui, sans-serif`;
`"JetBrains Mono", ui-monospace, Menlo, monospace`; `font-variant-numeric: tabular-nums`.

### Layout (1440px)

```
[Sidebar 300] | [Holat chizig'i 96px, to'liq kenglik]
              | [Jonli oqim (flex 1, padding 24/32/24/40)] | [Alertlar 424px, chap hairline]
              | [Nuqsonlar jurnali, yuqori hairline, padding 0/40/24]
```

- **Holat chizig'i:** chap — 14px chiroq nuqtasi + "BELTGUARD · LENTA HOLATI" (11px) +
  holat matni; o'ng — Kritik (red) · Jami · FPS (mono, muted). Holatlar:
  `OFF` "MONITORING O'CHIQ" (muted, panel fon) · `NORMAL` "LENTA NORMAL" (green chiroq) ·
  `HIGH` "JIDDIY SHIKAST" (amber, high_bg) · `CRITICAL` "KRITIK SHIKAST — LENTANI
  TO'XTATING" (red, crit_bg, pastki hairline red).
  Holat = oxirgi 10 s ichidagi eng yomon daraja (session eventlaridan), aks holda NORMAL.
- **Jonli oqim:** sarlavha qatori (chap "JONLI OQIM", o'ng mono meta: manba · imgsz ·
  conf), video radius 4px, ustida OpenCV banner 40px (yangi ranglar, `!!!` yo'q).
  Idle: panel fon, markazda "Manba: …" (mono) + "Boshlash uchun chap paneldagi
  tugmani yoqing" (muted).
- **Alertlar:** sarlavha ("ALERTLAR" · "oxirgi 7"), qatorlar 44px, hairline;
  lane'lar: teg 76px fixed → klass + `182×40 mm` (muted) → vaqt 64px mono o'ngda.
  Bo'sh: bitta qator "Alert yo'q — lenta holati normal".
- **Jurnal:** sarlavha "NUQSONLAR JURNALI · N" + o'ngda "CSV yuklab olish";
  `st.dataframe` + pandas Styler (Daraja rangli matn, emoji yo'q), 290px.
- **Sidebar:** Monitoring toggle kartasi (holat mono matni bilan) → Manba (mono input +
  yordam matni) → Kalibratsiya (2 ustun px/mm + natija mono) → `st.expander`
  "Kengaytirilgan sozlamalar" (Model fayli, Confidence, Inference o'lchami, Minimal
  nuqson, Alert oralig'i) → footer "BeltGuard v1.0 / Hackathon 2026 · YOLO11-seg".

## 3. Arxitektura (architect-agent tavsiyasi, Variant C)

- Yangi `ui.py`: `THEME_TOKENS`, `SEVERITY_HEX_*`, `SEVERITY_BGR`, `SEVERITY_LABEL`,
  `active_theme()`, `inject_css()`, render funksiyalari `status_bar()`, `stream_header()`,
  `alerts_html()`, `idle_html()`, `log_styler()`.
- `beltguard_dashboard.py`: sozlamalar, model, sikl, session state — mantiq o'zgarmaydi;
  `import ui`; `status_ph` topbar o'rniga; holat faqat o'zgarganda qayta chiziladi
  (`S.last_status` guard); barcha widgetlarga `key=`.
- `.streamlit/config.toml`: `primaryColor = "#ffb000"`, fonlar yangi palitraga.
- Yangi dependency yo'q. Google Fonts `@import` + system fallback (offline demo).

## 4. Tegilmaydigan qismlar

`while run:` sikli ichidagi predict / maska / `escalate` / cooldown; `CLASS_SEVERITY`,
`SIZE_ESCALATION_MM`; `SessionState`, `DefectEvent`; `cap.read()` loop-reset;
`render_table(with_download=...)` semantikasi (CSV tugmasi faqat sikl tashqarisida).

## 5. Tekshiruv

- `.venv/bin/python -m py_compile beltguard_dashboard.py ui.py`
- `.venv/bin/streamlit run beltguard_dashboard.py --server.headless true` + playwright
  screenshot: idle holat, dark va light (`?embed_options=dark_theme` / config).
- Paper mockup bilan vizual solishtirish (docs/superpowers/specs/redesign_dark.png).

## 6. Smoke-testda topilgan qo'shimcha xatolar (as-is, real brauzer)

- Topbar Streamlit header'i ostida kesilgan — `.block-container` `padding-top: 1.2rem`
  yetarli emas; yangi holat chizig'i header balandligini (≈3.5rem) hisobga olsin.
- Light mavzuda "Kalibratsiya" KPI matni deyarli ko'rinmaydi — `kpi_html` da rang
  hardcode (`#e8e8e2`). Yangi kodda barcha ranglar faqat CSS o'zgaruvchilardan.
- Sidebar'da "Monitoringni boshlash" toggle 900px balandlikda ko'rinmaydi (scroll kerak) —
  tepaga ko'chirish P0 ni tasdiqlaydi.
- Tekshiruv skripti: `tools_ui_smoke.py` (dark + light idle screenshot, st.exception tekshiradi).
