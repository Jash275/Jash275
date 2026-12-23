"""The project scenes. Each one is a 640 x 400 stage where the snake does the job.

Every function returns (scene, svg). Times are percents of the scene's loop.
"""
from math import cos, pi, sin

from art import THEMES, Route, Scene, num, snake, snake_head, text, text_width

W, H = 640, 400
MARK = THEMES["dark"]["bright"]  # what a game marks as deciding, in both themes


def rect(x, y, w, h, fill, r=6, extra=""):
    return f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{num(r)}" fill="{fill}"{extra}/>'


def circle(x, y, r, fill, extra=""):
    return f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" fill="{fill}"{extra}/>'


def line(d, colour, width, extra=""):
    return (f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{num(width)}" '
            f'stroke-linecap="round" stroke-linejoin="round"{extra}/>')


def move(x=0, y=0, more=""):
    return f"transform:translate({num(x)}px,{num(y)}px){more}"


# ------------------------------------------------------------------ audit ---
def badge(theme, left_company):
    """An ID badge centred on the origin. An ex-employee's badge is lit up but has nobody in it."""
    fill, ink = (theme["bright"], theme["panel"]) if left_company else (theme["panel"], theme["mid"])
    person = "M-26 26a26 24 0 0 1 52 0z"
    out = rect(-48, -62, 96, 124, fill, 12) + rect(-13, -54, 26, 7, theme["mid"], 3.5)
    if left_company:
        dash = f' stroke="{ink}" stroke-width="4" stroke-dasharray="6 6"'
        out += f'<circle cy="-16" r="15" fill="none"{dash}/><path d="{person}" fill="none"{dash}/>'
    else:
        out += circle(0, -16, 16, ink) + f'<path d="{person}" fill="{ink}"/>'
    return out + rect(-26, 38, 52, 7, ink, 3.5)


def audit(theme):
    s = Scene(9, 63)
    pitch, middle, top, size = 160, 320, 118, 50
    # Three slots pass per loop and every third badge belongs to someone who has left.
    # Slots left of the middle have been emptied already, so the loop closes without a jump.
    slide = {(0, 2): 0, (10, 20): 1, (30, 80): 2, (92, 100): 3}
    row = s.animate({at: move(-pitch * n) for at, n in slide.items()})
    hooks = badges = ""
    for slot in range(-3, 7):
        x = middle + slot * pitch
        hooks += line(f"M{x} 26V58", theme["panel"], 5)
        if (slot - 2) % 3:
            badges += f'<g transform="translate({x} {top})">{badge(theme, False)}</g>'
        elif slot > 2:
            badges += f'<g transform="translate({x} {top})">{badge(theme, True)}</g>'

    route = Route([(236, 900), (236, 330), (320, 262), (320, 40)], 90)

    def upto(y):
        low, high = 0, route.length
        while high - low > 0.1:
            mid = (low + high) / 2
            low, high = (mid, high) if route.at(mid)[1] > y else (low, mid)
        return low
    rest, sniff, bite, tug, gone = upto(352), upto(238), upto(206), upto(262), upto(560)
    moves = {(0, 34): rest, (42, 49): sniff, (53, 56): bite, (60, 70): tug, (80, 84): gone, (96, 100): rest}
    flat = {p: d for at, d in moves.items() for p in at}
    grip = upto(top) - bite  # the badge hangs this far ahead of the head
    caught = s.follow(route, {p: (d if p >= 53 else bite) + grip for p, d in flat.items() if p <= 84} | {100: gone + grip})
    arrive = s.animate({(0, 2): move(2 * pitch), (10, 20): move(pitch), (30, 80): move(0), 84: move(0),
                        (84.1, 100): "transform:translate(0px,900px)"})
    tilt = s.animate({(0, 56): "transform:none", (60, 70): "transform:rotate(-9deg)", 100: "transform:rotate(-9deg)"})
    svg = (line(f"M-20 26H{W + 20}", theme["panel"], 8) + f"<g{row}>{hooks}{badges}</g>"
           + f'<g{arrive}><g{caught}><g{tilt}>{badge(theme, True)}</g></g></g>'
           + snake(s, route, flat, size, 420, theme, blink=(14, 24, 65), tongue=(43,),
                   look={(0, 2): (0, .1), (8, 20): (0, -.1), (28, 94): (0, 0), 100: (0, .1)}))
    return s, svg


# ---------------------------------------------------------------- anomaly ---
def anomaly(theme):
    s = Scene(10, 50, 12)
    size, base = 40, 312
    ups = [(20, 0), (62, -34), (104, 14), (146, -20), (190, 18), (236, -40), (282, 10), (326, -16), (372, 12)]
    after = [(492, 14), (536, -24), (580, 12), (622, -14), (670, 8)]
    route = Route([(-1000, base), *[(x, base + y) for x, y in ups], (404, 84), (462, 84),
                   *[(x, base + y) for x, y in after], (1800, base)], 24)
    top = (route.vertex[len(ups) + 1] + route.vertex[len(ups) + 2]) / 2
    peak, stop = route.at(top), top - 78
    dots = "".join(circle(x, base + y, 12, theme["panel"]) for x, y in ups + after)
    ring = s.animate({(0, 46): "transform:scale(.2);opacity:0", (49, 95): "transform:scale(1);opacity:1",
                      (98, 100): "transform:scale(1);opacity:0"})
    svg = (dots + f'<g transform="translate({peak[0]} {peak[1]})">{circle(0, 0, 17, theme["bright"])}'
           + f'<g{ring}>{circle(0, 0, 35, "none", chr(32) + f"""stroke="{theme["bright"]}" stroke-width="7" """.strip())}</g></g>'
           + snake(s, route, {0: 966, (32, 62): stop, (99.5, 100): route.vertex[-2] + 985}, size, 1000, theme,
                   taper=.3, blink=(35, 58), tongue=(40, 52), pace={0: "ease-out", (32, 62): "ease-in"}))
    return s, svg


# --------------------------------------------------------------- pipeline ---
def crooked(theme, broken):
    if not broken:
        return f'<g transform="rotate(24)">{rect(-19, -19, 38, 38, theme["panel"], 5)}</g>'
    return (f'<g fill="{theme["panel"]}"><path transform="translate(-5 2) rotate(-14)" d="M-19 -19H4L-6 -4L2 4L-8 19H-19z"/>'
            '<path transform="translate(7 -4) rotate(16)" d="M8 -19H19V19H-4L6 4L-2 -4z"/></g>')


def pipeline(theme):
    s = Scene(8, 78)
    size, mouth, pitch = 58, (196, 150), 84
    route = Route([(520, 176), (520, 92), (412, 92), (412, 262), (300, 262), (300, 150), mouth], 54)
    # A valid row and a broken row arrive in turn. The queue moves two places per loop.
    gate = mouth[0] - 82
    queue = {(0, 2): 0, (10, 52): 1, (62, 100): 2}
    row = s.animate({at: move(pitch * n) for at, n in queue.items()})
    waiting = "".join(f'<g transform="translate({gate - n * pitch} 150)">{crooked(theme, n % 2 == 0)}</g>' for n in range(3, 6))
    fed = s.animate({(0, 2): move(gate - pitch, 150), 10: move(gate, 150), 14: move(gate, 150),
                     20: move(mouth[0], 150, " scale(.7)"), (20.1, 100): move(-200, 150)})
    dropped = s.animate({(0, 2): move(gate - 2 * pitch, 150), (10, 52): move(gate - pitch, 150), (62, 74): move(gate, 150),
                         (75, 80): move(gate, 176, " rotate(-12deg)"), (88, 100): move(gate, 376, " rotate(-70deg)")}, "ease-in")
    swallow = s.follow(route, {(0, 18): route.length - 6, 46: 8, 100: 8})
    shrink = s.animate({(0, 17): "transform:scale(0)", 20: "transform:scale(1)", 38: "transform:scale(1)",
                        46: "transform:scale(.4)", (47, 100): "transform:scale(0)"})
    neat = s.animate({(0, 45): move(0, 0), (53, 100): move(0, 50)})
    born = s.animate({(0, 45): move(0, -26, " scale(0)"), (53, 100): move(0, 0, " scale(1)")})
    out = "".join(rect(501, 176 + 32 + n * 50, 38, 38, theme["bright"], 5) for n in range(-0, 4))
    tray = gate - 62
    svg = (f"<g{row}>{waiting}</g><g{fed}>{crooked(theme, False)}</g>"
           + f"<g{neat}>{out}</g>" + f'<g transform="translate(520 227)"><g{born}>{rect(-19, -19, 38, 38, theme["bright"], 5)}</g></g>'
           + f"<g{dropped}>{crooked(theme, True)}</g>"
           + f'<path d="M{tray} 306h16l8 62h76l8 -62h16l-12 94h-100z" fill="{theme["panel"]}"/>' + rect(tray + 16, 330, 92, 80, theme["panel"], 0)
           + snake(s, route, {(0, 100): route.length}, size, route.length, theme, taper=.35, blink=(30, 94), tongue=(65,),
                   look={(0, 72): (0, 0), (77, 90): (0, -.12), (96, 100): (0, 0)})
           + f"<g{swallow}><g{shrink}>{circle(0, 0, size * .56, theme['text'])}</g></g>")
    return s, svg


# ----------------------------------------------------------- traceability ---
def station_icons(theme):
    ink = theme["mid"]
    hexagon = "M" + "L".join(f"{num(17 * cos(i * pi / 3))} {num(17 * sin(i * pi / 3))}" for i in range(6)) + "z"
    return [line("M0 -16V12M-11 2L0 14L11 2", ink, 6),
            line("M0 -18V2M-16 4H16M-16 17H16", ink, 6),
            f'<path d="{hexagon}" fill="{ink}"/>' + circle(0, 0, 7, theme["panel"]),
            line("M13 -13A18 18 0 1 0 13 13", ink, 8),
            circle(-3, -3, 12, "none", f' stroke="{ink}" stroke-width="6"') + line("M7 7L16 16", ink, 6),
            line("M-16 -8L0 -16L16 -8V11L0 18L-16 11zM-16 -8L0 0L16 -8M0 0V18", ink, 4.5)]


def wheel(theme):
    return (circle(0, 0, 33, theme["panel"])
            + "".join(circle(20 * cos(a * 2 * pi / 5), 20 * sin(a * 2 * pi / 5), 5, theme["mid"]) for a in range(5))
            + circle(0, 0, 8, theme["bright"]))


def traceability(theme):
    s = Scene(10, 44, 14)
    size, floor, back = 46, 326, 104  # the wheel rides this far behind the head
    route = Route([(-700 + i * 7, floor + 7 * sin(i / 9)) for i in range(315)], 400)
    xs = [58 + i * 105 for i in range(6)]

    def head(x):  # how far the head has to be for the wheel to be at x
        low, high = 0, route.length
        while high - low > 0.1:
            mid = (low + high) / 2
            low, high = (mid, high) if route.at(mid)[0] < x else (low, mid)
        return low + back
    start, stop, end = head(-140), head(xs[2]), head(882)
    moves = {0: start, (32, 62): stop, (99.5, 100): end}

    def passed(x):  # percent at which the wheel is under a station; movement is linear
        d = head(x)
        return 32 * (d - start) / (stop - start) if d <= stop else 62 + 37.5 * (d - stop) / (end - stop)
    x = xs[2]
    drill = s.animate({(0, 34): move(0, 0), (39, 54): move(0, 66), (59, 100): move(0, 0)})
    svg = (line(f"M-20 {floor + 34}H{W + 20}", theme["panel"], 6)
           + "".join(circle(20 + i * 40, floor + 46, 9, theme["panel"]) for i in range(16))
           + f'<g{drill}>{rect(x - 7, 90, 14, 98, theme["panel"], 3)}{rect(x - 15, 170, 30, 20, theme["panel"], 4)}</g>')
    for i, (x, icon) in enumerate(zip(xs, station_icons(theme))):
        svg += (rect(x - 4, -10, 8, 50, theme["panel"], 0) + rect(x - 36, 30, 72, 72, theme["panel"], 12)
                + f'<g transform="translate({x} 66)">{icon}</g>' + circle(x, 126, 17, theme["panel"]))
        when = 60 if i == 2 else passed(x)
        lamp = s.animate({(0, when): "opacity:0", (when + .5, 97): "opacity:1", (99, 100): "opacity:0"})
        svg += circle(x, 126, 11, theme["bright"], lamp)
        if i == 2:
            amber = s.animate({(0, 32): "opacity:0", (32.5, 59.5): "opacity:1", (60, 100): "opacity:0"})
            svg += circle(x, 126, 11, theme["warning"], amber)
    twist = s.animate({(0, 39): "transform:rotate(0deg)", (53, 100): "transform:rotate(360deg)"})
    carried = s.follow(route, {at: d - back for at, d in moves.items()}, "linear")
    svg += (f'<g{carried}><g transform="translate(0 -52)"><g{twist}>{wheel(theme)}</g></g></g>'
            + snake(s, route, moves, size, 330, theme, easing="linear", taper=.3, blink=(36, 57),
                    look={(0, 31): (0, 0), (35, 58): (-.05, -.1), (62, 100): (0, 0)}))
    return s, svg


# --------------------------------------------------------------- research ---
def research(theme):
    s = Scene(9, 66)
    size, y = 44, 210
    route = Route([(-600, 268), (50, 268), (120, y), (250, y), (330, 150), (700, 150)], 60)
    page_x, ahead = [30, 154, 278], 66
    finds, end = route.vertex[2] + 24, route.vertex[4] + 74
    moves = {(0, 6): 420, (28, 38): finds, (58, 72): end, (92, 100): 420}
    flat = {p: d for at, d in moves.items() for p in at}

    def page(x, gap=False):
        rows = "".join(rect(x + 16, 104 + i * 26, 78 if i % 3 != 2 else 50, 8, theme["mid"], 4)
                       for i in range(8) if not (gap and i == 4))
        return rect(x, 76, 110, 250, theme["panel"], 10) + rows
    carried = s.follow(route, {p: max(d, finds) + ahead if p <= 72 else end + ahead for p, d in flat.items() if p <= 72}
                       | {96: end + ahead, (96.5, 100): finds + ahead})
    show = s.animate({(0, 93): "opacity:1", (95.5, 97): "opacity:0", (99, 100): "opacity:1"})
    ask = s.animate({(0, 62): "opacity:1", (64, 95): "opacity:0", (98, 100): "opacity:1"})
    tick = s.animate({(0, 62): "opacity:0;transform:scale(.4)", (66, 94): "opacity:1;transform:scale(1)", (97, 100): "opacity:0;transform:scale(1)"})
    half = text_width("?", 92, "title") / 2
    svg = (page(page_x[1], gap=True)
           + f"<g{show}><g{carried}>{rect(-38, -8, 76, 16, theme['bright'], 7)}</g></g>"
           + snake(s, route, flat, size, 420, theme, blink=(32, 82), tongue=(29,))
           + page(page_x[0]) + page(page_x[2])
           + circle(572, 150, 50, theme["panel"])
           + f'<g{ask}>{text("?", 572 - half, 182, 92, "title", theme["text"], (0, W))}</g>'
           + f'<g transform="translate(572 150)"><g{tick}>{line("M-24 2L-7 20L25 -18", theme["bright"], 12)}</g></g>')
    return s, svg


# ----------------------------------------------------------------- asleep ---
def asleep(theme):
    s = Scene(6, 0)
    size, cx, cy, gap = 60, 268, 196, 54
    # The coil opens outwards from the tail, then the head comes to rest on the ground.
    turns, steps, points = 2.25, 54, []
    for i in range(steps + 1):
        a, r = 1.5 * pi - (1 - i / steps) * turns * 2 * pi, 14 + i / steps * turns * gap
        points.append((cx + 1.28 * r * cos(a), cy - .9 * r * sin(a)))
    ground = points[-1][1]
    route = Route(points + [(cx + 90, ground), (cx + 262, ground)], 400)
    breathe = s.animate({(0, 100): "transform:scale(1)", 50: "transform:scale(1.035)"})
    svg = (f'<ellipse cx="{cx + 40}" cy="{num(ground + 34)}" rx="290" ry="12" fill="{theme["panel"]}" opacity=".35"/>'
           f'<g transform="translate({cx} {cy})"><g{breathe}><g transform="translate({-cx} {-cy})">'
           + snake(s, route, {(0, 100): route.length}, size, route.length, theme, taper=.75, asleep=True) + "</g></g></g>")
    return s, svg


def icon(theme, game, paper="panel", ink="mid"):
    """A small picture for each game, centred on the origin. paper and ink are swapped to draw it on a card."""
    paper, ink = theme[paper], theme[ink]
    return {
        "audit": f'<g transform="scale(.8)">{badge(theme, False)}</g>',
        "anomaly": "".join(circle(dx, dy, r, c) for dx, dy, r, c in ((-42, 16, 15, paper), (0, 16, 15, paper), (42, -14, 24, MARK))),
        "quality": rect(-58, -32, 116, 64, paper, 8) + "".join(rect(-46 + i * 34, -4, 24, 9, ink, 4) for i in range(3)) + rect(-46, -20, 58, 9, ink, 4),
        "traceability": line("M-42 24A42 42 0 0 1 42 24", paper, 12) + line("M0 24L20 -8", paper, 9),
        "research": rect(-36, -48, 72, 96, paper, 8) + "".join(rect(-24, -34 + i * 17, 48 if i % 2 else 34, 8, MARK if i == 2 else ink, 4) for i in range(5)),
    }[game]


def lineup(theme):
    """One card for each game on a rail. The hungry snake sniffs at them all."""
    s, xs, size, length = Scene(12, 48, 10), [70, 195, 320, 445, 570], 44, 300
    games = ["audit", "anomaly", "quality", "traceability", "research"]
    route = Route([(-700, 322)] + [p for x in xs for p in ((x - 58, 322), (x - 26, 280), (x + 32, 280))]
                  + [(636, 322), (1400, 322)], 34)

    def under(x):
        low, high = 0, route.length
        while high - low > 0.1:
            mid = (low + high) / 2
            low, high = (mid, high) if route.at(mid)[0] < x else (low, mid)
        return low
    stops = [(8, 15), (24, 31), (40, 52), (61, 68), (77, 84)]
    svg = line(f"M-20 78H{W + 20}", theme["panel"], 8)
    for x, game, (start, stop) in zip(xs, games, stops):
        if game == "audit":
            card = f'<g transform="translate(0 86)">{badge(theme, False)}</g>'
        else:
            card = rect(-48, 24, 96, 124, theme["panel"], 12) + f'<g transform="translate(0 88) scale(.66)">{icon(theme, game, "mid", "panel")}</g>'
        swing = s.animate({(0, start): "transform:none", start + 2: "transform:rotate(-5deg)",
                           start + 4.5: "transform:rotate(4deg)", (stop, 100): "transform:none"})
        svg += f'<g transform="translate({x} 78)"><g{swing}>{line("M0 0V26", theme["panel"], 5)}{card}</g></g>'
    moves = {0: under(-40)} | {at: under(x + 10) for at, x in zip(stops, xs)} | {(99.5, 100): under(W + length + 40)}
    looks = {(0, 5): (0, 0)}
    for n, (start, stop) in enumerate(stops):
        looks |= {(start, stop - 1): (.04, -.13), stop + 4 if n < 4 else (stop + 4, 100): (0, 0)}
    return s, svg + snake(s, route, moves, size, length, theme, look=looks, tongue=(44,), blink=(12, 28, 64, 80))


def shelf(theme, groups, mobile=False):
    """Tools as labelled boxes on planks. The snake lies on the top row with its head on the first box."""
    s = Scene(7, 0)
    width, size, pad, gap, x0 = (720, 28, 16, 10, 36) if mobile else (1280, 26, 20, 12, 60)
    tall, plank, y, svg, tops = size + 40, size + 14, 118, "", []
    for name, items in groups.items():
        if name == list(groups)[-1]:
            y += 26
        rows, x = [[]], x0
        for item in items:
            w = text_width(item, size, "regular") + 2 * pad
            if x + w > width - x0:
                rows, x = rows + [[]], x0
            rows[-1].append((item, x, w))
            x += w + gap
        for n, row in enumerate(rows):
            for i, (item, x, w) in enumerate(row):
                svg += (rect(x, y, w, tall, theme["chip"], 6, f' stroke="{theme["border"]}" stroke-width="2"')
                        + text(item, x + pad, y + tall / 2 + size * .36, size, "regular", theme["text"], (x0, width - x0)))
            tops.append((y, row[-1][1] + row[-1][2]))
            y += tall
            last = n == len(rows) - 1
            svg += rect(x0 - 24, y, width - 2 * x0 + 48, plank if last else 8, theme["border"], 4)
            if last:
                svg += text(name, x0, y + plank / 2 + (size - 2) * .36, size - 2, "semibold", theme["text"], (x0, width - x0))
            y += (plank if last else 8) + 22
    top, right = tops[0]
    lie, edge = top - 17, right + 44
    # A soft wave along the box tops, with the tail hanging off the end of the row.
    points = [(edge, top + tall - 4), (edge, lie - 8)]
    x = edge - 80
    while x > x0 + 170:
        points.append((x, lie - 13 + 13 * cos((x - x0) / 62)))
        x -= 14
    route = Route(points + [(x0 + 120, lie), (x0 + 34, lie)], 55)
    svg += snake(s, route, {(0, 100): route.length}, 46, route.length, theme, taper=.35, blink=(30, 36, 80))
    return s, svg, width, round(y + 14)


SCENES = {f.__name__: f for f in (audit, anomaly, pipeline, traceability, research, asleep, lineup)}
