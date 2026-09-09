# BeltGuard UI — Paper MCP orqali review prompt

Quyidagi promptni Paper MCP ulangan Claude sessiyasiga yuboring. U hozirgi dashboardni
Paper'da qayta chizadi, senior dizayner sifatida baholaydi va qaysi qismlarni
redesign qilish kerakligini ustuvorlik bilan chiqaradi.

---

## PROMPT

Sen senior product-dizaynersan. Sanoat monitoring tizimlari (SCADA, CCTV, sifat nazorati)
UI'sida tajribang bor. Paper MCP orqali **BeltGuard** dashboardini review qilasan.

### 1. Kontekst

- **Mahsulot:** BeltGuard — konchilik konveyer lentasidagi shikastni (yirtiq, teshik, zarba)
  YOLO11-seg bilan real vaqtda topadi, o'lchamini **mm** da hisoblaydi va xavflilik
  darajasini beradi: `KRITIK / JIDDIY / KUZATUV / MA'LUMOT`.
- **Stack:** Streamlit (`beltguard_dashboard.py`), bitta sahifa, `layout="wide"`,
  chap sidebar. Custom CSS `st.markdown(unsafe_allow_html=True)` orqali. Jadval —
  `st.dataframe`. Video — `st.image` (OpenCV kadr, ustida maska va label chizilgan).
- **Auditoriya:** (a) hakamlar — 3 daqiqalik demo, birinchi taassurot muhim;
  (b) operator — 8 soatlik smena, ekranga uzoqdan qaraydi, faqat "hozir xavf bormi?"
  degan savolga javob kerak.
- **Mavzu:** dark (default) va light — ikkalasi ham ishlashi shart.

### 2. Hozirgi ekran tuzilishi (as-is)

Yuqoridan pastga, 1440px kenglik:

1. **Topbar** — gradient kartochka: 🛡️ logo emoji, "BeltGuard" (20px/700),
   sub-sarlavha (12.5px muted), o'ngda status pill: yashil "MONITORING ISHLAYAPTI"
   (pulsatsiya nuqta) yoki kulrang "⏸ TO'XTATILGAN".
2. **KPI qatori** — 4 ta bir xil kartochka (12px uppercase label + 26px qiymat):
   `Model tezligi (FPS)` · `Jami nuqsonlar` · `Kritik` (qizil bo'ladi) · `Kalibratsiya`
   (`1 px = 0.658 mm` matni, 17px).
3. **Asosiy zona** — 2 ustun `[2.1 : 1]`:
   - chap: "📹 JONLI OQIM" label + video (idle holatda dashed ramka, 📷 emoji,
     "Monitoring o'chiq — boshlash uchun chap paneldagi ▶️ tugmani yoqing")
   - o'ng: "🚨 OXIRGI ALERTLAR" label + oxirgi 7 ta alert chip
     (chap 4px rangli chiziq, icon, DARAJA, klass + `182×40 mm`, o'ngda vaqt),
     bo'sh bo'lsa "✅ Alert yo'q — lenta holati normal".
4. **"📋 NUQSONLAR JURNALI"** — `st.dataframe` (Vaqt, Klass, Daraja, Ishonch,
   Uzunlik mm, Kenglik mm, Kadr), 290px, pastida "⬇️ CSV hisobot" tugmasi.
5. **Sidebar** — "⚙️ Sozlamalar": Model fayli (text), Manba (text), Confidence
   slider, Inference o'lchami select_slider; divider; "📏 Kalibratsiya": 2 ta
   number_input + yashil success; divider; Minimal nuqson slider, alert oralig'i
   number_input, **▶️ Monitoringni boshlash** toggle; "BeltGuard v1.0 · Hackathon 2026".

Video ustida (OpenCV): eng yomon daraja bo'yicha 44px to'liq kenglikdagi rangli banner
(`!!! KRITIK SHIKAST - LENTANI TO'XTATING !!!`), har maska uchun rangli kontur,
35% fill va `class 0.87 | 182mm` label.

### 3. Hozirgi tokenlar

```
dark:  bg #1a1a19  surface #232322  surface2 #202020  border #33332f
       text #e8e8e2  strong #fff  muted #8a8a83  label #c3c2b7  good #0ca30c
light: bg #f7f7f4  surface #ffffff  surface2 #f4f4f1  border #dedcd4
       text #1f1f1d  muted #6e6e66  label #4a4a44  good #0a7d0a
severity dark:  CRITICAL #d03b3b  HIGH #ec835a  MEDIUM #fab219  INFO #8a8a83
severity light: CRITICAL #b32020  HIGH #c2551f  MEDIUM #9a6a00  INFO #6b6b64
primary (Streamlit): #3987e5     font: sans serif (Streamlit default)
radius: topbar 14, kpi 12, alert 10   spacing: 12/16px
```

### 4. Vazifa

**A. As-is rekonstruksiya.** Paper'da yangi fayl "BeltGuard UI" och. 1440×900 dark
artboard "As-is · Dark" yarat va yuqoridagi ekranni tokenlar bilan aniq qayta chiz
(sidebar ham). Real ma'lumot bilan to'ldir: FPS 14.2, jami 12, kritik 2, 5 ta alert
(2 KRITIK tear 182×40 mm, 1 JIDDIY impact damage 95×60 mm, 2 KUZATUV scratch),
jadvalda 6 qator. Ikkinchi artboard "As-is · Idle" — hech narsa yo'q holat.

**B. Kritika.** Screenshot ol va har bir qismni quyidagi mezonlar bo'yicha bahola:

| Mezon | Savol |
|---|---|
| Birinchi qarash | 3 metrdan qarab 1 soniyada "xavf bormi?" ko'rinadimi? |
| Ierarxiya | Nima eng muhim? Video? Kritik soni? Alert? Hozir hammasi teng og'irlikda emasmi? |
| Severity semantikasi | 4 daraja rangi bir-biridan darhol farqlanadimi? Light'da ham? |
| Typografiya | Sarlavha/label/qiymat kontrasti yetarlimi? 12px uppercase labellar juda mayda emasmi? |
| Bo'shliq va zichlik | Kartochka ichida kartochka yo'qmi? Ortiqcha border/gradient bormi? |
| Emoji | 🛡️📹🚨📋⚙️📏 emojilar professional ko'rinishga xalaqit beradimi? |
| Idle holat | "Monitoring o'chiq" ekrani hakamlarga nima demoqchi? Bo'sh joy ko'p emasmi? |
| Sidebar | 9 ta sozlama bir xil og'irlikda — operator uchun nimasi kerak, nimasi "developer"niki? |
| Jadval | `st.dataframe` default ko'rinishi dashboard bilan mos keladimi? |
| Brend | Topbar gradient + pill — 2019 SaaS shablonimi yoki o'ziga xosmi? |
| Video overlay | Banner + label ranglari UI ranglariga mos keladimi? |

**C. Hukm jadvali.** Har bir qism uchun:

```
| Qism | Hukm (Qoldir / Sayqalla / Redesign) | Ustuvorlik (P0/P1/P2) | Muammo | Taklif |
```

P0 — demo taassurotiga to'g'ridan-to'g'ri ta'sir qiladi; P1 — operator UX;
P2 — kosmetika.

**D. Redesign mockup.** Uchinchi artboard "Redesign · Dark" va to'rtinchi
"Redesign · Light". Talablar:

- Design brief: mood (industrial/vehicle dashboard/terminal yo'nalishidan tanla,
  "dark navy × neon" SaaS klishesidan qoch), 6 ta rang, type scale.
- Video — hero, qolgan hamma narsa unga xizmat qiladi.
- Global holat ko'rsatkichi: butun ekran darhol "NORMAL / KRITIK" ekanini bildirsin.
- Severity ranglari: 4 ta daraja, ikkala mavzuda WCAG AA.
- Emoji o'rniga SVG ikon yoki umuman ikonsiz typografik label.
- Sidebar: "Boshlash" + Manba tepada, qolgani "Kengaytirilgan" guruhga.
- Streamlit cheklovlarini hisobga ol: widgetlar sidebar'da, jadval `st.dataframe`
  (faqat CSS bilan sayqallanadi), custom HTML faqat statik bloklarda.

**E. Eksport.** Redesign artboard uchun `get_computed_styles` / `get_jsx` orqali:
CSS o'zgaruvchilar ro'yxati (dark + light), type scale, spacing, har bir blok
uchun HTML/CSS skeleti. Bu `beltguard_dashboard.py` dagi `THEME_TOKENS` va
`<style>` blokiga to'g'ridan-to'g'ri ko'chiriladi.

### 5. Cheklovlar

- Yangi npm/pip dependency yo'q — faqat Streamlit + CSS.
- OpenCV overlay ranglari (BGR) UI severity ranglariga mos bo'lsin.
- Light va dark ikkalasi ham to'liq ishlashi shart — `st.context.theme` orqali
  aniqlanadi.
- Matn o'zbek tilida qoladi.
- Node ID larni chatda ko'rsatma; ish tugagach `finish_working_on_nodes` chaqir.

### 6. Chiqish formati

1. Design brief (mood, palette, type)
2. Hukm jadvali (C)
3. Screenshotlar: as-is va redesign, dark va light
4. Eksport tokenlari (E) — kod bloklarida
5. Implementatsiya tartibi: P0 → P1 → P2, har biri uchun `beltguard_dashboard.py`
   dagi qaysi funksiya/blok o'zgarishini ko'rsat
