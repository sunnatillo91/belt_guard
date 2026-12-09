"""
BeltGuard — Konveyer lentasi monitoring dashboard (Streamlit) — v2 UI

Ishga tushirish:
    pip install -r requirements.txt
    streamlit run beltguard_dashboard.py

Model:  models/best960.pt  (YOLO11s-seg, 960 px da fine-tune)
Manba:  veb-kamera (0/1), video fayl yo'li, IP kamera URL yoki yuklangan video

Eslatma: chiroyli dark-mavzu uchun yonidagi .streamlit/config.toml faylini ham
loyiha papkasiga qo'ying (beltguard_dashboard.py bilan bir joyda).
"""

import logging
import tempfile
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import streamlit as st

import core
import ui

# ---------------------------------------------------------------- sozlamalar

MODEL_PATH_DEFAULT = "models/best960.pt"   # stend kadrlari bilan fine-tune qilingan
TRACKER_CFG = str(Path(__file__).with_name("beltguard_bytetrack.yaml"))
TRACK_MIN_CONF = 0.15                       # trackerga beriladigan past chegara (ID uzilmasin)
# Real vaqt rejimida ketma-ket tashlanadigan kadrlar chegarasi. Sekin CPU'da (masalan
# Streamlit Cloud, ~1 s/kadr) cheksiz tashlash har ~30 kadrdan 1 tasini qoldiradi:
# nuqson 2-3 kadrdagina ko'rinadi, ByteTrack uni tasdiqlay olmaydi va o'tkazib yuboriladi.
# Shuning uchun sekin qurilmada video real vaqtdan sekinroq o'ynaydi, lekin nuqson qolmaydi.
MAX_SKIP = 3
DISPLAY_MAX_H = 620                         # portret video ekrandan oshib ketmasin (px)

# Brauzer tab'i yopilganda asyncio har kadrda ConnectionResetError chiqaradi —
# ishlashga ta'sir qilmaydi, faqat terminalni to'ldiradi.
logging.getLogger("asyncio").setLevel(logging.CRITICAL)


@dataclass
class SessionState:
    log: core.EventLog = field(default_factory=core.EventLog)
    fps_hist: deque = field(default_factory=lambda: deque(maxlen=30))
    infer_hist: deque = field(default_factory=lambda: deque(maxlen=30))
    last_sev: str | None = None      # oxirgi kadrdagi eng yomon daraja
    last_sev_ts: float = 0.0         # uning vaqti (epoch)
    last_status_sig: tuple = ()      # holat chizig'i oxirgi chizilgan imzo

    @property
    def events(self):
        return self.log.events


@st.cache_resource(show_spinner="Model yuklanmoqda...")
def load_model(path: str):
    from ultralytics import YOLO
    return YOLO(path)


@st.cache_resource(show_spinner=False)
def accel_device() -> str:
    """GPU bormi: cuda / mps / cpu. CPU da 960 px seg modeli sekin."""
    try:
        import torch
        if torch.cuda.is_available():
            return "cuda"
        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            return "mps"
    except Exception:
        pass
    return "cpu"


@st.cache_data(show_spinner=False)
def probe_size(src: str):
    """Video fayl kadr o'lchami (w, h); kamera/URL uchun None."""
    if src.isdigit() or not Path(src).exists():
        return None
    cap = cv2.VideoCapture(src)
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    return (w, h) if w > 0 and h > 0 else None


def open_source(src: str):
    return cv2.VideoCapture(int(src)) if src.isdigit() else cv2.VideoCapture(src)


def display_width(frame_shape) -> int | str:
    """Portret kadr balandligi DISPLAY_MAX_H dan oshmasin; landshaft — ustun kengligida."""
    h, w = frame_shape[:2]
    if h > w:
        return max(320, int(DISPLAY_MAX_H * w / h))
    return "stretch"


# ---------------------------------------------------------------- UI: mavzu/CSS

st.set_page_config(page_title="BeltGuard", page_icon="🛡️", layout="wide",
                   initial_sidebar_state="expanded")
THEME = ui.active_theme()
ui.inject_css(THEME)

if "bg" not in st.session_state:
    st.session_state.bg = SessionState()
S: SessionState = st.session_state.bg

DEVICE = accel_device()

# ---------------------------------------------------------------- sidebar

with st.sidebar:
    run = st.toggle("Monitoring", value=False, key="run")
    st.markdown(ui.sidebar_run_html(run), unsafe_allow_html=True)

    st.markdown('<div class="bg-label">Manba</div>', unsafe_allow_html=True)
    source = st.text_input("Manba", "demo/demo.mp4", key="source", label_visibility="collapsed",
                           help="0 = veb-kamera · video fayl yo'li · IP kamera URL").strip()
    upload = st.file_uploader("Yoki video yuklang", type=["mp4", "mov", "avi", "mkv"],
                              key="upload")
    if upload is not None:
        up_path = Path(tempfile.gettempdir()) / f"beltguard_{upload.file_id}{Path(upload.name).suffix}"
        if not up_path.exists():
            up_path.write_bytes(upload.getbuffer())
        source = str(up_path)

    size = probe_size(source)
    cal_px, cal_mm, cal_x0 = core.calibration_default(source, size[0] if size else None)

    st.markdown('<div class="bg-label">Kalibratsiya · px → mm</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    # key manbaga bog'langan: manba almashsa, uning preseti default bo'ladi
    belt_px = c1.number_input("Lenta kadrda, px", 0, 4000, cal_px, key=f"belt_px::{source}")
    belt_mm = c2.number_input("Real, mm", 0, 3000, cal_mm, key=f"belt_mm::{source}")
    mm_per_px = (belt_mm / belt_px) if belt_px > 0 and belt_mm > 0 else None
    frame_info = f" · kadr {size[0]}×{size[1]}" if size else ""
    st.markdown(f'<div class="bg-mono">{"1 px = %.3f mm" % mm_per_px if mm_per_px else "kalibratsiya kiritilmagan"}'
                f'{frame_info}</div>', unsafe_allow_html=True)
    belt_x0 = st.number_input("Lenta chap cheti, px", 0, 4000, cal_x0, key=f"belt_x0::{source}",
                              help="Lenta zonasi: chap chet .. chap chet + lenta kengligi. "
                                   "Zonadan tashqaridagi (rama, rolik) detektsiyalar e'tiborga olinmaydi.")
    ref_pct = st.slider("O'lchov chizig'i (kadr balandligi, %)", 10, 90, 50, 5, key="ref_pct",
                        help="Kamera qiya bo'lgani uchun bir xil nuqson kadr pastida kattaroq, tepasida "
                             "kichikroq ko'rinadi. Uzunlik nuqson shu chiziqqa eng yaqin kelgan kadrdan "
                             "olinadi. Lenta kengligini (px) ham aynan shu chiziq balandligida o'lchang.")
    persp = st.number_input("Perspektiva, % / 100 px", -50.0, 50.0, core.perspective_default(source), 0.1,
                            format="%.1f", key=f"persp::{source}",
                            help="Kadr pastida (kameraga yaqin) nuqson shuncha foiz kattaroq ko'rinadi. "
                                 "0 = tuzatishsiz. demo.mp4 uchun 6.2 (videodan o'lchangan). O'z kamerangiz "
                                 "uchun: bitta yirtiqni kadr tepasida va pastida o'lchab, farqidan toping.")
    show_cal = st.checkbox("Kalibratsiya va lenta zonasini ko'rsatish", value=True, key="show_cal")

    with st.expander("Kengaytirilgan sozlamalar", expanded=False):
        model_path = st.text_input("Model fayli", MODEL_PATH_DEFAULT, key="model_path")
        conf_th = st.slider("Confidence chegarasi", 0.10, 0.90, 0.50, 0.05, key="conf",
                            help="Validation F1 maksimumi ≈ 0.41 da. Demo uchun 0.50: "
                                 "yolg'on signal kamroq, recall biroz pastroq.")
        imgsz = st.select_slider("Inference o'lchami", [480, 640, 960],
                                 value=960, key="imgsz",
                                 help="Model 960 px da o'qitilgan. 640 px tezroq, lekin demo videoda "
                                      "lentadagi oq chiziqni yirtiq deb oladi va haqiqiy yirtiqni "
                                      "ikki bo'lakka ajratadi — 960 tavsiya etiladi.")
        realtime = st.checkbox("Video real vaqt tezligida (kadr tashlab)", value=True, key="realtime",
                               help="Ulgurilmagan kadrlar tashlab o'tiladi, lekin ketma-ket "
                                    f"{MAX_SKIP} tadan ko'p emas: juda sekin qurilmada video "
                                    "sekinlashadi, nuqson esa o'tkazib yuborilmaydi.")
        min_area_pct = st.slider("Minimal nuqson o'lchami (kadr %)", 0.0, 2.0, 0.0, 0.05, key="min_area",
                                 help="Bundan kichik maskalar chang/dog' deb hisoblanadi. "
                                      "Chang ko'p bo'lsa 0.3–0.5 qiling.")
        alert_cooldown = st.number_input("Tracking bo'lmasa: bir klass uchun alert oralig'i (s)",
                                         1, 120, 10, key="cooldown")
        S.log.cooldown_s = float(alert_cooldown)

    if st.button("Jurnalni tozalash", key="reset", disabled=run):
        S.log.clear()
        S.fps_hist.clear()
        S.infer_hist.clear()
        S.last_sev = None

    st.markdown(f'<div class="bg-foot">BeltGuard v1.1 · YOLO11s-seg<br>Qurilma: {DEVICE.upper()}</div>',
                unsafe_allow_html=True)
    ui.theme_sync()

# ---------------------------------------------------------------- layout

status_ph = st.empty()

col_video, col_side = st.columns([1.8, 1], gap="medium")
with col_video:
    st.markdown(ui.stream_header_html(source, imgsz, conf_th), unsafe_allow_html=True)
    video_ph = st.empty()
with col_side:
    st.markdown(ui.alerts_header_html(), unsafe_allow_html=True)
    alerts_ph = st.empty()

st.markdown('<div class="bg-journal"></div>', unsafe_allow_html=True)
jh_col, dl_col = st.columns([4, 1])
journal_ph = jh_col.empty()
dl_ph = dl_col.empty()
table_ph = st.empty()


def _avg(d):
    return sum(d) / len(d) if d else 0.0


def render_status(running: bool, force: bool = False):
    """Holat chizig'i faqat holat/raqamlar o'zgarganda qayta chiziladi (flicker yo'q)."""
    key = ui.status_key(running, S.last_sev, S.last_sev_ts, time.time())
    fps, infer_ms = _avg(S.fps_hist), _avg(S.infer_hist)
    n_crit = sum(1 for e in S.events if e.severity == "CRITICAL")
    sig = (key, len(S.events), n_crit, round(fps, 1), round(infer_ms))
    if force or sig != S.last_status_sig:
        S.last_status_sig = sig
        status_ph.markdown(ui.status_html(key, len(S.events), n_crit, fps, infer_ms),
                           unsafe_allow_html=True)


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
                            "width_mm": "Kenglik (mm)", "frame_idx": "Kadr", "track_id": "ID"})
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
    video_ph.markdown(ui.idle_html(source), unsafe_allow_html=True)
    alerts_ph.markdown(ui.alerts_html(S.events), unsafe_allow_html=True)
    render_table(with_download=True)


def run_model(model, frame, persist: bool, use_track: bool):
    """Tracking (ByteTrack) bilan; ishlamasa oddiy predict ga o'tadi."""
    kw = dict(imgsz=imgsz, retina_masks=True, verbose=False)
    if use_track:
        try:
            # Trackerga past ishonchlilar ham beriladi (ID uzilmasin); ekranga va
            # jurnalga faqat conf_th dan yuqorilari chiqadi.
            res = model.track(frame, persist=persist, tracker=TRACKER_CFG,
                              conf=min(TRACK_MIN_CONF, conf_th), **kw)[0]
            return res, True
        except Exception as e:  # masalan, `lap` paketi o'rnatilmagan
            logging.warning("Tracking o'chirildi: %s", e)
    return model.predict(frame, conf=conf_th, **kw)[0], False


def draw_calibration(img, x0: int, px: int, y: int):
    """Lenta zonasi chegaralari va o'lchov chizig'i ('belt_mm' = 'px', y balandlikda)."""
    h, w = img.shape[:2]
    if not px:
        return
    x1 = min(w - 1, x0 + px)
    col = (200, 200, 200)
    for x in (x0, x1):
        for yy in range(0, h, 24):                      # punktir chiziq
            cv2.line(img, (x, yy), (x, min(h, yy + 12)), col, 1)
    cv2.line(img, (x0, y), (x1, y), col, 2)
    for x in (x0, x1):
        cv2.line(img, (x, y - 8), (x, y + 8), col, 2)
    label = f"o'lchov chizig'i: {belt_mm} mm = {px} px"
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
    cv2.rectangle(img, (x0 + 2, y - th - 16), (x0 + tw + 12, y - 6), (20, 20, 20), -1)
    cv2.putText(img, label, (x0 + 7, y - 11), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (235, 235, 235), 1)


# ---------------------------------------------------------------- asosiy sikl

if not run:
    render_idle()
    st.stop()

if not Path(model_path).exists():
    st.error(f"Model topilmadi: `{model_path}` — `models/best960.pt` faylini "
             "`models/` papkaga qo'ying.")
    render_idle()
    st.stop()

render_status(True, force=True)
model = load_model(model_path)
cap = open_source(source)
if not cap.isOpened():
    st.error(f"Manba ochilmadi: {source} — kamera indeksi yoki fayl yo'lini tekshiring.")
    render_idle()
    st.stop()

is_file = not source.isdigit() and Path(source).exists()
video_fps = cap.get(cv2.CAP_PROP_FPS) if is_file else 0.0
if not video_fps or video_fps > 240:
    video_fps = 30.0

pos = 0                     # video ichidagi kadr raqami
loop_t0 = time.time()       # real vaqt tezligi uchun boshlanish vaqti
persist = False             # birinchi kadrda tracker yangidan yaratiladi
use_track = True
S.log.reset_tracks()
reconnects = 0
n_proc = 0                  # qayta ishlangan kadrlar soni
t_prev = time.time()

while run:
    ok, frame = cap.read()
    if not ok:
        if is_file:
            # video boshiga qaytadi: tracker va vaqt hisobi yangidan
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            pos, loop_t0, persist = 0, time.time(), False
            S.log.reset_tracks()
            continue
        if reconnects < 5:
            reconnects += 1
            time.sleep(1.0)
            cap.release()
            cap = open_source(source)
            continue
        st.warning("Kamera oqimi uzildi — 5 marta qayta ulanishga urinildi.")
        break
    reconnects = 0

    t0 = time.time()
    try:
        res, use_track = run_model(model, frame, persist, use_track)
    except Exception as e:
        st.error(f"Inference xatosi: {e}")
        break
    persist = True
    S.infer_hist.append((time.time() - t0) * 1000.0)
    if n_proc == 0:
        # birinchi kadr modelni "isitadi" (sekin) — real vaqt hisobi shundan keyin boshlanadi
        loop_t0 = time.time() - pos / video_fps

    annotated = frame.copy()
    ref_y = int(frame.shape[0] * ref_pct / 100)
    frame_severities = []
    dets = []   # (mask, sev, label, box)

    if res.masks is not None and res.boxes is not None:
        masks = res.masks.data.cpu().numpy()
        ids = (res.boxes.id.int().tolist() if getattr(res.boxes, "id", None) is not None
               else [None] * len(res.boxes))
        now = time.time()
        ts = time.strftime("%H:%M:%S")
        for i, box in enumerate(res.boxes):
            cls_name = res.names[int(box.cls)].strip()
            base_sev = core.base_severity(cls_name)
            if base_sev == "IGNORE":
                continue
            conf = float(box.conf)
            tid = ids[i]
            # Gisterezis: bir marta tasdiqlangan (jurnalga tushgan) nuqson ishonch biroz
            # tushsa ham kuzatilishda davom etadi — ekranda "lipillamaydi".
            if conf < conf_th and not (tid is not None and tid in S.log.tracks):
                continue

            m = masks[i]
            if m.shape[:2] != frame.shape[:2]:
                m = cv2.resize(m, (frame.shape[1], frame.shape[0]),
                               interpolation=cv2.INTER_NEAREST)
            m_bin = (m > 0.5).astype(np.uint8)

            # Chang va mayda dog'lar filtri: kadr maydonining ma'lum foizidan
            # kichik maskalar nuqson deb qabul qilinmaydi.
            if m_bin.sum() / m_bin.size * 100 < min_area_pct:
                continue
            # Lenta zonasidan tashqarisi (rama, rolik, soya) — nuqson emas
            if mm_per_px and not core.in_belt_zone(m_bin, int(belt_x0), int(belt_px)):
                continue

            length_mm, width_mm = core.mask_size_mm(m_bin, mm_per_px)
            partial = core.touches_edge(m_bin)
            cy = core.mask_center_y(m_bin)
            scale = core.perspective_scale(cy, ref_y, persp)
            if length_mm is not None:
                length_mm = round(length_mm / scale, 1)
                width_mm = round(width_mm / scale, 1)
            ref_dist = abs(cy - ref_y) if cy is not None else None
            S.log.observe(cls=cls_name, base_sev=base_sev, conf=conf, length_mm=length_mm,
                          width_mm=width_mm, partial=partial, frame_idx=pos, now=now, ts=ts,
                          track_id=tid, ref_dist=ref_dist)
            # Ekranda — jurnaldagi (o'lchov chizig'ida olingan) uzunlik, kadrma-kadr sakramasin
            shown_mm = S.log.length_for(tid) or length_mm
            sev = core.escalate(base_sev, shown_mm)
            frame_severities.append(sev)

            label = (f"#{tid} " if tid is not None else "") + f"{cls_name} {conf:.2f}"
            if shown_mm:
                label += f" | {'>' if partial and shown_mm == length_mm else ''}{shown_mm:.0f}mm"
            dets.append((m_bin, sev, label, box))

    # Barcha maskalar bitta qatlamda, bir marta aralashtiriladi
    if dets:
        overlay = annotated.copy()
        any_mask = np.zeros(frame.shape[:2], dtype=bool)
        for m_bin, sev, _, _ in dets:
            overlay[m_bin == 1] = ui.SEVERITY_BGR.get(sev, (255, 255, 255))
            any_mask |= m_bin == 1
        blended = cv2.addWeighted(overlay, 0.35, annotated, 0.65, 0)
        annotated[any_mask] = blended[any_mask]
        for m_bin, sev, label, box in dets:
            color = ui.SEVERITY_BGR.get(sev, (255, 255, 255))
            contours, _ = cv2.findContours(m_bin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(annotated, contours, -1, color, 2)
            x1, y1 = map(int, box.xyxy[0][:2])
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            cv2.rectangle(annotated, (x1, max(0, y1 - th - 14)),
                          (x1 + tw + 8, max(th + 4, y1 - 2)), color, -1)
            cv2.putText(annotated, label, (x1 + 4, max(th, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX,
                        0.6, ui.SEVERITY_TEXT_BGR.get(sev, (255, 255, 255)), 2)

    if frame_severities:
        worst = max(frame_severities, key=lambda s: ui.SEVERITY_ORDER[s])
        S.last_sev, S.last_sev_ts = worst, time.time()
        bc = ui.SEVERITY_BGR.get(worst, (255, 255, 255))
        cv2.rectangle(annotated, (0, 0), (annotated.shape[1], 40), bc, -1)
        cv2.putText(annotated, ui.OVERLAY_TEXT[worst], (16, 28), cv2.FONT_HERSHEY_SIMPLEX,
                    0.75, ui.SEVERITY_TEXT_BGR.get(worst, (255, 255, 255)), 2)

    if show_cal and mm_per_px:
        draw_calibration(annotated, int(belt_x0), int(belt_px), ref_y)

    video_ph.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB),
                   channels="RGB", width=display_width(annotated.shape))
    alerts_ph.markdown(ui.alerts_html(S.events), unsafe_allow_html=True)

    if n_proc % 15 == 0:
        render_table()
    n_proc += 1

    pos += 1
    # Real vaqt: sekin kompyuterda ulgurilmagan kadrlarni tashlab o'tamiz
    if is_file and realtime:
        target = int((time.time() - loop_t0) * video_fps)
        skipped = 0
        while pos < target and skipped < MAX_SKIP and cap.grab():
            pos += 1
            skipped += 1
        if pos < target:
            # ulgurilmadi — soatni siljitamiz (video sekinlashadi, kadrlar yo'qolmaydi)
            loop_t0 += (target - pos) / video_fps

    # FPS — butun sikl (inference + chizish + UI), faqat model emas
    t_now = time.time()
    S.fps_hist.append(1.0 / max(t_now - t_prev, 1e-3))
    t_prev = t_now
    render_status(True)

cap.release()
render_table(with_download=True)
