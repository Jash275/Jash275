"""Build every SVG in assets/. Run: python scripts/build_assets.py

Text is drawn as vector outlines because GitHub shows SVGs as images,
and images cannot load web fonts.
"""
import random
from functools import cache
from heapq import heappop, heappush
from html import escape
from math import pi
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

# ---------------------------------------------------------------- content ---
ACCOUNTS, EXCEPTIONS, EX_EMPLOYEES, PER_SQUARE = 2398, 1065, 389, 7
HERO = {
    "name": "Jash Jivani",
    "role": "Data, audit analytics and GenAI engineering",
    "status": "IT undergrad at DJSCE Mumbai, open to internships",
    "tagline": ["I test the whole population,", "not a sample."],
    "caption": "2,398 accounts audited, 1,065 exceptions found.",
    "scale": "Each square is about 7 accounts.",
    "legend": [
        ("bright", "Ex-employee still had access", EX_EMPLOYEES),
        ("mid", "Other exception", EXCEPTIONS - EX_EMPLOYEES),
        ("clean", "Clean", ACCOUNTS - EXCEPTIONS),
    ],
}
CARDS = {
    "audit": {
        "title": "IT access audit",
        "lines": ["Tested all 2,398 accounts and scored every", "exception on a 5 by 5 risk matrix."],
        "stack": "Power BI, DAX, Excel",
    },
    "anomaly": {
        "title": "Financial anomaly detection",
        "lines": ["SQL audit queries and an Isolation Forest", "over 217,441 transactions."],
        "stack": "MySQL, Python, Scikit-learn, Power BI",
    },
    "pipeline": {
        "title": "Data quality pipeline",
        "lines": ["Cleans raw retail exports and logs why", "rows were dropped."],
        "stack": "Python, Pandas, OpenPyXL",
    },
    "traceability": {
        "title": "Automotive line traceability",
        "lines": ["Simulated MES: 600 units built, 592 packed,", "8 scrapped by quality checks."],
        "stack": "Python, SQL, SQLite",
    },
}
ROWS_IN, ROWS_OUT = 541909, 397884
STATIONS = ["Load", "Press", "Torque", "Caliper", "Inspect", "Pack"]
BUTTONS = ["Portfolio", "Resume", "LinkedIn", "Email"]  # the first one is filled
TOOLS = {
    "Languages": ["Python", "SQL", "TypeScript", "JavaScript", "Java", "C", "C++"],
    "Data and BI": ["Pandas", "NumPy", "Scikit-learn", "Power BI", "DAX", "Excel VBA", "OpenPyXL"],
    "GenAI": ["LangChain", "LlamaIndex", "RAG", "FAISS", "Weaviate", "AWS Bedrock"],
    "Apps and databases": ["FastAPI", "React", "MySQL", "PostgreSQL", "SQLite", "Git"],
    "Familiar with": ["Next.js", "Node.js", "Docker", "Tableau"],
}
TRACE = 0.3  # opacity of a square the snake has eaten

THEMES = {
    "dark": {
        "panel": "#18181b", "border": "#3f3f46", "text": "#fafafa", "muted": "#a1a1aa",
        "bright": "#33e092", "mid": "#0b8a5c", "clean": "#29292e",
        "chip": "#27272a", "warning": "#fbbf24",
    },
    "light": {
        "panel": "#ffffff", "border": "#d4d4d8", "text": "#27272a", "muted": "#52525b",
        "bright": "#047857", "mid": "#5fd3a6", "clean": "#ececef",
        "chip": "#f4f4f5", "warning": "#b45309",
    },
}

# ------------------------------------------------------------------- text ---
ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "scripts" / "fonts"
OUT = ROOT / "assets"


def load_font(filename, **axes):
    font = hb.Font(hb.Face(hb.Blob.from_file_path(str(FONT_DIR / filename))))
    if axes:
        font.set_variations(axes)
    return font


FONTS = {
    "title": load_font("SairaSemiCondensed-Bold.ttf"),
    "regular": load_font("Inter-Variable.ttf", wght=400),
    "semibold": load_font("Inter-Variable.ttf", wght=600),
}


def num(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def shape(string, font):
    buf = hb.Buffer()
    buf.add_str(string)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    for info in buf.glyph_infos:
        if info.codepoint == 0:
            raise ValueError(f"Missing glyph {string[info.cluster]!r} in {string!r}")
    return list(zip(buf.glyph_infos, buf.glyph_positions))


def text_width(string, size, font):
    return sum(p.x_advance for _, p in shape(string, FONTS[font])) * size / FONTS[font].face.upem


def text(string, x, y, size, font, fill, limit, anchor="start"):
    """Draw one line with its baseline at y. Fails if it leaves the span `limit`."""
    width = text_width(string, size, font)
    if anchor == "end":
        x -= width
    if x < limit[0] - 0.5 or x + width > limit[1] + 0.5:
        raise ValueError(f"{string!r} spans {x:.0f} to {x + width:.0f}, allowed {limit}")
    scale = size / FONTS[font].face.upem
    pen = SVGPathPen(None, ntos=lambda v: num(round(v, 1)))
    for info, pos in shape(string, FONTS[font]):
        glyph_pen = TransformPen(
            pen, (scale, 0, 0, -scale, x + pos.x_offset * scale, y - pos.y_offset * scale))
        FONTS[font].draw_glyph_with_pen(info.codepoint, glyph_pen)
        x += pos.x_advance * scale
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


# ------------------------------------------------------------------- grid ---
STEP, SEGMENTS = 0.085, 7
MOVES = ((1, 0), (0, 1), (-1, 0), (0, -1))  # clockwise, so index * 90 is the heading
SEEDS = 40


def nearest(start, heading, goals, blocked, cols, rows):
    """Shortest path to the nearest goal; between equal lengths, the one with fewest turns."""
    queue, seen = [(0, 0, start, heading, ())], set()
    while queue:
        length, turns, cell, facing, path = heappop(queue)
        if cell in goals and path:
            return list(path)
        if (cell, facing) in seen:
            continue
        seen.add((cell, facing))
        for i, (dx, dy) in enumerate(MOVES):
            nxt = (cell[0] + dx, cell[1] + dy)
            if 0 <= nxt[0] < cols and 0 <= nxt[1] < rows and nxt not in blocked:
                heappush(queue, (length + 1, turns + (i != facing), nxt, i, path + (nxt,)))
    return None


def heading_of(a, b):
    return MOVES.index((b[0] - a[0], b[1] - a[1]))


def try_seed(seed, cols, rows):
    """Return (greens in random order, looped path), or None if the snake gets stuck."""
    rng, start = random.Random(seed), (0, rows // 2)
    cells = [(c, r) for c in range(cols) for r in range(rows) if (c, r) != start]
    # Weighted draw: sparse on the left, denser on the right.
    keys = {cell: rng.random() ** (1 / (0.35 + cell[0] / cols)) for cell in cells}
    greens = sorted(cells, key=keys.get, reverse=True)[:round(EXCEPTIONS / PER_SQUARE)]
    rng.shuffle(greens)

    path, left, last_meal = [start], set(greens), 0
    while left or path[-1] != start:
        heading = heading_of(*path[-2:]) if len(path) > 1 else 0
        leg = nearest(path[-1], heading, left or {start}, set(path[-SEGMENTS:]), cols, rows)
        if leg is None:
            return None
        path += leg
        if left:
            left.discard(path[-1])
            last_meal = len(path) - 1
    # The body must stay clear of the head across the loop seam as well,
    # and the last square must be eaten before the grid refills at 97%.
    loop, steps = path[:-1], len(path) - 1
    clear = all(loop[i] != loop[i - k] for i in range(steps) for k in range(1, SEGMENTS + 1))
    return (greens, path) if clear and last_meal / steps < 0.965 else None


@cache
def solve(cols, rows):
    """Shortest loop among the first SEEDS layouts: less wandering across empty squares."""
    found = [r for seed in range(SEEDS) if (r := try_seed(seed, cols, rows))]
    return min(found, key=lambda r: len(r[1]))


def grid(cols, rows, x0, y0, pitch, size, theme):
    """Return (css, svg) for the population grid and the snake."""
    greens, path = solve(cols, rows)
    bright = set(greens[:round(EX_EMPLOYEES / PER_SQUARE)])
    assert abs(cols * rows - ACCOUNTS / PER_SQUARE) < 1
    assert len(set(greens)) == 152 and len(bright) == 56

    # Route through the cell centres with rounded corners. It starts halfway along the
    # first step, so the loop seam is always on a straight run.
    steps, bend = len(path) - 1, pitch / 2

    def point(cell, towards, distance):
        return (f"{num(x0 + size / 2 + cell[0] * pitch + (towards[0] - cell[0]) * distance)} "
                f"{num(y0 + size / 2 + cell[1] * pitch + (towards[1] - cell[1]) * distance)}")

    route, travelled, arrival = "M" + point(path[0], path[1], bend), 0, {}
    for i in range(1, steps + 1):
        before, cell, after = path[i - 1], path[i], path[1] if i == steps else path[i + 1]
        turn = (heading_of(cell, after) - heading_of(before, cell)) % 4
        leg = bend * pi / 2 if turn else pitch
        if turn:
            route += (f"L{point(cell, before, bend)}A{num(bend)} {num(bend)} 0 0 {int(turn == 1)} "
                      f"{point(cell, after, bend)}")
        arrival.setdefault(cell, travelled + leg / 2)
        travelled += leg
    route += "L" + point(path[0], path[1], bend)
    total, duration, radius = travelled, steps * STEP, num(size * 0.18)

    css = [f".g,.b,.h{{animation:{duration:.3f}s linear infinite}}"]
    svg = [f'<pattern id="c" x="{num(x0)}" y="{num(y0)}" width="{pitch}" height="{pitch}" '
           f'patternUnits="userSpaceOnUse"><rect width="{size}" height="{size}" rx="{radius}" '
           f'fill="{theme["clean"]}"/></pattern><rect x="{num(x0)}" y="{num(y0)}" '
           f'width="{cols * pitch}" height="{rows * pitch}" fill="url(#c)"/>']
    # An eaten square fades to a trace, so the population stays readable all the way round.
    for i, cell in enumerate(sorted(greens)):
        eaten = (arrival[cell] - pitch / 2) / total * 100
        css.append(f"@keyframes g{i}{{0%,{eaten:.2f}%{{opacity:1}}"
                   f"{eaten + 0.3:.2f}%,97%{{opacity:{TRACE}}}100%{{opacity:1}}}}#g{i}{{animation-name:g{i}}}")
        svg.append(f'<rect x="{num(x0 + cell[0] * pitch)}" y="{num(y0 + cell[1] * pitch)}" '
                   f'width="{size}" height="{size}" rx="{radius}" '
                   f'fill="{theme["bright" if cell in bright else "mid"]}" id="g{i}" class="g"/>')

    # Body: stacked dashes on the route that all end at the head. The shorter ones are
    # wider, which tapers the tail. The head follows the same route.
    css.append(f"@keyframes b{{to{{stroke-dashoffset:{num(-total)}}}}}.b{{animation-name:b}}"
               f'@keyframes h{{to{{offset-distance:100%}}}}.h{{offset-path:path("{route}");animation-name:h}}'
               "@media (prefers-reduced-motion:reduce){.g,.b,.h{animation:none}#snake{display:none}}")
    svg.append(f'<defs><path id="r" d="{route}"/></defs><g id="snake" fill="{theme["text"]}">'
               f'<g fill="none" stroke="{theme["text"]}" stroke-linecap="round">')
    layers = 10
    for k in range(layers):
        length = (SEGMENTS - 1) * pitch * (1 - 0.55 * k / (layers - 1))
        width = size * (0.3 + 0.5 * k / (layers - 1))
        svg.append(f'<use href="#r" class="b" stroke-width="{num(width)}" '
                   f'stroke-dasharray="0 {num(total - length)} {num(length)} 0"/>')
    long, wide = size * 1.3, size * 1.06
    svg.append(f'</g><g class="h"><rect x="{num(-long / 2)}" y="{num(-wide / 2)}" width="{num(long)}" '
               f'height="{num(wide)}" rx="{num(wide * 0.46)}"/>'
               + "".join(f'<circle cx="{num(size * 0.24)}" cy="{num(side * size * 0.27)}" r="{num(size * 0.1)}" '
                         f'fill="{theme["panel"]}"/>' for side in (-1, 1)) + "</g></g>")
    return "".join(css), "".join(svg)


# --------------------------------------------------------------- documents ---
def document(width, height, label, body, css="", margin=(0, 0)):
    """margin is transparent space (x, y) around the art: README images cannot have CSS gaps."""
    mx, my = margin
    full_width, full_height = width + 2 * mx, height + 2 * my
    label = escape(label)
    style = f"<style>{css}</style>" if css else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-mx} {-my} {full_width} {full_height}" '
            f'width="{full_width}" height="{full_height}" role="img" aria-label="{label}">'
            f"<title>{label}</title>{style}{body}</svg>\n")


def panel(width, height, theme, radius=20):
    return (f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="{radius}" '
            f'fill="{theme["panel"]}" stroke="{theme["border"]}" stroke-width="2"/>')


def hero_label():
    h = HERO
    return (f'{h["name"]}. {h["role"]}. {h["status"]}. {" ".join(h["tagline"])} '
            f'{h["caption"]} '
            + ", ".join(f"{label}: {count:,}" for _, label, count in h["legend"]) + ".")


def swatch(color, x, y, size, theme):
    box = size * 0.85
    return (f'<rect x="{num(x)}" y="{num(y - box + 1)}" width="{num(box)}" height="{num(box)}" '
            f'rx="4" fill="{theme[color]}"/>')


def hero_desktop(theme):
    x0, x1 = 54, 1226
    span, main, muted = (x0, x1), theme["text"], theme["muted"]
    css, squares = grid(49, 7, x0, 242, 24, 20, theme)
    body = [
        panel(1280, 560, theme),
        text(HERO["name"], x0, 116, 80, "title", main, span),
        text(HERO["role"], x0, 164, 28, "semibold", main, span),
        text(HERO["status"], x0, 201, 26, "regular", muted, span),
        text(HERO["tagline"][0], x1, 106, 46, "title", main, (680, x1), "end"),
        text(HERO["tagline"][1], x1, 158, 46, "title", main, (680, x1), "end"),
        squares,
        text(HERO["caption"], x0, 456, 28, "semibold", main, (x0, 780)),
        text(HERO["scale"], x1, 456, 26, "regular", muted, (800, x1), "end"),
    ]
    # Spread the legend so its last item ends on the right edge of the grid.
    size, y = 26, 508
    widths = [size * 0.85 + 12 + text_width(label, size, "regular") + 10
              + text_width(f"{count:,}", size, "semibold") for _, label, count in HERO["legend"]]
    gap = (x1 - x0 - sum(widths)) / (len(widths) - 1)
    x = x0
    for (color, label, count), width in zip(HERO["legend"], widths):
        body += [swatch(color, x, y, size, theme),
                 text(label, x + size * 0.85 + 12, y, size, "regular", muted, span),
                 text(f"{count:,}", x + width, y, size, "semibold", main, span, "end")]
        x += width + gap
    return document(1280, 560, hero_label(), "".join(body), css)


def hero_mobile(theme):
    x0, x1 = 39.5, 680.5
    span, main, muted = (x0, x1), theme["text"], theme["muted"]
    css, squares = grid(19, 18, x0, 332, 34, 29, theme)
    body = [
        panel(720, 1190, theme),
        text(HERO["name"], x0, 100, 80, "title", main, span),
        text(HERO["role"], x0, 147, 28, "semibold", main, span),
        text(HERO["status"], x0, 184, 26, "regular", muted, span),
        text(HERO["tagline"][0], x0, 250, 48, "title", main, span),
        text(HERO["tagline"][1], x0, 301, 48, "title", main, span),
        squares,
        text(HERO["caption"], x0, 986, 27, "semibold", main, span),
        text(HERO["scale"], x0, 1023, 26, "regular", muted, span),
    ]
    size = 26
    for i, (color, label, count) in enumerate(HERO["legend"]):
        y = 1068 + i * 38
        body += [swatch(color, x0, y, size, theme),
                 text(label, x0 + size * 0.85 + 12, y, size, "regular", muted, span),
                 text(f"{count:,}", x1, y, size, "semibold", main, span, "end")]
    return document(720, 1190, hero_label(), "".join(body), css)


# ------------------------------------------------------------------ cards ---
X0, X1 = 40, 740


def bar(x, y, width, height, fill, radius=4):
    return (f'<rect x="{num(x)}" y="{num(y)}" width="{num(width)}" height="{num(height)}" '
            f'rx="{radius}" fill="{fill}"/>')


def audit_visual(theme):
    parts = [(EXCEPTIONS - EX_EMPLOYEES, ("Other", "exceptions"), theme["mid"]),
             (EX_EMPLOYEES, ("Ex-employees",), theme["bright"]),
             (ACCOUNTS - EXCEPTIONS, ("Clean",), theme["border"])]
    starts = [X0]
    for count, _, _ in parts:
        starts.append(starts[-1] + count / ACCOUNTS * (X1 - X0))
    out = []
    for i, (count, label, fill) in enumerate(parts):
        out.append(bar(starts[i], 84, starts[i + 1] - starts[i] - (4 if i < 2 else 0), 64, fill))
        # The last label sits on the right edge: the narrow middle segment needs the room.
        x, anchor = (X1, "end") if i == 2 else (starts[i], "start")
        room = [(X0, starts[1] - 24), (starts[1], 600), (610, X1)][i]
        out.append(text(f"{count:,}", x, 68, 40, "title", theme["text"], room, anchor))
        out += [text(line, x, 178 + j * 29, 25, "regular", theme["muted"], room, anchor)
                for j, line in enumerate(label)]
    return "".join(out)


def anomaly_visual(theme):
    pitch, flagged = (X1 - X0 + 6) / 50, 33
    out = [bar(X0 + i * pitch, 98 if i == flagged else 126, pitch - 6, 98 if i == flagged else 70,
               theme["bright" if i == flagged else "border"], 2) for i in range(50)]
    out.append(text("1 in 50 flagged for review", X0 + (flagged + 1) * pitch - 6, 76, 28, "semibold",
                    theme["text"], (X0, X1), "end"))
    return "".join(out)


def pipeline_visual(theme):
    out = []
    for y, count, label, fill in ((66, ROWS_IN, "rows in", "border"), (156, ROWS_OUT, "valid rows out", "bright")):
        value = f"{count:,}"
        out += [text(value, X0, y, 32, "title", theme["text"], (X0, X1)),
                text(label, X0 + text_width(value, 32, "title") + 10, y, 24, "regular", theme["muted"], (X0, X1)),
                bar(X0, y + 14, count / ROWS_IN * (X1 - X0), 30, theme[fill])]
    return "".join(out)


def traceability_visual(theme):
    held, radius, y = 2, 26, 124
    xs = [X0 + 40 + i * (X1 - X0 - 80) / 5 for i in range(6)]
    out = [f'<path d="M{num(a)} {y}H{num(b)}" stroke="{theme["bright" if i < held else "border"]}" stroke-width="6"/>'
           for i, (a, b) in enumerate(zip(xs, xs[1:]))]
    for i, (x, name) in enumerate(zip(xs, STATIONS)):
        fill, line = ((theme["bright"], theme["bright"]) if i < held else
                      (theme["warning"], theme["warning"]) if i == held else (theme["panel"], theme["border"]))
        out.append(f'<circle cx="{num(x)}" cy="{y}" r="{radius}" fill="{fill}" stroke="{line}" stroke-width="6"/>')
        if i < held:
            out.append(f'<path d="M{num(x - 10)} {y + 1}l7 8l13 -16" fill="none" stroke="{theme["panel"]}" '
                       'stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')
        if i == held:
            out += [bar(x - 10, y - 12, 7, 24, theme["panel"], 1), bar(x + 3, y - 12, 7, 24, theme["panel"], 1)]
        half = text_width(name, 23, "regular") / 2
        out.append(text(name, x - half, 190, 23, "regular", theme["text" if i == held else "muted"],
                        (x - 62, x + 62)))
    note = "Unit held until torque passes"
    half = text_width(note, 25, "semibold") / 2
    out.append(text(note, xs[held] - half, 68, 25, "semibold", theme["warning"], (X0, X1)))
    return "".join(out)


def card(key, theme):
    c = CARDS[key]
    body = [panel(780, 452, theme), globals()[f"{key}_visual"](theme),
            text(c["title"], X0, 274, 42, "title", theme["text"], (X0, X1))]
    body += [text(line, X0, 320 + i * 36, 28, "regular", theme["text"], (X0, X1))
             for i, line in enumerate(c["lines"])]
    body.append(text(c["stack"], X0, 410, 25, "regular", theme["muted"], (X0, X1)))
    return document(780, 452, f'{c["title"]}. {" ".join(c["lines"])} Built with {c["stack"]}.', "".join(body),
                    margin=(8, 12))


# ------------------------------------------------------ buttons and tools ---
def button(label, theme):
    width = round(text_width(label, 17, "semibold")) + 40
    filled = label == BUTTONS[0]
    fill, line = (theme["bright"],) * 2 if filled else (theme["chip"], theme["border"])
    body = (f'<rect x="0.5" y="0.5" width="{width - 1}" height="39" rx="8" fill="{fill}" stroke="{line}"/>'
            + text(label, 20, 26, 17, "semibold", theme["panel" if filled else "text"], (20, width - 19)))
    return document(width, 40, label, body, margin=(2, 4))


def tools(theme, mobile):
    width, margin, size = (720, 40, 28) if mobile else (1280, 54, 23)
    height, pad, gap = size + 28, 18 if mobile else 14, 12 if mobile else 10
    left = margin if mobile else 308
    y, body = 44, []
    for group, names in TOOLS.items():
        if mobile:
            body.append(text(group, margin, y + 28, 30, "semibold", theme["text"], (margin, width - margin)))
            y += 48
        else:
            body.append(text(group, margin, y + 34, 24, "semibold", theme["text"], (margin, left - 12)))
        x = left
        for name in names:
            chip = text_width(name, size, "regular") + 2 * pad
            if x + chip > width - margin:
                x, y = left, y + height + gap
            body += [bar(x, y, chip, height, theme["chip"], 8),
                     text(name, x + pad, y + height / 2 + size * 0.36, size, "regular", theme["text"],
                          (left, width - margin))]
            x += chip + gap
        y += height + (36 if mobile else 22)
    total = y + (44 - 36 if mobile else 44 - 22)
    label = "Tools. " + ". ".join(f"{group}: {', '.join(names)}" for group, names in TOOLS.items()) + "."
    return document(width, total, label, panel(width, total, theme) + "".join(body))


def main():
    OUT.mkdir(exist_ok=True)
    for mode, theme in THEMES.items():
        files = {
            "hero": hero_desktop(theme),
            "hero-mobile": hero_mobile(theme),
            "tools": tools(theme, mobile=False),
            "tools-mobile": tools(theme, mobile=True),
            **{f"card-{key}": card(key, theme) for key in CARDS},
            **{f"button-{label.lower()}": button(label, theme) for label in BUTTONS},
        }
        for name, svg in files.items():
            assert len(svg) < 200_000, f"{name} is over 200 KB"
            (OUT / f"{name}-{mode}.svg").write_text(svg, encoding="utf-8", newline="\n")
    print(f"Wrote {len(files) * len(THEMES)} files to {OUT}")


if __name__ == "__main__":
    main()
