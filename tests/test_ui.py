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
    evs = [_Ev("14:28:40", "scratch", "MEDIUM", 0.62, None, None, 900),
           _Ev("14:30:12", "impact damage", "HIGH", 0.71, 95.0, 60.0, 1312),
           _Ev("14:32:07", "tear", "CRITICAL", 0.87, 182.0, 40.0, 1842)]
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
    assert ui.TABLE_SEVERITY_COLOR["CRITICAL"] in rendered
    assert ui.TABLE_SEVERITY_COLOR["HIGH"] in rendered


def test_log_styler_formats_numbers():
    import pandas as pd
    df = pd.DataFrame({"Daraja": ["KRITIK", "KUZATUV"], "Ishonch": [0.8712, 0.5],
                       "Uzunlik (mm)": [182.04, None], "Kenglik (mm)": [40.0, None]})
    rendered = ui.log_styler(df, theme="dark").to_html()
    assert "0.87" in rendered and "0.8712" not in rendered
    assert ">182<" in rendered and "182.04" not in rendered
    assert "nan" not in rendered.lower()


def test_inject_css_writes_style(monkeypatch):
    captured = {}
    monkeypatch.setattr(ui.st, "markdown", lambda s, **kw: captured.setdefault("css", s))
    ui.inject_css("light")
    css = captured["css"]
    assert "<style>" in css and "--bg-red: #c8102e" in css
    assert "fonts.googleapis.com" in css and "JetBrains Mono" in css
