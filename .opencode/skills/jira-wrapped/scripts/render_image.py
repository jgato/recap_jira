#!/usr/bin/env python3
"""
Jira Wrapped image renderer.

Renders each recap page as a colored PNG (terminal look), so the recap can
be shown inline in a chat instead of as uncolored text. Reuses render.py
for the content, so the output is identical to the terminal version.

Usage:
    python3 render_image.py --data DATA.json --out-dir OUT_DIR [--gif] [--open]

Requires Pillow (`pip install pillow`) and a monospace font (DejaVu Sans Mono).
"""
import argparse
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
from contextlib import redirect_stdout

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))

FONT_CANDIDATES = [
    "/usr/share/fonts/dejavu-sans-mono-fonts/DejaVuSansMono.ttf",
    "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
    "/usr/share/fonts/dejavu/DejaVuSansMono.ttf",
    "/Library/Fonts/DejaVuSansMono.ttf",
    "C:\\Windows\\Fonts\\consola.ttf",
]
FONT_SIZE = 16

FG_256 = {
    46: (46, 230, 110), 118: (138, 226, 52), 51: (70, 220, 230),
    201: (230, 80, 220), 220: (240, 196, 50), 208: (240, 140, 50),
    196: (235, 70, 70), 213: (235, 130, 200), 245: (140, 140, 145),
}
DEFAULT_FG = (214, 214, 214)
BRIGHT_WHITE = (255, 255, 255)
BG = (18, 18, 20)
TITLEBAR_BG = (38, 38, 42)
DOTS = [(237, 106, 94), (245, 191, 79), (97, 194, 85)]
ANSI_RE = re.compile(r"(\033\[[0-9;]*m)")


def load_renderer():
    spec = importlib.util.spec_from_file_location("render", os.path.join(HERE, "render.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.clear = lambda: None
    module.pause = lambda *a, **k: None
    return module


def find_font(bold=False):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            if bold:
                bold_path = path.replace(".ttf", "-Bold.ttf")
                if os.path.exists(bold_path):
                    return bold_path
            return path
    raise SystemExit("No monospace font found. Install DejaVu Sans Mono.")


def parse_ansi(text):
    """Turn ANSI-colored text into lines of (text, style) runs."""
    lines, line = [], []
    cur = {"fg": DEFAULT_FG, "bold": False, "dim": False}
    for tok in ANSI_RE.split(text):
        if not tok:
            continue
        if ANSI_RE.fullmatch(tok):
            params = tok[2:-1].split(";") if len(tok) > 3 else ["0"]
            if params == ["0"]:
                cur = {"fg": DEFAULT_FG, "bold": False, "dim": False}
            elif params[0] == "1":
                cur = {**cur, "bold": True}
            elif params[0] == "2":
                cur = {**cur, "dim": True}
            elif params[0] == "97":
                cur = {**cur, "fg": BRIGHT_WHITE}
            elif params[0] == "38" and len(params) >= 3 and params[1] == "5":
                cur = {**cur, "fg": FG_256.get(int(params[2]), DEFAULT_FG)}
            continue
        parts = tok.split("\n")
        for i, part in enumerate(parts):
            if part:
                line.append((part, dict(cur)))
            if i < len(parts) - 1:
                lines.append(line)
                line = []
    lines.append(line)
    return lines


def draw_page(lines, title, fonts, cell_w, line_h, size):
    width, height = size
    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)
    titlebar_h = 34
    draw.rectangle([0, 0, width, titlebar_h], fill=TITLEBAR_BG)
    for i, color in enumerate(DOTS):
        cx = 22 + i * 22
        draw.ellipse([cx - 6, titlebar_h // 2 - 6, cx + 6, titlebar_h // 2 + 6], fill=color)
    draw.text((width / 2, titlebar_h / 2), title, font=fonts[False], fill=(170, 170, 175), anchor="mm")

    y = titlebar_h + 20
    for line in lines:
        x = 26
        for text, style in line:
            font = fonts[bool(style["bold"])]
            color = style["fg"]
            if style["dim"]:
                color = tuple(int(c * 0.6) for c in color)
            draw.text((x, y), text, font=font, fill=color)
            x += font.getlength(text)
        y += line_h
    return img


def main():
    parser = argparse.ArgumentParser(description="Render Jira Wrapped pages as colored PNG images")
    parser.add_argument("--data", required=True, help="path to the data JSON file")
    parser.add_argument("--out-dir", required=True, help="directory to write the images to")
    parser.add_argument("--gif", action="store_true", help="also write an animated jira-wrapped.gif")
    parser.add_argument("--open", action="store_true",
                        help="open the result in the OS image viewer (the GIF if --gif, else page 1)")
    args = parser.parse_args()

    render = load_renderer()
    with open(args.data) as f:
        data = json.load(f)
    user_first = data["meta"]["user"].split()[0].lower()
    title = f"{user_first}@terminal: jira-wrapped"

    pages = [render.page_title, render.page_grind, render.page_battlefields,
             render.page_shape, render.page_timing, render.page_awards, render.page_outro]
    raw = []
    render.PAL = render.Palette()
    for page in pages:
        buf = io.StringIO()
        with redirect_stdout(buf):
            page(data, True)
        raw.append(buf.getvalue())

    # Strip the terminal clear-screen sequences that page functions emit.
    clear_re = re.compile(r"\033\[H\033\[2J\033\[3J")
    parsed = [parse_ansi(clear_re.sub("", t)) for t in raw]

    regular = ImageFont.truetype(find_font(), FONT_SIZE)
    bold = ImageFont.truetype(find_font(bold=True), FONT_SIZE)
    fonts = {False: regular, True: bold}
    cell_w = regular.getlength("M")
    line_h = int(FONT_SIZE * 1.55)

    max_cols = max(sum(len(t) for t, _ in line) for page in parsed for line in page)
    max_rows = max(len(page) for page in parsed)
    size = (int(52 + max_cols * cell_w) + 10, int(40 + max_rows * line_h) + 34)

    os.makedirs(args.out_dir, exist_ok=True)
    images = []
    for i, page in enumerate(parsed, start=1):
        img = draw_page(page, title, fonts, cell_w, line_h, size)
        out = os.path.join(args.out_dir, f"jira-wrapped-page-{i}.png")
        img.save(out)
        images.append(img)
        print(out)

    to_open = images and os.path.join(args.out_dir, "jira-wrapped-page-1.png")
    if args.gif:
        gif_path = os.path.join(args.out_dir, "jira-wrapped.gif")
        images[0].save(gif_path, save_all=True, append_images=images[1:],
                       duration=2200, loop=0, optimize=True)
        print(gif_path)
        to_open = gif_path

    if args.open and to_open:
        open_in_viewer(to_open)


def open_in_viewer(path):
    if sys.platform == "darwin":
        subprocess.Popen(["open", path])
    elif sys.platform == "win32":
        os.startfile(path)
    else:
        subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    sys.exit(main())
