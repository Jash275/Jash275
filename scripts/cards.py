"""The game cards: what the snake looks at in play/. Text and answers live in build_play.py.

A card is 1280 wide, or 720 on a phone. Every card function returns a finished SVG.
"""
from math import cos, pi, sin

from art import THEMES, Route, Scene, document, num, panel, snake, snake_head, text, text_width
from scenes import MARK, circle, icon, line, rect, wheel

MARK_INK = THEMES["dark"]["panel"]  # text on a marked line, in both themes


def stage(width, height, art, scene, theme, label, part=None):
    """The green stage with rounded corners that every card stands on. part cuts out one of five equal slices."""
    x, shown = (part * width / 5, width // 5) if part is not None else (0, width)
    return document(shown, height, label,
                    f'<clipPath id="p"><rect width="{width}" height="{height}" rx="20"/></clipPath><g transform="translate({num(-x)} 0)">'
                    f'<g clip-path="url(#p)"><rect width="{width}" height="{height}" fill="{theme["mid"]}"/>{art}</g></g>', scene.style())


def chew(route):
    """The head nibbles twice at the end of its route."""
    end = route.length
    return {0: end - 6, 5: end, 10: end - 6, 15: end, (22, 100): end - 6}


def bite(x, y, theme, side=False):
    """A bite out of an edge: from below, or from the right."""
    spots = ((4, -40), (-8, -4), (6, 32)) if side else ((-44, 4), (0, -6), (44, 4))
    return "".join(circle(x + dx, y + dy, 30, theme["mid"]) for dx, dy in spots)


def wrap(words, size, font, width):
    """Break text into lines that fit."""
    lines = [""]
    for word in words.split():
        longer = f"{lines[-1]} {word}".strip()
        lines = lines[:-1] + [longer] if text_width(longer, size, font) <= width else lines + [word]
    return lines


def middle(words, x, y, size, font, fill, limit):
    return text(words, x - text_width(words, size, font) / 2, y, size, font, fill, limit)


def meal(size, theme, moves=""):
    """A swallowed meal: a bump in the belly, lying along the body."""
    return f'<ellipse rx="{num(size * 1.02)}" ry="{num(size * .68)}" fill="{theme["text"]}"{moves}/>'


def swallowed(scene, route, size, theme):
    """A meal that travels from the head down the body: the snake has just eaten."""
    trip = scene.follow(route, {(0, 6): route.length - size * .5, (70, 100): route.length - size * 6}, turn=True)
    grow = scene.animate({(0, 6): "transform:scale(.5)", 20: "transform:scale(1)", 45: "transform:scale(1)", (70, 100): "transform:scale(.4)"})
    return f"<g{trip}>{meal(size, theme, grow)}</g>"


def tick(x, y, size, colour):
    return line(f"M{num(x - size * .5)} {num(y)}l{num(size * .36)} {num(size * .38)}l{num(size * .64)} {num(-size * .76)}", colour, size * .26)


def cross(x, y, size, colour):
    a = size * .4
    return line(f"M{num(x - a)} {num(y - a)}l{num(2 * a)} {num(2 * a)}M{num(x + a)} {num(y - a)}l{num(-2 * a)} {num(2 * a)}", colour, size * .26)


# ----------------------------------------------------------- the games ---
# Every card takes marked (show the line that decides) and done (the snake reacts to the right answer).
def audit(q, theme, mobile, label, marked=False, done=False):
    """A hanging badge. The snake bites it or turns away."""
    eats = done and q["right"] == "Eat it"
    s = Scene(6, 30, 6 if eats else 0)
    width, height, size = (720, 540, 54) if mobile else (1280, 300, 60)
    x, y, w, h = (40, 48, 640, 292) if mobile else (70, 44, 740, 234)
    left, right, few = x + (150 if mobile else 190), x + w - 34, len(q["rows"]) < 3
    pitch, letters = (72 if few else 56, 33 if few else 30) if mobile else (60 if few else 48, 32 if few else 28)
    art = rect(x + w / 2 - 16, 16, 32, y - 6, theme["panel"], 4) + rect(x, y, w, h, theme["panel"], 18)
    art += rect(x + w / 2 - 26, y + 9, 52, 9, theme["mid"], 4.5)
    face, half = x + (left - x) / 2 - 6, y + h / 2 - 6
    art += (circle(face, half - 26, 30, theme["mid"])
            + f'<path d="M{num(face - 50)} {num(half + 58)}a50 46 0 0 1 100 0z" fill="{theme["mid"]}"/>')
    base = y + (72 if mobile else 64)
    art += text(q["title"], left, base, 44, "title", theme["text"], (left, right))
    for name, value in q["rows"]:
        base += pitch
        ink, note = theme["text"], theme["muted"]
        if marked and name == q["mark"]:
            art += rect(left - 16, base - letters * 1.12, right - left + 32, letters * 1.54, MARK, 8)
            ink = note = MARK_INK
        art += text(name, left, base, letters, "regular", note, (left, right))
        art += text(value, right, base, letters, "semibold", ink, (left, right), "end")
    if eats:
        bx, by = (x + 60, y + h) if mobile else (x + w, y + 34)
        art += bite(bx, by, theme, side=not mobile)
        points = [(1300, 474), (bx, 474), (bx, by + 22)] if mobile else [(1900, 236), (1120, 236), (980, by + 4), (bx + 30, by + 4)]
        face = {"blink": (40, 88)}
    elif done:
        points = ([(1300, 492), (240, 492), (240, 396), (420, 396)] if mobile
                  else [(1900, 244), (900, 244), (900, 132), (1075, 132)])
        face = {"blink": (30, 80)}
    else:
        points = [(1300, 460), (400, 460), (300, 412)] if mobile else [(1900, 240), (1090, 240), (990, 170), (900, 170)]
        face = {"blink": (18, 74), "tongue": (42,)}
    art += line(f"M-20 20H{width + 20}", theme["panel"], 8)
    route = Route(points, 50)
    art += snake(s, route, chew(route) if eats else {(0, 100): route.length}, size, 900, theme, taper=.35, **face)
    return stage(width, height, art + (swallowed(s, route, size, theme) if eats else ""), s, theme, label)


def anomaly(q, theme, mobile, label, marked=False, done=False, part=None):
    """Five bank notes along the snake's path. As buttons they are cut into five parts."""
    s = Scene(6, 30, 6 if done else 0)
    width, height, size = (720, 300, 46) if mobile else (1280, 300, 56)
    step, w, h, y, letters = width / 5, 134 if mobile else 212, 104, 40, 33 if mobile else 46
    ground = height - 46
    art = line(f"M10 {ground}H{width - 10}", theme["panel"], 6, ' stroke-dasharray="2 20"')
    for i, amount in enumerate(q["amounts"]):
        x, odd = step * (i + .5), marked and amount == q["right"]
        fill, ink = (MARK, MARK_INK) if odd else (theme["panel"], theme["text"])
        art += rect(x - 4, y + h - 10, 8, ground - y - h + 10, theme["panel"], 3) + rect(x - w / 2, y, w, h, fill, 12)
        if not (mobile or odd):
            art += rect(x - w / 2 + 8, y + 8, w - 16, h - 16, "none", 7, f' stroke="{theme["mid"]}" stroke-width="3"')
        art += middle(amount, x, y + h / 2 + letters * .36, letters, "semibold", ink, (x - w / 2 + 6, x + w / 2 - 6))
        if odd and done:
            art += bite(x, y + h + 10, theme)
            route = Route([(-1400, ground), (x, ground), (x, y + h + 30)], 40)
    if done:
        art += snake(s, route, chew(route), size, 1300, theme, taper=.3, blink=(40, 88)) + swallowed(s, route, size, theme)
    elif part in (None, 0):
        route = Route([(-900, ground), (step * .56, ground)], 40)
        art += snake(s, route, {(0, 100): route.length}, size, 700, theme, taper=.35, blink=(18, 74), tongue=(42,))
    return stage(width, height, art, s, theme, label, part)


def quality(q, theme, mobile, label, marked=False, done=False):
    """One printed sales row. The snake swallows it or spits it out."""
    spits, eats = done and q["right"] == "Spit it out", done and q["right"] == "Swallow"
    s = Scene(6, 30, 6 if eats else 0)
    width, height, size = (720, 510, 54) if mobile else (1280, 300, 60)
    x, y, w, h = (30, 36, 660, 250) if mobile else (56, 40, 900, 214)
    pad, letters, small = (26, 30, 28) if mobile else (44, 36, 27)
    paper = rect(x, y, w, h, theme["panel"], 8)
    paper += "".join(circle(x + side, y + 22 + i * (h - 44) / 5, 5, theme["mid"]) for i in range(6) for side in (13, w - 13))
    paper += text(q["title"], x + pad + 6, y + (62 if mobile else 60), 44, "title", theme["text"], (x, x + w))
    parts, top, cell = [1.14, 1, .78, 1.08], y + 88, x + pad
    paper += line(f"M{x + pad + 6} {top}H{x + w - pad - 6}", theme["border"], 3)
    for (name, value), part in zip(q["rows"], parts):
        wide = (w - 2 * pad) * part / sum(parts)
        ink, note = theme["text"], theme["muted"]
        if marked and name == q["mark"]:
            paper += rect(cell - 4, top + 10, wide - 4, 98 if mobile else 104, MARK, 8)
            ink = note = MARK_INK
        paper += text(name, cell + 6, top + (46 if mobile else 44), small, "regular", note, (cell, cell + wide))
        paper += text(value, cell + 6, top + (88 if mobile else 92), letters, "semibold", ink, (cell, cell + wide))
        cell += wide
    if spits:
        push = s.animate({(0, 30): "transform:none", 38: "transform:translate(-9px,0)" if not mobile else "transform:translate(0,-7px)", (52, 100): "transform:none"})
        art = f'<g transform="rotate(-2 {x + w / 2} {y + h / 2})"><g{push}>{paper}</g></g>'
        points = [(1300, 462), (330, 462), (330, 378)] if mobile else [(1900, 244), (1230, 244), (1200, 146), (1090, 146)]
        mouth, away = ((330, 350), (0, -1)) if mobile else ((1052, 146), (-1, 0))
        for n, (spread, r) in enumerate(((-20, 7), (2, 9), (22, 6))):
            far = move_to(mouth, away, 40, spread)
            fly = s.animate({(0, 24): f"transform:translate({num(mouth[0])}px,{num(mouth[1])}px);opacity:0", 27 + n: f"transform:translate({num(mouth[0])}px,{num(mouth[1])}px);opacity:1",
                             (38 + n, 48): f"transform:translate({num(far[0])}px,{num(far[1])}px);opacity:1", (58, 100): f"transform:translate({num(far[0])}px,{num(far[1])}px);opacity:0"}, "ease-out")
            art += circle(0, 0, r, theme["text"], fly)
        s.key, face = 43, {"blink": (70,), "tongue": (76,)}
        route = Route(points, 46)
        steps = {(0, 18): route.length - 10, 27: route.length, 36: route.length - 16, (60, 100): route.length - 10}
    else:
        art = paper
        if eats:
            bx, by = (x + 60, y + h + 8) if mobile else (x + w, y + 34)
            art += bite(bx, by, theme, side=not mobile)
            points = [(1300, 446), (bx, 446), (bx, by + 22)] if mobile else [(1900, 240), (1200, 240), (1100, by + 4), (bx + 30, by + 4)]
            face = {"blink": (40, 88)}
        else:
            points = [(1300, 430), (400, 430), (300, 382)] if mobile else [(1900, 240), (1200, 240), (1110, 160), (1040, 160)]
            face = {"blink": (18, 74), "tongue": (42,)}
        route = Route(points, 46)
        steps = chew(route) if eats else {(0, 100): route.length}
    art += snake(s, route, steps, size, 900, theme, taper=.35, **face)
    return stage(width, height, art + (swallowed(s, route, size, theme) if eats else ""), s, theme, label)


def move_to(start, way, far, spread):
    """A point some way ahead of start, moved sideways by spread."""
    return start[0] + way[0] * far + way[1] * spread, start[1] + way[1] * far + way[0] * spread


GAUGES = {"Force": (22, 42, 28.0, 36.0), "Depth": (41.5, 42.5, 41.8, 42.2)}  # scale from and to, limits from and to


def gauge(x, y, w, name, value, theme, marked):
    """A dial with its reading. The good zone only shows once the answer is given."""
    low, high, good, bad = GAUGES[name]
    cx, cy, r, h = x + w / 2, y + 150, 92, 252

    def spot(reading, r):
        a = pi * (reading - low) / (high - low)
        return f"{num(cx - r * cos(a))} {num(cy - r * sin(a))}"

    def arc(a, b, colour, width):
        return line(f"M{spot(a, r)}A{r} {r} 0 0 1 {spot(b, r)}", colour, width)
    out = rect(x, y, w, h, theme["panel"], 18) + text(name, x + 22, y + 42, 30, "semibold", theme["text"], (x, x + w))
    out += arc(low, high, theme["border"], 14) + (arc(good, bad, MARK, 14) if marked else "")
    out += line(f"M{num(cx)} {cy}L{spot(float(value.split()[0]), 74)}", theme["text"], 9) + circle(cx, cy, 13, theme["text"])
    if marked:
        out += rect(x + 40, y + 178, w - 80, 58, MARK, 10)
    return out + middle(value, cx, y + 222, 42, "semibold", MARK_INK if marked else theme["text"], (x, x + w))


def traceability(q, theme, mobile, label, marked=False, done=False):
    """Two gauges at the press. The snake has the wheel hub on its back and goes on or waits."""
    goes = done and q["right"] == "Let it go"
    s = Scene(6, 40)
    width, height, size = (720, 520, 52) if mobile else (1280, 300, 56)
    w, xs, y = (316, (30, 374), 26) if mobile else (370, (46, 440), 24)
    ground = height - (56 if mobile else 46)
    panels = "".join(gauge(x, y, w, name, value, theme, marked and name in q["mark"]) for x, (name, value) in zip(xs, q["rows"]))
    lamp = (640, 338) if mobile else (1190, 72)
    if goes:
        route = Route([(-1200, ground), (560 if mobile else 1190, ground)], 50)
        moves, back, face = {0: route.length - 26, 50: route.length, 100: route.length - 26}, 150, {"blink": (30, 80)}
        light = circle(*lamp, 34, theme["panel"]) + circle(*lamp, 25, MARK) + tick(*lamp, 25, MARK_INK)
    else:
        points = [(1500, ground), (300, ground), (210, ground - 84)] if mobile else [(1900, ground), (1050, ground), (970, 176), (886, 176)]
        route = Route(points, 50)
        moves, back, face = {(0, 100): route.length}, 300 if mobile else 330, {"blink": (18, 74)} | ({} if done else {"tongue": (42,)})
        bars = "".join(rect(lamp[0] + dx - 3.5, lamp[1] - 11, 7, 22, theme["panel"], 2) for dx in (-7, 7))
        light = circle(*lamp, 34, theme["panel"]) + circle(*lamp, 25, theme["warning"]) + bars if done else ""
    hub = s.follow(route, {at: d - back for at, d in moves.items()})
    body = snake(s, route, moves, size, 1100, theme, taper=.3, **face)
    art = f'<g{hub}><g transform="translate(0 {num(-size * .4 - 31)})">{wheel(theme)}</g></g>' + body
    return stage(width, height, art + panels + light if goes else panels + art + light, s, theme, label)


def research(q, theme, mobile, label, marked=False, done=False):
    """The question on a card, then the contract page with the right line in the snake's mouth."""
    s = Scene(6, 40)
    if not done:
        width, size = (720, 48) if mobile else (1280, 48)
        lines = wrap(q["title"], 46, "title", 600) if mobile else [q["title"]]
        height = 172 + 52 * len(lines) if mobile else 132
        art = rect(30, 26, 660 if mobile else 900, 32 + 52 * len(lines) if mobile else 80, theme["panel"], 14)
        for i, words in enumerate(lines):
            art += text(words, 58, 78 + i * 52 if mobile else 82, 46 if mobile else 44, "title", theme["text"], (40, 680 if mobile else 910))
        points = [(1500, height - 44), (380, height - 44), (300, height - 74)] if mobile else [(1900, 92), (1130, 92), (1070, 64), (1000, 64)]
        route = Route(points, 40)
        return stage(width, height, art + snake(s, route, {(0, 100): route.length}, size, 900, theme, taper=.35, blink=(18, 74), tongue=(42,)), s, theme, label)
    width, size, letters, x, wide = (720, 46, 31, 24, 586) if mobile else (1280, 54, 30, 44, 1010)
    y, rows, art = (78, 0, "") if mobile else (76, 0, "")
    for words in wrap(q["title"], 44, "title", wide - 50):
        art += text(words, x + 26, y, 44, "title", theme["text"], (x, x + wide))
        y += 50
    y -= 18
    for letter, words in q["lines"].items():
        lines = wrap(words, letters, "regular", wide - 100)
        tall, right = 22 + 40 * len(lines), letter == q["right"]
        ink = MARK_INK if right else theme["text"]
        if right:
            art += rect(x + 10, y, wide - 10 + (28 if mobile else 40), tall, MARK, 8)
            hold = (x + wide + (54 if mobile else 78), y + tall / 2)
        art += text(letter, x + 26, y + 41, letters, "semibold", ink if right else theme["muted"], (x, x + wide))
        for i, part in enumerate(lines):
            art += text(part, x + 66, y + 41 + i * 40, letters, "regular", ink, (x, x + wide))
        y += tall + 8
    height = round(y + 30)
    page = rect(x, 24, wide, height - 48, theme["panel"], 14)
    points = [(692, 1700), (692, hold[1]), hold] if mobile else [(1900, height - 60), (1230, height - 60), (1190, hold[1]), hold]
    route = Route(points, 30)
    tug = {(0, 20): route.length, 30: route.length - 5, 40: route.length, 50: route.length - 5, (60, 100): route.length}
    return stage(width, height, page + art + snake(s, route, tug, size, 1000, theme, taper=.3, blink=(36, 82)), s, theme, label)


def answer_line(letter, words, theme, mobile, label, marked=False):
    """One line of a contract as a wide button."""
    width, size, room = (720, 32, 580) if mobile else (1280, 32, 1130)
    lines = wrap(words, size, "regular", room)
    spare = 14 if mobile else 0  # a button is at least 48 px high on a phone
    height = 40 + 42 * len(lines) + 2 * spare
    fill, edge, ink = (MARK, MARK, MARK_INK) if marked else (theme["chip"], theme["border"], theme["text"])
    art = rect(1.5, 1.5, width - 3, height - 3, fill, 14, f' stroke="{edge}" stroke-width="3"')
    art += text(letter, 34, 51 + spare, size, "semibold", ink, (0, width))
    for i, part in enumerate(lines):
        art += text(part, 84, 51 + spare + i * 42, size, "regular", ink, (0, width))
    return document(width, height, label, art, margin=(0, 5))


CARDS = {f.__name__: f for f in (audit, anomaly, quality, traceability, research)}


def menu_card(g, theme, mobile, label):
    """One game in the menu: a small picture, the name, the story and its length."""
    width, x, story = 720 if mobile else 1280, 196, wrap(g["story"], 31, "regular", 494)
    height = 144 + 40 * len(story) if mobile else 140
    wide = 156 if mobile else 164
    art = (f'<clipPath id="p"><rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="20"/></clipPath>' + panel(width, height, theme)
           + f'<g clip-path="url(#p)"><rect width="{wide}" height="{height}" fill="{theme["mid"]}"/></g><g transform="translate({wide / 2} {height / 2})">{icon(theme, g["key"])}</g>')
    count = f'{len(g["questions"])} questions'
    span = (x, width - 24)
    if mobile:
        art += text(g["name"], x, 62, 44, "title", theme["text"], span)
        for i, words in enumerate(story):
            art += text(words, x, 108 + i * 40, 31, "regular", theme["text"], span)
        return document(width, height, label, art + text(count, x, height - 30, 28, "regular", theme["muted"], span), margin=(0, 6))
    art += text(g["name"], x, 62, 44, "title", theme["text"], span) + text(g["story"], x, 106, 27, "regular", theme["text"], span)
    return document(width, height, label, art + text(count, width - 44, 62, 28, "regular", theme["muted"], span, "end"), margin=(0, 6))


# ---------------------------------------------------------------- shared ---
def speaker(theme, mobile, label, mark=None):
    """The snake's head beside its words, with a tick or a cross after an answer.

    One line of text high on desktop. On a phone it is tall, so that no words wrap below it.
    GitHub adds 20 px of space on the right.
    """
    s, size = Scene(5, 0), 40 if mobile else 30
    head = f'<g transform="translate({num(size * .7)} {num(size * .55)})">{snake_head(s, size, theme, blink=(40, 80))}</g>'
    if mark:
        x, y, r = (28, 66, 15) if mobile else (62, 16.5, 14)
        colour = theme["bright" if mark == "right" else "warning"]
        head += circle(x, y, r, colour) + (tick if mark == "right" else cross)(x, y, r, theme["panel"])
    return document(55 if mobile else 77 if mark else 42, 90 if mobile and mark else 74 if mobile else 34, label, head, s.style())


def progress(theme, total, right, wrong, label):
    """A snake with one place per question: ticks first, then crosses, then empty places."""
    s, pitch, y = Scene(5, 0), 56, 28
    end = 40 + total * pitch
    body = f'<path d="M4 {y}Q24 {y - 9} 44 {y - 15}H{end}V{y + 15}H44Q24 {y + 9} 4 {y}z" fill="{theme["text"]}"/>'
    for n in range(total):
        x = 66 + n * pitch
        if n < right:
            body += circle(x, y, 25, theme["text"]) + circle(x, y, 18, theme["bright"]) + tick(x, y, 18, theme["panel"])
        elif n < right + wrong:
            body += circle(x, y, 20, theme["text"]) + circle(x, y, 16, theme["warning"]) + cross(x, y, 17, theme["panel"])
        else:
            body += circle(x, y, 20, theme["text"]) + circle(x, y, 14, theme["panel"])
    head = f'<g transform="translate({end + 24} {y})">{snake_head(s, 40, theme, blink=(30, 70))}</g>'
    return document(end + 56, 56, label, body + head, s.style())


def meals(theme, mobile, count, label):
    """The result: one bump in the belly for every right answer."""
    s = Scene(6, 50)
    width, height, size, gap = (720, 260, 60, 132) if mobile else (1280, 230, 66, 176)
    ground, front = height / 2 + 24, width - (110 if mobile else 200)
    route = Route([(-300 + i * 10, ground + 14 * cos(i / 13)) for i in range((front + 300) // 10 - 10)] + [(front, ground - 14)], 400)
    art = f'<ellipse cx="{width / 2}" cy="{num(ground + 56)}" rx="{width * .46}" ry="10" fill="{theme["panel"]}" opacity=".3"/>'
    bumps = ""
    for n in range(count):
        x, y, angle = route.at(route.length - size * 1.95 - n * gap)
        beat = s.animate({(0, 14 + n * 9): "transform:scale(1)", 20 + n * 9: "transform:scale(1.09)", (28 + n * 9, 100): "transform:scale(1)"})
        bumps += f'<g transform="translate({num(x)} {num(y)}) rotate({num(angle)})">{meal(size, theme, beat)}</g>'
    body = snake(s, route, {(0, 100): route.length}, size, route.length, theme, taper=.45, blink=(24, 76), tongue=(8, 60))
    return stage(width, height, art + bumps + body, s, theme, label)
