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
