"""Controlled negative cases and unseen card faces from the pre-upgrade audit."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def make(folder):
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40
    )
    for style, col in [
        ("teal", "#126e85"),
        ("gray", "#777777"),
        ("white", "#126e85"),
        ("rectangle", "#126e85"),
        ("shift", "#126e85"),
    ]:
        im = Image.new("RGB", (950, 1160), "#c5c5c5")
        d = ImageDraw.Draw(im)
        d.rectangle(
            (160, 140, 789, 1019), fill="white" if style == "white" else "#0b0b0b"
        )
        d.rectangle(
            (
                220 if style == "shift" else 200,
                180,
                769 if style == "shift" else 749,
                979,
            ),
            fill=col,
        )
        if style != "rectangle":
            d.text((270, 235), "LUNAR GARDEN", font=font, fill="white")
            d.ellipse(
                (320, 400, 650, 730), fill="#aaaaff" if style != "gray" else "#cccccc"
            )
            d.text((250, 850), "Test Series   04/20", font=font, fill="#eeeeee")
        im.save(folder / (style + ".png"))
    Image.new("RGB", (600, 820), "#aaa").save(folder / "blank.png")
