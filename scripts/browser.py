"""Exercise the static site at its Pages subpath in clean Chromium contexts."""

import argparse
import csv
from contextlib import contextmanager, nullcontext
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from mimetypes import guess_type
from pathlib import Path
from shutil import which
from threading import Thread
from urllib.parse import unquote, urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
CSV = ROOT / "results/hourly.csv"
PREFIX = "/bike-demand-costs/"
PAGES = "https://loaff123.github.io" + PREFIX
SOURCE = "https://github.com/loaff123/bike-demand-costs"
FORECASTS = ("typical", "higher")


class PagesHandler(BaseHTTPRequestHandler):
    """Serve only regular files inside docs/ under the project prefix."""

    def do_GET(self):
        path = unquote(urlsplit(self.path).path)
        file = (DOCS / (path.removeprefix(PREFIX) or "index.html")).resolve()
        if not path.startswith(PREFIX) or not file.is_relative_to(DOCS) or not file.is_file():
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", guess_type(file)[0] or "application/octet-stream")
        self.end_headers()
        self.wfile.write(file.read_bytes())

    def log_message(self, *args):
        pass


@contextmanager
def local_site():
    with ThreadingHTTPServer(("127.0.0.1", 0), PagesHandler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}{PREFIX}"
        finally:
            server.shutdown()
            thread.join()


def check_scores(page, rows, ratio):
    """Independently price the signed CSV errors and check rendered bar lengths."""
    expect(page.locator("#triple")).to_have_attribute("aria-checked", str(ratio == 3).lower())
    totals = []
    for key in FORECASTS:
        errors = (Decimal(row["actual"]) - Decimal(row[key]) for row in rows if row["actual"])
        value = sum(error * ratio if error > 0 else -error for error in errors)
        expect(page.locator("#loss-" + key)).to_have_text(f"{value:,.2f}")
        totals.append(value)
    # Wait for any width transitions. A common linear scale must preserve ratios.
    page.wait_for_function("""expected => {
        const width = id => document.getElementById(id).getBoundingClientRect().width;
        const a = width('bar-typical'), b = width('bar-higher');
        return a > 0 && b > 0 && Math.abs(a - b * expected) < 1;
    }""", arg=float(totals[0] / totals[1]), timeout=3000)
    return page.locator("#verdict").inner_text()


def check_hour(page, rows, index):
    row = rows[index]
    expect(page.locator("#plot")).to_have_attribute("aria-valuenow", str(index))
    expect(page.locator("#time")).to_have_attribute("datetime", row["timestamp"])
    if not row["actual"]:
        text = page.locator("#actual").inner_text().strip()
        assert text and not any(c.isdigit() for c in text), (row, text)
        return
    for key in ("actual", *FORECASTS):
        text = page.locator("#" + key).inner_text().strip()
        assert Decimal(text.replace(",", "")) == Decimal(row[key]), (row, key, text)


def check_gap(page, rows, activate):
    """Scrub into the October outage without assuming chart margins in pixels."""
    plot = page.locator("#plot")
    box = plot.bounding_box()
    left, right = 1, box["width"] - 1
    target = next(i for i, row in enumerate(rows) if not row["actual"])
    for _ in range(10):
        x = (left + right) / 2
        activate("#plot", position={"x": x, "y": box["height"] / 2})
        index = int(plot.get_attribute("aria-valuenow"))
        if not rows[index]["actual"]:
            check_hour(page, rows, index)
            return
        if index < target:
            left = x
        else:
            right = x
    raise AssertionError("Could not scrub into the Oct 29–30 gap")


def check_layout(page, width):
    assert page.evaluate("window.innerWidth") == width
    assert page.evaluate("document.documentElement.scrollWidth") <= width, "Horizontal overflow"


def exercise(browser, base, rows, mobile, screenshots):
    name, width, height = ("mobile", 390, 844) if mobile else ("desktop", 1440, 900)
    context = browser.new_context(viewport={"width": width, "height": height}, locale="en-US",
                                  is_mobile=mobile, has_touch=mobile, device_scale_factor=1)
    page = context.new_page()
    page.set_default_timeout(5000)
    failures, assets = [], []
    page.on("pageerror", lambda error: failures.append(str(error)))
    page.on("console", lambda msg: failures.append(msg.text) if msg.type == "error" else None)
    page.on("requestfailed", lambda req: failures.append((req.url, req.failure)))
    page.on("request", lambda req: assets.append(req.url))
    page.on("response", lambda res: failures.append((res.url, res.status)) if res.status >= 400 else None)
    response = page.goto(base, wait_until="networkidle", timeout=30000)
    assert response.ok and page.url == base, (page.url, response.status)
    page.evaluate("document.fonts.ready")
    assert page.evaluate("[...document.fonts].some(f => f.status === 'loaded')")
    assert page.locator("#source").evaluate("a => a.href").rstrip("/") == SOURCE
    url = page.locator("#download").evaluate("a => a.href")
    assert url.startswith(base) and context.request.get(url).body() == CSV.read_bytes()
    activate = page.tap if mobile else page.click
    week = rows[:5 * 24]
    plot = page.locator("#plot")
    expect(plot).to_have_role("slider")
    expect(page.locator("#triple")).to_have_role("switch")
    expect(page.locator("html")).to_have_attribute("lang", "en")
    expect(page.locator("#week")).to_have_attribute("aria-pressed", "true")
    check_hour(page, rows, 8)
    initial = check_scores(page, week, 1)
    check_layout(page, width)
    if screenshots:
        page.screenshot(path=ROOT / f"screenshots/{name}.png", full_page=False)

    activate("#triple")
    assert check_scores(page, week, 3) != initial
    check_hour(page, rows, 8)
    plot.press("ArrowLeft")
    check_hour(page, rows, 7)
    plot.press("ArrowRight")
    check_hour(page, rows, 8)
    activate("#play")
    expect(page.locator("#play")).to_have_attribute("aria-pressed", "true")
    expect(plot).not_to_have_attribute("aria-valuenow", "8")
    activate("#play")
    expect(page.locator("#play")).to_have_attribute("aria-pressed", "false")
    paused = int(plot.get_attribute("aria-valuenow"))
    # Wait beyond a playback tick to check that pausing stopped the timer.
    page.wait_for_timeout(1200)
    check_hour(page, rows, paused)
    activate("#full")
    expect(page.locator("#full")).to_have_attribute("aria-pressed", "true")
    english = check_scores(page, rows, 3)
    plot.press("End")
    check_hour(page, rows, len(rows) - 1)
    activate("#language")
    expect(page.locator("html")).to_have_attribute("lang", "zh-CN")
    check_hour(page, rows, len(rows) - 1)
    assert check_scores(page, rows, 3) != english
    check_layout(page, width)
    activate("#triple")
    check_scores(page, rows, 1)
    plot.press("Home")
    check_hour(page, rows, 0)
    check_gap(page, rows, activate)
    activate("#triple")
    activate("#reset")
    expect(page.locator("html")).to_have_attribute("lang", "en")
    expect(page.locator("#week")).to_have_attribute("aria-pressed", "true")
    check_hour(page, rows, 8)
    assert check_scores(page, week, 1) == initial
    assert all(url.startswith(base) for url in assets), assets
    assert not failures, failures

    if base == PAGES:
        repo = context.new_page()
        assert repo.goto(SOURCE, wait_until="domcontentloaded", timeout=30000).ok
        link = repo.locator(f'article a[href="{PAGES}"]').first
        expect(link).to_be_visible(timeout=15000)
        assert link.evaluate("a => a.href") == base
    context.close()
    print(f"PASS {name} {width}×{height} • {base} • {len(assets)} requests")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Visit GitHub Pages and the GitHub README")
    parser.add_argument("--screenshots", action="store_true", help="Save opening views in screenshots/")
    args = parser.parse_args()
    with CSV.open(encoding="utf-8", newline="") as data:
        rows = list(csv.DictReader(data))
    site = nullcontext(PAGES) if args.live else local_site()
    with site as base, sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=which("chromium"))
        for mobile in (False, True):
            exercise(browser, base, rows, mobile, args.screenshots)
        browser.close()


if __name__ == "__main__":
    main()
