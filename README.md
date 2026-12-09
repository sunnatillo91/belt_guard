# 🛡️ BeltGuard — konveyer lentasidagi shikastni real vaqtda aniqlash

Konchilik konveyer lentasidagi nuqsonlarni deep learning yordamida topadigan va ularning
**millimetrdagi real o'lchamini** hisoblab, xavflilik darajasini beradigan tizim.

Javob "nuqson bor" emas — **"182 mm uzunlikdagi yirtiq, KRITIK, lentani to'xtating"**.

## Nima ishlaydi

| Bosqich | Izoh |
|---|---|
| Kadr olish | Kamera oqimi, telefon kamerasi (IP Webcam) yoki video fayl |
| Segmentatsiya | YOLO11-seg har nuqson uchun piksel maskasi qaytaradi |
| Geometriya | `minAreaRect` orqali nuqsonning uzunlik/kengligi |
| Kalibratsiya | Lenta kengligi orqali piksel → millimetr |
| Qaror | Klass + o'lcham → xavflilik darajasi, alert, CSV jurnal |

**Nega ramka emas, segmentatsiya:** yirtiq — uzun, ingichka va egri chiziq. To'g'ri to'rtburchak
ramkaga o'ralganda maydonning katta qismi sog'lom lentaga tegishli bo'ladi va o'lcham buziladi.
Maska esa aniq konturni beradi — qiya yirtiqda ham o'lcham to'g'ri chiqadi.

## Natijalar

`models/best960.pt` — YOLO11s-seg (10.07M parametr), 640 px da 100 epoch + 960 px da 40 epoch
fine-tune (Colab T4) · valid to'plami (185 rasm, 493 obyekt):

| Metrika | Qiymat |
|---|---|
| Segment mAP@50 | **0.779** |
| Segment mAP@50-95 | 0.409 |
| Box mAP@50 | 0.834 |
| Box mAP@50-95 | 0.537 |
| Precision / Recall (box) | 0.824 / 0.820 |
| Inference (T4) | 16.6 ms/kadr |

Klasslar bo'yicha box mAP@50: Hole 0.995, impact damage 0.984, patch work 0.936, Roller 0.890,
Tear 0.831, Human 0.816, Other Objects 0.735, **Puncture 0.481** (eng zaif klass).

Hali o'lchanmagan: test to'plami (92 rasm), stendda mm o'lchov xatosi (o'lchagich bilan),
soatiga yolg'on signal soni.

## Ishga tushirish

```bash
pip install -r requirements.txt
streamlit run beltguard_dashboard.py
pytest -q tests    # core.py va ui.py unit testlari
# e2e (Playwright): brauzerda dashboard — idle, kalibratsiya, mavzu almashish, xatolar, monitoring, CSV
pip install pytest playwright && python -m playwright install chromium
pytest -q tests_e2e
```

Brauzerda: http://localhost:8501

Yon paneldagi **Manba** maydoni:

| Qiymat | Nima |
|---|---|
| `0` | Noutbuk veb-kamerasi |
| `test_video.mp4` | Video fayl |
| `http://192.168.1.50:8080/video` | Telefon kamerasi (Android · IP Webcam ilovasi) |

Video faylni yon paneldagi **Yoki video yuklang** orqali ham berish mumkin (Streamlit Cloud uchun).

**Kalibratsiya va lenta zonasi.** "Lenta kadrda, px" — lentaning kadrdagi kengligi, "Real, mm" —
haqiqiy kengligi, "Lenta chap cheti, px" — lenta qayerdan boshlanishi. Video ustida punktir chiziqlar
lenta zonasini ko'rsatadi; zonadan tashqaridagi detektsiyalar (rama, rolik) e'tiborga olinmaydi.
`demo/demo.mp4` (540×960) uchun preset: 480 px / 421 mm / chap chet 30 px (stend: asl 720 px videoda
640 px edi). Boshqa manbalar uchun default — butun kadr kengligi; o'zingiz kiriting.

**Jurnal.** Har bir nuqson ByteTrack orqali kuzatiladi va jurnalga bitta yozuv bo'lib tushadi.
Uzunlik nuqson **o'lchov chizig'iga** eng yaqin kelgan (va kadrga to'liq kirgan) kadrdan olinadi.

**Perspektiva.** Kamera lentaga qiya qaraydi: demo videoda bitta yirtiq kadr pastida ~198 mm,
tepasida ~130 mm chiqardi. Shuning uchun (1) lenta kengligi (px) o'lchov chizig'i balandligida
olinadi, (2) "Perspektiva, % / 100 px" koeffitsienti bilan uzunlik shu chiziqdagi masshtabga
keltiriladi. demo.mp4 uchun 6.2 (ikki yirtiqning 160+ kadrdagi o'lchovidan topilgan; tuzatishdan
keyin bir yirtiq uchun standart chetlanish ~17 mm dan ~5 mm ga tushdi). Bu taxminiy model —
aniq yechim lentada ma'lum o'lchamdagi to'rtburchak bo'yicha 4 nuqtali gomografiya. Nuqson kattalashib daraja oshsa, yozuv yangilanadi. FPS — butun sikl tezligi,
"Model, ms" — faqat inference. Sekin kompyuterda video real vaqt tezligida o'ynashi uchun ulgurilmagan
kadrlar tashlab o'tiladi (Kengaytirilgan sozlamalar).

Mavzu (light/dark): yuqori o'ng burchakdagi ☰ menyu → Settings → Appearance.

Dizayn — "vehicle dashboard": tepadagi holat chizig'i lentaning hozirgi holatini
(LENTA NORMAL / JIDDIY SHIKAST / KRITIK SHIKAST) bir qarashda ko'rsatadi; video — asosiy
maydon, o'ngda yassi alert jurnali. Sozlamalar chap panelda: Monitoring tugmasi va Manba
tepada, qolganlari "Kengaytirilgan sozlamalar" ostida. Dizayn spetsifikatsiyasi:
`docs/superpowers/specs/2026-09-10-ui-redesign-design.md`.

## Modelni o'rgatish

- **Colab (GPU bilan tez):** [`BeltGuard_training.ipynb`](BeltGuard_training.ipynb)
- **Lokal:** [`BeltGuard_training_local.ipynb`](BeltGuard_training_local.ipynb)

Dataset avtomatik yuklanadi — Roboflow API kaliti kerak (bepul akkaunt yetadi).
Repoda dataset yo'q, u notebook orqali qayta yuklab olinadi.

## Xavflilik mantiqi

Xavflilik ikki manbadan yig'iladi — nuqson **turi** (bazaviy daraja) va **o'lchami** (kuchaytirish):

| Daraja | Nima kiradi |
|---|---|
| 👁 KUZATUV | Yuza tirnalish, yeyilish |
| ⚠️ JIDDIY | Zarbadan shikast yoki 80 mm dan oshgan yuza nuqson (yuza nuqson KRITIK ga ko'tarilmaydi) |
| ⛔ KRITIK | Yirtiq, teshik, teshilish yoki 150 mm dan oshgan jiddiy nuqson |

`Roller`, `Human` kabi klasslar alert bermaydi — ular nuqson emas, sahnaning bir qismi.
Bitta yirtiq har kadrda qayta signal bermaydi: har nuqsonga bitta jurnal yozuvi (track ID).
Tracking ishlamasa (masalan, `lap` o'rnatilmagan), klass bo'yicha alert oralig'i ishlatiladi.

## Dataset

[conveyor-belt-damage](https://universe.roboflow.com/sample-wy2mp/conveyor-belt-damage) —
922 rasm (645 / 185 / 92), 8 klass, CC BY 4.0.

Klasslar: `Tear`, `Hole`, `Puncture`, `impact damage`, `patch work`, `Roller`, `Human`, `Other Objects`.

## Loyiha tarkibi

```
beltguard_dashboard.py           Streamlit dashboard (asosiy dastur)
core.py                          Yadro: xavflilik, mm o'lcham, kalibratsiya, lenta zonasi, jurnal (EventLog)
beltguard_bytetrack.yaml         Tracker sozlamalari
ui.py                            UI qatlami: mavzu tokenlari, CSS, HTML render
tests/test_core.py               core.py testlari (pytest)
tests/test_ui.py                 ui.py testlari (pytest)
tools_ui_smoke.py                UI smoke-test: idle holat screenshot dark/light (.venv + playwright)
docs/ui_review_prompt.md         Paper MCP orqali UI review prompti
BeltGuard_training.ipynb         Colab training notebook
BeltGuard_training_local.ipynb   Lokal training notebook
models/best960.pt                Asosiy model (YOLO11s-seg, 960 px)
.streamlit/config.toml           Light/dark mavzu sozlamalari
hakamlar_uchun.html              Texnik qismning qisqacha bayoni
BeltGuard_reja.md                To'liq loyiha rejasi va tadqiqot
```

## Rejadagi keyingi qadamlar

- Nuqsonni lenta koordinatasiga bog'lash (optik oqim orqali "lenta xaritasi") — har aylanishda
  qayta o'lchab, o'sish tezligini ko'rsatish
- Anomaliya qatlami — datasetda uchramagan yangi turdagi nuqsonni topish
- Edge qurilmada (Jetson) INT8 optimizatsiya va tezlik o'lchovi
