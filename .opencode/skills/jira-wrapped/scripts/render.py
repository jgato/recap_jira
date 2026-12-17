#!/usr/bin/env python3
"""
Jira Wrapped renderer.

Renders a Spotify-Wrapped-style terminal recap from a JSON data file.
This script only renders; all data must be gathered first (via the
Atlassian MCP, see ../SKILL.md and ../reference/jql-cookbook.md) and
written to a JSON file matching ../reference/data-schema.json.

Usage:
    python3 render.py --data /path/to/jira-wrapped-data.json
    python3 render.py --data data.json --auto       # force auto-advance
    python3 render.py --data data.json --no-color    # plain text
"""
import json
import os
import re
import sys
import time
import argparse


# ---------------------------------------------------------------------------
# Color handling
# ---------------------------------------------------------------------------
class Palette:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    ITALIC = "\033[3m"
    GREEN = "\033[38;5;46m"
    SPOTIFY_GREEN = "\033[38;5;118m"
    CYAN = "\033[38;5;51m"
    MAGENTA = "\033[38;5;201m"
    YELLOW = "\033[38;5;220m"
    ORANGE = "\033[38;5;208m"
    RED = "\033[38;5;196m"
    PINK = "\033[38;5;213m"
    GREY = "\033[38;5;245m"
    WHITE = "\033[97m"
    BG_BLACK = "\033[40m"


class NoColor:
    def __getattr__(self, name):
        return ""


PAL = Palette()
WIDTH = 72


def c(text, *styles):
    if not styles:
        return str(text)
    return "".join(styles) + str(text) + PAL.RESET


def strip_ansi(text):
    return re.sub(r"\033\[[0-9;]*m", "", text)


def clear():
    os.system("cls" if os.name == "nt" else "clear")


def center(text, width=WIDTH):
    visible_len = len(strip_ansi(text))
    pad = max(0, (width - visible_len) // 2)
    return " " * pad + text


def rule(char="-", width=WIDTH, color=None):
    line = char * width
    print(c(line, color) if color else line)


def art(lines, color=None, indent=4):
    pad = " " * indent
    for line in lines:
        print(pad + (c(line, color) if color else line))


def header(page_no, total, title, color):
    clear()
    print()
    tag = " PAGE {}/{} ".format(page_no, total)
    print(center(c(tag, PAL.BOLD, PAL.BG_BLACK, PAL.WHITE)))
    print()
    rule("=", WIDTH, color)
    print(center(c(title, PAL.BOLD, color)))
    rule("=", WIDTH, color)
    print()


def bar(label, value, max_value, width=28, color=None, unit=""):
    color = color or PAL.GREEN
    filled = int(round((value / max_value) * width)) if max_value else 0
    filled = max(0, min(width, filled))
    bar_str = "#" * filled + "." * (width - filled)
    label_str = "{:<16}".format(label)
    print("  {} {} {}{}".format(label_str, c(bar_str, color), value, unit))


def pause(auto, seconds=2.2):
    print()
    if auto:
        rule(".", WIDTH, PAL.GREY)
        time.sleep(seconds)
        return
    try:
        input(center(c("[Enter] continue   ·   Ctrl+C quit", PAL.DIM, PAL.GREY)))
    except (EOFError, KeyboardInterrupt):
        print()
        sys.exit(0)


# ---------------------------------------------------------------------------
# ASCII art (plain strings, not raw, so trailing backslashes are safe)
# ---------------------------------------------------------------------------
ART_INTRO = [
    "      ___________________ ",
    "     /                   \\ ",
    "    |   *  J I R A  *     |",
    "    |      W R A P P E D  |",
    "    |   ___________       |",
    "     \\__|_|_|_|_|_|_|____/ ",
    "        |_|_|_|_|_|_|      ",
]

ART_TICKET = [
    " .------------------------------------.",
    " |  (o)                          (o)  |",
    " |     J I R A   T I C K E T   >8     |",
    " |  . . . . . . . . . . . . . . . . .  |",
    " |     'admit one (1) developer'       |",
    " |  (o)                          (o)  |",
    " '--------------------------------------'",
]

ART_FLAG = [
    "          /|",
    "         / |",
    "        /  |",
    "       / X |",
    "      /____|",
    "         ||",
    "         ||",
    "      ~~~||~~~~  BATTLEFIELDS  ~~~~",
]

ART_BUG = [
    "            \\   |   /",
    "             \\  |  /",
    "          .___\\_|_/___.",
    "         /     (o)     \\",
    "        |  .--------.   |",
    "        |  |  x  x  |   |",
    "        |  '--------'   |",
    "         \\_____________/",
    "          /   / \\   \\ ",
    "         /   /   \\   \\ ",
]

ART_CLOCK = [
    "           _.-'''''-._",
    "         .'    12     '.",
    "        /    \\   |      \\ ",
    "       | 9  ---+---   3  |",
    "        \\      |       /",
    "         '.    6    .'",
    "           '-._____.-'",
    "          tick... tock...",
]

ART_TROPHY = [
    "           ___________",
    "          '._==_==_=_.'",
    "          .-\\:      /-.",
    "         | (|:.     |) |",
    "          '-|:.     |-'",
    "            \\::.    /",
    "             '::. .'",
    "               ) (",
    "             _.' '._",
    "            '-------'",
]

ART_OUTRO = [
    "     *   .  @  .   *   .  @  .   *",
    "           T H A T 'S   A   W R A P",
    "     *   .  @  .   *   .  @  .   *",
]


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_title(d, auto):
    clear()
    print("\n")
    art(ART_INTRO, PAL.SPOTIFY_GREEN, indent=18)
    print()
    meta = d["meta"]
    print(center(c("{}'s {} in Jira".format(meta["user"], meta["period_label"]), PAL.BOLD, PAL.WHITE)))
    print(center(c("{} -> {}  ·  {}".format(meta["period_start"], meta["period_end"], meta["site"]), PAL.DIM, PAL.GREY)))
    print("\n")
    print(center(c("5 pages. Zero therapy. All real data.", PAL.ITALIC, PAL.CYAN)))
    pause(auto, 2.5)


def page_grind(d, auto):
    header(1, 5, "THE GRIND", PAL.GREEN)
    art(ART_TICKET, PAL.GREEN)
    g = d["grind"]
    print()
    print(center(c("You opened  {}  tickets".format(g["created"]), PAL.BOLD, PAL.WHITE)))
    print(center(c("You closed  {}  tickets".format(g["resolved"]), PAL.BOLD, PAL.WHITE)))
    print(center(c("You still have  {}  open and staring at you".format(g["open"]), PAL.BOLD, PAL.YELLOW)))
    print(center(c("You left  {}  comments".format(g["comments"]), PAL.BOLD, PAL.CYAN)))
    print()
    ratio = round(g["resolved"] / g["created"] * 100) if g["created"] else 0
    print(center(c("Close rate: {}% of what you opened".format(ratio), PAL.DIM, PAL.GREY)))
    if g["comments"] > g["created"] + g["resolved"]:
        print(center(c("Verdict: you talk about tickets more than you close them.", PAL.ITALIC, PAL.MAGENTA)))
    pause(auto)


def page_battlefields(d, auto):
    header(2, 5, "YOUR BATTLEFIELDS", PAL.ORANGE)
    art(ART_FLAG, PAL.ORANGE)
    print()
    projects = d["projects"]
    top = projects[:6]
    max_val = top[0][1] if top else 1
    for name, val in top:
        bar(name, val, max_val, color=PAL.ORANGE)
    print()
    total_all = sum(v for _, v in projects) or 1
    total_other = sum(v for _, v in projects[6:])
    main_proj, main_val = projects[0]
    share = round(main_val / total_all * 100)
    print(center(c("{}% of your year happened inside {}.".format(share, main_proj), PAL.BOLD, PAL.WHITE)))
    if total_other:
        print(center(c("(plus {} stray tickets scattered across {} other projects)".format(
            total_other, max(len(projects) - 6, 0)), PAL.DIM, PAL.GREY)))
    pause(auto)


def page_shape(d, auto):
    header(3, 5, "SHAPE OF YOUR WORK", PAL.RED)
    art(ART_BUG, PAL.RED)
    print()
    print(center(c("Created:", PAL.BOLD, PAL.WHITE)))
    created = d["types_created"]
    max_c = created[0][1] if created else 1
    for name, val in created:
        bar(name, val, max_c, color=PAL.RED)
    print()
    print(center(c("Resolved:", PAL.BOLD, PAL.WHITE)))
    resolved = d["types_resolved"]
    max_r = resolved[0][1] if resolved else 1
    for name, val in resolved:
        bar(name, val, max_r, color=PAL.GREEN)
    print()
    bugs_created = dict(created).get("Bug", 0)
    bugs_resolved = dict(resolved).get("Bug", 0)
    print(center(c("You squashed {} bugs and birthed {} new ones.".format(bugs_resolved, bugs_created), PAL.ITALIC, PAL.YELLOW)))
    if bugs_created > bugs_resolved:
        print(center(c("Net bug population: still growing. Nature finds a way.", PAL.DIM, PAL.GREY)))
    pause(auto)


def activity_line(ev):
    parts = []
    if ev.get("created"):
        parts.append("{} opened".format(ev["created"]))
    if ev.get("resolved"):
        parts.append("{} closed".format(ev["resolved"]))
    if ev.get("comments"):
        parts.append("{} comments".format(ev["comments"]))
    return " · ".join(parts) if parts else "quiet one, somehow"


def page_timing(d, auto):
    header(4, 5, "TIMING IS EVERYTHING", PAL.CYAN)
    art(ART_CLOCK, PAL.CYAN)
    print()

    mm = d["most_active_month"]
    print(center(c("MOST ACTIVE MONTH: {}".format(mm["label"]), PAL.BOLD, PAL.YELLOW)))
    print(center(c(activity_line(mm), PAL.WHITE)))
    print()

    md = d["most_active_day"]
    print(center(c("MOST ACTIVE DAY: {}, {}".format(md["weekday"], md["date"]), PAL.BOLD, PAL.ORANGE)))
    print(center(c(activity_line(md), PAL.WHITE)))
    print()

    dows = d["comments_by_dow"]
    max_d = max((v for _, v in dows), default=1) or 1
    busiest_dow = max(dows, key=lambda x: x[1]) if dows else ("-", 0)
    print(center(c("Comment activity by weekday - peak: {} ({} comments)".format(
        busiest_dow[0], busiest_dow[1]), PAL.BOLD, PAL.WHITE)))
    for name, val in dows:
        bar(name, val, max_d, width=22, color=PAL.PINK)
    print()
    res = d["resolution"]
    print(center(c("Average time to close a ticket: {:.1f} days".format(res["avg_days"]), PAL.DIM, PAL.GREY)))
    fastest_label = "same day!" if res["fastest"]["days"] < 1 else "{:.0f} days".format(res["fastest"]["days"])
    print(center(c("Fastest close: {} - {} ({})".format(
        res["fastest"]["key"], fastest_label, res["fastest"]["summary"][:40]), PAL.GREEN)))
    slow_days = res["slowest"]["days"]
    print(center(c("Slowest close: {} - {:.0f} days ({:.1f} years!)".format(
        res["slowest"]["key"], slow_days, slow_days / 365), PAL.RED)))
    pause(auto)


def personality_title(d):
    g = d["grind"]
    comments, created, resolved = g["comments"], g["created"], g["resolved"]
    top_project = d["projects"][0][0] if d.get("projects") else "Jira"
    types_created = d.get("types_created", [])
    if comments > (created + resolved) * 1.3:
        return '"THE {} COMMENTATOR" -- more words than tickets'.format(top_project)
    if types_created and dict(types_created).get("Bug", 0) >= max(v for _, v in types_created):
        return '"THE BUG WHISPERER OF {}"'.format(top_project)
    return '"THE QUIET FORCE BEHIND {}"'.format(top_project)


def page_awards(d, auto):
    header(5, 5, "AWARDS & YOUR JIRA PERSONALITY", PAL.MAGENTA)
    art(ART_TROPHY, PAL.YELLOW)
    print()
    oo = d["oldest_open"]
    mc = d["most_commented_ticket"]
    print(center(c("The 'It's Fine, I'll Get To It' Award", PAL.BOLD, PAL.YELLOW)))
    print(center(c("  {} ({}) - open for {} days".format(oo["key"], oo["project"], oo["age_days"]), PAL.WHITE)))
    print(center(c('  "{}"'.format(oo["summary"][:50]), PAL.DIM, PAL.GREY)))
    print()
    print(center(c("Hottest Thread You Were Part Of", PAL.BOLD, PAL.RED)))
    print(center(c("  {} - {} comments and counting".format(mc["key"], mc["total"]), PAL.WHITE)))
    print()
    collab = d.get("collaborators", {})
    top_r = collab.get("top_reporters_to_me", [[None, 0]])[0]
    top_a = collab.get("top_assignees_from_me", [[None, 0]])[0]
    if top_r[0] or top_a[0]:
        print(center(c("Work Besties", PAL.BOLD, PAL.CYAN)))
        if top_r[0]:
            print(center(c("  Sent you the most tickets: {} ({})".format(top_r[0], top_r[1]), PAL.WHITE)))
        if top_a[0]:
            print(center(c("  Received the most tickets from you: {} ({})".format(top_a[0], top_a[1]), PAL.WHITE)))
        print()
    rule("-", WIDTH, PAL.MAGENTA)
    print(center(c("Your Jira Personality:", PAL.DIM, PAL.GREY)))
    print(center(c(personality_title(d), PAL.BOLD, PAL.MAGENTA)))
    rule("-", WIDTH, PAL.MAGENTA)
    pause(auto)


def page_outro(d, auto):
    clear()
    print("\n")
    art(ART_OUTRO, PAL.SPOTIFY_GREEN, indent=2)
    print()
    g = d["grind"]
    print(center(c("{} opened - {} closed - {} comments later...".format(
        g["created"], g["resolved"], g["comments"]), PAL.WHITE)))
    print(center(c("...you're still here. Respect.", PAL.ITALIC, PAL.CYAN)))
    print()
    print(center(c("See you next sprint.", PAL.DIM, PAL.GREY)))
    print("\n")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Jira Wrapped -- render a Jira year-in-review recap")
    parser.add_argument("--data", default=None, help="path to the data JSON file (see reference/data-schema.json)")
    parser.add_argument("--auto", action="store_true", help="auto-advance slides without waiting for Enter")
    parser.add_argument("--no-color", action="store_true", help="disable ANSI colors")
    args = parser.parse_args()

    global PAL
    if args.no_color:
        PAL = NoColor()

    data_path = args.data
    if not data_path:
        here = os.path.dirname(os.path.abspath(__file__))
        fallback = os.path.join(here, "data.json")
        if os.path.exists(fallback):
            data_path = fallback
        else:
            print("error: --data PATH is required (no data.json found next to this script)", file=sys.stderr)
            sys.exit(1)

    with open(data_path) as f:
        d = json.load(f)

    # When stdin isn't a real interactive terminal (e.g. invoked by an agent
    # through a tool call), there's nothing to wait Enter on -- auto-advance.
    auto = args.auto or not sys.stdin.isatty()

    pages = [page_title, page_grind, page_battlefields, page_shape, page_timing, page_awards, page_outro]
    for page in pages:
        page(d, auto)


if __name__ == "__main__":
    main()
