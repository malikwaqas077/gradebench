"""Disposable Chrome context for local or public acceptance testing."""

from playwright.sync_api import sync_playwright
from fresh_inputs import make
import json, os, xml.etree.ElementTree as ET
from pathlib import Path

out = Path("/tmp/gb2-check")
make(out)
url = os.environ.get("GB_URL", "http://localhost:8568/gradebench/")
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome")
    t = b.new_page(viewport={"width": 1440, "height": 1000}, accept_downloads=True)
    t.set_default_timeout(25000)
    errors = []
    t.on("pageerror", lambda e: errors.append(str(e)))
    t.goto(url)

    def click(x):
        t.get_by_role("button", name=x, exact=True).first.click()

    def snap(n):
        t.evaluate("window.scrollTo(0,0)")
        t.wait_for_timeout(340)
        t.screenshot(path=str(out / (n + ".png")))

    def idle():
        t.locator(".processing").wait_for(state="detached", timeout=90000)

    def run(label):
        with t.expect_response(lambda r: "/api/inspect" in r.url, timeout=60000):
            click(label)
        idle()

    def download(button, ext):
        with t.expect_download() as d:
            click(button)
        file = out / ("decision." + ext)
        d.value.save_as(file)
        assert file.stat().st_size > 50
        return file

    t.get_by_text("Front centring", exact=True).wait_for(timeout=60000)
    idle()
    snap("01-desk")
    click("Original")
    snap("02-original")
    click("Corners")
    snap("03-corners")
    run("Apply corners")
    click("Margins")
    snap("04-margins")
    run("Apply margins")
    click("Back")
    snap("05-back")
    for x in t.locator(".region").all():
        x.get_by_text("Dismiss").click()
    click("Front")
    click("Mark")
    t.locator(".plane").click(position={"x": 115, "y": 145})
    click("Squared")
    for x in t.locator(".region").all():
        x.get_by_text("Confirm").click()
    snap("06-regions")
    click("OCR")
    click("Identity")
    snap("07-identity")
    assert t.locator(".candidate").count() == 3
    click("None of these · use OCR")
    assert t.locator(".candidate.selected").count() == 0
    t.locator(".candidate").first.click()
    t.get_by_label("Variant", exact=True).fill("First print")
    click("Clean")
    click("Decision")
    t.locator("select").nth(1).select_option("6")
    t.locator("textarea").fill(
        "Review example. Rechecked the upper corner manually. The lower pale mark requires a second opinion. Confirmed the printed variant."
    )
    click("Plum")
    t.locator("input[type=checkbox]").check()
    snap("08-review")
    if not t.get_by_role("button", name="Save decision").is_enabled():
        print(t.locator(".controls").inner_text())
    click("Save decision")
    t.locator("[role=dialog]").wait_for()
    snap("09-label")
    svg = download("Label SVG", "svg")
    ET.parse(svg)
    record = json.loads(download("Evidence JSON", "json").read_text())
    assert record["scores"]["corners"] == 6
    click("View decisions")
    assert "First print" in download("Export CSV", "csv").read_text()
    snap("10-log")
    t.reload()
    click("Decisions")
    t.get_by_text("Reopen", exact=True).wait_for()
    click("Reopen")
    click("Decision")
    t.locator("textarea").fill("Second inspection")
    t.locator("input[type=checkbox]").check()
    click("Save decision")
    t.get_by_text("Decision saved · R2").wait_for()
    click("Close")
    click("Catalogue")
    snap("11-catalogue")
    click("New intake")
    t.locator("dialog input").count()
    t.locator("[role=dialog] input").first.set_input_files(str(out / "teal.png"))
    t.locator("[role=dialog] input").last.set_input_files(str(out / "gray.png"))
    run("Inspect 1 card")
    snap("12-upload")
    assert t.locator("h1").inner_text() == "LUNAR GARDEN"
    click("Decision")
    assert "Manual only" in t.locator(".grade").inner_text()
    click("New intake")
    t.locator("[role=dialog] input").first.set_input_files(
        [
            str(out / (n + ".png"))
            for n in ("rectangle", "blank", "shift", "white", "gray")
        ]
    )
    run("Inspect 5 cards")
    snap("13-reject")
    assert "No grade issued" in t.locator("body").inner_text()
    t.locator(".item").nth(2).click()
    assert "75 / 25" in t.locator(".controls").inner_text()
    t.locator(".item").nth(3).click()
    assert "50 / 50" in t.locator(".controls").inner_text()
    t.locator(".item").nth(4).click()
    assert "50 / 50" in t.locator(".controls").inner_text()
    snap("14-gray")
    click("Performance")
    snap("15-performance")
    t.set_viewport_size({"width": 390, "height": 844})
    click("Studio")
    snap("mobile")
    assert t.evaluate("document.documentElement.scrollWidth") <= 390
    assert not errors, errors
    print(
        "PASS paired intake, manual corners and margins, flags, OCR, identity, two saved revisions, exports, six fresh inputs, mobile"
    )
