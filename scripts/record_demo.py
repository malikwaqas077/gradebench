"""Captioned walkthrough. The mp4 is written where you pass it, never committed.

    python scripts/record_demo.py /path/GradeBench_Demo_Waqas_Ahmad.mp4
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = "https://waqas-thinkcentre-m91p.tail92ae0.ts.net/gradebench/"
DOCS = ROOT / "docs"
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DOCS / "GradeBench_Demo_Waqas_Ahmad.mp4"
TMP = Path("/tmp/gradebench-frames")
W, H = 1440, 900

OVERLAY = """
([kind, title, sub]) => {
  let el = document.getElementById('gb-cap');
  if (!el) { el = document.createElement('div'); el.id = 'gb-cap'; document.body.appendChild(el); }
  if (kind === 'none') { el.style.display = 'none'; return; }
  if (kind === 'card') {
    el.style.cssText = 'display:flex;position:fixed;inset:0;z-index:2147483647;background:#141210;' +
      'color:#f3eee6;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:72px;' +
      'font-family:Georgia,serif;';
    el.innerHTML = '<div style="font-size:56px;margin-bottom:18px">' + title + '</div>' +
                   '<div style="font-size:26px;line-height:1.45;max-width:980px;font-family:Segoe UI,sans-serif">' + sub + '</div>';
  } else {
    el.style.cssText = 'display:block;position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:2147483647;width:1100px;' +
      'background:rgba(20,18,16,.94);color:#f3eee6;padding:16px 26px;border-radius:12px;' +
      'font-family:Segoe UI,sans-serif;border:1px solid #4a4036;';
    el.innerHTML = '<div style="font-size:14px;letter-spacing:.08em;text-transform:uppercase;color:#e08a45;margin-bottom:6px">' +
                   title + '</div><div style="font-size:22px;line-height:1.4">' + sub + '</div>';
  }
}
"""


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)
    frames: list[tuple[Path, float]] = []
    shots = {
        "tray": False,
        "even": False,
        "worn": False,
        "label": False,
        "limits": False,
    }
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": W, "height": H})
        page.goto(URL, wait_until="networkidle", timeout=120_000)
        page.get_by_role("button", name="Northline Heron Even print").wait_for(timeout=120_000)

        def snap(kind, title="", sub="", hold=6.0, shot=None):
            page.evaluate(OVERLAY, [kind, title, sub])
            page.wait_for_timeout(400)
            path = TMP / f"frame_{len(frames):03d}.png"
            page.screenshot(path=str(path))
            frames.append((path, hold))
            if shot and not shots[shot]:
                shutil.copy(path, DOCS / f"{shot}.png")
                shots[shot] = True

        def hide():
            page.evaluate(OVERLAY, ["none", "", ""])

        snap(
            "card",
            "GradeBench",
            "A grading desk for the University of Salford × Ace Grading KTP."
            "<br><br>Waqas Ahmad"
            "<br><br>The cards are stand-ins. The grade on the label is not an Ace grade.",
            8.0,
        )
        snap(
            "bar",
            "1 · The tray",
            "Start with an even card, then an off-centre one. Whitening and the pale rub are painted on, so the desk can be checked.",
            8.0,
            "tray",
        )
        hide()
        page.get_by_role("button", name="Northline Heron Even print").click()
        page.get_by_role("heading", name="Northline Heron").wait_for(timeout=120_000)
        page.wait_for_timeout(800)
        snap(
            "bar",
            "2 · Even print",
            "The card is found on the bench, squared, and the four margins are measured. This one sits inside the published Gem Mint split.",
            11.0,
            "even",
        )
        hide()
        page.get_by_role("button", name="Bench photo").click()
        page.wait_for_timeout(600)
        snap(
            "bar",
            "3 · The photograph",
            "The bench photo is what arrives. The squared card is what the margins are read from. The scale assumes a 63 mm card. It is not a 1/1000 mm stage.",
            9.0,
        )
        hide()
        page.get_by_role("button", name="Tray").click()
        page.get_by_role("button", name="Quiet Lantern Off-centre").click()
        page.get_by_role("heading", name="Quiet Lantern").wait_for(timeout=120_000)
        page.wait_for_timeout(800)
        snap(
            "bar",
            "4 · Off-centre, nothing else painted",
            "Centring uses Ace's published front bands. This card is far enough off that centring sits two grades below the other three, so the suggestion carries OC.",
            12.0,
            "worn",
        )
        hide()
        page.get_by_role("button", name="Note from the figures").click()
        page.wait_for_timeout(1200)
        snap(
            "bar",
            "5 · A note from the figures",
            "With no model key, the note is filled from the measurement. It says this is a desk suggestion, not an Ace grade.",
            8.0,
        )
        hide()
        page.get_by_role("button", name="Save decision").click()
        page.get_by_alt_text("Draft label").wait_for(timeout=30_000)
        page.wait_for_timeout(600)
        snap(
            "bar",
            "6 · The draft label",
            "The grader's numbers are stored. The label says it is a draft, and that it is not an Ace certification.",
            9.0,
            "label",
        )
        hide()
        page.get_by_role("button", name="Decisions").click()
        page.get_by_role("heading", name="Decisions").wait_for()
        page.wait_for_timeout(700)
        snap(
            "bar",
            "7 · What was saved",
            "Each override stays on the desk. That log is the set a later model would learn from. This version does not train on it.",
            8.0,
        )
        hide()
        page.get_by_role("button", name="Limits").click()
        page.get_by_role("heading", name="What this desk is").wait_for()
        page.wait_for_timeout(800)
        snap(
            "bar",
            "8 · The limit",
            "On the hold-out stand-ins, centring error is 0.63 percentage points, against 8.29 for a guess of 50/50. The perfect flag scores are on wear this desk was built to see.",
            11.0,
            "limits",
        )
        snap(
            "card",
            "GradeBench",
            "github.com/malikwaqas077/gradebench"
            "<br>waqas-thinkcentre-m91p.tail92ae0.ts.net/gradebench/"
            "<br><br>Waqas Ahmad",
            7.0,
        )
        browser.close()

    list_path = TMP / "frames.txt"
    lines = []
    for path, dur in frames:
        lines.append(f"file '{path}'")
        lines.append(f"duration {dur:.2f}")
    lines.append(f"file '{frames[-1][0]}'")
    list_path.write_text("\n".join(lines) + "\n")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise SystemExit("ffmpeg not found")
    subprocess.run(
        [
            ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(list_path),
            "-vf", f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-crf", "28", "-preset", "medium",
            "-movflags", "+faststart", str(OUT),
        ],
        check=True,
    )
    print("wrote", OUT, OUT.stat().st_size)


if __name__ == "__main__":
    main()
