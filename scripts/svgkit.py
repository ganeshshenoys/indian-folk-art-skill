"""svgkit.py - tiny, dependency-free SVG builder shared by warli.py and madhubani.py.

Design goals
- Pure Python 3.8+ standard library. No numpy, no lxml.
- Every drawing is organised into named <g id="..."> groups so the file opens in
  Figma / Illustrator with a readable layer tree.
- Colours are inline hex (Figma ignores CSS variables), but every hex comes from a
  named palette token and the token table is written into <metadata> so a designer
  can "Select matching colours" and recolour the whole piece in one go.

Typical use
    from svgkit import Doc
    d = Doc(800, 600, title="Warli harvest", palette=warli.PALETTE)
    with d.group("background"):
        d.rect(0, 0, 800, 600, fill=d.c("ground"))
    d.save("warli-harvest-scene.svg")
"""

from __future__ import annotations

import math
import random
import re
from contextlib import contextmanager
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

Point = Tuple[float, float]


def fmt(v: float) -> str:
    """Compact number formatting (2 dp, trailing zeros stripped)."""
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "layer"


def attrs(**kw) -> str:
    out = []
    for k, v in kw.items():
        if v is None:
            continue
        k = k.rstrip("_").replace("_", "-")
        if isinstance(v, float):
            v = fmt(v)
        out.append(f'{k}="{v}"')
    return (" " + " ".join(out)) if out else ""


def rot(p: Point, deg: float, about: Point = (0, 0)) -> Point:
    a = math.radians(deg)
    x, y = p[0] - about[0], p[1] - about[1]
    return (about[0] + x * math.cos(a) - y * math.sin(a), about[1] + x * math.sin(a) + y * math.cos(a))


def polyline_d(pts: Sequence[Point], close: bool = False) -> str:
    d = "M" + " L".join(f"{fmt(x)} {fmt(y)}" for x, y in pts)
    return d + (" Z" if close else "")


class Doc:
    """An SVG document with a group stack, id de-duplication and a palette."""

    def __init__(
        self,
        width: float,
        height: float,
        title: str = "",
        palette: Optional[Dict[str, str]] = None,
        seed: int = 7,
        tradition: str = "",
    ):
        self.w, self.h = width, height
        self.title = title
        self.palette = dict(palette or {})
        self.tradition = tradition
        self.rng = random.Random(seed)
        self._root: List[str] = []
        self._stack: List[List[str]] = [self._root]
        self._defs: List[str] = []
        self._ids: Dict[str, int] = {}
        self._defined: Dict[str, str] = {}  # define() key -> id
        self.taps: list = []  # callables(kind, geom, kw) - lets a helper record what was drawn

    # ---- palette -----------------------------------------------------
    def c(self, token: str) -> str:
        """Resolve a palette token ('ochre') or pass a raw '#hex' through."""
        if token.startswith("#") or token in ("none", "currentColor"):
            return token
        return self.palette[token]

    # ---- ids / groups ------------------------------------------------
    def uid(self, name: str) -> str:
        base = slug(name)
        n = self._ids.get(base, 0)
        self._ids[base] = n + 1
        return base if n == 0 else f"{base}-{n + 1}"

    @contextmanager
    def group(self, name: str, transform: Optional[str] = None, **kw):
        gid = self.uid(name)
        buf: List[str] = []
        self._stack.append(buf)
        try:
            yield gid
        finally:
            self._stack.pop()
            self.raw(f'<g id="{gid}"{attrs(transform=transform, **kw)}>' + "".join(buf) + "</g>")

    def raw(self, s: str):
        self._stack[-1].append(s)

    def defs(self, s: str):
        self._defs.append(s)

    # ---- reuse (Figma-safe: plain <g> in <defs> + <use>; never <symbol>/<pattern>) ----
    @contextmanager
    def capture(self):
        """Collect whatever is drawn inside the block into a list instead of the page."""
        buf: List[str] = []
        self._stack.append(buf)
        try:
            yield buf
        finally:
            self._stack.pop()

    def define(self, key: str, build, name: Optional[str] = None) -> str:
        """Define a reusable <g> once (keyed by `key`) and return its id. `build()`
        draws the content with the normal primitives. Use it with `use()`."""
        if key not in self._defined:
            gid = self.uid(name or key)
            taps, self.taps = self.taps, []  # defs are local coords: don't record them
            try:
                with self.capture() as buf:
                    build()
            finally:
                self.taps = taps
            self._defs.append(f'<g id="{gid}">' + "".join(buf) + "</g>")
            self._defined[key] = gid
        return self._defined[key]

    def use(self, ref: str, transform: Optional[str] = None, **kw):
        self.raw(f'<use xlink:href="#{ref}"{attrs(transform=transform, **self._paint(kw))}/>')

    # ---- primitives --------------------------------------------------
    def _paint(self, kw):
        for key in ("fill", "stroke"):
            if key in kw and kw[key] is not None:
                kw[key] = self.c(kw[key])
        return kw

    def _tap(self, kind, geom, kw):
        for t in self.taps:
            t(kind, geom, kw)

    def rect(self, x, y, w, h, **kw):
        self._tap("rect", (x, y, w, h), kw)
        self.raw(f"<rect{attrs(x=float(x), y=float(y), width=float(w), height=float(h), **self._paint(kw))}/>")

    def circle(self, cx, cy, r, **kw):
        self._tap("circle", (cx, cy, r), kw)
        self.raw(f"<circle{attrs(cx=float(cx), cy=float(cy), r=float(r), **self._paint(kw))}/>")

    def ellipse(self, cx, cy, rx, ry, **kw):
        self._tap("ellipse", (cx, cy, rx, ry), kw)
        self.raw(f"<ellipse{attrs(cx=float(cx), cy=float(cy), rx=float(rx), ry=float(ry), **self._paint(kw))}/>")

    def path(self, d: str, **kw):
        self._tap("path", d, kw)
        self.raw(f'<path d="{d}"{attrs(**self._paint(kw))}/>')

    def line(self, x1, y1, x2, y2, **kw):
        self.raw(f"<line{attrs(x1=float(x1), y1=float(y1), x2=float(x2), y2=float(y2), **self._paint(kw))}/>")

    def poly(self, pts: Sequence[Point], close=True, **kw):
        self.path(polyline_d(pts, close), **kw)

    # ---- helpers -----------------------------------------------------
    def jitter(self, pts: Iterable[Point], amt: float) -> List[Point]:
        """Hand-drawn wobble: nudge each vertex by up to `amt` units."""
        r = self.rng
        return [(x + r.uniform(-amt, amt), y + r.uniform(-amt, amt)) for x, y in pts]

    def render(self) -> str:
        meta = ""
        if self.palette:
            rows = "".join(f'<token name="{k}" value="{v}"/>' for k, v in self.palette.items())
            meta = f'<metadata><palette tradition="{self.tradition}">{rows}</palette></metadata>'
        defs = f"<defs>{''.join(self._defs)}</defs>" if self._defs else ""
        title = f"<title>{self.title}</title>" if self.title else ""
        xl = (
            ' xmlns:xlink="http://www.w3.org/1999/xlink"'
            if any("xlink:href" in x for x in self._root + self._defs)
            else ""
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg"{xl} viewBox="0 0 {fmt(self.w)} {fmt(self.h)}" '
            f'width="{fmt(self.w)}" height="{fmt(self.h)}">{title}{meta}{defs}' + "".join(self._root) + "</svg>\n"
        )

    def save(self, path: str):
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.render())
        return path
