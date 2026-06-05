"""Render monospace text (e.g. CLI output) to a terminal-style PNG.

Used to capture milestone proof for CLI/backend stages that have no browser UI
yet. Usage: python tools/text_to_png.py <input.txt> <output.png> [title]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BG = (30, 32, 38)
FG = (220, 223, 228)
TITLEBAR = (45, 48, 56)
ACCENT = (97, 175, 239)
PAD = 24
LINE_H = 22


def _font(size: int):
    for path in [
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/SFNSMono.ttf",
        "/Library/Fonts/Courier New.ttf",
    ]:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def render(text: str, out_path: str, title: str = "ATS Match Analyzer") -> None:
    lines = text.rstrip("\n").split("\n")
    font = _font(15)
    title_font = _font(13)
    width = max(640, max((len(ln) for ln in lines), default=0) * 9 + 2 * PAD)
    height = 2 * PAD + 40 + len(lines) * LINE_H

    img = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 36], fill=TITLEBAR)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([PAD + i * 22, 13, PAD + i * 22 + 12, 25], fill=c)
    d.text((width // 2 - len(title) * 3, 11), title, font=title_font, fill=(150, 153, 160))

    y = 40 + PAD // 2
    for ln in lines:
        color = ACCENT if ("Match Rate" in ln or "✕" in ln) else FG
        d.text((PAD, y), ln, font=font, fill=color)
        y += LINE_H
    img.save(out_path)


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    ttl = sys.argv[3] if len(sys.argv) > 3 else "ATS Match Analyzer"
    render(Path(src).read_text(), dst, ttl)
    print(f"wrote {dst}")
