"""Save dashboard pictures for the report. Bank names stay hidden."""
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

from bankrun import config as c

PORT = 8599


def main():
    srv = subprocess.Popen([sys.executable, "-m", "streamlit", "run", str(c.ROOT / "app" / "dashboard.py"),
                            "--server.port", str(PORT), "--server.address", "127.0.0.1"], cwd=c.ROOT)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{PORT}/_stcore/health", timeout=2)
                break
            except OSError:
                time.sleep(1)
        with sync_playwright() as p:
            b = p.chromium.launch(channel="msedge")
            for page, name in (("Watchlist", "watchlist"), ("Stress test", "stress"), ("Track record", "record")):
                t = b.new_page(viewport={"width": 1280, "height": 1060 if page == "Track record" else 900},
                               device_scale_factor=1.6)
                t.goto(f"http://127.0.0.1:{PORT}/?page={page.replace(' ', '%20')}")
                t.wait_for_selector("[data-testid=stMetric]", timeout=60000)
                if page != "Stress test":
                    t.wait_for_selector("[data-testid=stDataFrame] canvas", timeout=60000)
                t.wait_for_timeout(3000)
                assert t.locator("[data-testid=stException]").count() == 0, f"error on {page}"
                t.screenshot(path=str(c.FIGURES / f"dashboard_{name}.png"))
                t.close()
            b.close()
    finally:
        srv.terminate()


if __name__ == "__main__":
    main()
