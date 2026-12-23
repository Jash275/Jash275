"""Build every SVG in assets/. Run: python scripts/build_assets.py

Text is drawn as vector outlines because GitHub shows SVGs as images,
and images cannot load web fonts.
"""
import random
from functools import cache
from heapq import heappop, heappush

from art import ROOT, THEMES, Route, Scene, document, num, panel, snake, text, text_width
from scenes import SCENES, shelf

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
# side is where the scene stands on desktop. crop trims that much off the top and bottom of the scene.
STRIPS = {
    "lineup": {
        "side": "right", "title": "The snake is hungry.", "crop": 50,
        "lines": ["Five short games."], "button": "Choose a game",
        "scene": "A snake sniffs at a badge, payments, a sales row, a gauge and a page.",
    },
    "audit": {
        "side": "left", "title": "IT access audit", "number": "1,065", "unit": "exceptions",
        "lines": ["Every one of 2,398 accounts tested,", "every exception scored for risk."],
        "tools": "Power BI, DAX, Excel",
        "scene": "A snake lets valid ID badges pass and pulls down the badge of someone who has left.",
    },
    "anomaly": {
        "side": "right", "title": "Financial anomaly detection", "number": "217,441", "unit": "transactions",
        "lines": ["SQL checks and an Isolation Forest", "mark the unusual ones for review."],
        "tools": "MySQL, Python, Scikit-learn, Power BI",
        "scene": "A snake follows a line of transactions and rears up at the unusual one.",
    },
    "pipeline": {
        "side": "left", "title": "Data quality pipeline", "number": "397,884", "unit": "valid rows",
        "lines": ["Cleaned from 541,909 raw rows, with a", "reason logged for what was dropped."],
        "tools": "Python, Pandas, OpenPyXL",
        "scene": "A snake swallows crooked squares and neat ones come out. Broken ones drop into a bin.",
    },
    "traceability": {
        "side": "right", "title": "Automotive line traceability", "number": "592", "unit": "of 600 units packed",
        "lines": ["A simulated assembly line. The other", "8 were scrapped by quality checks."],
        "tools": "Python, SQL, SQLite",
        "scene": "A snake carries a wheel past six stations and waits at the torque station for a green light.",
    },
    "research": {
        "side": "left", "title": "Research paper", "crop": 50,
        "lines": ["Hybrid legal summarization and", "RAG-based Q&A, co-authored and", "accepted at ISICVA 2026."],
        "scene": "A snake slips between document pages and brings one line to a question mark, which becomes a check.",
    },
    "asleep": {
        "side": "right", "title": "All 2,398 checked.",
        "lines": ["Open to internships and", "entry-level roles."],
        "scene": "The snake is curled up asleep.",
    },
}
BUTTONS = ["Portfolio", "Resume", "LinkedIn", "Email"]  # the first one is filled
TOOLS = {
    "Languages": ["Python", "SQL", "TypeScript", "JavaScript", "Java", "C", "C++"],
    "Data and BI": ["Pandas", "NumPy", "Scikit-learn", "Power BI", "DAX", "Excel VBA", "OpenPyXL"],
    "GenAI": ["LangChain", "LlamaIndex", "RAG", "FAISS", "Weaviate", "AWS Bedrock"],
    "Apps and databases": ["FastAPI", "React", "MySQL", "PostgreSQL", "SQLite", "Git"],
    "Familiar with": ["Next.js", "Node.js", "Docker", "Tableau"],
}
TRACE = 0.3  # opacity of a square the snake has eaten

# ------------------------------------------------------------------- grid ---
SEGMENTS, MAX_LOOP, SEEDS = 7, 34, 24
MOVES = ((1, 0), (0, 1), (-1, 0), (0, -1))  # clockwise, so index * 90 is the heading
NAME = """
####..##...###.#..#
...#.#..#.#....#..#
...#.#..#.#....#..#
...#.####..##..####
...#.#..#....#.#..#
#..#.#..#....#.#..#
.##..#..#.###..#..#
""".split()
LETTER_ENDS = (4, 9, 14, 19)  # columns where J, A, S and H stop


def nearest(start, heading, goals, blocked, costly, allowed):
    """Cheapest path to the nearest goal; between equal costs, the one with fewest turns."""
    queue, seen = [(0, 0, start, heading, ())], set()
    while queue:
        cost, turns, cell, facing, path = heappop(queue)
        if cell in goals and path:
            return list(path)
        if (cell, facing) in seen:
            continue
        seen.add((cell, facing))
        for i, (dx, dy) in enumerate(MOVES):
            nxt = (cell[0] + dx, cell[1] + dy)
            if nxt in allowed and nxt not in blocked:
                heappush(queue, (cost + (40 if nxt in costly else 1), turns + (i != facing), nxt, i, path + (nxt,)))
    return None


def heading_of(a, b):
    return MOVES.index((b[0] - a[0], b[1] - a[1]))


def try_seed(seed, cols, rows, name_at):
    """Return (letters, mid squares, looped path), or None if the snake gets stuck or spoils the name."""
    rng, start = random.Random(seed), (0, rows // 2 if cols > 19 else 0)
    left, top = name_at
    bright = {(left + c, top + r) for r, line in enumerate(NAME) for c, mark in enumerate(line) if mark == "#"}
    letters = [{b for b in bright if (LETTER_ENDS[i - 1] if i else 0) <= b[0] - left < end}
               for i, end in enumerate(LETTER_ENDS)]
    near_name = {(c, r) for c in range(left - 1, left + 20) for r in range(top - 1, top + 8)}
    cells = {(c, r) for c in range(cols) for r in range(rows)}
    # The name spans the whole grid, so the snake may pass it through the margin outside.
    allowed = cells | {(c, r) for c, r in near_name if -1 <= c <= cols and -1 <= r <= rows}
    free = sorted(cells - near_name - {start})
    # Weighted draw: sparser on the left.
    keys = {cell: rng.random() ** (1 / (1.5 + cell[0] / cols)) for cell in free}
    mid = set(sorted(free, key=keys.get, reverse=True)[:round(EXCEPTIONS / PER_SQUARE) - len(bright)])

    path, last_meal = [start], 0
    for goals in [set(mid), *map(set, letters), {start}]:
        while goals:
            heading = heading_of(*path[-2:]) if len(path) > 1 else 0
            costly = bright - set(path) - goals
            leg = nearest(path[-1], heading, goals, set(path[-SEGMENTS:]), costly, allowed)
            if leg is None or costly & set(leg):
                return None
            path += leg
            goals -= set(leg)
        if path[-1] != start:
            last_meal = len(path) - 1
    # The body must stay clear of the head across the loop seam as well,
    # and the last square must be eaten before the grid refills at 97%.
    loop, steps = path[:-1], len(path) - 1
    clear = all(loop[i] != loop[i - k] for i in range(steps) for k in range(1, SEGMENTS + 1))
    return (letters, mid, path) if clear and last_meal / steps < 0.965 else None


@cache
def solve(cols, rows, name_at):
    """Shortest loop among the first SEEDS layouts: less wandering across empty squares."""
    found = [r for seed in range(SEEDS) if (r := try_seed(seed, cols, rows, name_at))]
    return min(found, key=lambda r: len(r[2]))


def grid(cols, rows, name_at, x0, y0, pitch, size, theme):
    """Return (css, svg) for the population grid and the snake."""
    letters, mid, path = solve(cols, rows, name_at)
    bright = set().union(*letters)
    assert abs(cols * rows - ACCOUNTS / PER_SQUARE) < 1
    assert [len(letter) for letter in letters] == [12, 16, 12, 16]
    assert len(bright) == round(EX_EMPLOYEES / PER_SQUARE) == 56 and len(mid) == 96 and not bright & mid

    # The route starts halfway along the first step, so the loop seam is always on a straight run.
    centres = [(x0 + size / 2 + c * pitch, y0 + size / 2 + r * pitch) for c, r in path]
    seam = tuple((a + b) / 2 for a, b in zip(centres[0], centres[1]))
    route = Route([seam, *centres[1:], seam], pitch / 2)
    arrival = {}
    for cell, distance in zip(path[1:], route.vertex[1:]):
        arrival.setdefault(cell, distance)
    scene, radius = Scene(min(MAX_LOOP, (len(path) - 1) * 0.085), 0), num(size * 0.18)

    svg = [f'<pattern id="c" x="{num(x0)}" y="{num(y0)}" width="{pitch}" height="{pitch}" '
           f'patternUnits="userSpaceOnUse"><rect width="{size}" height="{size}" rx="{radius}" '
           f'fill="{theme["clean"]}"/></pattern><rect x="{num(x0)}" y="{num(y0)}" '
           f'width="{cols * pitch}" height="{rows * pitch}" fill="url(#c)"/>']
    # An eaten square fades to a trace, so the population stays readable all the way round.
    for cell in sorted(bright | mid):
        eaten = (arrival[cell] - pitch / 2) / route.length * 100
        fade = scene.animate({(0, eaten): "opacity:1", (eaten + 0.3, 97): f"opacity:{TRACE}", 100: "opacity:1"}, "linear")
        svg.append(f'<rect{fade} x="{num(x0 + cell[0] * pitch)}" y="{num(y0 + cell[1] * pitch)}" '
                   f'width="{size}" height="{size}" rx="{radius}" fill="{theme["bright" if cell in bright else "mid"]}"/>')
    svg.append(snake(scene, route, {0: 0, 100: route.length}, size, (SEGMENTS - 1) * pitch, theme,
                     easing="linear", closed=True, blink=(12, 37, 61, 84)))
    return scene.style(".a{animation:none}#snake{display:none}"), "".join(svg)


def hero_label():
    h = HERO
    return (f'{h["name"]}. {h["role"]}. {h["status"]}. {" ".join(h["tagline"])} '
            f'{h["caption"]} '
            "A snake eats the green squares; the brightest ones spell JASH. "
            + ", ".join(f"{label}: {count:,}" for _, label, count in h["legend"]) + ".")


def swatch(color, x, y, size, theme):
    box = size * 0.85
    return (f'<rect x="{num(x)}" y="{num(y - box + 1)}" width="{num(box)}" height="{num(box)}" '
            f'rx="4" fill="{theme[color]}"/>')


def hero_desktop(theme):
    x0, x1 = 54, 1226
    span, main, muted = (x0, x1), theme["text"], theme["muted"]
    css, squares = grid(49, 7, (15, 0), x0, 242, 24, 20, theme)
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
    css, squares = grid(19, 18, (0, 5), x0, 332, 34, 29, theme)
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


# ----------------------------------------------------------------- strips ---
def strip_label(c):
    fact = f'{c["number"]} {c["unit"]}. ' if "number" in c else ""
    tools = f' Built with {c["tools"]}.' if "tools" in c else ""
    action = f' {c["button"]}.' if "button" in c else ""
    return f'{c["title"].rstrip(".")}. {fact}{c.get("text") or " ".join(c["lines"])}{tools}{action} {c["scene"]}'


def strip(c, stage, theme, mobile):
    """The scene on a solid stage, with the facts in c beside it (below it on a phone)."""
    scene, art = stage
    big, zoom, crop = "number" in c, 720 / 640 if mobile else 1, c.get("crop", 0)
    tall = (400 - 2 * crop) * zoom
    block = 42 * len(c["lines"]) + (92 if "button" in c else 0)
    if mobile:
        width, x, left, y = 720, 0, 40, tall + 62
        height = tall + (316 if big else 100 + block)
    else:
        width, height, right = 1280, tall, c["side"] == "right"
        x, left = (640, 60) if right else (0, 700)
        y = 92 if big else (height - 58 - block) / 2 + 46
    span = (left, left + (640 if mobile else 530))
    body = (f'<clipPath id="p"><rect x="1" y="1" width="{width - 2}" height="{num(height - 2)}" rx="20"/></clipPath>'
            f'<clipPath id="w"><rect width="640" height="{400 - 2 * crop}"/></clipPath>' + panel(width, round(height), theme)
            + f'<g clip-path="url(#p)"><g transform="translate({x} 0) scale({zoom})" clip-path="url(#w)">'
            f'<rect width="640" height="400" fill="{theme["mid"]}"/><g transform="translate(0 {-crop})">{art}</g></g></g>')
    size = 44 if big else 54
    body += text(c["title"], left, y, size, "title", theme["text"], span)
    if big:
        y += 92 if mobile else 104
        body += (text(c["number"], left, y, 92, "title", theme["bright"], span)
                 + text(c["unit"], left + text_width(c["number"], 92, "title") + 16, y, 30, "semibold", theme["text"], span))
    y += 14 if big else 8
    for line in c["lines"]:
        y += 38 if big else 42
        body += text(line, left, y, 28 if big else 31, "regular", theme["text"], span)
    if big:
        body += text(c["tools"], left, y + 56 - 6 * mobile, 26 if mobile else 24, "regular", theme["muted"], span)
    if "button" in c:
        wide = text_width(c["button"], 28, "semibold") + 56
        body += (f'<rect x="{left}" y="{num(y + 30)}" width="{num(wide)}" height="62" rx="12" fill="{theme["bright"]}"/>'
                 + text(c["button"], left + 28, y + 71, 28, "semibold", theme["panel"], span))
    return document(width, round(height), strip_label(c), body, scene.style(), margin=(0, 8))


# ------------------------------------------------------ buttons and tools ---
def button(label, theme, filled=False):
    width = round(text_width(label, 17, "semibold")) + 40
    fill, line = (theme["bright"],) * 2 if filled else (theme["chip"], theme["border"])
    body = (f'<rect x="0.5" y="0.5" width="{width - 1}" height="39" rx="8" fill="{fill}" stroke="{line}"/>'
            + text(label, 20, 26, 17, "semibold", theme["panel" if filled else "text"], (20, width - 19)))
    return document(width, 40, label, body, margin=(2, 4))


def tools(theme, mobile):
    scene, art, width, height = shelf(theme, TOOLS, mobile)
    label = "Tools. " + ". ".join(f"{group}: {', '.join(names)}" for group, names in TOOLS.items()) + "."
    return document(width, height, label, panel(width, height, theme) + art, scene.style())


OUT = ROOT / "assets"


def main():
    OUT.mkdir(exist_ok=True)
    for mode, theme in THEMES.items():
        files = {
            "hero": hero_desktop(theme),
            "hero-mobile": hero_mobile(theme),
            "tools": tools(theme, mobile=False),
            "tools-mobile": tools(theme, mobile=True),
            **{f"scene-{key}": strip(c, SCENES[key](theme), theme, mobile=False) for key, c in STRIPS.items()},
            **{f"scene-{key}-mobile": strip(c, SCENES[key](theme), theme, mobile=True) for key, c in STRIPS.items()},
            **{f"button-{label.lower()}": button(label, theme, label == BUTTONS[0]) for label in BUTTONS},
        }
        for name, svg in files.items():
            assert len(svg) < 200_000, f"{name} is over 200 KB"
            (OUT / f"{name}-{mode}.svg").write_text(svg, encoding="utf-8", newline="\n")
    print(f"Wrote {len(files) * len(THEMES)} files to {OUT}")


if __name__ == "__main__":
    main()
