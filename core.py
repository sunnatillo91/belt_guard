"""
BeltGuard yadrosi — Streamlit'ga bog'liq bo'lmagan mantiq (testlanadi).

- Klass -> xavflilik darajasi va o'lcham bo'yicha kuchaytirish
- Maskadan mm o'lchami, kadr chetiga tegishini tekshirish
- Kalibratsiya presetlari (manba -> lenta kengligi px / mm)
- EventLog: har bir nuqson (track ID) uchun bitta jurnal yozuvi
"""

from __future__ import annotations

from dataclasses import dataclass, field
import cv2
import numpy as np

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

SEV_ORDER = {"CRITICAL": 3, "HIGH": 2, "MEDIUM": 1, "INFO": 0, "IGNORE": -1}

# README dagi qoida: yuza nuqson 80 mm dan oshsa JIDDIY,
# jiddiy nuqson 150 mm dan oshsa KRITIK. Bir chaqiruvda faqat bir pog'ona.
SIZE_ESCALATION_MM = {"MEDIUM_TO_HIGH": 80.0, "HIGH_TO_CRITICAL": 150.0}

# Kalibratsiya presetlari: manba -> (lenta kengligi kadrda, px; real kenglik, mm).
# Stend: 421 mm lenta asl 720 px videoda 640 px edi. demo.mp4 540 px ga
# kichraytirilgan (x0.75), shuning uchun lenta ~480 px.
STAND_BELT_MM = 421
# Uchinchi qiymat — lentaning chap cheti (px); None bo'lsa lenta kadr markazida.
CALIBRATION_PRESETS = {
    "demo/demo.mp4": (480, STAND_BELT_MM, 30),
}


# Perspektiva: kamera lentaga qiya qaragani uchun kadr pastidagi nuqson kattaroq,
# tepasidagi kichikroq ko'rinadi. Qiymat — o'lchov chizig'idan har 100 px pastga
# masshtab necha % oshishi. demo.mp4 uchun ikki yirtiqning 160+ kadrdagi o'lchovlaridan
# topilgan (eng kichik kvadratlar): 6.2 % / 100 px. Bu taxminiy model; aniq yechim —
# lentada ma'lum o'lchamdagi to'rtburchak bo'yicha 4 nuqtali gomografiya.
PERSPECTIVE_PRESETS = {
    "demo/demo.mp4": 6.2,
}


def perspective_default(source: str) -> float:
    return PERSPECTIVE_PRESETS.get(source.strip().replace("\\", "/"), 0.0)


def perspective_scale(cy: float | None, ref_y: float, pct_per_100px: float) -> float:
    """cy balandlikdagi ko'rinma masshtab / o'lchov chizig'idagi masshtab."""
    if cy is None or not pct_per_100px:
        return 1.0
    return max(0.3, 1.0 + pct_per_100px / 100.0 * (cy - ref_y) / 100.0)


def base_severity(cls_name: str) -> str:
    return CLASS_SEVERITY.get(cls_name.strip().lower(), "MEDIUM")


def escalate(severity: str, length_mm: float | None) -> str:
    """O'lcham bo'yicha darajani ko'pi bilan bir pog'ona oshiradi."""
    if length_mm is None:
        return severity
    if severity == "MEDIUM" and length_mm >= SIZE_ESCALATION_MM["MEDIUM_TO_HIGH"]:
        return "HIGH"
    if severity == "HIGH" and length_mm >= SIZE_ESCALATION_MM["HIGH_TO_CRITICAL"]:
        return "CRITICAL"
    return severity


def worse(a: str, b: str) -> str:
    return a if SEV_ORDER.get(a, -1) >= SEV_ORDER.get(b, -1) else b


def mask_size_mm(mask: np.ndarray, mm_per_px: float | None):
    """Maskaning minAreaRect bo'yicha (uzunlik, kenglik) mm da."""
    if mm_per_px is None:
        return None, None
    pts = cv2.findNonZero(mask.astype(np.uint8))
    if pts is None or len(pts) < 5:
        return None, None
    (_, _), (w, h), _ = cv2.minAreaRect(pts)
    return round(max(w, h) * mm_per_px, 1), round(min(w, h) * mm_per_px, 1)


def touches_edge(mask: np.ndarray, margin: int = 2) -> bool:
    """Maska kadr chetiga tegsa — nuqson kadrga to'liq kirmagan, o'lchami to'liq emas."""
    if mask.size == 0:
        return False
    return bool(mask[:margin].any() or mask[-margin:].any()
                or mask[:, :margin].any() or mask[:, -margin:].any())


def calibration_default(source: str, frame_width: int | None) -> tuple[int, int, int]:
    """Manba uchun boshlang'ich kalibratsiya (lenta px, lenta mm, chap chet px).

    Preset bo'lmasa: lenta butun kadr kengligida deb olinadi.
    """
    key = source.strip().replace("\\", "/")
    if key in CALIBRATION_PRESETS:
        px, mm, x0 = CALIBRATION_PRESETS[key]
    else:
        px, mm, x0 = (int(frame_width) if frame_width else 640), STAND_BELT_MM, None
    if x0 is None:
        x0 = max(0, ((frame_width or px) - px) // 2)
    return px, mm, x0


def mask_center_y(mask: np.ndarray) -> float | None:
    rows = mask.sum(axis=1)
    tot = rows.sum()
    if tot == 0:
        return None
    return float((rows * np.arange(mask.shape[0])).sum() / tot)


def in_belt_zone(mask: np.ndarray, x0: int, belt_px: int) -> bool:
    """Maska markazi lenta zonasida (x0 .. x0 + belt_px) yotadimi.

    Lenta chetidagi rama, rolik va soyalar ba'zan "yirtiq" deb topiladi —
    zonadan tashqaridagilar nuqson hisoblanmaydi.
    """
    if belt_px <= 0:
        return True
    xs = np.nonzero(mask.any(axis=0))[0]
    if xs.size == 0:
        return False
    cols = mask.sum(axis=0)
    cx = float((cols * np.arange(mask.shape[1])).sum() / max(cols.sum(), 1))
    return x0 <= cx <= x0 + belt_px


@dataclass
class DefectEvent:
    ts: str
    cls: str
    severity: str
    conf: float
    length_mm: float | None
    width_mm: float | None
    frame_idx: int
    track_id: int | None = None


@dataclass
class _Track:
    idx: int                 # events ro'yxatidagi indeks
    base_sev: str
    partial: bool            # o'lcham faqat chetga tegib turgan kadrlardan olinganmi
    ref_dist: float | None = None   # o'lcham olingan kadrda nuqson markazidan o'lchov chizig'igacha, px


@dataclass
class EventLog:
    """Nuqsonlar jurnali.

    Track ID bo'lsa: har bir nuqsonga bitta yozuv. O'lcham nuqson o'lchov
    chizig'iga eng yaqin turgan (va kadrga to'liq kirgan) kadrdan olinadi:
    kamera qiya turgani uchun (perspektiva) bir xil yirtiq kadr pastida kattaroq,
    tepasida kichikroq chiqadi, kalibratsiya esa faqat o'lchov chizig'ida to'g'ri.
    `ref_dist` berilmasa — to'liq kadrlardagi maksimum. Daraja oshsa
    `observe` True qaytaradi (alert).
    Track ID bo'lmasa: eski xulq — klass bo'yicha `cooldown_s` oralig'i.
    """
    cooldown_s: float = 10.0
    events: list = field(default_factory=list)
    tracks: dict = field(default_factory=dict)
    last_cls_alert: dict = field(default_factory=dict)

    def length_for(self, track_id: int | None) -> float | None:
        """Track uchun jurnaldagi (o'lchov chizig'ida olingan) uzunlik."""
        tr = self.tracks.get(track_id) if track_id is not None else None
        return self.events[tr.idx].length_mm if tr else None

    def reset_tracks(self) -> None:
        """Video boshidan boshlanganda yoki tracker qayta ishga tushganda."""
        self.tracks.clear()

    def clear(self) -> None:
        self.events.clear()
        self.tracks.clear()
        self.last_cls_alert.clear()

    def observe(self, *, cls: str, base_sev: str, conf: float,
                length_mm: float | None, width_mm: float | None, partial: bool,
                frame_idx: int, now: float, ts: str,
                track_id: int | None = None, ref_dist: float | None = None) -> bool:
        if base_sev in ("INFO", "IGNORE"):
            return False
        # Chetga tegib turgan maskaning uzunligi — pastki chegara, shuning uchun
        # u ham kuchaytirish uchun yaroqli (haqiqiy nuqson undan kichik emas).
        sev = escalate(base_sev, length_mm)

        if track_id is None:
            if now - self.last_cls_alert.get(cls, -1e9) <= self.cooldown_s:
                return False
            self.last_cls_alert[cls] = now
            self.events.append(DefectEvent(ts, cls, sev,
                                           round(conf, 2), length_mm, width_mm, frame_idx))
            return True

        tr = self.tracks.get(track_id)
        if tr is None:
            self.events.append(DefectEvent(ts, cls, sev, round(conf, 2), length_mm,
                                           width_mm, frame_idx, track_id))
            self.tracks[track_id] = _Track(len(self.events) - 1, base_sev, partial,
                                           None if partial else ref_dist)
            return True

        ev: DefectEvent = self.events[tr.idx]
        ev.conf = max(ev.conf, round(conf, 2))
        if length_mm is not None:
            if tr.partial != partial:
                better = tr.partial                     # to'liq kadr qisman kadrdan ustun
            elif ref_dist is not None and not partial:
                better = tr.ref_dist is None or ref_dist < tr.ref_dist
            else:
                better = ev.length_mm is None or length_mm > ev.length_mm
            if better:
                ev.length_mm, ev.width_mm, tr.partial = length_mm, width_mm, partial
                if not partial:
                    tr.ref_dist = ref_dist
        new_sev = worse(ev.severity, escalate(worse(tr.base_sev, base_sev), ev.length_mm))
        if new_sev != ev.severity:
            ev.severity, ev.ts, ev.frame_idx = new_sev, ts, frame_idx
            return True
        return False
