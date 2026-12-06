#!/usr/bin/env python3
"""Build the profile art: the guide hero, channel cards, section bars and the sign-off.

Everything renders locally and gets committed. No services, no Actions.

    python3 tools/build.py --src <folder of source screenshots>

Needs rsvg-convert, magick and exiftool on PATH (cards are SVG rasterized to PNG).
"""
import argparse
import base64
import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

# 5x7 pixel font. Each glyph is 7 rows of 5 bits.
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 10001 11001 10101 10011 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010",
    "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111",
    "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    " ": "00000 00000 00000 00000 00000 00000 00000",
    ".": "00000 00000 00000 00000 00000 01100 01100",
    ",": "00000 00000 00000 00000 01100 00100 01000",
    ":": "00000 01100 01100 00000 01100 01100 00000",
    "-": "00000 00000 00000 11111 00000 00000 00000",
    "'": "00100 00100 01000 00000 00000 00000 00000",
    "/": "00001 00010 00010 00100 01000 01000 10000",
    "+": "00000 00100 00100 11111 00100 00100 00000",
    "!": "00100 00100 00100 00100 00100 00000 00100",
    "?": "01110 10001 00001 00010 00100 00000 00100",
    "&": "01100 10010 10100 01000 10101 10010 01101",
    "(": "00010 00100 01000 01000 01000 00100 00010",
    ")": "01000 00100 00010 00010 00010 00100 01000",
    "#": "01010 01010 11111 01010 11111 01010 01010",
    "*": "00000 10101 01110 11111 01110 10101 00000",
    ">": "01000 00100 00010 00001 00010 00100 01000",
}
GLYPH_KEYS = {ch: f"g{i}" for i, ch in enumerate(FONT)}


def glyph_defs(chars):
    """One <path> per glyph, built from horizontal pixel runs."""
    out = []
    for ch in sorted(set(chars)):
        if ch == " ":
            continue
        rows = FONT[ch].split()
        d = []
        for y, row in enumerate(rows):
            x = 0
            while x < 5:
                if row[x] == "1":
                    start = x
                    while x < 5 and row[x] == "1":
                        x += 1
                    d.append(f"M{start} {y}h{x - start}v1h{start - x}z")
                else:
                    x += 1
        out.append(f'<path id="{GLYPH_KEYS[ch]}" d="{"".join(d)}"/>')
    return "".join(out)


def text(s, x, y, scale, fill, cls=""):
    """Pixel text at (x, y), top-left. Advance is 6 px per glyph at scale 1."""
    s = s.upper()
    uses = "".join(
        f'<use href="#{GLYPH_KEYS[ch]}" x="{i * 6}"/>' for i, ch in enumerate(s) if ch != " "
    )
    c = f' class="{cls}"' if cls else ""
    return f'<g{c} fill="{fill}" transform="translate({x} {y}) scale({scale})">{uses}</g>'


def width(s, scale):
    return (len(s) * 6 - 1) * scale


def svg(w, h, body, chars, style="", title=""):
    t = f"<title>{title}</title>" if title else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'shape-rendering="crispEdges">{t}'
        f"<defs>{glyph_defs(chars)}"
        '<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="2" fill="#000" opacity=".22"/></pattern>'
        '<radialGradient id="vig" cx="50%" cy="50%" r="75%">'
        '<stop offset="60%" stop-color="#000" stop-opacity="0"/>'
        '<stop offset="100%" stop-color="#000" stop-opacity=".55"/></radialGradient>'
        f"</defs><style>{style}</style>{body}</svg>"
    )


# Palette: late-'90s cable guide.
NAVY = "#070b2e"
GRID = "#14249a"
GRID_HI = "#2a44d6"
CELL = "#1a30b8"
YELLOW = "#ffe14d"
WHITE = "#f4f6ff"
CYAN = "#5ff3ff"
MAGENTA = "#ff4fd8"

# (channel, show, note) rows in the hero guide. Order = channel number.
LINEUP = [
    ("02", "SONIC CD", "SATURN PORT"),
    ("03", "SNATCHER", "SATURN PORT"),
    ("04", "SNATCHER PATCHER", "SEGA CD"),
    ("05", "SPITETV", "APPLE TV"),
    ("06", "PORT ANY GAME", "AGENT SKILL"),
    ("07", "BATOCERA TOOLBOX", "ARCADE"),
    ("08", "UNIFI SKILLS", "NETWORK"),
    ("09", "ARR STACK SKILLS", "SERVER"),
    ("10", "HOME ASSISTANT", "SMART HOME"),
    ("11", "FAN CONTROL", "DELL R-SERIES"),
    ("12", "PRE-ROLL ROULETTE", "PLEX"),
    ("13", "PSN STATS", "PLAYSTATION"),
    ("14", "FASTFETCH HUD", "MACOS"),
]


def build_hero():
    w, h = 960, 540
    row_h = 46
    top = 236  # first grid row
    view_h = h - top
    chars = set()
    parts = []

    def t(s, *a, **k):
        chars.update(s.upper())
        return text(s, *a, **k)

    # Top half: station ID.
    parts.append(f'<rect width="{w}" height="{h}" fill="{NAVY}"/>')
    parts.append('<rect x="0" y="0" width="960" height="190" fill="url(#sky)"/>')
    title = "TECH NASTY"
    parts.append(t(title, 40 + 6, 58 + 6, 9, MAGENTA))
    parts.append(t(title, 40, 58, 9, YELLOW))
    parts.append(t("RETRO PORTS  .  HOME LAB  .  90S CABLE", 42, 140, 3, CYAN))
    # Clock, colon blinks.
    parts.append(f'<rect x="714" y="22" width="226" height="40" fill="{GRID}" stroke="{GRID_HI}" stroke-width="2"/>')
    parts.append(t("SUN 8", 728, 33, 3, WHITE))
    parts.append(t(":", 728 + 5 * 18, 33, 3, WHITE, "blink"))
    parts.append(t("00", 728 + 6 * 18, 33, 3, WHITE))
    parts.append(t("PM", 728 + 9 * 18 - 4, 33, 3, YELLOW))

    # Time header.
    parts.append(f'<rect x="0" y="190" width="{w}" height="44" fill="{GRID_HI}"/>')
    parts.append(t("CH", 24, 205, 2, YELLOW))
    for i, label in enumerate(["8:00 PM", "8:30 PM", "9:00 PM", "9:30 PM"]):
        parts.append(t(label, 176 + i * 196, 205, 2, WHITE))
    parts.append(f'<rect x="0" y="232" width="{w}" height="4" fill="{YELLOW}"/>')

    # Scrolling grid. Two copies so the loop is seamless.
    rows = []
    for copy in range(2):
        for i, (ch, show, note) in enumerate(LINEUP):
            y = (copy * len(LINEUP) + i) * row_h
            rows.append(f'<rect x="0" y="{y}" width="152" height="{row_h - 4}" fill="{GRID}"/>')
            rows.append(t(ch, 24, y + 12, 3, YELLOW))
            rows.append(f'<rect x="156" y="{y}" width="540" height="{row_h - 4}" fill="{CELL}"/>')
            rows.append(t(show, 172, y + 12, 3, WHITE))
            rows.append(f'<rect x="700" y="{y}" width="260" height="{row_h - 4}" fill="{GRID}"/>')
            rows.append(t(note, 716, y + 16, 2, CYAN))
    loop = len(LINEUP) * row_h
    parts.append(
        f'<clipPath id="grid"><rect x="0" y="{top}" width="{w}" height="{view_h}"/></clipPath>'
        f'<g clip-path="url(#grid)"><g transform="translate(0 {top + 4})">'
        f'<g class="roll">{"".join(rows)}</g></g></g>'
    )

    parts.append(f'<rect width="{w}" height="{h}" fill="url(#scan)"/>')
    parts.append(f'<rect width="{w}" height="{h}" fill="url(#vig)"/>')

    style = (
        f".roll{{animation:roll {len(LINEUP) * 2.4}s linear infinite}}"
        f"@keyframes roll{{from{{transform:translateY(0)}}to{{transform:translateY(-{loop}px)}}}}"
        ".blink{animation:blink 1s steps(1) infinite}"
        "@keyframes blink{50%{opacity:0}}"
        "@media (prefers-reduced-motion:reduce){.roll,.blink{animation:none}}"
    )
    sky = (
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#1b0b4a"/><stop offset="1" stop-color="#07123f"/></linearGradient>'
    )
    doc = svg(w, h, "".join(parts), chars, style, "tech nasty cable guide")
    doc = doc.replace("<defs>", "<defs>" + sky, 1)
    (OUT / "guide.svg").write_text(doc)


def build_bar(name, label, right=""):
    """Section header: a 960x56 guide bar."""
    chars = set(label.upper() + right.upper())
    body = (
        f'<rect width="960" height="56" fill="{GRID}"/>'
        f'<rect y="52" width="960" height="4" fill="{YELLOW}"/>'
        f'<rect x="0" y="0" width="12" height="52" fill="{MAGENTA}"/>'
        + text(label, 32, 14, 4, WHITE)
        + (text(right, 960 - 24 - width(right, 2), 22, 2, CYAN) if right else "")
        + '<rect width="960" height="56" fill="url(#scan)"/>'
    )
    (OUT / f"bar-{name}.svg").write_text(svg(960, 56, body, chars, title=label.lower()))


def build_signoff():
    """SMPTE-style bars with the sign-off card."""
    w, h = 960, 300
    top = ["#c0c0c0", "#c0c000", "#00c0c0", "#00c000", "#c000c0", "#c00000", "#0000c0"]
    mid = ["#0000c0", "#131313", "#c000c0", "#131313", "#00c0c0", "#131313", "#c0c0c0"]
    bw = w / 7
    parts = []
    for i, c in enumerate(top):
        parts.append(f'<rect x="{i * bw:.2f}" y="0" width="{bw + 1:.2f}" height="200" fill="{c}"/>')
    for i, c in enumerate(mid):
        parts.append(f'<rect x="{i * bw:.2f}" y="200" width="{bw + 1:.2f}" height="24" fill="{c}"/>')
    low = [("#00214c", 1.25), ("#ffffff", 1.25), ("#32006a", 1.25), ("#131313", 3.25)]
    x = 0.0
    for c, units in low:
        parts.append(f'<rect x="{x:.2f}" y="224" width="{units * bw + 1:.2f}" height="76" fill="{c}"/>')
        x += units * bw
    line1 = "THIS CONCLUDES OUR"
    line2 = "BROADCAST DAY"
    box_w = 620
    parts.append(f'<rect x="{(w - box_w) / 2}" y="44" width="{box_w}" height="112" fill="#000" opacity=".82"/>')
    parts.append(text(line1, (w - width(line1, 4)) / 2, 62, 4, WHITE))
    parts.append(text(line2, (w - width(line2, 4)) / 2, 110, 4, YELLOW))
    parts.append(f'<rect width="{w}" height="{h}" fill="url(#scan)"/>')
    parts.append(f'<rect width="{w}" height="{h}" fill="url(#vig)"/>')
    (OUT / "signoff.svg").write_text(svg(w, h, "".join(parts), set(line1 + line2), title="this concludes our broadcast day"))


# (slug, channel, title, tag, source image, crop gravity)
CARDS = [
    ("sonic-cd-saturn", "02", "SONIC CD", "SATURN", "sonic-social.png", "center"),
    ("snatcher-saturn", "03", "SNATCHER", "SATURN", "sn-60.png", "north"),
    ("snatcher-uncut-segacd", "04", "SNATCHER PATCHER", "SEGA CD", "uncut-oh-right.png", "center"),
    ("spitetv", "05", "SPITETV", "FREE", "spite-6.png", "north"),
    ("port-any-game-anywhere", "06", "PORT ANY GAME", "SKILL", "paga.png", "north"),
    ("batocera-toolbox", "07", "BATOCERA TOOLBOX", "ARCADE", "bt-main.png", "north"),
]


def build_card(src_dir, tmp, slug, ch, title, tag, image, gravity):
    w, h = 960, 600
    head = 96
    shot = tmp / f"{slug}.png"
    filt = ["-filter", "point"] if image.startswith("sn-") else []
    subprocess.run(
        ["magick", str(src_dir / image), *filt, "-resize", f"{w}x{h - head}^",
         "-gravity", gravity, "-extent", f"{w}x{h - head}", "-strip", str(shot)],
        check=True,
    )
    data = base64.b64encode(shot.read_bytes()).decode()
    chars = set(("CH " + ch + title + tag).upper())
    tag_w = width(tag, 3) + 32
    body = (
        f'<rect width="{w}" height="{h}" fill="{NAVY}"/>'
        f'<image href="data:image/png;base64,{data}" x="0" y="{head}" width="{w}" height="{h - head}" preserveAspectRatio="xMidYMid slice"/>'
        f'<rect y="{head}" width="{w}" height="{h - head}" fill="url(#scan)"/>'
        f'<rect y="{head}" width="{w}" height="{h - head}" fill="url(#vig)"/>'
        f'<rect width="{w}" height="{head}" fill="{GRID}"/>'
        f'<rect y="{head - 6}" width="{w}" height="6" fill="{YELLOW}"/>'
        f'<rect x="0" y="0" width="216" height="{head - 6}" fill="{GRID_HI}"/>'
        + text("CH " + ch, 20, 24, 6, YELLOW)
        + text(title, 240, 30, 5, WHITE)
        + f'<rect x="{w - tag_w - 20}" y="{h - 64}" width="{tag_w}" height="44" fill="{MAGENTA}"/>'
        + text(tag, w - tag_w - 20 + 16, h - 64 + 11, 3, WHITE)
        + f'<rect x="3" y="3" width="{w - 6}" height="{h - 6}" fill="none" stroke="#000" stroke-width="6"/>'
    )
    card_svg = tmp / f"card-{slug}.svg"
    card_svg.write_text(svg(w, h, body, chars))
    out = OUT / f"card-{slug}.png"
    subprocess.run(["rsvg-convert", "-w", str(w), str(card_svg), "-o", str(out)], check=True)
    subprocess.run(["magick", str(out), "-strip", "-quality", "95", "PNG8:" + str(out)], check=False)
    subprocess.run(["exiftool", "-q", "-all=", "-overwrite_original", str(out)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=pathlib.Path, help="folder of source screenshots for the cards")
    args = ap.parse_args()
    for tool in ("rsvg-convert", "magick", "exiftool"):
        if not shutil.which(tool):
            raise SystemExit(f"missing {tool}")
    OUT.mkdir(exist_ok=True)
    build_hero()
    build_bar("lineup", "CHANNEL LINEUP", "PRIME TIME")
    build_bar("now", "NOW AIRING", "WHAT I'M ON")
    build_bar("afterdark", "AFTER DARK", "HOME LAB BLOCK")
    build_signoff()
    if args.src:
        with tempfile.TemporaryDirectory() as d:
            for card in CARDS:
                build_card(args.src, pathlib.Path(d), *card)
    print("built:", ", ".join(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()
