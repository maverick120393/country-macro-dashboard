"""Capture the design checkpoint from a running local Streamlit app."""

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / "docs/screenshots"


def capture(url, theme="light"):
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for name, width in (("desktop", 1440), ("mobile", 390)):
            page = browser.new_page(viewport={"width": width, "height": 2950 if name == "mobile" else 1600}, color_scheme=theme,
                                    device_scale_factor=1, is_mobile=name == "mobile", has_touch=name == "mobile")
            page.goto(url)
            page.locator(".st-key-healthy .js-plotly-plot").nth(1).wait_for(timeout=90000)
            page.wait_for_function("document.querySelectorAll('.kpi').length === 8")
            page.wait_for_function("document.querySelectorAll('.kpi .mini-trend').length === 8 && [...document.querySelectorAll('.mini-trend')].every(el => getComputedStyle(el).backgroundImage.startsWith('url(') && el.clientWidth > 25)")
            page.evaluate("document.fonts.ready")
            section = page.locator(".st-key-healthy")
            box = section.bounding_box()
            height = int(box["y"] + box["height"] + 10)
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_function("""() => [...document.querySelectorAll('.st-key-healthy .js-plotly-plot')]
                .every(e => e.clientWidth > 0 && Math.abs(e.clientWidth - e._fullLayout.width) < 3)""")
            if page.locator("[data-testid=stException]").count():
                raise ValueError("Streamlit reported an exception")
            for el in page.locator(".kpi, .st-key-healthy .js-plotly-plot, .mast-meta").all():
                pos = el.bounding_box()
                if pos["x"] < -1 or pos["x"] + pos["width"] > width + 1:
                    raise ValueError(f"Clipped checkpoint element at {width}px: {pos}")
            box = section.bounding_box()
            path = OUT / f"checkpoint-{name}-{theme}.png"
            page.screenshot(path=path, clip={"x": 0, "y": 0, "width": width,
                                            "height": min(height, int(box["y"] + box["height"] + 6))},
                            animations="disabled")
            print(path)
            page.close()
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8501")
    parser.add_argument("--theme", choices=("dark", "light"), default="light")
    args = parser.parse_args()
    capture(args.url, args.theme)
