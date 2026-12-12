"""Render screenshot memo gaya terminal dengan PIL (tanpa browser headless).

Pakai: python3 tools/make_screenshots.py
Menghasilkan docs/screenshot-*.png dari examples/*.md.
Screenshot batch dibuat dari output batch live yang disimpan di
docs/batch-output.txt bila ada.
"""
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
BG, FG, DIM, ACCENT = (13, 17, 23), (230, 237, 243), (139, 148, 158), (88, 166, 255)
GREEN, AMBER, RED = (63, 185, 80), (210, 153, 34), (248, 81, 73)
EMOJI = {"✅": "[OK] ", "⚠️": "[!] ", "⛔": "[X] ", "ℹ️": "[i] "}


def clean(line):
    for k, v in EMOJI.items():
        line = line.replace(k, v)
    return line.replace("**", "").replace("`", "")


def render(cmd, text, out, width_chars=98):
    lines = [f"$ {cmd}", ""]
    for raw in text.splitlines():
        lines.extend(textwrap.wrap(clean(raw), width_chars,
                                   subsequent_indent="  ") or [""])
    size, pad, lh = 15, 28, 21
    font = ImageFont.truetype(FONT, size)
    font_b = ImageFont.truetype(FONT_B, size)
    W = int(pad * 2 + font.getlength("M") * width_chars)
    H = pad * 2 + lh * len(lines)
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    y = pad
    for line in lines:
        color, f = FG, font
        if line.startswith("$ ") or line.startswith("# "):
            color = ACCENT
            f = font_b if line.startswith("# ") else font
        elif line.startswith("## "):
            color, f = DIM, font_b
        elif "Vonis: AMAN" in line:
            color, f = GREEN, font_b
        elif "Vonis: HATI-HATI" in line:
            color, f = AMBER, font_b
        elif "Vonis: HINDARI" in line:
            color, f = RED, font_b
        d.text((pad, y), line, font=f, fill=color)
        y += lh
    img.save(out)
    print(out, img.size)


if __name__ == "__main__":
    (ROOT / "docs").mkdir(exist_ok=True)
    render("./cek-ca --offline fixtures/bonk.json",
           (ROOT / "examples/memo-bonk.md").read_text(),
           ROOT / "docs/screenshot-memo-bonk.png")
    render("./cek-ca --offline fixtures/copycat-bonk.json",
           (ROOT / "examples/memo-copycat-bonk.md").read_text(),
           ROOT / "docs/screenshot-memo-copycat.png")
    batch = ROOT / "docs/batch-output.txt"
    if batch.exists():
        render("./cek-ca --batch daftar-ca.txt", batch.read_text(),
               ROOT / "docs/screenshot-batch.png")
