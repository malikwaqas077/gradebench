"""Captioned walkthrough of GradeBench 2.0. The mp4 is written where you pass it, never committed.

    python scripts/record_demo.py /path/GradeBench_Demo_Waqas_Ahmad.mp4

Set GB_URL to record against another host. Uses a fresh browser profile, so no saved decisions leak in.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright
from fresh_inputs import make

ROOT = Path(__file__).resolve().parents[1]
URL = os.environ.get("GB_URL", "https://waqas-thinkcentre-m91p.tail92ae0.ts.net/gradebench/")
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path("/tmp/GradeBench_Demo_Waqas_Ahmad.mp4")
TMP = Path("/tmp/gradebench-frames")
INPUTS = TMP / "inputs"
W, H = 1440, 900

OVERLAY = """
([kind, title, sub]) => {
  let el = document.getElementById('gb-cap');
  if (!el) { el = document.createElement('div'); el.id = 'gb-cap'; document.body.appendChild(el); }
  if (kind === 'none') { el.style.display = 'none'; return; }
  if (kind === 'card') {
    el.style.cssText = 'display:flex;position:fixed;inset:0;z-index:2147483647;background:#091926;' +
      'color:#eef6f3;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:72px;' +
      'font-family:Inter,Segoe UI,sans-serif;';
    el.innerHTML = '<div style="font-size:58px;font-weight:700;margin-bottom:20px;color:#bdf483">' + title + '</div>' +
                   '<div style="font-size:26px;line-height:1.5;max-width:1000px">' + sub + '</div>';
  } else {
    const pos = kind === 'top' ? 'top:96px' : 'bottom:18px';
    el.style.cssText = 'display:block;position:fixed;left:50%;' + pos + ';transform:translateX(-50%);z-index:2147483647;width:1120px;' +
      'background:rgba(9,25,38,.95);color:#eef6f3;padding:15px 26px;border-radius:12px;' +
      'font-family:Inter,Segoe UI,sans-serif;border:1px solid #2c4a5c;box-shadow:0 10px 30px #0006';
    el.innerHTML = '<div style="font-size:14px;letter-spacing:.08em;text-transform:uppercase;color:#bdf483;margin-bottom:6px">' +
                   title + '</div><div style="font-size:21px;line-height:1.42">' + sub + '</div>';
  }
}
"""


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)
    make(INPUTS)
    frames: list[tuple[Path, float]] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        t = browser.new_context(viewport={"width": W, "height": H}).new_page()
        t.set_default_timeout(30_000)
        t.goto(URL, wait_until="networkidle", timeout=120_000)

        def click(name):
            t.get_by_role("button", name=name, exact=True).first.click()

        def idle():
            t.locator(".processing").wait_for(state="detached", timeout=90_000)

        def run(label):
            with t.expect_response(lambda r: "/api/inspect" in r.url, timeout=90_000):
                click(label)
            idle()

        def snap(kind, title="", sub="", hold=7.0):
            t.evaluate("window.scrollTo(0,0)")
            t.evaluate(OVERLAY, [kind, title, sub])
            t.wait_for_timeout(450)
            path = TMP / f"frame_{len(frames):03d}.png"
            t.screenshot(path=str(path))
            frames.append((path, hold))
            t.evaluate(OVERLAY, ["none", "", ""])

        t.get_by_text("Front centring", exact=True).wait_for(timeout=90_000)
        idle()

        snap("card", "GradeBench 2.0",
             "An inspection desk for the University of Salford × Ace Grading KTP."
             "<br><br>The machine measures and flags. The grader decides."
             "<br><br>Waqas Ahmad"
             "<br><span style='font-size:19px;color:#9fb8c4'>Original stand-in prints. The label is not an Ace certification.</span>",
             8.0)
        snap("bar", "1 · Intake",
             "Front and back photographs go in as a pair. A batch queue holds the tray. Each card is squared, then both margins are measured "
             "and mapped to Ace's published centring bands.", 9.0)
        click("Original")
        t.wait_for_timeout(500)
        snap("bar", "2 · What arrived",
             "This is the bench photograph: skewed, on a background. Everything on the desk is measured from the squared card, not this.", 7.0)
        click("Corners")
        t.wait_for_timeout(500)
        snap("bar", "3 · Correctable geometry",
             "If the automatic corners are wrong, the grader drags them and the card is measured again. The margin guides work the same way. "
             "That is how pale and grey frames get handled instead of failing.", 9.0)
        run("Apply corners")
        click("Back")
        t.wait_for_timeout(500)
        snap("bar", "4 · The back",
             "The reverse gets its own centring reading. It is labelled measure-only, because Ace's rear bars are not applied here.", 7.0)
        for x in t.locator(".region").all():
            x.get_by_text("Dismiss").click()
        click("Front")
        click("Squared")
        t.wait_for_timeout(400)
        snap("bar", "5 · Review regions",
             "Whitening comes from a small logistic model on border patches. On held-out patches it caught 70 of 100 scuffs with one false alarm, "
             "so every region has to be confirmed or dismissed. The desk says what it misses.", 10.0)
        click("Mark")
        t.locator(".plane").click(position={"x": 115, "y": 145})
        click("Squared")
        for x in t.locator(".region").all():
            x.get_by_text("Confirm").click()
        t.wait_for_timeout(400)
        snap("bar", "6 · The grader's own marks",
             "The grader can mark a region the model missed. It is recorded as a grader mark, separate from the model's proposals.", 7.0)
        click("OCR")
        click("Identity")
        t.wait_for_timeout(500)
        snap("bar", "7 · Identity",
             "OCR reads the title and number. ORB matching ranks three catalogue prints. A visual resemblance alone never fills in the identity: "
             "the read title has to agree.", 9.0)
        t.locator(".candidate").first.click()
        t.get_by_label("Variant", exact=True).fill("First print")
        click("Clean")
        click("Decision")
        t.locator("select").nth(1).select_option("6")
        t.locator("textarea").fill(
            "Rechecked the upper corner manually. Pale mark lower right needs a second opinion. Variant confirmed."
        )
        t.locator("input[type=checkbox]").check()
        t.wait_for_timeout(400)
        snap("bar", "8 · The decision",
             "The grader sets each subgrade and the overall grade, with a note. Saving needs every flag resolved and a confirmation that "
             "both sides were checked.", 9.0)
        click("Save decision")
        t.locator("[role=dialog]").wait_for()
        t.wait_for_timeout(500)
        snap("bar", "9 · Draft label and evidence",
             "Each save is a numbered revision. The label exports as SVG; the full evidence, images, flags and overrides, as JSON.", 8.0)
        click("View decisions")
        t.wait_for_timeout(600)
        snap("bar", "10 · Decision log",
             "Decisions stay in the grader's browser. The server keeps nothing. Reopening a card makes R2 and keeps R1. The log exports as CSV.", 8.0)
        click("New intake")
        t.locator("[role=dialog] input").first.set_input_files(str(INPUTS / "teal.png"))
        t.locator("[role=dialog] input").last.set_input_files(str(INPUTS / "gray.png"))
        run("Inspect 1 card")
        t.wait_for_timeout(500)
        snap("bar", "11 · A card it has never seen",
             "This print is not in the catalogue. The title is read, the identity is left for the grader, and no automatic overall grade is given.", 9.0)
        click("New intake")
        t.locator("[role=dialog] input").first.set_input_files(
            [str(INPUTS / (n + ".png")) for n in ("rectangle", "blank", "shift", "white", "gray")]
        )
        run("Inspect 5 cards")
        t.wait_for_timeout(500)
        snap("top", "12 · Knowing when not to grade",
             "A plain rectangle and a blank sheet get no grade. White and grey borders switch the whitening model off and say so.", 8.0)
        click("Performance")
        t.wait_for_timeout(600)
        snap("bar", "13 · Performance",
             "Session figures sit next to the model's own test result. In a KTP, this is where Ace's real tray and graders' overrides "
             "would retrain and recalibrate it.", 9.0)
        snap("card", "GradeBench 2.0",
             "github.com/malikwaqas077/gradebench"
             "<br>waqas-thinkcentre-m91p.tail92ae0.ts.net/gradebench/"
             "<br><br>Waqas Ahmad", 6.0)
        browser.close()

    list_path = TMP / "frames.txt"
    lines = []
    for path, dur in frames:
        lines += [f"file '{path}'", f"duration {dur:.2f}"]
    lines.append(f"file '{frames[-1][0]}'")
    list_path.write_text("\n".join(lines) + "\n")
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(list_path),
            "-vf", f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-crf", "26", "-preset", "medium",
            "-movflags", "+faststart", str(OUT),
        ],
        check=True,
    )
    print("wrote", OUT, OUT.stat().st_size, "seconds", sum(d for _, d in frames))


if __name__ == "__main__":
    main()
