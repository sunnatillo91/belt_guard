"""
BeltGuard dashboard — Playwright e2e testlari.

Ishga tushirish (loyiha papkasida):
    pip install pytest playwright && python -m playwright install chromium
    pytest -q tests_e2e

Har bir test uchun Streamlit alohida portda ishga tushiriladi (headless).
Tizimdagi Chrome ishlatish uchun: BELTGUARD_CHROME=/path/to/chrome
"""

import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")
from playwright.sync_api import expect, sync_playwright  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models" / "best960.pt"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def server():
    port = _free_port()
    log = open(ROOT / "tests_e2e" / f"streamlit_{port}.log", "w")
    proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "beltguard_dashboard.py",
         "--server.headless", "true", "--server.port", str(port),
         "--browser.gatherUsageStats", "false"],
        cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    url = f"http://localhost:{port}"
    for _ in range(90):
        try:
            urllib.request.urlopen(url + "/_stcore/health", timeout=2)
            break
        except Exception:
            time.sleep(1)
    else:
        proc.terminate()
        pytest.fail("Streamlit ishga tushmadi")
    yield url
    proc.terminate()
    proc.wait(10)
    log.close()


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        exe = os.environ.get("BELTGUARD_CHROME")
        b = p.chromium.launch(executable_path=exe, args=["--no-sandbox"]) if exe \
            else p.chromium.launch()
        yield b
        b.close()


def _open(browser, url, scheme="dark"):
    page = browser.new_page(viewport={"width": 1600, "height": 900}, color_scheme=scheme)
    page.goto(url)
    expect(page.locator(".bg-status")).to_be_visible(timeout=30_000)
    return page


def _no_exception(page):
    assert page.locator('[data-testid="stException"]').count() == 0, \
        page.locator('[data-testid="stException"]').first.inner_text()


def _monitoring(page):
    page.locator('[data-testid="stSidebar"]').get_by_text("Monitoring", exact=True).click()


def _number_input(page, label):
    return page.locator('[data-testid="stNumberInput"]').filter(has_text=label).locator("input")


def _luminance(rgb: str) -> float:
    r, g, b = [float(x) for x in re.findall(r"[\d.]+", rgb)[:3]]
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255


# ------------------------------------------------------------------ idle holat

def test_idle_page_loads(server, browser):
    page = _open(browser, server)
    expect(page.locator(".bg-status .title")).to_have_text("MONITORING O'CHIQ")
    expect(page.locator(".bg-idle")).to_contain_text("demo/demo.mp4")
    expect(page.get_by_text("Hozircha nuqson qayd etilmagan")).to_be_visible()
    _no_exception(page)
    page.close()


def test_demo_calibration_preset(server, browser):
    page = _open(browser, server)
    expect(_number_input(page, "Lenta kadrda, px")).to_have_value("480")
    expect(_number_input(page, "Real, mm")).to_have_value("421")
    expect(_number_input(page, "Lenta chap cheti, px")).to_have_value("30")
    expect(page.locator('[data-testid="stSidebar"]')).to_contain_text("kadr 540×960")
    page.close()


# ------------------------------------------------------------------ mavzu

@pytest.mark.parametrize("start,target", [("dark", "Light"), ("light", "Dark")])
def test_theme_switch_keeps_text_readable(server, browser, start, target):
    page = _open(browser, server, scheme=start)
    page.locator('[data-testid="stMainMenu"]').click()
    item = page.locator(f'[data-testid="stMainMenuItem-theme-{target}"]')
    if item.count() == 0:
        pytest.skip("Bu Streamlit versiyasida menyuda mavzu tugmalari yo'q (>= 1.5x kerak)")
    item.click()
    page.keyboard.press("Escape")
    want = target.lower()
    expect(page.locator("html")).to_have_attribute("data-bg-theme", want, timeout=5_000)
    page.wait_for_timeout(500)
    bg = _luminance(page.evaluate("getComputedStyle(document.querySelector('.stApp')).backgroundColor"))
    for sel in (".bg-status .title", ".bg-label", '[data-testid="stSidebar"] label'):
        fg = _luminance(page.evaluate(
            f"getComputedStyle(document.querySelector({sel!r})).color"))
        assert abs(fg - bg) > 0.35, f"{sel}: matn fon bilan bir xil ({fg:.2f} vs {bg:.2f})"
    page.close()


# ------------------------------------------------------------------ xatolar

def test_missing_model_shows_error(server, browser):
    page = _open(browser, server)
    page.get_by_text("Kengaytirilgan sozlamalar").click()
    inp = page.locator('[data-testid="stTextInput"]').filter(has_text="Model fayli").locator("input")
    inp.fill("models/yoq.pt")
    inp.press("Enter")
    page.wait_for_timeout(1000)
    _monitoring(page)
    expect(page.get_by_text("Model topilmadi")).to_be_visible(timeout=15_000)
    page.close()


def test_bad_source_shows_error(server, browser):
    if not MODEL.exists():
        pytest.skip("model fayli yo'q")
    page = _open(browser, server)
    inp = page.locator('[data-testid="stSidebar"] [data-testid="stTextInput"]').first.locator("input")
    inp.fill("yoq_video.mp4")
    inp.press("Enter")
    page.wait_for_timeout(1000)
    _monitoring(page)
    expect(page.get_by_text("Manba ochilmadi")).to_be_visible(timeout=60_000)
    page.close()


# ------------------------------------------------------------------ monitoring

@pytest.mark.skipif(not MODEL.exists(), reason="model fayli yo'q")
def test_monitoring_detects_tear_and_logs_once(server, browser):
    page = _open(browser, server)
    _monitoring(page)
    expect(page.locator(".bg-status .title")).to_have_text(re.compile("LENTA NORMAL|KRITIK"),
                                                           timeout=60_000)
    # demo videoda birinchi yirtiq ~11 s da chiqadi
    expect(page.locator(".bg-alert-row").first).to_be_visible(timeout=90_000)
    row = page.locator(".bg-alert-row").first.inner_text()
    assert "KRITIK" in row.upper() and "Tear" in row
    mm = re.search(r"(\d+)×(\d+) mm", row)
    assert mm, row
    length = int(mm.group(1))
    assert 100 <= length <= 260, f"uzunlik shubhali: {length} mm"
    page.wait_for_timeout(5000)
    # bitta yirtiq bir necha soniya kadrda turadi — baribir bitta yozuv bo'lishi kerak
    n_rows = page.locator(".bg-alert-row").count()
    assert n_rows <= 2, f"bitta yirtiq uchun {n_rows} ta alert"
    _no_exception(page)

    # to'xtatish -> CSV tugmasi va jurnal
    _monitoring(page)
    expect(page.get_by_role("button", name="CSV yuklab olish")).to_be_visible(timeout=30_000)
    expect(page.locator(".bg-status .title")).to_have_text("MONITORING O'CHIQ")
    with page.expect_download() as dl:
        page.get_by_role("button", name="CSV yuklab olish").click()
    csv = Path(dl.value.path()).read_text()
    assert csv.splitlines()[0].startswith("Vaqt,Klass,Daraja")
    assert "Tear" in csv

    # jurnalni tozalash
    page.get_by_role("button", name="Jurnalni tozalash").click()
    expect(page.get_by_text("Hozircha nuqson qayd etilmagan")).to_be_visible(timeout=15_000)
    expect(page.locator(".bg-status")).to_contain_text("0")
    page.close()
