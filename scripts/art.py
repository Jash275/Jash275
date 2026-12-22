"""Shared drawing kit: colours, outlined text, routes, the snake and SVG documents."""
from html import escape
from math import acos, atan2, cos, degrees, hypot, sin, tan
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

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


# ------------------------------------------------------------------ route ---
class Route:
    """A line through points with rounded corners that knows its own length."""

    def __init__(self, points, radius):
        self.d, self.length = f"M{num(points[0][0])} {num(points[0][1])}", 0
        self.vertex = [0]  # distance along the route at which each point is passed
        self.parts = []  # (start distance, length, function from 0..1 to x, y, angle)
        here = points[0]
        for i in range(1, len(points) - 1):
            before, corner, after = points[i - 1], points[i], points[i + 1]
            reach_in, reach_out = hypot(corner[0] - before[0], corner[1] - before[1]), hypot(after[0] - corner[0], after[1] - corner[1])
            u = ((corner[0] - before[0]) / reach_in, (corner[1] - before[1]) / reach_in)
            w = ((after[0] - corner[0]) / reach_out, (after[1] - corner[1]) / reach_out)
            turn = acos(max(-1, min(1, u[0] * w[0] + u[1] * w[1])))
            if turn < 1e-6:
                self._line(here, corner)
                self.vertex.append(self.length)
                here = corner
                continue
            # Neighbouring corners share a segment, so each may use half of it.
            cut = min(radius * tan(turn / 2), reach_in / (1 if i == 1 else 2),
                      reach_out / (1 if i == len(points) - 2 else 2))
            r, side = cut / tan(turn / 2), 1 if u[0] * w[1] - u[1] * w[0] > 0 else -1
            a = (corner[0] - u[0] * cut, corner[1] - u[1] * cut)
            b = (corner[0] + w[0] * cut, corner[1] + w[1] * cut)
            self._line(here, a, emit=True)
            centre, start = (a[0] - u[1] * r * side, a[1] + u[0] * r * side), atan2(u[1], u[0])

            def arc(t, centre=centre, start=start, r=r, side=side, turn=turn):
                angle = start + side * turn * t
                return centre[0] + sin(angle) * r * side, centre[1] - cos(angle) * r * side, degrees(angle)
            self.parts.append((self.length, r * turn, arc))
            self.vertex.append(self.length + r * turn / 2)
            self.length += r * turn
            self.d += f"A{num(r)} {num(r)} 0 0 {int(side > 0)} {num(b[0])} {num(b[1])}"
            here = b
        self._line(here, points[-1], emit=True)
        self.vertex.append(self.length)

    def _line(self, a, b, emit=False):
        span = hypot(b[0] - a[0], b[1] - a[1])
        if span > 1e-9:
            angle = degrees(atan2(b[1] - a[1], b[0] - a[0]))
            self.parts.append((self.length, span, lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, angle)))
            self.length += span
        if emit:
            self.d += f"L{num(b[0])} {num(b[1])}"

    def at(self, distance):
        """Return (x, y, angle) at a distance along the route."""
        start, span, place = next(p for p in reversed(self.parts) if p[0] <= distance + 1e-9)
        return place(min(1, (distance - start) / span))


# ------------------------------------------------------------------ scene ---
def paced(pace, at):
    return f";animation-timing-function:{pace[at]}" if at in pace else ""


class Scene:
    """Collects animations that share one clock, so a paused frame is always consistent."""

    def __init__(self, seconds, key, start=0):
        """key is the percent shown with reduced motion, start the percent the loop opens on."""
        self.seconds, self.key, self.start, self.css, self.count = seconds, key, start, [], 0

    def animate(self, frames, easing="ease-in-out"):
        """frames: {percent or (percent, ...): declarations}. Returns a class attribute."""
        self.count += 1
        name = f"a{self.count}"
        steps = "".join(",".join(f"{num(round(p, 3))}%" for p in (at if isinstance(at, tuple) else (at,)))
                        + "{" + style + "}" for at, style in frames.items())
        self.css.append(f"@keyframes {name}{{{steps}}}.{name}{{animation-name:{name};animation-timing-function:{easing}}}")
        return f' class="a {name}"'

    def follow(self, route, frames, easing="ease-in-out", turn=False, pace={}):
        """Move something along a route. frames: {percent: distance}. pace overrides the easing after a percent."""
        moves = self.animate({at: f"offset-distance:{num(d)}px" + paced(pace, at) for at, d in frames.items()}, easing)
        self.css.append(f'.a{self.count}{{offset-path:path("{route.d}")' + ("}" if turn else ";offset-rotate:0deg}"))
        return moves

    def style(self, reduced=None):
        """With reduced motion the scene freezes on its key moment unless told otherwise."""
        frozen = reduced or (f".a{{animation-delay:-{num(self.seconds * self.key / 100)}s;animation-play-state:paused}}")
        return (f".a{{animation-duration:{num(self.seconds)}s;animation-iteration-count:infinite;"
                f"animation-delay:-{num(self.seconds * self.start / 100)}s}}"
                + "".join(self.css) + f"@media (prefers-reduced-motion:reduce){{{frozen}}}")


# ------------------------------------------------------------------ snake ---
def snake_head(scene, size, theme, blink=(), look=None, tongue=(), asleep=False):
    """Head at the origin facing right. blink and tongue are percents, look maps percent to (x, y)."""
    long, wide = size * 1.3, size * 1.06
    out = ""
    if tongue:
        frames = {0: "transform:scaleX(0)", 100: "transform:scaleX(0)"}
        for t in tongue:
            frames |= {t: "transform:scaleX(0)", t + 1.2: "transform:scaleX(1)", t + 2.4: "transform:scaleX(.55)",
                       t + 3.6: "transform:scaleX(1)", t + 4.8: "transform:scaleX(0)"}
        s = size
        out += (f'<path{scene.animate(dict(sorted(frames.items())))} d="M{num(s * .5)} 0H{num(s * 1.02)}l{num(s * .2)} {num(-s * .13)}'
                f'M{num(s * 1.02)} 0l{num(s * .2)} {num(s * .13)}" fill="none" stroke="{theme["panel"]}" '
                f'stroke-width="{num(s * .1)}" stroke-linecap="round"/>')
    out += (f'<rect x="{num(-long / 2)}" y="{num(-wide / 2)}" width="{num(long)}" height="{num(wide)}" '
            f'rx="{num(wide * 0.46)}" fill="{theme["text"]}"/>')
    if asleep:
        eyes = "".join(f'<path d="M{num(size * .22)} {num(side * size * .13)}q{num(-size * .16)} {num(side * size * .13)} 0 {num(side * size * .26)}" '
                       f'fill="none" stroke="{theme["panel"]}" stroke-width="{num(size * .075)}" stroke-linecap="round"/>'
                       for side in (-1, 1))
        return out + eyes
    eyes = "".join(f'<circle cy="{num(side * size * 0.27)}" r="{num(size * 0.1)}"/>' for side in (-1, 1))
    if blink:
        frames = {0: "transform:none", 100: "transform:none"}
        for t in blink:
            frames |= {t: "transform:none", t + 1: "transform:scaleX(.12)", t + 2: "transform:none"}
        eyes = f"<g{scene.animate(dict(sorted(frames.items())))}>{eyes}</g>"
    if look:
        eyes = f'<g{scene.animate({t: f"transform:translate({num(x * size)}px,{num(y * size)}px)" for t, (x, y) in look.items()})}>{eyes}</g>'
    return out + f'<g transform="translate({num(size * 0.24)} 0)" fill="{theme["panel"]}">{eyes}</g>'


def snake(scene, route, moves, size, length, theme, easing="ease-in-out", taper=0.55, closed=False, pace={}, **face):
    """The one snake. moves maps percent to the head's distance along the route.

    The body is a stack of dashes that all end at the head. Shorter ones are wider,
    which tapers the tail. On a closed route the body wraps across the seam.
    """
    period, layers = route.length + (0 if closed else length), max(10, round(size / 2.2))
    body = scene.animate({at: f"stroke-dashoffset:{num(-d)}" + paced(pace, at) for at, d in moves.items()}, easing)
    out = (f'<defs><path id="r" d="{route.d}"/></defs><g id="snake"><g fill="none" stroke="{theme["text"]}" '
           'stroke-linecap="round">')
    for k in range(layers):
        part = length * (1 - taper * k / (layers - 1))
        out += (f'<use href="#r"{body} stroke-width="{num(size * (0.3 + 0.5 * k / (layers - 1)))}" '
                f'stroke-dasharray="0 {num(period - part)} {num(part)} 0"/>')
    head = scene.follow(route, moves, easing, turn=True, pace=pace)
    return out + f"</g><g{head}>{snake_head(scene, size, theme, **face)}</g></g>"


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
