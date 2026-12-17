#!/usr/bin/env python3
"""
Generates assets/demo.gif for the recap_jira README, by driving the real
scripts/render.py renderer against assets/demo-data.json -- which is
entirely fictional data, made up for this demo. No real Jira data, account
IDs, or names are used anywhere in this repo.

Usage (from the assets/ directory):
    python3 make_demo_gif.py \\
        ../.opencode/skills/jira-wrapped/scripts/render.py \\
        demo-data.json \\
        demo.gif

Requires Pillow (`pip install pillow`) and DejaVu Sans Mono (commonly
preinstalled on Linux; install `dejavu-sans-mono-fonts` otherwise).
"""
import io
import json
import re
import sys
import importlib.util
from contextlib import redirect_stdout

from PIL import Image, ImageDraw, ImageFont

RENDER_PATH = sys.argv[1] if len(sys.argv) > 1 else "../.opencode/skills/jira-wrapped/scripts/render.py"
DATA_PATH = sys.argv[2] if len(sys.argv) > 2 else "demo-data.json"
OUT_PATH = sys.argv[3] if len(sys.argv) > 3 else "demo.gif"

# --- load render.py as a module -------------------------------------------
spec = importlib.util.spec_from_file_location("render", RENDER_PATH)
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)

render.clear = lambda: None
render.pause = lambda *a, **k: None

with open(DATA_PATH) as f:
    data = json.load(f)

PAGE_FUNCS = [
    render.page_title, render.page_grind, render.page_battlefields,
    render.page_shape, render.page_timing, render.page_awards, render.page_outro,
]

frames_raw = []
for fn in PAGE_FUNCS:
    buf = io.StringIO()
    with redirect_stdout(buf):
        fn(data, True)
    frames_raw.append(buf.getvalue())

# --- ANSI -> styled runs ----------------------------------------------------
ANSI_RE = re.compile(r"(\033\[[0-9;]*m)")

FG_256 = {
    46: (46, 230, 110),    # GREEN
    118: (138, 226, 52),   # SPOTIFY_GREEN
    51: (70, 220, 230),    # CYAN
    201: (230, 80, 220),   # MAGENTA
    220: (240, 196, 50),   # YELLOW
    208: (240, 140, 50),   # ORANGE
    196: (235, 70, 70),    # RED
    213: (235, 130, 200),  # PINK
    245: (140, 140, 145),  # GREY
}
DEFAULT_FG = (214, 214, 214)
BRIGHT_WHITE = (255, 255, 255)


def parse_frame(text):
    """Return list of lines; each line is a list of (text, style) runs."""
    lines_runs = []
    cur = {"fg": DEFAULT_FG, "bold": False, "italic": False, "dim": False}
    current_line = []
    for tok in ANSI_RE.split(text):
        if not tok:
            continue
        m = ANSI_RE.match(tok)
        if m:
            params = tok[2:-1].split(";") if len(tok) > 3 else [""]
            if params == ["0"] or params == [""]:
                cur = {"fg": DEFAULT_FG, "bold": False, "italic": False, "dim": False}
            elif params[0] == "1":
                cur = {**cur, "bold": True}
            elif params[0] == "2":
                cur = {**cur, "dim": True}
            elif params[0] == "3":
                cur = {**cur, "italic": True}
            elif params[0] == "97":
                cur = {**cur, "fg": BRIGHT_WHITE}
            elif params[0] == "40":
                pass  # background black -- canvas is already black
            elif params[0] == "38" and len(params) >= 3 and params[1] == "5":
                code = int(params[2])
                cur = {**cur, "fg": FG_256.get(code, DEFAULT_FG)}
            continue
        # plain text token -- may contain newlines
        parts = tok.split("\n")
        for i, part in enumerate(parts):
            if part:
                current_line.append((part, dict(cur)))
            if i < len(parts) - 1:
                lines_runs.append(current_line)
                current_line = []
    lines_runs.append(current_line)
    return lines_runs


frames = [parse_frame(t) for t in frames_raw]

# --- render to images --------------------------------------------------------
FONT_SIZE = 16
PAD_X, PAD_Y = 26, 20
TITLEBAR_H = 34
FONT_DIR = "/usr/share/fonts/dejavu-sans-mono-fonts/"
fonts = {
    (False, False): ImageFont.truetype(FONT_DIR + "DejaVuSansMono.ttf", FONT_SIZE),
    (True, False): ImageFont.truetype(FONT_DIR + "DejaVuSansMono-Bold.ttf", FONT_SIZE),
    (False, True): ImageFont.truetype(FONT_DIR + "DejaVuSansMono-Oblique.ttf", FONT_SIZE),
    (True, True): ImageFont.truetype(FONT_DIR + "DejaVuSansMono-BoldOblique.ttf", FONT_SIZE),
}
probe = ImageFont.truetype(FONT_DIR + "DejaVuSansMono.ttf", FONT_SIZE)
bbox = probe.getbbox("M")
CHAR_W = probe.getlength("M")
LINE_H = int(FONT_SIZE * 1.55)

def line_len(line):
    return sum(len(text) for text, _ in line)


max_cols = max(line_len(line) for frame in frames for line in frame)
max_rows = max(len(frame) for frame in frames)

CANVAS_W = int(PAD_X * 2 + max_cols * CHAR_W) + 10
CANVAS_H = int(PAD_Y * 2 + max_rows * LINE_H) + TITLEBAR_H

BG = (18, 18, 20)
TITLEBAR_BG = (38, 38, 42)
DOTS = [(237, 106, 94), (245, 191, 79), (97, 194, 85)]

png_frames = []
for frame in frames:
    img = Image.new("RGB", (CANVAS_W, CANVAS_H), BG)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, CANVAS_W, TITLEBAR_H], fill=TITLEBAR_BG)
    for i, color in enumerate(DOTS):
        cx = 22 + i * 22
        draw.ellipse([cx - 6, TITLEBAR_H // 2 - 6, cx + 6, TITLEBAR_H // 2 + 6], fill=color)
    title_user = data["meta"]["user"].split()[0].lower()
    draw.text((CANVAS_W / 2, TITLEBAR_H / 2), f"{title_user}@terminal: jira-wrapped",
               font=fonts[(False, False)], fill=(170, 170, 175), anchor="mm")

    y = TITLEBAR_H + PAD_Y
    for line in frame:
        x = PAD_X
        for text, style in line:
            font = fonts[(style["bold"], style["italic"])]
            color = style["fg"]
            if style["dim"]:
                color = tuple(int(c * 0.6) for c in color)
            draw.text((x, y), text, font=font, fill=color)
            x += font.getlength(text)
        y += LINE_H
    png_frames.append(img)

durations = []
for i in range(len(png_frames)):
    durations.append(1400 if i in (0, len(png_frames) - 1) else 2200)

png_frames[0].save(
    OUT_PATH, save_all=True, append_images=png_frames[1:],
    duration=durations, loop=0, optimize=True,
)
print("wrote", OUT_PATH, "size", CANVAS_W, "x", CANVAS_H, "frames", len(png_frames))
