"""Capture the full offline dashboard in both themes and verify responsive rendering."""

import argparse
import csv
import json
import subprocess
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from io import StringIO
from math import ceil
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / "docs/screenshots"


def expected_header():
    log = OUT.parents[1] / "data/refresh_log.jsonl"
    runs = [json.loads(line) for line in log.read_text().splitlines() if line.strip()]
    finished = max(datetime.fromisoformat(run["finished_at_utc"]) for run in runs
                   if run["status"] in {"success", "partial"})
    india = finished.astimezone(ZoneInfo("Asia/Kolkata"))
    central = finished.astimezone(ZoneInfo("America/Chicago"))
    central_fmt = "%H:%M CT" if india.date() == central.date() else "%-d %b %Y, %H:%M CT"
    return runs[-1], f"{india:%-d %b %Y, %H:%M IST} · {central.strftime(central_fmt)}"


def confirm_header(surface):
    run, expected = expected_header()
    pill = surface.locator(".pill")
    assert pill.get_attribute("data-run") == run["run_id"]
    assert surface.locator(".mast-sub").text_content() == "Eight indicators, five questions · primary sources · refreshed daily"
    assert expected in surface.locator(".mast-meta").inner_text()
    assert run["status"] in pill.get_attribute("class").split()
    stale = any(label == "Stale" or label.startswith("Stale ·") for label in surface.locator(".vintage li small").all_text_contents())
    tone = "amber" if run["status"] == "failed" or stale else "green"
    assert tone in pill.get_attribute("class").split()
    return {"run_id": run["run_id"], "displayed_time": expected, "pill": pill.inner_text()}


def capture_live_header(browser, url):
    page = browser.new_page(viewport={"width":1440,"height":1080}, color_scheme="light", device_scale_factor=1)
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=90000)
        run, _ = expected_header()
        # Community Cloud wraps the app in an iframe; a standalone deployment owns its main frame.
        selector = f'.pill:is(.green, .amber)[data-run="{run["run_id"]}"]'
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            app = next((frame for frame in page.frames if frame.locator(selector).count()), None)
            if app:
                break
            page.wait_for_timeout(500)
        else:
            raise RuntimeError(f"Deployed header did not show expected release {run['run_id']} at {url}")
        header = confirm_header(app)
        app.locator(".vintage summary").click()
        panel = app.locator(".vintage .status-panel")
        assert panel.is_visible() and panel.locator("li").count() == len(run["series"])
        assert panel.evaluate("""e => {
            const r=e.getBoundingClientRect();
            return getComputedStyle(e).backgroundColor === 'rgb(250, 248, 243)' &&
              e.contains(document.elementFromPoint(r.left+20, r.top+r.height*.5));
        }"""), "Data vintage must be opaque and above the dashboard"
        app.evaluate("document.fonts.ready")
        box = panel.bounding_box()
        time_box = app.locator(".mast-meta .dates > div:first-child b").bounding_box()
        assert box["y"] >= time_box["y"] + time_box["height"], "Open vintage panel covers the refresh time"
        bottom = ceil(box["y"] + box["height"] + 16)
        destination = OUT.parent / "refresh_demo"
        page.mouse.move(0, 0)
        page.screenshot(path=destination / "live-header.png",
                        clip=dict(x=0, y=0, width=1440, height=bottom), animations="disabled")
        manifest = {"url":page.url, "captured_utc":datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "source_commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(), **header}
        (destination / "capture.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+"\n")
        print(json.dumps(manifest, ensure_ascii=False))
    finally:
        page.close()


def capture(browser, url, name, width, theme):
    page = browser.new_page(viewport={"width": width, "height": 920}, color_scheme=theme,
                            device_scale_factor=1, reduced_motion="reduce", is_mobile=name == "mobile", has_touch=name == "mobile")
    try:
        page.goto(url)
        page.locator(".st-key-csv-oil-inr").wait_for(timeout=90000)
        page.wait_for_function("""() => document.querySelectorAll('.js-plotly-plot').length >= 10 &&
            [...document.querySelectorAll('.js-plotly-plot')].every(e=>e._fullLayout)""")
        page.evaluate("document.fonts.ready")
        assert page.locator(".stApp").evaluate("(e)=>getComputedStyle(e).backgroundColor") == (
            "rgb(20, 34, 37)" if theme == "dark" else "rgb(250, 248, 243)")
        confirm_header(page)
        if name == "mobile":
            assert page.locator(".card-meta").evaluate_all("els=>els.every(e=>e.scrollWidth<=e.clientWidth+1 && getComputedStyle(e).whiteSpace==='normal')")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        clipped = page.locator(".js-plotly-plot:visible").evaluate_all("""plots=>plots.flatMap(p=>{
            const area=p.querySelector('.nsewdrag')?.getBoundingClientRect();
            if(!area || !area.width) return [];
            return [...p.querySelectorAll('.scatterlayer path.point')].filter(el=>{
                const r=el.getBoundingClientRect();return r.width &&
                    (r.left < area.left-1 || r.right > area.right+1 || r.top < area.top-1 || r.bottom > area.bottom+1);
            }).map(el=>el.getAttribute('transform'));
        })""")
        assert not clipped, f"Clipped latest-point markers: {clipped}"
        ink = page.locator(".st-key-section_health path.js-line").first.evaluate("(e)=>getComputedStyle(e).stroke")
        assert ink == ("rgb(98, 198, 188)" if theme == "dark" else "rgb(20, 108, 101)"), ink
        labels = page.locator(".st-key-section_health .annotation-text")
        covid = labels.filter(has_text="COVID base effects")
        a, b = covid.bounding_box(), labels.filter(has_text="GDP base changed").bounding_box()
        assert a["y"] + a["height"] < b["y"]
        assert page.locator(".nav-row a").count() == 6
        assert page.locator(".kpi .status-dot").count() == 8
        assert page.locator(".kpi .mini-trend").evaluate_all("""items=>items.length===8 && items.every(
            e=>e.clientWidth>20 && getComputedStyle(e).backgroundImage.startsWith('url('))""")
        assert page.locator(".card-reading").count() == 10
        assert page.locator(".card-meta").count() == 10
        assert page.locator("details").count() >= 10
        assert not page.locator("[data-testid=stException]").count()
        page.get_by_text("Data vintage", exact=True).click()
        assert page.locator(".vintage li").count() == 24
        page.get_by_text("Data vintage", exact=True).click()
        page.get_by_text("Nominal exchange rate · ₹ per US dollar", exact=True).click()
        assert page.locator(".st-key-section_external .js-plotly-plot:visible").count() == 3
        page.get_by_text("Nominal exchange rate · ₹ per US dollar", exact=True).click()
        page.locator(".run-status").focus()
        assert page.locator(".run-status .status-panel").is_visible() and page.locator(".run-status .status-panel li").count() == 24
        page.locator(".run-status").evaluate("(e)=>e.blur()")
        # Exercise every CSV through its normal user-facing control.
        for button in page.locator("[data-testid=stDownloadButton] button").all():
            button.evaluate("e=>e.scrollIntoView({block:'center'})")
            with page.expect_download() as download:
                button.click()
            rows = list(csv.DictReader(StringIO(download.value.path().read_text(encoding="utf-8-sig"))))
            assert rows and {"date", "series", "value", "units", "source_url"} <= rows[0].keys()
        for label, sample in (("Methodology & sources","Real GDP growth"), ("Refresh log","US Central"),
                              ("Verification","Latest and historical source checks")):
            evidence = page.locator("details").filter(has=page.get_by_text(label, exact=True)).last
            evidence.locator("summary").click()
            if label == "Refresh log":
                assert evidence.locator("[data-testid=stDataFrame]").is_visible()
            else:
                assert evidence.get_by_text(sample, exact=True).first.is_visible()
            evidence.locator("summary").click()
        page.locator(".mast-rule").scroll_into_view_if_needed()
        height = ceil(page.locator(".stMainBlockContainer").bounding_box()["height"]) + 10
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_function("""() => [...document.querySelectorAll('.js-plotly-plot')].every(
            e=>!e.clientWidth || (Math.abs(e._fullLayout.width-e.clientWidth)<3 && e._fullLayout.showlegend===false))""")
        check = page.evaluate("""() => [...document.querySelectorAll('.kpi,.card-meta,.mast-meta,.js-plotly-plot')].every(
            e=>{const r=e.getBoundingClientRect();return r.left>=-1 && r.right<=innerWidth+1})""")
        assert check, f"Horizontal overflow at {width}px"
        assert page.locator(".st-key-csv-oil-inr").bounding_box()["y"] < height
        footer = page.locator("[data-testid=stCaptionContainer]").last
        # Disclosure animations can temporarily inflate the measured page height.
        # Capture to the settled footer, with the masthead at the top of the viewport.
        page.evaluate("""async () => {
            await Promise.allSettled(document.getAnimations().filter(a => a.effect?.getTiming().iterations !== Infinity)
                .map(a => a.finished));
            document.querySelector('[data-testid="stMain"]').scrollTo(0, 0);
        }""")
        footer_box = footer.bounding_box()
        height = ceil(footer_box["y"] + footer_box["height"] + 28)
        if height > page.viewport_size["height"]:
            page.set_viewport_size({"width": width, "height": height})
        assert page.locator(".mast-rule").bounding_box()["y"] < 50
        path = OUT / f"dashboard-{name}-{theme}.png"
        page.mouse.move(0, 0)
        page.screenshot(path=path, clip=dict(x=0, y=0, width=width, height=height), animations="disabled")
        assert page.locator(".nav-row a").evaluate_all(
            "items=>items.every(a=>document.getElementById(a.hash.slice(1)))")
        if name == "mobile" and theme == "light":
            for history, first_year in (("10Y", 2016), ("Max", 2012)):
                page.get_by_role("button", name=history, exact=True).click()
                page.wait_for_function("""year => {
                    const plots = document.querySelectorAll('.st-key-section_health .js-plotly-plot');
                    return plots.length === 2 && plots[1].data &&
                        new Date(plots[1].data[0].x[0]).getUTCFullYear() === year;
                }""", arg=first_year)
                assert not page.locator("[data-testid=stException]").count()
            page.locator(".st-key-section_health summary").last.click()
            assert page.locator(".st-key-section_health").get_by_text("Core starts Jan 2015:", exact=False).is_visible()
        print(f"{path.name} · {width} × {height}", flush=True)
    finally:
        page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8501")
    parser.add_argument("--checkpoint", action="store_true", help="Only desktop light and mobile dark.")
    parser.add_argument("--live-header", action="store_true", help="Capture the deployed masthead and open data vintage panel.")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        if args.live_header:
            capture_live_header(browser, args.url)
        for theme in (() if args.live_header else ("light", "dark")):
            for name, width in (("desktop", 1440), ("mobile", 390)):
                if args.checkpoint and (name, theme) not in {("desktop", "light"), ("mobile", "dark")}:
                    continue
                capture(browser, args.url, name, width, theme)
        browser.close()
