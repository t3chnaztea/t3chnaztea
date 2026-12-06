#!/usr/bin/env python3
"""Build the profile art: the shelf header, project cards and section bars.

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

# (title, platform) spines on the header shelf, in shelf order.
SHELF = [
    ("SONIC CD", "SATURN"),
    ("SNATCHER", "SATURN"),
    ("NIGHT TRAP", "SATURN"),
    ("MARIO KART GP 2", "GAMECUBE"),
    ("SNATCHER PATCHER", "SEGA CD"),
    ("SPITETV", "APPLE TV"),
    ("PORT ANY GAME", "SKILL"),
    ("BATOCERA TOOLBOX", "ARCADE"),
]
SHELF_CODE = ["#0057b8", "#6d2077", "#c8102e", "#f5c400", "#00857d", "#e4007c", "#3f9c35", "#ff6a13"]
SHELF_BODY = ["#2b2b2b", "#bfc1bd", "#141414", "#e9e9e6"]


def build_hero():
    """Header: wordmark and a shelf of project spines. Rendered to PNG because it uses
    system fonts (DIN Condensed, Helvetica Neue), which an SVG on GitHub can't carry."""
    w, h = 1280, 320
    grey, ink, haz = "#d7d8d4", "#141414", "#f5c400"
    x0, sw, gap, top, hgt = 640, 72, 6, 36, 248
    bot = top + hgt

    def tx(s, x, y, font, size, fill, weight, ls, extra=""):
        return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
                f'fill="{fill}" letter-spacing="{ls}" {extra}>{s}</text>')

    def vt(s, x, y, size, fill, weight, ls):
        return (f'<text transform="translate({x} {y}) rotate(-90)" font-family="Helvetica Neue" '
                f'font-size="{size}" font-weight="{weight}" fill="{fill}" letter-spacing="{ls}">{s}</text>')

    b = [f'<rect width="{w}" height="{h}" fill="{grey}"/>']
    b.append(tx(f"TN 01 - TN {len(SHELF):02d}", 48, 44, "Helvetica Neue", 12, ink, "bold", 3))
    b.append(tx("TECH NASTY", 44, 156, "DIN Condensed", 118, ink, "bold", 1))
    b.append(f'<rect x="48" y="170" width="520" height="3" fill="{ink}"/>')
    b.append(tx("RETRO PORTS AND HOME LAB TOOLS", 48, 200, "Helvetica Neue", 15, ink, "500", 4.2))
    for k, c in enumerate(SHELF_CODE):
        b.append(f'<rect x="{48 + k * 26}" y="226" width="20" height="20" fill="{c}"/>')
    for i, (name, tag) in enumerate(SHELF):
        x = x0 + i * (sw + gap)
        body = SHELF_BODY[i % 4]
        fg = "#f2f2ef" if body in ("#2b2b2b", "#141414") else ink
        b.append(f'<rect x="{x}" y="{top}" width="{sw}" height="{hgt}" fill="{body}"/>')
        b.append(f'<rect x="{x}" y="{top}" width="{sw}" height="12" fill="{SHELF_CODE[i]}"/>')
        b.append(tx(f"TN {i + 1:02d}", x + sw / 2, top + 38, "Helvetica Neue", 11, fg, "bold", 1.5, 'text-anchor="middle"'))
        b.append(f'<rect x="{x + 12}" y="{top + 48}" width="{sw - 24}" height="1.5" fill="{fg}"/>')
        b.append(vt(name, x + 31, bot - 14, 14.5, fg, "bold", 0.8))
        b.append(vt(tag, x + 55, bot - 14, 10.5, fg, "500", 3))
    b.append(f'<rect x="0" y="{bot}" width="{w}" height="{h - bot}" fill="url(#haz)"/>')
    b.append(f'<rect x="0" y="{bot}" width="{w}" height="3" fill="{ink}"/>')
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>'
           '<pattern id="haz" width="40" height="40" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
           f'<rect width="40" height="40" fill="{haz}"/><rect width="20" height="40" fill="{ink}"/></pattern></defs>'
           f'{"".join(b)}</svg>')
    out = OUT / "shelf.png"
    with tempfile.TemporaryDirectory() as d:
        src = pathlib.Path(d) / "shelf.svg"
        src.write_text(doc)
        subprocess.run(["rsvg-convert", "-w", str(w * 2), str(src), "-o", str(out)], check=True)
    subprocess.run(["exiftool", "-q", "-all=", "-overwrite_original", str(out)], check=True)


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


# (slug, channel, title, tag, source image, crop gravity)
CARDS = [
    ("sonic-cd-saturn", "02", "SONIC CD", "SATURN", "sonic-social.png", "center"),
    ("snatcher-saturn", "03", "SNATCHER", "SATURN", "sn-60.png", "north"),
    ("night-trap-saturn", "04", "NIGHT TRAP", "SATURN", "nt-src.png", "center"),
    ("mario-kart-gp2", "05", "MARIO KART GP 2", "GAMECUBE", "mk-src.png", "center"),
    ("snatcher-uncut-segacd", "06", "SNATCHER PATCHER", "SEGA CD", "uncut-oh-right.png", "center"),
    ("spitetv", "07", "SPITETV", "FREE", "spite-6.png", "north"),
    ("port-any-game-anywhere", "08", "PORT ANY GAME", "SKILL", "paga.png", "north"),
    ("batocera-toolbox", "09", "BATOCERA TOOLBOX", "ARCADE", "bt-main.png", "north"),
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
    chars = set((title + tag).upper())
    tag_w = width(tag, 3) + 32
    body = (
        f'<rect width="{w}" height="{h}" fill="{NAVY}"/>'
        f'<image href="data:image/png;base64,{data}" x="0" y="{head}" width="{w}" height="{h - head}" preserveAspectRatio="xMidYMid slice"/>'
        f'<rect y="{head}" width="{w}" height="{h - head}" fill="url(#scan)"/>'
        f'<rect y="{head}" width="{w}" height="{h - head}" fill="url(#vig)"/>'
        f'<rect width="{w}" height="{head}" fill="{GRID}"/>'
        f'<rect y="{head - 6}" width="{w}" height="6" fill="{YELLOW}"/>'
        f'<rect x="0" y="0" width="12" height="{head - 6}" fill="{MAGENTA}"/>'
        + text(title, 32, 30, 5, WHITE)
        + f'<rect x="{w - tag_w - 20}" y="{h - 64}" width="{tag_w}" height="44" fill="{MAGENTA}"/>'
        + text(tag, w - tag_w - 20 + 16, h - 64 + 11, 3, WHITE)
        + f'<rect x="3" y="3" width="{w - 6}" height="{h - 6}" fill="none" stroke="#000" stroke-width="6"/>'
    )
    card_svg = tmp / f"card-{slug}.svg"
    card_svg.write_text(svg(w, h, body, chars))
    out = OUT / f"tile-{slug}.png"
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
    build_bar("projects", "PROJECTS")
    build_bar("status", "NOW")
    build_bar("homelab", "HOME LAB")
    if args.src:
        with tempfile.TemporaryDirectory() as d:
            for card in CARDS:
                build_card(args.src, pathlib.Path(d), *card)
    print("built:", ", ".join(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()
