"""
BeltGuard — Konveyer lentasi monitoring dashboard (Streamlit) — v2 UI

Ishga tushirish:
    pip install streamlit ultralytics opencv-python pandas
    streamlit run beltguard_dashboard.py

Model:  models/best.pt  (Colab'dan yuklab olingan fayl)
Manba:  veb-kamera (0/1) yoki video fayl

Eslatma: chiroyli dark-mavzu uchun yonidagi .streamlit/config.toml faylini ham
loyiha papkasiga qo'ying (beltguard_dashboard.py bilan bir joyda).
"""

import logging
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import streamlit as st

import ui

# ---------------------------------------------------------------- sozlamalar

MODEL_PATH_DEFAULT = "models/best960.pt"   # stend kadrlari bilan fine-tune qilingan

# Brauzer tab'i yopilganda asyncio har kadrda ConnectionResetError chiqaradi —
# ishlashga ta'sir qilmaydi, faqat terminalni to'ldiradi.
logging.getLogger("asyncio").setLevel(logging.CRITICAL)

CLASS_SEVERITY = {
    "tear": "CRITICAL",
    "longitudinal_tear": "CRITICAL",
    "hole": "CRITICAL",
    "puncture": "CRITICAL",
    "impact damage": "HIGH",
    "impact_damage": "HIGH",
    "deep_gouge": "HIGH",
    "transverse_tear": "HIGH",
    "gouge": "HIGH",
    "scratch": "MEDIUM",
    "surface_wear": "MEDIUM",
    "wear": "MEDIUM",
    "edge_damage": "MEDIUM",
    "conveyor": "IGNORE",
    "roller": "IGNORE",
    "human": "IGNORE",
    "patch work": "INFO",
    "patch_work": "INFO",
    "other objects": "IGNORE",
}

SIZE_ESCALATION_MM = {"MEDIUM_TO_HIGH": 80.0, "HIGH_TO_CRITICAL": 150.0}


@dataclass
class DefectEvent:
    ts: str
    cls: str
    severity: str
    conf: float
    length_mm: float | None
    width_mm: float | None
    frame_idx: int


@dataclass
class SessionState:
    events: list = field(default_factory=list)
    last_alert_key: dict = field(default_factory=dict)
    fps_hist: deque = field(default_factory=lambda: deque(maxlen=30))
    last_sev: str | None = None      # oxirgi kadrdagi eng yomon daraja
    last_sev_ts: float = 0.0         # uning vaqti (epoch)
    last_status_sig: tuple = ()      # holat chizig'i oxirgi chizilgan imzo


def escalate(severity: str, length_mm: float | None) -> str:
    if length_mm is None:
        return severity
    if severity == "MEDIUM" and length_mm >= SIZE_ESCALATION_MM["MEDIUM_TO_HIGH"]:
        severity = "HIGH"
    if severity == "HIGH" and length_mm >= SIZE_ESCALATION_MM["HIGH_TO_CRITICAL"]:
        severity = "CRITICAL"
    return severity


def mask_size_mm(mask: np.ndarray, mm_per_px: float | None):
    if mm_per_px is None:
        return None, None
    pts = cv2.findNonZero(mask.astype(np.uint8))
    if pts is None or len(pts) < 5:
        return None, None
    (_, _), (w, h), _ = cv2.minAreaRect(pts)
    return round(max(w, h) * mm_per_px, 1), round(min(w, h) * mm_per_px, 1)


@st.cache_resource(show_spinner="Model yuklanmoqda...")
def load_model(path: str):
    from ultralytics import YOLO
    return YOLO(path)


def open_source(src: str):
    return cv2.VideoCapture(int(src)) if src.isdigit() else cv2.VideoCapture(src)


# ---------------------------------------------------------------- UI: mavzu/CSS

st.set_page_config(page_title="BeltGuard", page_icon="🛡️", layout="wide",
                   initial_sidebar_state="expanded")
THEME = ui.active_theme()
ui.inject_css(THEME)


# ---------------------------------------------------------------- sidebar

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

# ---------------------------------------------------------------- layout

if "bg" not in st.session_state:
    st.session_state.bg = SessionState()
S: SessionState = st.session_state.bg

status_ph = st.empty()

col_video, col_side = st.columns([1.8, 1], gap="medium")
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


# ---------------------------------------------------------------- asosiy sikl

if not run:
    render_idle()
    st.stop()

if not Path(model_path).exists():
    st.error(f"Model topilmadi: `{model_path}` — Colab'dan `best.pt` ni yuklab, "
             "`models/` papkaga qo'ying.")
    render_idle()
    st.stop()

render_status(True, force=True)
model = load_model(model_path)
cap = open_source(source.strip())
if not cap.isOpened():
    st.error(f"Manba ochilmadi: {source} — kamera indeksi yoki fayl yo'lini tekshiring.")
    render_idle()
    st.stop()

is_file = not source.strip().isdigit()
frame_idx = 0

while run:
    ok, frame = cap.read()
    if not ok:
        if is_file:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            continue
        st.warning("Kamera oqimi uzildi")
        break

    t0 = time.time()
    res = model.predict(frame, conf=conf_th, imgsz=imgsz, verbose=False)[0]
    S.fps_hist.append(1000.0 / max((time.time() - t0) * 1000, 1e-3))

    annotated = frame.copy()
    frame_severities = []

    if res.masks is not None and res.boxes is not None:
        masks = res.masks.data.cpu().numpy()
        for i, box in enumerate(res.boxes):
            cls_name = res.names[int(box.cls)].strip()
            sev = CLASS_SEVERITY.get(cls_name.lower(), "MEDIUM")
            if sev == "IGNORE":
                continue
            conf = float(box.conf)

            m = masks[i]
            if m.shape[:2] != frame.shape[:2]:
                m = cv2.resize(m, (frame.shape[1], frame.shape[0]),
                               interpolation=cv2.INTER_NEAREST)
            m_bin = (m > 0.5).astype(np.uint8)

            # Chang va mayda dog'lar filtri: kadr maydonining ma'lum foizidan
            # kichik maskalar nuqson deb qabul qilinmaydi.
            if m_bin.sum() / m_bin.size * 100 < min_area_pct:
                continue

            length_mm, width_mm = mask_size_mm(m_bin, mm_per_px)
            sev = escalate(sev, length_mm)
            frame_severities.append(sev)
            color = ui.SEVERITY_BGR.get(sev, (255, 255, 255))

            overlay = annotated.copy()
            overlay[m_bin == 1] = color
            annotated = cv2.addWeighted(overlay, 0.35, annotated, 0.65, 0)
            contours, _ = cv2.findContours(m_bin, cv2.RETR_EXTERNAL,
                                           cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(annotated, contours, -1, color, 2)

            x1, y1 = map(int, box.xyxy[0][:2])
            label = f"{cls_name} {conf:.2f}"
            if length_mm:
                label += f" | {length_mm:.0f}mm"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            cv2.rectangle(annotated, (x1, max(0, y1 - th - 14)),
                          (x1 + tw + 8, max(th + 4, y1 - 2)), color, -1)
            cv2.putText(annotated, label, (x1 + 4, max(th, y1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, ui.SEVERITY_TEXT_BGR.get(sev, (255, 255, 255)), 2)

            now = time.time()
            if sev != "INFO" and now - S.last_alert_key.get(cls_name, 0) > alert_cooldown:
                S.last_alert_key[cls_name] = now
                S.events.append(DefectEvent(
                    ts=time.strftime("%H:%M:%S"), cls=cls_name, severity=sev,
                    conf=round(conf, 2), length_mm=length_mm, width_mm=width_mm,
                    frame_idx=frame_idx))

    if frame_severities:
        worst = max(frame_severities, key=lambda s: ui.SEVERITY_ORDER[s])
        S.last_sev, S.last_sev_ts = worst, time.time()
        bc = ui.SEVERITY_BGR.get(worst, (255, 255, 255))
        cv2.rectangle(annotated, (0, 0), (annotated.shape[1], 40), bc, -1)
        cv2.putText(annotated, ui.OVERLAY_TEXT[worst], (16, 28), cv2.FONT_HERSHEY_SIMPLEX,
                    0.75, ui.SEVERITY_TEXT_BGR.get(worst, (255, 255, 255)), 2)

    video_ph.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB),
                   channels="RGB", width="stretch")
    render_status(True)
    alerts_ph.markdown(ui.alerts_html(S.events), unsafe_allow_html=True)

    if frame_idx % 15 == 0:
        render_table()

    frame_idx += 1

cap.release()
render_table(with_download=True)
