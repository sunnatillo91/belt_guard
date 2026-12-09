import numpy as np

import core


def test_escalate_one_step_only():
    assert core.escalate("MEDIUM", 50) == "MEDIUM"
    assert core.escalate("MEDIUM", 90) == "HIGH"
    assert core.escalate("MEDIUM", 200) == "HIGH"       # README: yuza nuqson KRITIK bo'lmaydi
    assert core.escalate("HIGH", 149) == "HIGH"
    assert core.escalate("HIGH", 150) == "CRITICAL"
    assert core.escalate("CRITICAL", None) == "CRITICAL"


def test_base_severity_mapping():
    assert core.base_severity("Tear") == "CRITICAL"
    assert core.base_severity(" impact damage ") == "HIGH"
    assert core.base_severity("Roller") == "IGNORE"
    assert core.base_severity("patch work") == "INFO"
    assert core.base_severity("unknown") == "MEDIUM"


def test_mask_size_mm_known_rectangle():
    m = np.zeros((200, 300), np.uint8)
    m[50:60, 20:220] = 1                    # 200 x 10 px
    length, width = core.mask_size_mm(m, 0.5)
    assert abs(length - 100) <= 1.0         # 200 px * 0.5 mm
    assert abs(width - 5) <= 1.0
    assert core.mask_size_mm(m, None) == (None, None)


def test_touches_edge():
    m = np.zeros((100, 100), np.uint8)
    m[40:60, 40:60] = 1
    assert not core.touches_edge(m)
    m[0:10, 50] = 1
    assert core.touches_edge(m)


def test_calibration_presets():
    assert core.calibration_default("demo/demo.mp4", 540) == (480, 421, 30)
    assert core.calibration_default("other.mp4", 1280) == (1280, 421, 0)
    assert core.calibration_default("other.mp4", 1280)[2] == 0
    assert core.calibration_default("0", None) == (640, 421, 0)


def test_in_belt_zone():
    m = np.zeros((100, 540), np.uint8)
    m[:, 515:525] = 1                       # lenta chetidagi rama
    assert not core.in_belt_zone(m, 30, 480)
    m[:] = 0
    m[20:80, 240:250] = 1                   # lenta o'rtasidagi yirtiq
    assert core.in_belt_zone(m, 30, 480)
    assert core.in_belt_zone(m, 0, 0)       # zona berilmagan


def _obs(log, **kw):
    base = dict(cls="Tear", base_sev="CRITICAL", conf=0.8, length_mm=100.0, width_mm=5.0,
                partial=False, frame_idx=0, now=0.0, ts="00:00:00", track_id=1)
    base.update(kw)
    return log.observe(**base)


def test_one_event_per_track():
    log = core.EventLog()
    assert _obs(log, now=0) is True
    for t in range(1, 60):                  # bir xil nuqson 60 kadr davomida
        assert _obs(log, now=t, frame_idx=t) is False
    assert len(log.events) == 1


def test_two_tracks_same_class_are_two_events():
    log = core.EventLog()
    _obs(log, track_id=1)
    _obs(log, track_id=2)
    assert len(log.events) == 2


def test_escalation_inside_track_is_reported():
    log = core.EventLog()
    assert _obs(log, cls="impact damage", base_sev="HIGH", length_mm=100) is True
    assert log.events[0].severity == "HIGH"
    assert _obs(log, cls="impact damage", base_sev="HIGH", length_mm=170) is True
    assert log.events[0].severity == "CRITICAL"
    assert log.events[0].length_mm == 170
    assert len(log.events) == 1


def test_measurement_taken_closest_to_reference_line():
    log = core.EventLog()
    _obs(log, length_mm=198, ref_dist=320)     # kadr pastida — perspektiva kattalashtiradi
    _obs(log, length_mm=166, ref_dist=10)      # o'lchov chizig'ida
    _obs(log, length_mm=130, ref_dist=250)     # kadr tepasida — kichrayadi
    assert log.events[0].length_mm == 166
    assert log.length_for(1) == 166
    assert log.length_for(99) is None


def test_mask_center_y():
    m = np.zeros((100, 50), np.uint8)
    m[60:80, 10:20] = 1
    assert abs(core.mask_center_y(m) - 69.5) < 1e-6
    assert core.mask_center_y(np.zeros((5, 5), np.uint8)) is None


def test_full_view_measurement_replaces_partial():
    log = core.EventLog()
    _obs(log, length_mm=60, partial=True)
    _obs(log, length_mm=55, partial=False)     # to'liq ko'ringan kadr ustun
    assert log.events[0].length_mm == 55
    _obs(log, length_mm=80, partial=True)      # keyingi qisman kadr o'zgartirmaydi
    assert log.events[0].length_mm == 55


def test_info_and_ignore_never_logged():
    log = core.EventLog()
    assert _obs(log, cls="patch work", base_sev="INFO") is False
    assert _obs(log, cls="Roller", base_sev="IGNORE") is False
    assert log.events == []


def test_cooldown_fallback_without_track_id():
    log = core.EventLog(cooldown_s=10)
    assert _obs(log, track_id=None, now=0) is True
    assert _obs(log, track_id=None, now=5) is False
    assert _obs(log, track_id=None, now=11) is True
    assert len(log.events) == 2


def test_reset_tracks_starts_new_event():
    log = core.EventLog()
    _obs(log, track_id=1)
    log.reset_tracks()
    _obs(log, track_id=1)                      # video boshidan: yangi aylanish
    assert len(log.events) == 2
    log.clear()
    assert log.events == []


def test_perspective_scale():
    assert core.perspective_scale(480, 480, 6.2) == 1.0
    assert abs(core.perspective_scale(800, 480, 6.2) - 1.1984) < 1e-3   # pastda kattaroq
    assert core.perspective_scale(160, 480, 6.2) < 1.0                  # tepada kichikroq
    assert core.perspective_scale(800, 480, 0.0) == 1.0
    assert core.perspective_scale(None, 480, 6.2) == 1.0
    assert core.perspective_default("demo/demo.mp4") == 6.2
    assert core.perspective_default("boshqa.mp4") == 0.0
