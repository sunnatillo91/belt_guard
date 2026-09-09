"""
UI smoke-test: dashboardni headless ishga tushirib, idle holatni dark va light
mavzuda screenshot qiladi (model/ultralytics kerak emas — faqat idle holat).

    .venv/bin/python tools_ui_smoke.py [chiqish_papka]

Natija: <papka>/idle_dark.png, <papka>/idle_light.png. Sahifada Python xatosi
(st.exception) chiqsa exit code 1.
"""

import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

PORT = 8599
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "ui_smoke_out")
OUT.mkdir(parents=True, exist_ok=True)


def wait_server(url: str, timeout: float = 40.0) -> None:
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            urllib.request.urlopen(url, timeout=2)
            return
        except Exception:
            time.sleep(0.5)
    raise SystemExit("Streamlit server ishga tushmadi")


proc = subprocess.Popen(
    [sys.executable, "-m", "streamlit", "run", "beltguard_dashboard.py",
     "--server.headless", "true", "--server.port", str(PORT),
     "--browser.gatherUsageStats", "false"],
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
)
try:
    wait_server(f"http://localhost:{PORT}/_stcore/health")
    from playwright.sync_api import sync_playwright

    failed = False
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for scheme in ("dark", "light"):
            ctx = browser.new_context(viewport={"width": 1440, "height": 900},
                                      color_scheme=scheme)
            page = ctx.new_page()
            page.goto(f"http://localhost:{PORT}", wait_until="networkidle")
            page.wait_for_timeout(2500)
            errors = page.locator('[data-testid="stException"]').count()
            if errors:
                print(f"[{scheme}] st.exception topildi!")
                failed = True
            body = page.locator("body").inner_text()
            emojis = re.findall(r"[\U0001F000-\U0001FAFF☀-➿⬀-⯿]", body)
            if emojis:
                print(f"[{scheme}] sahifada emoji bor: {''.join(sorted(set(emojis)))}")
                failed = True
            path = OUT / f"idle_{scheme}.png"
            page.screenshot(path=str(path), full_page=True)
            print(f"[{scheme}] {path}")
            ctx.close()
        browser.close()
finally:
    proc.terminate()
    try:
        out = proc.communicate(timeout=5)[0]
    except subprocess.TimeoutExpired:
        proc.kill()
        out = proc.communicate()[0]
    tail = "\n".join(out.strip().splitlines()[-15:])
    if "Traceback" in out:
        print("Server log (traceback):\n" + tail)
        failed = True

sys.exit(1 if failed else 0)
