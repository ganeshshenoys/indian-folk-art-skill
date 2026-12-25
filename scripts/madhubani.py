"""madhubani.py - Madhubani / Mithila painting primitives (Bihar).

Encodes the rules in references/madhubani.md:
- every form gets a DOUBLE outline (two ink lines with a coloured band between);
- flat natural colours (Bharni) or ink + one red (Kachni): same helpers, swap the palette;
- every region is patterned, and empty ground is filled with a field that belongs to the
  scene (water ripples, net, packed leaves, a pond of tiny fish and lotus buds);
- big eyes: frontal on fish, birds and the sun, one large eye on profile faces.

The output is light and Figma-safe:
- curves are real cubic Bezier path data, not sampled polylines;
- repeated marks are drawn once in <defs> as a plain <g>, placed with <use> and clipped
  with <clipPath>;
- no <pattern>, <symbol>, <marker>, <mask>, filters, CSS or text, which Figma drops or
  mangles. Dotted rows are zero-length dashes with round caps.

Every drawing helper takes the Doc first and draws into its current group.

Sections: palettes, path geometry, outlines and patterns, organic shapes, footprints and
fields, fish, flowers and leaves, trees, birds, pond life, faces, people, sky, lamps and
offerings, wedding, borders, small living things.
"""
from __future__ import annotations

import math
import re
from contextlib import contextmanager
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple, Union

from svgkit import Doc, Point, fmt, rot

# Bharni palette (bright natural pigments on handmade paper).
PALETTE = {
    "paper": "#F4E6C4",      # handmade paper / lime-washed wall
    "ink": "#1C1512",        # lamp-black outline (kajal / soot)
    "vermilion": "#D3272B",  # sindoor red
    "turmeric": "#F3B21B",   # haldi yellow
    "indigo": "#1E4C9A",     # neel blue
    "leaf": "#2E8F45",       # bean-leaf / parrot green
    "rose": "#E0507A",       # palash / rose pink
    "saffron": "#EE7C1E",    # marigold orange
    "cream": "#FBF3DF",      # band colour inside double outlines
    "skin": "#F6DCC0",       # faces and arms (paper-light, as on many village figures)
    "sky": "#BFE3E4",        # open contemporary ground (light blue wash)
    "violet": "#5E3F95",     # border triangles
    "umber": "#8A4B2A",      # geru / earth brown: bark, pots
}

# Kachni: same token names remapped to ink + vermilion on paper, so every helper works
# unchanged: Doc(..., palette=M.KACHNI).
KACHNI = {"paper": "#F4E6C4", "ink": "#1C1512", "vermilion": "#B81E22", "turmeric": "#F4E6C4",
          "indigo": "#1C1512", "leaf": "#F4E6C4", "rose": "#B81E22", "saffron": "#F4E6C4", "cream": "#F4E6C4",
          "skin": "#F4E6C4", "sky": "#F4E6C4", "violet": "#1C1512",
          "umber": "#F4E6C4"}

# Natural-colour set: same keys as PALETTE so every helper works; bazaar tokens are remapped.
NATURAL = dict(PALETTE, vermilion="#B8322A", turmeric="#E3B23C", indigo="#2B3F73", leaf="#5E7D3A",
               saffron="#D9772B", ink="#1E1A18", paper="#EADBB8", cream="#F4EAD2",
               rose="#B8322A", violet="#2B3F73", sky="#EADBB8")
GOBAR_GROUND = "#D9C29A"      # cow-dung wash, light brown (estimate)
PathLike = Union[str, Sequence[Point]]
BBox = Tuple[float, float, float, float]  # x0, y0, x1, y1


# ------------------------------------------------------------------------ path geometry
def n1(v: float) -> str:
    """1-decimal number for path data (0.1 px is invisible at 1000 px)."""
    s = f"{v:.1f}"
    if s.endswith(".0"):
        s = s[:-2]
    return "0" if s in ("-0", "") else s


def pt(p: Point) -> str:
    return f"{n1(p[0])} {n1(p[1])}"


def add(a, b): return (a[0] + b[0], a[1] + b[1])


def sub(a, b): return (a[0] - b[0], a[1] - b[1])


def mul(a, k): return (a[0] * k, a[1] * k)


def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def polar(c: Point, r: float, deg: float) -> Point:
    a = math.radians(deg)
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))


def aff(x=0.0, y=0.0, a=0.0, sx=1.0, sy=1.0) -> Callable[[Point], Point]:
    """Affine map: scale, then rotate `a` degrees, then translate. Bezier-exact."""
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    def f(p):
        px, py = p[0] * sx, p[1] * sy
        return (x + px * ca - py * sa, y + px * sa + py * ca)
    return f


def cubic_at(p0, p1, p2, p3, t) -> Point:
    a, b, c, e = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
    return (a * p0[0] + b * p1[0] + c * p2[0] + e * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + e * p3[1])


def cubic_tan(p0, p1, p2, p3, t) -> Point:
    u = 1 - t
    x = 3 * u * u * (p1[0] - p0[0]) + 6 * u * t * (p2[0] - p1[0]) + 3 * t * t * (p3[0] - p2[0])
    y = 3 * u * u * (p1[1] - p0[1]) + 6 * u * t * (p2[1] - p1[1]) + 3 * t * t * (p3[1] - p2[1])
    L = math.hypot(x, y) or 1.0
    return (x / L, y / L)


def _cr(pts: Sequence[Point], closed: bool) -> List[Tuple[Point, Point, Point]]:
    """Catmull-Rom through pts -> cubic segments (c1, c2, end)."""
    n = len(pts)
    out = []
    for i in range(n if closed else n - 1):
        p0 = pts[i - 1] if (closed or i > 0) else pts[i]
        p1, p2 = pts[i], pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out.append((c1, c2, p2))
    return out


def smooth_d(pts: Sequence[Point], closed=False) -> str:
    """Smooth cubic curve through the points (few points in, short C path out)."""
    s = "M" + pt(pts[0]) + "".join("C" + pt(a) + " " + pt(b) + " " + pt(c) for a, b, c in _cr(pts, closed))
    return s + ("Z" if closed else "")


def runs_d(runs: Sequence[Sequence[Point]], closed=True) -> str:
    """Several smooth runs joined at sharp corners (run[i][-1] == run[i+1][0]).
    A 2-point run is a straight line."""
    s = "M" + pt(runs[0][0])
    for r in runs:
        if len(r) == 2:
            s += "L" + pt(r[1])
        else:
            s += "".join("C" + pt(a) + " " + pt(b) + " " + pt(c) for a, b, c in _cr(r, False))
    return s + ("Z" if closed else "")


def cubics_d(segs, T=None, closed=True) -> str:
    """Chain of cubic segments (p0, c1, c2, p3); p0 of each after the first is ignored."""
    T = T or (lambda p: p)
    s = "M" + pt(T(segs[0][0]))
    for _, a, b, c in segs:
        s += "C" + pt(T(a)) + " " + pt(T(b)) + " " + pt(T(c))
    return s + ("Z" if closed else "")


def poly_d(pts: Sequence[Point], closed=True) -> str:
    return "M" + "L".join(pt(p) for p in pts) + ("Z" if closed else "")


def circle_d(c: Point, r: float) -> str:
    return f"M{n1(c[0] - r)} {n1(c[1])}a{n1(r)} {n1(r)} 0 1 0 {n1(2 * r)} 0a{n1(r)} {n1(r)} 0 1 0 {n1(-2 * r)} 0Z"


def bbox(pts: Iterable[Point], pad=0.0) -> BBox:
    pts = list(pts)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)


def _as_d(p: PathLike, closed=True) -> str:
    return p if isinstance(p, str) else poly_d(p, closed)


# ---------------------------------------------------------------- outlines and patterns
def lw_for(s: float) -> float:
    return max(1.0, s * 0.011)


def double_outline(d: Doc, path: PathLike, fill: Optional[str], band: str = "cream",
                   gap: float = 6, lw: float = 1.6, ticks: bool = False, closed: bool = True,
                   name: Optional[str] = None, ink: str = "ink"):
    """THE Madhubani move. One path, stroked twice: ink at width gap+2*lw, then `band`
    at width gap on top = two ink lines with a coloured band. `fill` (if any) rides on
    the first element. ticks=True adds dashes across the band (Kachni rendering).
    `path` is SVG path data (preferred) or a point list (straight polyline)."""
    dd = _as_d(path, closed)
    def body():
        d.path(dd, fill=fill if (fill and closed) else "none", stroke=ink, stroke_width=gap + 2 * lw)
        d.path(dd, fill="none", stroke=band, stroke_width=gap)
        if ticks:
            d.path(dd, fill="none", stroke=ink, stroke_width=gap, stroke_linecap="butt",
                   stroke_dasharray=f"{fmt(lw * 0.9)} {fmt(max(1.5, gap * 0.6))}")
    if name:
        with d.group(name):
            body()
    else:
        body()


def outline_only(d: Doc, path: PathLike, band="cream", gap=6, lw=1.6, ticks=False, closed=True, ink="ink"):
    double_outline(d, path, None, band=band, gap=gap, lw=lw, ticks=ticks, closed=closed, ink=ink)


def tube(d: Doc, path: str, width: float, fill: str, lw: float = 1.4, ink="ink"):
    """A limb, stem or branch as a thick stroke with ink edges (2 editable paths)."""
    d.path(path, fill="none", stroke=ink, stroke_width=width + 2 * lw)
    d.path(path, fill="none", stroke=fill, stroke_width=width)


def ink_line(d: Doc, pts: PathLike, lw, ink="ink", closed=False, **kw):
    d.path(_as_d(pts, closed), fill="none", stroke=ink, stroke_width=lw, **kw)


def clip(d: Doc, path: PathLike, name: str = "clip") -> str:
    cid = d.uid(f"clip-{name}")
    d.defs(f'<clipPath id="{cid}"><path d="{_as_d(path, True)}"/></clipPath>')
    return f"url(#{cid})"


def background(d: Doc, tone: str = "paper"):
    with d.group("background"):
        d.rect(0, 0, d.w, d.h, fill=tone)


TILE_KINDS = ("hatch", "net", "wave", "dots", "scales", "zigzag")


def _bucket(h: float) -> int:
    for b in (24, 48, 96, 160, 256, 384, 512, 768):
        if h <= b:
            return b
    return int(math.ceil(h / 256) * 256)


def tile(d: Doc, kind: str, sp: float, color="ink", lw=1.0, half: float = 96, amp: float = 0.0,
         half_y: Optional[float] = None) -> str:
    """Define (once) a square tile of repeated marks centred on 0,0 and return its id.
    hatch: parallel lines; net: diagonal cross-hatch; wave: rows of ripples;
    dots: staggered dot grid (lw = dot diameter); scales: rows of scallops;
    zigzag: rows of chevrons. All marks of one tile are ONE path element.
    half_y: a rectangular tile (half-width `half`, half-height `half_y`) for unrotated
    fills - far fewer marks than the square tile a rotated fill needs."""
    H = _bucket(half)
    V = _bucket(half_y) if half_y is not None else H
    key = f"tile-{kind}-{n1(sp)}-{color}-{n1(lw)}-{H}x{V}-{n1(amp)}"

    def build():
        sw = dict(fill="none", stroke=color, stroke_width=lw)
        if kind == "hatch":
            k = int(2 * H / sp) + 1
            d.path("".join(f"M{n1(-H + i * sp)} {-V}v{2 * V}" for i in range(k)), **sw)
        elif kind == "net":
            st = sp * math.sqrt(2)
            k = int(2 * (H + V) / st) + 2
            a = "".join(f"M{n1(-H - 2 * V + i * st)} {-V}l{2 * V} {2 * V}" for i in range(k))
            b = "".join(f"M{n1(-H + i * st)} {-V}l{-2 * V} {2 * V}" for i in range(k))
            d.path(a + b, **sw)
        elif kind == "dots":
            rs = sp * 0.87
            k = int(2 * V / rs) + 2
            ev = "".join(f"M{-H} {n1(-V + j * rs)}h{2 * H}" for j in range(0, k, 2))
            od = "".join(f"M{n1(-H + sp / 2)} {n1(-V + j * rs)}h{2 * H}" for j in range(1, k, 2))
            d.path(ev + od, fill="none", stroke=color, stroke_width=lw, stroke_linecap="round",
                   stroke_dasharray=f"0.01 {fmt(sp)}")
        elif kind in ("wave", "scales", "zigzag"):
            # row-based: one row path is defined once, every row is a <use> of it
            if kind == "wave":
                p = sp * 2.6
                A = amp or sp * 0.32
                nrep = int(2 * H / (p / 2)) + 3
                row = f"M{n1(-H - p)} 0q{n1(p / 4)} {n1(-2 * A)} {n1(p / 2)} 0" + f"t{n1(p / 2)} 0" * nrep
                dy, shift = sp, p / 2
            elif kind == "scales":
                r = sp / 2
                nrep = int(2 * H / sp) + 3
                row = f"M{n1(-H - sp)} 0" + f"a{n1(r)} {n1(r)} 0 0 0 {n1(sp)} 0" * nrep
                dy, shift = r * 1.1, r
            else:
                p = sp * 1.6
                A = amp or sp * 0.45
                nrep = int(2 * H / p) + 3
                row = f"M{n1(-H - p)} 0" + f"l{n1(p / 2)} {n1(-A)}l{n1(p / 2)} {n1(A)}" * nrep
                dy, shift = sp, 0
            rid = d.define(f"row-{key}", lambda: d.path(row, **sw), name=f"row-{kind}")
            for j in range(int(2 * V / dy) + 2):
                d.use(rid, x=n1(shift if j % 2 else 0), y=n1(-V + j * dy))
        else:
            raise ValueError(f"unknown tile kind {kind}; use one of {TILE_KINDS}")
    return d.define(key, build, name=f"tile-{kind}")


def pattern_fill(d: Doc, path: PathLike, box: BBox, kind: str, sp: float, color="ink", lw=1.0,
                 angle: float = 0.0, amp: float = 0.0, name: Optional[str] = None):
    """Clip a repeat tile into a shape: <g clip-path><use/></g>. `box` = shape bounds."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if angle % 180 == 0:
        tid = tile(d, kind, sp, color, lw, half=(x1 - x0) / 2 + sp, amp=amp, half_y=(y1 - y0) / 2 + sp)
    else:
        tid = tile(d, kind, sp, color, lw, half=math.hypot(x1 - x0, y1 - y0) / 2 + sp, amp=amp)
    tr = f"translate({n1(cx)} {n1(cy)})" + (f" rotate({n1(angle)})" if angle else "")
    with d.group(name or kind, clip_path=clip(d, path, name or kind)):
        d.use(tid, transform=tr)


def _sp(v: float, lo: float = 6.0) -> float:
    """Pattern spacing with a floor: tiny repeats read as grey and bloat the file."""
    return max(lo, v)


# ----------------------------------------------------------------------- organic shapes
def hand(d: Doc, pts: Sequence[Point], amt: float) -> List[Point]:
    """Hand-drawn irregularity: nudge every point by up to `amt` px (seeded, so the
    wobble is reproducible). Use ~0.4-0.8% of the motif size on outlines of figures."""
    return [(p[0] + d.rng.uniform(-amt, amt), p[1] + d.rng.uniform(-amt, amt)) for p in pts]


def sample_cubics(segs, n=10):
    """Sample a chain of cubic segments (p0, c1, c2, p3; p0 of later segments ignored)
    into a list of (point, unit tangent)."""
    out = []
    prev = None
    for i, sg in enumerate(segs):
        s4 = (sg[0] if i == 0 else prev, sg[1], sg[2], sg[3])
        for k in range(0 if i == 0 else 1, n + 1):
            out.append((cubic_at(*s4, k / n), cubic_tan(*s4, k / n)))
        prev = sg[3]
    return out


def _spine_cubics(pts):
    """Catmull-Rom through pts -> cubic segments usable by sample_cubics()."""
    segs = []
    prev = pts[0]
    for c1, c2, e in _cr(pts, False):
        segs.append((prev, c1, c2, e))
        prev = e
    return segs


def ribbon(samples, wfun) -> Tuple[List[Point], List[Point]]:
    """Left and right edges of a band of half-width wfun(u), u = 0..1 along the spine."""
    N = max(1, len(samples) - 1)
    L, R = [], []
    for i, (p, tg) in enumerate(samples):
        w = wfun(i / N)
        nrm = (-tg[1], tg[0])
        L.append(add(p, mul(nrm, w)))
        R.append(add(p, mul(nrm, -w)))
    return L, R


def ribbon_d(L, R, a=0, b=None) -> str:
    """Closed path of the ribbon between sample indices a..b (smooth sides, straight caps)."""
    b = len(L) - 1 if b is None else b
    return runs_d([L[a:b + 1], [L[b], R[b]], list(reversed(R[a:b + 1])), [R[a], L[a]]])


def bark(d: Doc, L, R, fill="saffron", rings=6, lw=1.4, pats=("grain", "zigzag", "grain", "dots"),
         ring_band="cream", name="trunk", taper_tip=True):
    """Patterned trunk/branch from ribbon edges L, R (index 0 = base). Mithila bark is
    never a plain tube: the trunk is divided by pale double ring-bands (slightly bowed,
    like rings round a cylinder) into sections, each with its own texture -
    'grain' (fine lines along the wood), 'zigzag', 'dots', 'hatch' (lines across) or
    None (flat colour). Ends in a point if taper_tip."""
    n = len(L) - 1
    keep = sorted(set(list(range(0, n + 1, 2)) + [n]))
    Ld, Rd = [L[i] for i in keep], [R[i] for i in keep]
    if taper_tip:
        tip = lerp(L[-1], R[-1], 0.5)
        outline = runs_d([Ld + [tip], [tip] + list(reversed(Rd)), [Rd[0], Ld[0]]])
    else:
        outline = ribbon_d(Ld, Rd)
    with d.group(name):
        d.path(outline, fill=fill)
        idx = [round(n * k / rings) for k in range(rings + 1)]
        for k in range(rings):
            a, b = idx[k], idx[k + 1]
            pat = pats[k % len(pats)] if pats else None
            if not pat or b - a < 1:
                continue
            m = (a + b) // 2
            tg = sub(lerp(L[min(m + 1, n)], R[min(m + 1, n)], .5), lerp(L[max(m - 1, 0)], R[max(m - 1, 0)], .5))
            ang = math.degrees(math.atan2(tg[1], tg[0]))
            wid = math.hypot(L[m][0] - R[m][0], L[m][1] - R[m][1])
            seg = ribbon_d(L, R, a, b) if (b < n or not taper_tip) else outline
            bb = bbox(L[a:b + 1] + R[a:b + 1], pad=2)
            if pat == "grain":
                pattern_fill(d, seg, bb, "hatch", max(3.0, wid * 0.11), "ink", lw * 0.6, ang + 90, name="bark-grain")
            elif pat == "hatch":
                pattern_fill(d, seg, bb, "hatch", max(3.0, wid * 0.1), "ink", lw * 0.6, ang, name="bark-hatch")
            elif pat == "zigzag":
                pattern_fill(d, seg, bb, "zigzag", max(4.0, wid * 0.16), "ink", lw * 0.7, ang + 90, amp=wid * 0.06, name="bark-zigzag")
            elif pat == "dots":
                pattern_fill(d, seg, bb, "dots", max(4.0, wid * 0.13), "ink", lw * 1.5, ang, name="bark-dots")
        rd = ""
        for k in range(1, rings):
            i = idx[k]
            a, b = L[i], R[i]
            tg = sub(lerp(L[min(i + 1, n)], R[min(i + 1, n)], .5), lerp(L[max(i - 1, 0)], R[max(i - 1, 0)], .5))
            Lt = math.hypot(*tg) or 1
            wid = math.hypot(a[0] - b[0], a[1] - b[1])
            c = add(lerp(a, b, .5), mul(tg, -wid * 0.22 / Lt))
            rd += "M" + pt(a) + "Q" + pt(c) + " " + pt(b)
        if rd:
            outline_only(d, rd, band=ring_band, gap=max(2.0, lw * 2.2), lw=lw * 0.8, closed=False)
        outline_only(d, outline, gap=max(2.0, lw * 1.6), lw=lw)
    return outline


def twin(d: Doc, name: str, draw, axis_x: float):
    """Mirror symmetry, the Kohbar / tree-of-life convention: `draw()` paints the RIGHT
    member of a pair with x measured from the axis (x = 0 is the axis); it is defined
    once and placed twice - as drawn and mirrored - with <use>. Halves the bytes of
    symmetric compositions. If a Footprint is recording (draw_behind), both mirrored
    members are recorded too, so fields still hug them."""
    st = d.rng.getstate()
    ref = d.define(f"twin-{name}", draw, name=name)
    if d.taps:
        st2 = d.rng.getstate()
        d.rng.setstate(st)
        outer = list(d.taps)

        def mirrored(kind, g, kw):
            for sg in (1, -1):
                if kind in ("circle", "ellipse"):
                    g2 = (axis_x + sg * g[0],) + tuple(g[1:])
                elif kind == "path":
                    pts, closed = Footprint._parse(g)
                    if not pts:
                        continue
                    g2 = poly_d([(axis_x + sg * p[0], p[1]) for p in pts], closed)
                elif kind == "rect":
                    x, y, w, h = g
                    g2 = (axis_x + x, y, w, h) if sg > 0 else (axis_x - x - w, y, w, h)
                else:
                    continue
                for t in outer:
                    t(kind, g2, kw)
        d.taps = [mirrored]
        d.defs = lambda _s: None          # footprint pass only: no new clip paths
        try:
            with d.capture():
                draw()
        finally:
            d.taps = outer
            del d.defs
            d.rng.setstate(st2)
    d.use(ref, transform=f"translate({n1(axis_x)} 0)")
    d.use(ref, transform=f"translate({n1(axis_x)} 0) scale(-1 1)")


# ---------------------------------------------------------------- footprints and fields
_TOK = re.compile(r"[MLCQZmlcqzAaHhVvTtSs]|-?\d*\.?\d+(?:e-?\d+)?")


class Footprint:
    """Records the page-space outline of every shape drawn while active, so a field
    can fill right up to the motifs (pass the Footprint itself in `keepout`).
    Shapes inside transformed groups are recorded untransformed: record motifs drawn
    in page coordinates (all M.* motif helpers are)."""

    def __init__(self):
        self.polys: List[Tuple[BBox, List[Point]]] = []
        self.blobs: List[Tuple[float, float, float]] = []
        self.lines: List[Tuple[BBox, List[Point], float]] = []
        self.active = True

    def tap(self, kind, g, kw):
        if not self.active:
            return
        sw = float(kw.get("stroke_width") or 0) if kw.get("stroke") not in (None, "none") else 0.0
        if kind == "circle":
            self.blobs.append((g[0], g[1], g[2] + sw / 2))
        elif kind == "ellipse":
            self.blobs.append((g[0], g[1], max(g[2], g[3]) + sw / 2))
        elif kind == "path":
            pts, closed = self._parse(g)
            if not pts:
                return
            filled = kw.get("fill") not in (None, "none")
            if filled and closed and len(pts) > 2:
                self.polys.append((bbox(pts, sw / 2), pts))
            if sw:
                self.lines.append((bbox(pts, sw / 2), pts, sw / 2))

    @staticmethod
    def _parse(dd):
        toks = _TOK.findall(dd)
        if any(t.isalpha() and t not in "MLCQZ" for t in toks):
            m = re.match(r"M(-?[\d.]+) (-?[\d.]+)a(-?[\d.]+) ", dd)
            if m:  # circle_d
                x, y, r = float(m.group(1)), float(m.group(2)), float(m.group(3))
                return [(x + r + r * math.cos(a * math.pi / 8), y + r * math.sin(a * math.pi / 8)) for a in range(16)], True
            return [], False
        nums = [float(t) for t in toks if t not in "MLCQZ"]
        pts = [(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
        return pts, "Z" in toks

    def blocked(self, px, py, margin) -> bool:
        for cx, cy, r in self.blobs:
            if (px - cx) ** 2 + (py - cy) ** 2 < (r + margin) ** 2:
                return True
        for (x0, y0, x1, y1), pts in self.polys:
            if x0 - margin <= px <= x1 + margin and y0 - margin <= py <= y1 + margin:
                if _in_poly(px, py, pts) or _near_line(px, py, pts, margin, True):
                    return True
        for (x0, y0, x1, y1), pts, hw in self.lines:
            if x0 - margin <= px <= x1 + margin and y0 - margin <= py <= y1 + margin:
                if _near_line(px, py, pts, margin + hw, False):
                    return True
        return False


def _in_poly(x, y, pts):
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi:
            inside = not inside
        j = i
    return inside


def _near_line(x, y, pts, dist, closed):
    n = len(pts)
    for i in range(n if closed else n - 1):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy or 1e-9
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
        if (x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2 < dist * dist:
            return True
    return False


@contextmanager
def footprint(d: Doc):
    """with M.footprint(d) as fp: draw motifs ... ; then M.field(..., keepout=[fp])."""
    fp = Footprint()
    d.taps.append(fp.tap)
    try:
        yield fp
    finally:
        d.taps.remove(fp.tap)


def draw_behind(d: Doc, draw_motifs, draw_ground):
    """Draw motifs first (recording their footprint) but place the ground UNDER them:
    draw_ground(fp) receives the Footprint to use as keepout."""
    with d.capture() as buf:
        with footprint(d) as fp:
            draw_motifs()
    draw_ground(fp)
    d.raw("".join(buf))
    return fp


FIELD_KINDS = ("water", "net", "strokes", "hatch", "leaves", "pond", "grove")


def _region_geom(reg):
    if reg[0] == "rect":
        _, x, y, w, h = reg
        return (poly_d([(x, y), (x + w, y), (x + w, y + h), (x, y + h)]), (x, y, x + w, y + h),
                lambda px, py: x <= px <= x + w and y <= py <= y + h)
    if reg[0] == "circle":
        _, cx, cy, r = reg
        return circle_d((cx, cy), r), (cx - r, cy - r, cx + r, cy + r), lambda px, py: math.hypot(px - cx, py - cy) <= r
    raise ValueError("region must be ('rect', x, y, w, h) or ('circle', cx, cy, r)")


def _free(px, py, keepout, margin) -> bool:
    for k in keepout:
        if isinstance(k, Footprint):
            if k.blocked(px, py, margin):
                return False
            continue
        if len(k) == 3 and not isinstance(k[0], str):
            cx, cy, r = k
            if math.hypot(px - cx, py - cy) < r + margin:
                return False
        elif k[0] == "rect":
            _, x, y, w, h = k
            if x - margin <= px <= x + w + margin and y - margin <= py <= y + h + margin:
                return False
        elif k[0] == "ellipse":
            _, cx, cy, rx, ry = k
            if ((px - cx) / (rx + margin)) ** 2 + ((py - cy) / (ry + margin)) ** 2 < 1:
                return False
    return True


def _scatter(d: Doc, inside, box, keepout, step, margin, jitter=0.35):
    x0, y0, x1, y1 = box
    out = []
    yy, row = y0 + step / 2, 0
    while yy < y1:
        xx = x0 + step / 2 + (step / 2 if row % 2 else 0)
        while xx < x1:
            px = xx + d.rng.uniform(-step * jitter, step * jitter)
            py = yy + d.rng.uniform(-step * jitter, step * jitter)
            if inside(px, py) and _free(px, py, keepout, margin):
                out.append((px, py))
            xx += step
        yy += step * 0.866
        row += 1
    return out


def field(d: Doc, kind: str, reg, keepout: Sequence = (), step: float = 34, name: Optional[str] = None,
          colors: Sequence[str] = ("leaf", "vermilion", "leaf", "turmeric", "leaf", "rose"), ink="ink", lw=1.2,
          ground: Optional[str] = None, angle: float = 0.0, fish_colors=None, flow: Optional[Point] = None):
    """Fill leftover ground with a treatment that belongs to the SCENE (Madhubani filler
    is thematic, never confetti). Draw it BEFORE the main motifs; they sit on top.
      water  - rows of short ripples (medallion grounds, ponds, around fish)
      net    - diagonal cross-hatch (Kohbar pond, wedding grounds)
      hatch  - fine parallel Kachni lines (small areas: over a whole sky it turns grey and ruled)
      strokes - staggered short brush arcs, each a little different (open sky, quiet copy zones)
      leaves - packed single-vein leaves at varied angles (grove, around peacocks)
      pond   - water ripples + tiny fish + lotus buds (living filler around a hero fish)
      grove  - packed leaves + a few red buds (tree of life)
    reg = ('rect', x, y, w, h) or ('circle', cx, cy, r). keepout = [(cx, cy, r) |
    ('rect', x, y, w, h) | ('ellipse', cx, cy, rx, ry)] footprints of the main motifs
    (used by the scattered kinds), or a Footprint recorded with footprint()/draw_behind().
    `ground` paints a flat colour under the field. flow=(cx, cy) makes leaves radiate
    from that point as V-shaped sprigs (orderly, painterly) instead of random angles."""
    if kind not in FIELD_KINDS:
        raise ValueError(f"unknown field kind {kind!r}; use one of {FIELD_KINDS}")
    dd, box, inside = _region_geom(reg)
    with d.group(name or f"field-{kind}"):
        if ground:
            d.path(dd, fill=ground)
        if kind in ("water", "pond"):
            pattern_fill(d, dd, box, "wave", step * 0.3, ink, lw * 0.8, angle, name="ripples")
        elif kind == "net":
            # a hand-strung net: threads drift a little in spacing and angle, so the ground
            # reads painted rather than a machine cross-hatch (spacing, angle and a slight bend; more than this reads as scribble)
            cid = clip(d, dd, "net")
            x0, y0, x1, y1 = box
            sp = step * 0.32
            diag = (x1 - x0) + (y1 - y0)
            lines = ""
            for sgn in (1, -1):
                t = -diag
                while t < diag:
                    t += sp * d.rng.uniform(0.8, 1.2)
                    a0 = (x0 + t, y0) if sgn > 0 else (x1 - t, y0)
                    # drift is tied to the mesh, not the panel height: on tall panels a
                    # percentage drift made neighbouring threads touch and clump
                    dx = (y1 - y0) * sgn + sp * d.rng.uniform(-0.3, 0.3)
                    bow = sp * d.rng.uniform(-0.22, 0.22)  # a painted thread bends a little
                    hy = (y1 - y0) / 2
                    lines += (f"M{a0[0]:.0f} {a0[1]:.0f}q{dx / 2 + bow:.0f} {hy:.0f} {dx:.0f} {y1 - y0:.0f}")  # whole px
            with d.group(name or "net", clip_path=cid):
                d.path(lines, fill="none", stroke=ink, stroke_width=lw * 0.8, stroke_linecap="round")
        elif kind == "strokes":
            cid = clip(d, dd, "strokes")
            x0, y0, x1, y1 = box
            marks, row, yy = "", 0, y0 + step * 0.3
            while yy < y1:
                xx = x0 + step * (0.5 if row % 2 else 0.05)
                while xx < x1:
                    L = step * d.rng.uniform(0.4, 0.62)
                    px, py = xx + d.rng.uniform(-0.08, 0.08) * step, yy + d.rng.uniform(-0.07, 0.07) * step
                    marks += f"M{px:.0f} {py:.0f}q{L / 2:.0f} {-step * d.rng.uniform(0.1, 0.22):.0f} {L:.0f} 0"
                    xx += step
                yy += step * 0.42
                row += 1
            with d.group(name or "strokes", clip_path=cid):
                d.path(marks, fill="none", stroke=ink, stroke_width=lw, stroke_linecap="round")
        elif kind == "hatch":
            pattern_fill(d, dd, box, "hatch", step * 0.16, ink, lw * 0.8, angle, name="hatch")
        if kind == "pond":
            pts = [p for p in _scatter(d, inside, box, keepout, step * 1.2, step * 0.6)
                   if box[0] + step * 0.6 < p[0] < box[2] - step * 0.6 and box[1] + step * 0.9 < p[1] < box[3] - step * 0.4]  # clear of the border
            fc = fish_colors or [("vermilion", "indigo"), ("turmeric", "leaf"), ("indigo", "saffron")]
            fdefs = [mini_fish_def(d, step * 1.1, b, t, lw) for b, t in fc]
            bud = lotus_bud_def(d, step * 0.95, "rose", lw)
            for i, (px, py) in enumerate(pts):
                if i % 3 == 2:
                    d.use(bud, transform=f"translate({n1(px)} {n1(py)})")
                else:
                    d.use(fdefs[i % len(fdefs)], transform=f"translate({n1(px)} {n1(py)}) rotate({n1(d.rng.choice((0, 180, 20, 200, -20, 160)))})")
        elif kind in ("leaves", "grove"):
            pts = _scatter(d, inside, box, keepout, step * (0.8 if flow else 0.62), step * 0.42, jitter=0.3)
            for i, (px, py) in enumerate(pts):
                if kind == "grove" and d.rng.random() < 0.07:
                    d.circle(px, py, step * 0.14, fill="vermilion" if i % 2 else "rose", stroke=ink, stroke_width=lw)
                    d.circle(px, py, step * 0.05, fill=ink)
                    continue
                if flow:
                    # a V sprig of two leaves pointing away from the hero: one <use> per pair
                    a = math.degrees(math.atan2(py - flow[1], px - flow[0])) + d.rng.uniform(-10, 10)
                    L = step * d.rng.choice((0.8, 0.92))
                    c1, c2 = colors[i % len(colors)], colors[(i + 3) % len(colors)]
                    pid = _leaf_pair_def(d, round(L), c1, c2, lw)
                    b = (px - math.cos(math.radians(a)) * L * 0.4, py - math.sin(math.radians(a)) * L * 0.4)
                    d.use(pid, transform=f"translate({round(b[0])} {round(b[1])}) rotate({round(a)})")
                    continue
                a = d.rng.uniform(0, 360)
                L = step * d.rng.choice((0.78, 0.86, 0.94))
                b = (px - math.cos(math.radians(a)) * L / 2, py - math.sin(math.radians(a)) * L / 2)
                lid = leaf_def(d, round(L), round(L * 0.19, 1), colors[i % len(colors)], "mid", lw)
                d.use(lid, transform=f"translate({round(b[0])} {round(b[1])}) rotate({round(a)})")


# --------------------------------------------------------------------------------- fish
FISH_COLORS = dict(head="turmeric", a="vermilion", b="indigo", c="turmeric", tail="leaf", fin="rose")

# half-width profile along the body (u: 0 = tail root, 1 = snout), as a fraction of s
FISH_W = [(0.0, 0.05), (0.1, 0.085), (0.25, 0.135), (0.42, 0.168), (0.58, 0.178), (0.72, 0.165),
          (0.84, 0.13), (0.93, 0.08), (0.985, 0.03), (1.0, 0.0)]

# body partitions: (u0, u1, treatment). Each gets its own fill + pattern (rule: every
# region different), separated by double dividers. Treatments: stripes, net, scales,
# dots, zigzag, head (the last one must be "head").
FISH_PARTS = [(0.0, 0.2, "stripes"), (0.2, 0.42, "net"), (0.42, 0.66, "scales"), (0.66, 1.0, "head")]


def _interp(knots, u):
    for (u0, w0), (u1, w1) in zip(knots, knots[1:]):
        if u0 <= u <= u1:
            t = (u - u0) / (u1 - u0)
            t = t * t * (3 - 2 * t)
            return w0 + (w1 - w0) * t
    return knots[-1][1]


def arc_spine(cx, cy, R, a0, a1):
    """Spine along a circle (screen degrees). Tail root at a0, snout at a1."""
    sg = 1 if a1 >= a0 else -1
    def pos(u):
        return polar((cx, cy), R, a0 + (a1 - a0) * u)
    def tan(u):
        a = math.radians(a0 + (a1 - a0) * u)
        return (-math.sin(a) * sg, math.cos(a) * sg)
    return pos, tan, R * abs(math.radians(a1 - a0))


def fish(d: Doc, x=0.0, y=0.0, s=200.0, angle=0.0, colors: Optional[Dict[str, str]] = None,
         name="fish", flip=False, spine=None, width=1.0, parts=FISH_PARTS, lw=None, eye_ring=False,
         tail_len=0.22, fin=1.0, tail_spread=None, layers=("fins", "tail", "body", "face"), eye="almond"):
    """Mithila fish facing +x (rotated by `angle`), total length ~s, centred on (x, y).
    Body in banded partitions under one double outline, big round eye, curved gill band,
    fan tail with comb lines, hatched fins. spine=arc_spine(...) bends the fish along a
    circle (x, y, angle, s are then ignored; length comes from the arc). width scales
    the body depth; flip mirrors top/bottom. eye='almond' (default: the painted Mithila
    fish eye, pointed at both ends along the body, big black pupil) or 'round' (a plain
    round eye). Returns the outline points."""
    col = dict(FISH_COLORS, **(colors or {}))
    sgn = -1 if flip else 1
    if spine is None:
        s_ = s
        T = aff(x, y, angle)
        pos = lambda u: T((-0.3 * s + 0.8 * s * u, 0))
        t0 = (math.cos(math.radians(angle)), math.sin(math.radians(angle)))
        tan = lambda u: t0
    else:
        pos, tan, Lb = spine
        s_ = Lb / 0.8
    depth = s_ * min(1.0, width * 1.1)       # visual size of the fish (a thin bent fish is lighter)
    lw = lw or max(1.0, depth * 0.0085)
    gap = depth * 0.013
    W = lambda u: _interp(FISH_W, u) * s_ * width
    nrm = lambda u: (tan(u)[1] * sgn, -tan(u)[0] * sgn)  # the "top" side
    top = lambda u: add(pos(u), mul(nrm(u), W(u)))
    bot = lambda u: sub(pos(u), mul(nrm(u), W(u)))
    U = sorted(set([round(i / 12, 4) for i in range(13)] + [p[0] for p in parts] + [0.985]))

    def ang(u):
        t = tan(u)
        return math.degrees(math.atan2(t[1], t[0]))

    outline = runs_d([[top(u) for u in U] + [bot(u) for u in reversed(U[:-1])], [bot(0), top(0)]])
    allpts = [top(u) for u in U] + [bot(u) for u in U]

    with d.group(name):
        if "fins" in layers:
            with d.group("fins"):
                for (ua, ub, side, ln) in ((0.44, 0.64, 1, 0.13 * fin), (0.36, 0.52, -1, 0.1 * fin)):
                    edge = top if side > 0 else bot
                    nn = lambda u, sd=side: mul(nrm(u), sd)
                    a, b = edge(ub), edge(ua)
                    tip = add(edge(ua - 0.08), mul(nn(ua), ln * s_ * width))
                    mid = add(lerp(edge(ub), edge(ua), 0.4), mul(nn((ua + ub) / 2), ln * s_ * width * 0.78))
                    fd = runs_d([[a, mid, tip], [tip, lerp(tip, b, 0.5), b], [b, a]])
                    double_outline(d, fd, col["fin"], gap=gap * 0.5, lw=lw)
                    rays = "".join("M" + pt(lerp(a, b, k / 6)) + "L" + pt(lerp(lerp(mid, tip, k / 6), lerp(a, b, k / 6), 0.15)) for k in range(1, 6))
                    d.path(rays, fill="none", stroke="ink", stroke_width=lw * 0.8)
        if "tail" in layers:
            with d.group("tail"):
                back = mul(tan(0), -1)
                n0, p0 = nrm(0), pos(0)
                spread = s_ * (tail_spread if tail_spread is not None else 0.19 * width)
                tl = tail_len * s_
                tip_t = add(add(p0, mul(back, tl)), mul(n0, spread))
                tip_b = add(add(p0, mul(back, tl)), mul(n0, -spread))
                notch = add(p0, mul(back, tl * 0.62))
                mid_t = add(add(p0, mul(back, tl * 0.45)), mul(n0, spread * 0.42))
                mid_b = add(add(p0, mul(back, tl * 0.45)), mul(n0, -spread * 0.42))
                root_t, root_b = add(p0, mul(n0, W(0) * 1.1)), add(p0, mul(n0, -W(0) * 1.1))
                td = runs_d([[root_t, mid_t, tip_t], [tip_t, notch, tip_b], [tip_b, mid_b, root_b], [root_b, root_t]])
                d.path(td, fill=col["tail"])
                rays = ""
                r0 = add(p0, mul(back, tl * 0.05))
                for k in range(7):
                    t = k / 6
                    e = lerp(tip_t, notch, t * 2) if t <= 0.5 else lerp(notch, tip_b, t * 2 - 1)
                    rays += "M" + pt(r0) + "L" + pt(lerp(r0, e, 0.9))
                d.path(rays, fill="none", stroke="ink", stroke_width=lw)
                outline_only(d, td, gap=gap * 0.8, lw=lw, ticks=True)
        if "body" in layers:
            with d.group("body"):
                fills = {"stripes": col["c"], "net": col["b"], "scales": col["a"], "head": col["head"],
                         "dots": col.get("d", col["c"]), "zigzag": col.get("e", col["c"])}
                for (u0, u1, kind) in parts:
                    us = [u for u in U if u0 <= u <= u1]
                    if u1 >= 1:
                        rd = runs_d([[top(u) for u in us] + [bot(u) for u in reversed(us[:-1])], [bot(u0), top(u0)]])
                    else:
                        rd = runs_d([[top(u) for u in us], [top(u1), bot(u1)], [bot(u) for u in reversed(us)], [bot(u0), top(u0)]])
                    bx = bbox([top(u) for u in us] + [bot(u) for u in us])
                    um = (u0 + u1) / 2
                    spec = {"stripes": ("hatch", s_ * 0.022, "ink", lw, ang(um)),
                            "net": ("net", s_ * 0.03, "cream", lw * 0.8, ang(um)),
                            "scales": ("scales", s_ * 0.06, "ink", lw, ang(um) - 90),
                            "dots": ("dots", s_ * 0.035, "ink", lw * 2.2, ang(um)),
                            "zigzag": ("zigzag", s_ * 0.035, "ink", lw, ang(um) + 90),
                            "head": (None, 0, None, 0, 0)}[kind]
                    d.path(rd, fill=fills[kind])
                    if spec[0]:
                        pattern_fill(d, rd, bx, spec[0], spec[1], spec[2], spec[3], spec[4], name=kind)
                for u0, _, _ in parts[1:]:
                    outline_only(d, poly_d([top(u0), bot(u0)], False), gap=gap * 0.8, lw=lw, closed=False, ticks=True)
                ug = parts[-1][0] + 0.02
                outline_only(d, smooth_d([top(ug), pos(ug - 0.07), bot(ug)]), band="vermilion", gap=gap, lw=lw, closed=False)
                outline_only(d, outline, gap=gap * 0.9, lw=lw, ticks=True)
        if "face" in layers:
            with d.group("face"):
                ue = 0.86
                er = W(ue) * 0.5
                pe = add(pos(ue), mul(nrm(ue), W(ue) * 0.18))
                if eye == "almond":
                    tv, nv = tan(ue), nrm(ue)
                    a0, a1 = add(pe, mul(tv, -er * 1.35)), add(pe, mul(tv, er * 1.25))
                    up, dn = add(pe, mul(nv, er * 0.78)), add(pe, mul(nv, -er * 0.78))
                    eyed = ("M" + pt(a0) + "Q" + pt(add(up, mul(tv, -er * 0.1))) + " " + pt(a1) +
                            "Q" + pt(add(dn, mul(tv, -er * 0.1))) + " " + pt(a0) + "Z")
                    if eye_ring:
                        d.circle(pe[0], pe[1], er * 1.55, fill="none", stroke="vermilion", stroke_width=lw * 1.8,
                                 stroke_linecap="round", stroke_dasharray=f"0.01 {fmt(er * 0.42)}")
                    d.path(eyed, fill="cream", stroke="ink", stroke_width=lw * 1.5, stroke_linejoin="round")
                    pp = add(pe, mul(tv, er * 0.2))
                    d.circle(pp[0], pp[1], er * 0.5, fill="ink")
                    # kohl flick at the back corner
                    ink_line(d, "M" + pt(a0) + "L" + pt(add(a0, add(mul(tv, -er * 0.45), mul(nv, er * 0.22)))), lw * 1.3)
                else:
                    d.circle(pe[0], pe[1], er, fill="cream", stroke="ink", stroke_width=lw * 1.5)
                    if eye_ring:
                        d.circle(pe[0], pe[1], er * 1.35, fill="none", stroke="vermilion", stroke_width=lw * 1.8,
                                 stroke_linecap="round", stroke_dasharray=f"0.01 {fmt(er * 0.42)}")
                    pp = add(pe, mul(tan(ue), er * 0.25))
                    d.circle(pp[0], pp[1], er * 0.52, fill="ink")
                    d.circle(pp[0] + er * 0.18, pp[1] - er * 0.18, er * 0.14, fill="cream")
                m0, m1 = add(pos(0.995), mul(nrm(1), -W(0.95) * 0.1)), add(pos(0.93), mul(nrm(0.93), -W(0.93) * 0.55))
                ink_line(d, smooth_d([m0, lerp(m0, m1, 0.5), m1]), lw * 1.3)
    return allpts


def fish_pair(d: Doc, cx, cy, r, colors2: Optional[Dict[str, str]] = None, name="fish-pair",
              colors1: Optional[Dict[str, str]] = None, width=0.62, gap_deg=2.0, tail_deg=24, tail_len=0.27, fin=1.35):
    """Two fish locked into ONE circle (Kohbar / wedding medallion): they swim up either
    side of the ring so their mouths meet at the top and their tails cross at the bottom.
    Fins sit on the outside of the ring. r = spine radius; the medallion reaches about
    1.45 r. Fish 2 is an exact mirror of fish 1 in other colours."""
    a0, a1 = 90 + tail_deg, 270 - gap_deg
    c2 = colors2 or dict(head="rose", a="leaf", b="vermilion", c="turmeric", tail="indigo", fin="saffron")
    with d.group(name):
        # fish 2 is the mirror image: angle t -> 180 - t, and flip keeps its fins outside.
        # Layering interlocks them: both tails first (crossing in an X), then both bodies.
        kw1 = dict(spine=arc_spine(cx, cy, r, a0, a1), width=width, colors=colors1, tail_len=tail_len, fin=fin, tail_spread=0.15)
        kw2 = dict(spine=arc_spine(cx, cy, r, 180 - a0, 180 - a1), width=width, colors=c2, flip=True,
                   tail_len=tail_len, fin=fin, tail_spread=0.15)
        fish(d, name="fish-1-tail", layers=("tail",), **kw1)
        fish(d, name="fish-2-tail", layers=("tail",), **kw2)
        fish(d, name="fish-2", layers=("fins", "body", "face"), **kw2)
        fish(d, name="fish-1", layers=("fins", "body", "face"), **kw1)


def fish_ring(d: Doc, cx, cy, r_in, r_out, n=8, palettes: Optional[Sequence[Dict[str, str]]] = None,
              florals=True, name="fish-ring", centre=True):
    """Radial plate ring: n fish point their mouths at the centre and touch a rosette of
    radius ~r_in; tails fan out to r_out; a flower on a leafy stem fills each wedge
    between neighbours. Draw a net/water field underneath first."""
    s = r_out - r_in
    pals = palettes or [dict(head="rose", a="vermilion", b="indigo", c="saffron", tail="leaf", fin="rose"),
                        dict(head="saffron", a="leaf", b="vermilion", c="cream", tail="indigo", fin="cream")]
    rmid = r_in + s / 2
    wfit = 9.0
    for u in [i / 20 for i in range(21)]:
        rho = rmid - (-0.3 * s + 0.8 * s * u)
        w = _interp(FISH_W, u) * s
        if w > 0:
            wfit = min(wfit, rho * math.sin(math.pi / n) * 0.82 / w)
    wfit = min(1.0, wfit)
    lw = lw_for(s)
    with d.group(name):
        if florals:
            with d.group("florals"):
                for i in range(n):
                    th = 360 * (i + 0.5) / n
                    stem0, stem1 = polar((cx, cy), r_in + s * 0.25, th), polar((cx, cy), r_in + s * 0.95, th)
                    tube(d, poly_d([stem0, stem1], False), s * 0.012, "leaf", lw=lw * 0.8)
                    for rr, dl in ((0.42, 26), (0.82, 22)):
                        q = polar((cx, cy), r_in + s * rr, th)
                        for sg in (-1, 1):
                            leaf(d, q, polar(q, s * 0.15, th + sg * (90 - dl)), s * 0.03, fill="leaf", veins="mid", lw=lw * 0.8)
                    fc = polar((cx, cy), r_in + s * 0.64, th)
                    rosette(d, fc[0], fc[1], s * 0.1, petals=7, fill=["vermilion", "saffron"][i % 2], center="turmeric", lw=lw * 0.8)
                    b = polar((cx, cy), r_in + s * 0.97, th)
                    d.circle(b[0], b[1], s * 0.028, fill="rose", stroke="ink", stroke_width=lw * 0.8)
        with d.group("fish"):
            for i in range(n):
                th = 360 * i / n
                c = polar((cx, cy), rmid, th)
                fish(d, c[0], c[1], s, angle=th + 180, colors=pals[i % len(pals)], width=wfit,
                     name=f"fish-{i + 1}", flip=bool(i % 2))
        if centre:
            with d.group("centre"):
                double_outline(d, circle_d((cx, cy), r_in * 1.02), "turmeric", band="vermilion", gap=r_in * 0.08, lw=lw)
                rosette(d, cx, cy, r_in * 0.82, petals=8, fill="vermilion", center="indigo", lw=lw)


def mini_fish_def(d: Doc, L: float, body="vermilion", tail="indigo", lw=1.0) -> str:
    """A tiny fish (living filler), drawn once; place it with d.use()."""
    def build():
        b = smooth_d([(L * 0.5, 0), (L * 0.12, -L * 0.2), (-L * 0.25, -L * 0.1), (-L * 0.3, 0), (-L * 0.25, L * 0.1), (L * 0.12, L * 0.2)], True)
        d.path(poly_d([(-L * 0.27, 0), (-L * 0.5, -L * 0.17), (-L * 0.44, 0), (-L * 0.5, L * 0.17)]), fill=tail, stroke="ink", stroke_width=lw)
        d.path(b, fill=body, stroke="ink", stroke_width=lw)
        d.path(f"M{n1(-L * 0.05)} {n1(-L * 0.15)}v{n1(L * 0.3)}M{n1(-L * 0.14)} {n1(-L * 0.12)}v{n1(L * 0.24)}", fill="none", stroke="ink", stroke_width=lw * 0.8)
        d.circle(L * 0.3, -L * 0.03, L * 0.065, fill="cream", stroke="ink", stroke_width=lw * 0.8)
        d.circle(L * 0.31, -L * 0.03, L * 0.03, fill="ink")
    return d.define(f"mini-fish-{n1(L)}-{body}-{tail}", build, name="mini-fish")


# ------------------------------------------------------------------- flowers and leaves
def _leaf_shape(L, w):
    return cubics_d([((0, 0), (L * 0.3, -w * 1.3), (L * 0.75, -w * 1.1), (L, 0)),
                     (None, (L * 0.75, w * 1.1), (L * 0.3, w * 1.3), (0, 0))])


def leaf_def(d: Doc, L: float, w: float, fill="leaf", veins: Union[bool, str] = True, lw=1.4, band="cream") -> str:
    """Almond leaf from (0,0) to (L,0) drawn once: double outline + vein(s).
    veins: True = mid-rib + side veins, "mid" = single central vein, False = none."""
    key = f"leaf-{n1(L)}-{n1(w)}-{fill}-{veins}-{n1(lw)}-{band}"
    def build():
        double_outline(d, _leaf_shape(L, w), fill, band=band, gap=max(1.2, w * 0.16), lw=lw)
        if veins:
            v = f"M{n1(L * 0.06)} 0L{n1(L * 0.88)} 0"
            if veins is True:
                for k in range(1, 5):
                    t = k / 6
                    sv = w * (0.6 if k < 4 else 0.4)
                    v += f"M{n1(L * t)} 0l{n1(sv * 0.7)} {n1(-sv)}M{n1(L * t)} 0l{n1(sv * 0.7)} {n1(sv)}"
            d.path(v, fill="none", stroke="ink", stroke_width=lw * 0.85)
    return d.define(key, build, name="leaf")


def leaf(d: Doc, p0: Point, p1: Point, w: float, fill="leaf", veins: Union[bool, str] = True, name=None, lw=1.4,
         band="cream"):
    """Almond leaf from p0 (stem) to p1 (tip), max half-width w. Identical leaves are
    defined once and reused with <use> (big saving in dense trees and borders)."""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    a = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    lid = leaf_def(d, round(L), round(w, 1), fill, veins, round(lw, 1), band)
    if d.taps:
        T = aff(p0[0], p0[1], a)
        poly = [T(q) for q in ((0, 0), (L * 0.3, -w * 0.95), (L * 0.7, -w * 0.8), (L, 0), (L * 0.7, w * 0.8), (L * 0.3, w * 0.95))]
        d._tap("path", poly_d(poly), dict(fill=fill, stroke="ink", stroke_width=max(1.2, w * 0.16) + 2 * lw))
    d.use(lid, transform=f"translate({round(p0[0])} {round(p0[1])}) rotate({round(a)})", id=d.uid(name) if name else None)


def _leaf_pair_def(d: Doc, L, c1, c2, lw):
    """Two single-vein leaves in a V (+-26 deg) from a common base, pointing +x."""
    def build():
        for a, c in ((-26, c1), (26, c2)):
            lid = leaf_def(d, L, round(L * 0.19, 1), c, "mid", round(lw, 1))
            d.use(lid, transform=f"rotate({a})")
    return d.define(f"leafpair-{L}-{c1}-{c2}-{n1(lw)}", build, name="leaf-pair")


def _spray_body(d: Doc, p0, p1, bend, pairs, leaf_len, fills, lw, stem, veins, spread):
    ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    nx, ny = -(p1[1] - p0[1]) / ln, (p1[0] - p0[0]) / ln
    c1 = add(lerp(p0, p1, 0.33), (nx * ln * bend, ny * ln * bend))
    c2 = add(lerp(p0, p1, 0.66), (nx * ln * bend * 0.8, ny * ln * bend * 0.8))
    sg_ = (p0, c1, c2, p1)
    sd = cubics_d([sg_], closed=False)
    d.path(sd, fill="none", stroke="ink", stroke_width=lw * 2.6)
    d.path(sd, fill="none", stroke=stem, stroke_width=lw * 0.9)
    for k in range(pairs):
        t = 0.12 + 0.84 * k / max(1, pairs - 1)
        q = cubic_at(*sg_, t)
        tg = cubic_tan(*sg_, t)
        a = math.degrees(math.atan2(tg[1], tg[0]))
        Lk = leaf_len * (1 - 0.3 * t)
        for j, sg in enumerate((-1, 1)):
            la = math.radians(a + sg * spread)
            leaf(d, q, (q[0] + math.cos(la) * Lk, q[1] + math.sin(la) * Lk), Lk * 0.17,
                 fill=fills[(k + j) % len(fills)], veins=veins, lw=lw)
    tg = cubic_tan(*sg_, 1)
    a = math.atan2(tg[1], tg[0])
    Lt = leaf_len * 0.65
    leaf(d, p1, (p1[0] + math.cos(a) * Lt, p1[1] + math.sin(a) * Lt), Lt * 0.17, fill=fills[0], veins=veins, lw=lw)


def leaf_spray(d: Doc, p0: Point, p1: Point, bend=0.25, pairs=6, leaf_len=40.0, fills=("leaf",), lw=1.3,
               stem="leaf", veins="mid", name="spray", spread=38, reuse=True):
    """A curved stem from p0 to p1 with `pairs` of narrow single-vein leaves angled
    forward along it - the dense grove texture of Madhubani trees. reuse=True draws
    each distinct spray shape once (length rounded to 12 px) and places it with <use>."""
    ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    if d.taps:  # footprint: a thick band along the stem
        d._tap("path", poly_d([p0, lerp(p0, p1, 0.5), p1], False), dict(stroke="ink", stroke_width=leaf_len * 1.2))
    if not reuse:
        with d.group(name):
            _spray_body(d, p0, p1, bend, pairs, leaf_len, fills, lw, stem, veins, spread)
        return
    q = 12 if ln < 120 else 24
    Lq = max(24, round(ln / q) * q)
    bq = round(bend * 20) / 20
    key = f"spray-{Lq}-{n1(bq)}-{pairs}-{n1(leaf_len)}-{'.'.join(fills)}-{n1(lw)}-{stem}-{veins}-{spread}"
    sid = d.define(key, lambda: _spray_body(d, (0, 0), (Lq, 0), bq, pairs, leaf_len, fills, lw, stem, veins, spread), name="spray")
    d.use(sid, transform=f"translate({round(p0[0])} {round(p0[1])}) rotate({round(ang)})")


def rosette(d: Doc, x, y, r, petals=8, fill="rose", center="turmeric", lw=1.4, name="rosette"):
    """Top-view flower: double-outlined petals around a dotted centre. Identical
    rosettes are defined once and placed with <use>."""
    if d.taps:
        d._tap("circle", (x, y, r * 1.02), dict(fill=fill))
    rid = d.define(f"rosette-{n1(r)}-{petals}-{fill}-{center}-{n1(lw)}", lambda: _rosette_body(d, 0, 0, r, petals, fill, center, lw),
                   name=name)
    d.use(rid, transform=f"translate({n1(x)} {n1(y)})")


def _rosette_body(d: Doc, x, y, r, petals, fill, center, lw):
    order = list(range(1, petals, 2)) + list(range(0, petals, 2)) if petals % 2 == 0 else list(range(petals))
    for i in order:
        tip = rot((r, 0), 360 * i / petals - 90)
        leaf(d, (x, y), (x + tip[0], y + tip[1]), r * 0.3, fill=fill, veins=False, lw=lw)
    d.circle(x, y, r * 0.3, fill=center, stroke="ink", stroke_width=lw * 1.5)
    d.circle(x, y, r * 0.1, fill="ink")


def lotus(d: Doc, x, y, s, fill="rose", name="lotus"):
    """Side-view lotus, (x, y) = base of the flower. Five petals, each double-outlined
    and hatched from the base, sitting on a ticked cup."""
    lw = lw_for(s)
    with d.group(name):
        for ang, ln, fc in [(-58, 0.62, "saffron"), (58, 0.62, "saffron"), (-30, 0.85, fill), (30, 0.85, fill), (0, 1.0, fill)]:
            L = s * ln
            T = aff(x, y, ang)
            pd = cubics_d([((0, 0), (-L * 0.42, -L * 0.3), (-L * 0.18, -L * 0.85), (0, -L)),
                           ((0, -L), (L * 0.18, -L * 0.85), (L * 0.42, -L * 0.3), (0, 0))], T)
            double_outline(d, pd, fc, gap=s * 0.03, lw=lw)
            h = "".join("M" + pt(T((0, -L * 0.05))) + "L" + pt(T((-L * 0.25 * (k / 5) + L * 0.12, -L * (0.3 + 0.5 * k / 5)))) for k in range(1, 5))
            d.path(h, fill="none", stroke="ink", stroke_width=lw * 0.8)
        cup = cubics_d([((x - s * 0.4, y), (x - s * 0.3, y + s * 0.25), (x + s * 0.3, y + s * 0.25), (x + s * 0.4, y))])
        double_outline(d, cup, "leaf", gap=s * 0.03, lw=lw, ticks=True)


def lotus_bud_def(d: Doc, L: float, fill="rose", lw=1.0) -> str:
    """Tiny lotus bud with a pad - pond filler, pointing up (-y)."""
    def build():
        d.path(f"M0 0v{n1(L * 0.5)}", fill="none", stroke="ink", stroke_width=lw * 2)
        pad = smooth_d([(0, L * 0.5), (-L * 0.32, L * 0.42), (-L * 0.4, L * 0.56), (0, L * 0.62), (L * 0.4, L * 0.56), (L * 0.32, L * 0.42)], True)
        d.path(pad, fill="leaf", stroke="ink", stroke_width=lw)
        bud = runs_d([[(0, L * 0.02), (-L * 0.2, -L * 0.15), (0, -L * 0.5)], [(0, -L * 0.5), (L * 0.2, -L * 0.15), (0, L * 0.02)]])
        d.path(bud, fill=fill, stroke="ink", stroke_width=lw)
        d.path(f"M0 0L0 {n1(-L * 0.42)}", fill="none", stroke="ink", stroke_width=lw * 0.8)
    return d.define(f"lotus-bud-{n1(L)}-{fill}", build, name="lotus-bud")


def lotus_wheel(d: Doc, x, y, r, fill="rose", ring="turmeric", center="vermilion", name="lotus-wheel", lw=None, tiers=2):
    """Top-view lotus as a wheel (the Kohbar circle): a scalloped petal ring, a ticked
    band, a net-filled disc and a rosette centre. tiers=2 adds an inner petal ring."""
    lw = lw or max(1.1, r * 0.022)
    with d.group(name):
        rosette(d, x, y, r, petals=14, fill=fill, center=ring, lw=lw, name="petals")
        double_outline(d, circle_d((x, y), r * 0.62), "cream", band=ring, gap=r * 0.07, lw=lw, ticks=True)
        pattern_fill(d, circle_d((x, y), r * 0.56), (x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6), "net", r * 0.1, "ink", lw * 0.6,
                     name="wheel-net")
        if tiers > 1:
            rosette(d, x, y, r * 0.4, petals=8, fill=center, center="turmeric", lw=lw, name="centre")


# -------------------------------------------------------------------------------- trees
def tree_of_life(d: Doc, x, y, h, name="tree-of-life", birds=True, bark_fill="saffron"):
    """(x, y) = foot of trunk. A trunk that FLARES at the root and tapers to the crown,
    with banded bark (pale ring-bands dividing grain / zigzag / dot sections, see bark()),
    curling branches that are near-symmetric but hand-varied in length and lift,
    alternating-colour leaves, rosettes at the tips, parrots."""
    lw = max(1.2, h * 0.0024)
    leafc = ["leaf", "vermilion", "turmeric", "leaf", "rose", "saffron"]
    rng = d.rng
    with d.group(name):
        tw = h * 0.055
        top = (x + rng.uniform(-1, 1) * h * 0.01, y - h * 0.82)
        spine = [((x, y), (x + h * 0.02, y - h * 0.3), (x - h * 0.025, y - h * 0.55), top)]
        smp = sample_cubics(spine, 20)
        L, R = ribbon(smp, lambda u: tw * (0.42 + 0.58 * (1 - u) ** 1.3 + 0.9 * max(0.0, 0.1 - u) * 10 * 0.12))
        # root flare: widen the first samples
        for i in range(3):
            k = (3 - i) / 3 * tw * 0.7
            L[i] = (L[i][0] + k * (1 if L[i][0] > x else -1), L[i][1])
            R[i] = (R[i][0] + k * (1 if R[i][0] > x else -1), R[i][1])
        tips = []
        with d.group("branches"):
            for side in (-1, 1):
                for (t, Ln, lift) in [(0.30, 0.42, 0.10), (0.48, 0.36, -0.02), (0.64, 0.28, -0.12), (0.78, 0.18, -0.2)]:
                    Ln *= rng.uniform(0.9, 1.08)
                    lift += rng.uniform(-0.03, 0.03)
                    p0 = (x + side * tw * 0.3, y - h * t)
                    p3 = (x + side * h * Ln, y - h * (t + 0.12 + lift))
                    sg = (p0, (x + side * h * Ln * 0.4, y - h * (t - 0.02)), (x + side * h * Ln * 0.7, y - h * (t + 0.2 + lift)), p3)
                    bl, br = ribbon(sample_cubics([sg], 5), lambda u: h * (0.013 * (1 - u) + 0.004))
                    tip = lerp(bl[-1], br[-1], .5)
                    bdp = runs_d([bl + [tip], [tip] + list(reversed(br)), [br[0], bl[0]]])
                    d.path(bdp, fill=bark_fill)
                    outline_only(d, bdp, gap=max(1.5, h * 0.004), lw=lw * 0.9)
                    tips.append(p3)
                    for k, u in enumerate((0.22, 0.38, 0.54, 0.7, 0.86)):
                        q = cubic_at(*sg, u)
                        tg = cubic_tan(*sg, u)
                        ang = math.atan2(tg[1], tg[0])
                        for s2 in (-1, 1):
                            la = ang + s2 * (0.9 + rng.uniform(-0.12, 0.12))
                            Lf = h * (0.08 if rng.random() < 0.5 else 0.09)
                            leaf(d, q, (q[0] + math.cos(la) * Lf, q[1] + math.sin(la) * Lf), h * 0.022,
                                 fill=leafc[(k + (s2 > 0) + int(t * 10)) % len(leafc)], lw=lw)
            tops = top
            for k in range(7):
                a = math.radians(-90 + (k - 3) * 26 + rng.uniform(-5, 5))
                leaf(d, tops, (tops[0] + math.cos(a) * h * 0.15, tops[1] + math.sin(a) * h * 0.15), h * 0.03, fill=leafc[k % len(leafc)], lw=lw)
        bark(d, L, R, fill=bark_fill, rings=7, lw=lw, pats=("grain", "zigzag", "dots", "grain", "hatch", "zigzag", "grain"), name="trunk")
        with d.group("blossoms"):
            for i, p in enumerate(tips):
                rosette(d, p[0], p[1], h * 0.045, fill=["rose", "vermilion", "indigo", "saffron"][i % 4], lw=lw)
            rosette(d, tops[0], tops[1] - h * 0.02, h * 0.05, fill="vermilion", lw=lw)
        if birds:
            with d.group("birds"):
                parrot(d, x - h * 0.2, y - h * 0.52, h * 0.09, facing=-1)
                parrot(d, x + h * 0.21, y - h * 0.52, h * 0.09, facing=1, fill="rose")
    return dict(tips=tips, top=tops)


def bower_tree(d: Doc, x, y, h, reach=0.75, side=-1, name="bower-tree", leaf_len=None, lw=None,
               bark_fill="saffron", fills=("leaf",), sprays=10, bark_pats=("grain", "dots", "grain", "zigzag")):
    """A tree whose trunk rises from (x, y), leans and arches over towards `side`
    (-1 = left) to shelter a figure. ONE continuous trunk that flares at the root and
    tapers to a point, with banded bark (ring-bands + textured sections, bark()), one
    tapering side branch, and drooping sprays of single-vein leaves along the crown.
    Returns perch points on the bough. Clip to the panel if sprays could cross the border."""
    lw = lw or max(1.2, h * 0.0022)
    Lf = leaf_len or h * 0.05
    tw = h * 0.038
    sx = side
    sp = ((x, y), (x + sx * h * 0.07, y - h * 0.38), (x - sx * h * 0.05, y - h * 0.78), (x + sx * h * reach * 0.42, y - h * 0.97))
    sp2 = (sp[3], (x + sx * h * reach * 0.75, y - h * 1.05), (x + sx * h * reach * 0.98, y - h * 0.9), (x + sx * h * reach * 1.04, y - h * 0.66))
    q0 = cubic_at(*sp, 0.62)
    br = (q0, (q0[0] - sx * h * 0.08, q0[1] - h * 0.08), (q0[0] - sx * h * 0.12, q0[1] - h * 0.2), (q0[0] - sx * h * 0.2, q0[1] - h * 0.26))
    with d.group(name):
        with d.group("sprays"):
            anchors = [cubic_at(*sp2, 0.05 + 0.92 * k / (sprays - 1)) for k in range(sprays)]
            anchors += [cubic_at(*sp, 0.5 + 0.48 * k / 4) for k in range(5)] + [cubic_at(*br, 0.3 + 0.7 * k / 3) for k in range(4)]
            for i, q in enumerate(anchors):
                for sg in (-1, 1):
                    end = (q[0] + sg * h * (0.09 + 0.05 * (i % 2)) + d.rng.uniform(-h * 0.02, h * 0.02),
                           q[1] + h * (0.15 + 0.06 * (i % 3)))
                    leaf_spray(d, q, end, bend=0.15 * sg, pairs=5, leaf_len=Lf, fills=fills, lw=lw, name="spray")
                for a in (-140, -40):
                    if i % 2 == 0:
                        leaf_spray(d, q, polar(q, h * 0.13, a + d.rng.uniform(-15, 15)), bend=0.1, pairs=4, leaf_len=Lf * 0.9,
                                   fills=fills, lw=lw, name="spray")
        smp = sample_cubics([sp, sp2], 12)
        L, R = ribbon(smp, lambda u: tw * ((1 - u) ** 0.9 * 0.92 + 0.08 + 0.7 * max(0.0, 0.08 - u) / 0.08))
        bl, brr = ribbon(sample_cubics([br], 8), lambda u: tw * 0.42 * (1 - u) + tw * 0.04)
        bark(d, bl, brr, fill=bark_fill, rings=3, lw=lw, pats=bark_pats, name="branch")
        bark(d, L, R, fill=bark_fill, rings=9, lw=lw, pats=bark_pats, name="trunk")
    return [cubic_at(*sp2, 0.2), cubic_at(*sp2, 0.42), cubic_at(*sp, 0.85)]


def bamboo(d: Doc, x, y, h, lean=0.06, nodes=7, fill="leaf", leaf_fill=("leaf", "turmeric"), name="bamboo", lw=None):
    """One bamboo stalk rising from (x, y), height h, leaning `lean`*h sideways. Kohbar
    meaning: lineage and the masculine principle (paired with the lotus pond). Drawn as
    a slightly tapering segmented culm: pale double node-rings, fine grain in each
    segment, and a fan of 2-3 narrow pointed leaves at alternate nodes. Returns node points."""
    lw = lw or max(1.1, h * 0.0028)
    w0 = h * 0.024
    tip = (x + lean * h, y - h)
    sp = [((x, y), (x, y - h * 0.4), (x + lean * h * 0.4, y - h * 0.75), tip)]
    smp = sample_cubics(sp, nodes * 2)
    with d.group(name):
        L, R = ribbon(smp, lambda u: w0 * (1 - 0.45 * u))
        nds = [smp[i * 2][0] for i in range(1, nodes)]
        with d.group("leaves"):
            for i, q in enumerate(nds):
                if i == 0:
                    continue
                sg = 1 if i % 2 else -1
                base = math.degrees(math.atan2(smp[i * 2][1][1], smp[i * 2][1][0]))
                for k, da in enumerate((-24, 22) if i % 3 else (-30, 0, 28)):
                    a = base + sg * (70 + da) + d.rng.uniform(-6, 6)
                    Lf = round(h * (0.16 - 0.006 * i) / 6) * 6
                    leaf(d, q, polar(q, Lf, a), Lf * 0.11, fill=leaf_fill[(i + k) % len(leaf_fill)], veins="mid", lw=lw * 0.9)
        bark(d, L, R, fill=fill, rings=nodes, lw=lw, pats=(), ring_band="turmeric", name="culm", taper_tip=True)
        d.path("".join(smooth_d([lerp(L[i], R[i], f) for i in range(0, len(L), 2)]) for f in (0.3, 0.68)), fill="none", stroke="ink",
               stroke_width=lw * 0.6)
        tg = smp[-1][1]
        base = math.degrees(math.atan2(tg[1], tg[0]))
        for k, da in enumerate((-38, -14, 12, 36)):
            leaf(d, smp[-2][0], polar(smp[-2][0], h * 0.12, base + da), h * 0.012, fill=leaf_fill[k % len(leaf_fill)], veins="mid", lw=lw * 0.9)
    return nds


def bamboo_grove(d: Doc, x, y, h, n=3, spread=0.12, name="bamboo-grove", **kw):
    """n stalks fanning from one clump at (x, y): the Kohbar bamboo grove."""
    with d.group(name):
        for i in range(n):
            t = (i - (n - 1) / 2)
            bamboo(d, x + t * h * 0.05, y, h * (1 - 0.08 * abs(t)), lean=t * spread + d.rng.uniform(-0.02, 0.02),
                   nodes=6 - int(abs(t)), name="stalk", **kw)


# -------------------------------------------------------------------------------- birds
def parrot(d: Doc, x, y, s, facing=1, fill="leaf", name="parrot"):
    """Small perched parrot (Kohbar & tree-of-life filler). (x, y) = feet."""
    lw = lw_for(s) * 1.2
    T = aff(x, y, 0, facing, 1)
    P = lambda a, b: (s * a, s * b)
    with d.group(name):
        bd = cubics_d([(P(.3, -.75), P(.45, -.4), P(.15, -.05), P(-.05, -.1)),
                       (None, P(-.35, 0), P(-.6, .12), P(-.75, .15)),
                       (None, P(-.5, -.15), P(-.2, -.4), P(-.05, -.6)),
                       (None, P(.05, -.8), P(.2, -.85), P(.3, -.75))], T)
        double_outline(d, bd, fill, gap=s * 0.05, lw=lw)
        wd = cubics_d([(P(-.02, -.5), P(.15, -.45), P(.15, -.2), P(-.05, -.15)),
                       (None, P(-.3, -.15), P(-.3, -.3), P(-.02, -.5))], T)
        double_outline(d, wd, "turmeric", gap=s * 0.04, lw=lw, ticks=True)
        bk = cubics_d([(P(.33, -.72), P(.45, -.72), P(.49, -.6), P(.41, -.54)),
                       (None, P(.38, -.6), P(.35, -.62), P(.33, -.72))], T)
        d.path(bk, fill="vermilion", stroke="ink", stroke_width=lw)
        c = T(P(.2, -.66))
        d.circle(c[0], c[1], s * 0.07, fill="cream", stroke="ink", stroke_width=lw)
        c = T(P(.21, -.66))
        d.circle(c[0], c[1], s * 0.035, fill="ink")
        d.path("".join("M" + pt(T(P(lx, -.12))) + "L" + pt(T(P(lx, 0))) for lx in (0.0, 0.08)), fill="none", stroke="ink", stroke_width=lw * 1.4)


PEACOCK_COLORS = dict(body="indigo", neck_pat="cream", wing=("turmeric", "vermilion", "leaf"), crest="turmeric",
                      plume=("leaf", "indigo"), fan="saffron", fan_base="vermilion", tail=("indigo", "turmeric", "vermilion"),
                      eye_ring="vermilion")


def _peacock_body(d: Doc, x, y, s, facing, colors, lw, name="body"):
    """Graceful bird in profile, (x, y) = feet. Unit coords: facing +x, up = -y, height
    ~1.15 s. ONE smooth outline from breast up an S-shaped neck (concave throat, swelling
    nape) to a small head; nested chevron feather-bands on the wing; collar of dots; big
    eye ringed with red dots; three dotted crest stalks. Returns unit->page map + anchors."""
    T = aff(x, y, 0, s * facing, s)
    j = 0.006
    P = lambda pts: [T(p) for p in hand(d, pts, j)]
    body_u = [(-0.24, -0.31), (-0.08, -0.2), (0.1, -0.22), (0.21, -0.36), (0.2, -0.52), (0.13, -0.63), (0.095, -0.75),
              (0.12, -0.88), (0.2, -0.96), (0.245, -1.03), (0.22, -1.1), (0.14, -1.135), (0.06, -1.1), (0.03, -1.0),
              (0.0, -0.87), (-0.02, -0.72), (-0.08, -0.6), (-0.18, -0.5)]
    bd = smooth_d(P(body_u), closed=True)
    with d.group(name):
        with d.group("legs"):
            lg = ""
            for lx, k in ((-0.01, -0.035), (0.08, 0.02)):
                lg += "M" + pt(T((lx, -0.22))) + "L" + pt(T((lx + k, -0.1))) + "L" + pt(T((lx, -0.01)))
                lg += "M" + pt(T((lx - 0.05, 0.0))) + "L" + pt(T((lx, -0.01))) + "L" + pt(T((lx + 0.07, 0.005)))
                lg += "M" + pt(T((lx, -0.01))) + "L" + pt(T((lx + 0.04, 0.02)))
            d.path(lg, fill="none", stroke="ink", stroke_width=lw * 2.4, stroke_linecap="round", stroke_linejoin="round")
        d.path(bd, fill=colors["body"])
        cb = clip(d, bd, "peacock-body")
        with d.group("plumage", clip_path=cb):
            yc = -0.6
            neck = poly_d([T((-0.4, -1.3)), T((0.4, -1.3)), T((0.4, yc)), T((-0.4, yc))])
            pattern_fill(d, neck, bbox([T((-0.1, -1.15)), T((0.3, yc))]), "scales", _sp(s * 0.044), colors["neck_pat"], lw * 0.8,
                         name="neck-scales")
            breast = poly_d([T((-0.4, yc)), T((0.4, yc)), T((0.4, 0)), T((-0.4, 0))])
            pattern_fill(d, breast, bbox([T((-0.3, yc)), T((0.3, -0.18))]), "scales", _sp(s * 0.062), colors["neck_pat"], lw * 0.9,
                         name="breast-scales")
            col = smooth_d([T((-0.3, yc + 0.06)), T((0.0, yc - 0.02)), T((0.3, yc - 0.06))])
            d.path(col, fill="none", stroke="ink", stroke_width=s * 0.05)
            d.path(col, fill="none", stroke="turmeric", stroke_width=s * 0.05 - 2 * lw)
            d.path(col, fill="none", stroke="vermilion", stroke_width=s * 0.024, stroke_linecap="round",
                   stroke_dasharray=f"0.01 {fmt(s * 0.04)}")
        outline_only(d, bd, gap=max(1.5, s * 0.014), lw=lw)
        with d.group("wing"):
            tip = (-0.44, -0.25)
            wing_u = [(0.15, -0.5), (0.02, -0.56), (-0.2, -0.47), tip, (-0.2, -0.27), (0.03, -0.29), (0.15, -0.38)]
            wing_u = hand(d, wing_u, j)
            for k, (fc, pat, pc) in enumerate(((colors["wing"][0], "scales", "vermilion"), (colors["wing"][1], "dots", "turmeric"),
                                               (colors["wing"][2], "hatch", "cream"))):
                f = (1.0, 0.7, 0.42)[k]
                wd = smooth_d([T(lerp(tip, p, f)) for p in wing_u], closed=True)
                d.path(wd, fill=fc)
                sp = _sp(s * (0.044, 0.034, 0.024)[k], (7, 6, 4)[k])
                pattern_fill(d, wd, bbox([T(lerp(tip, p, f)) for p in wing_u]), pat, sp, pc, lw * (0.9, 1.8, 0.7)[k],
                             angle=-30 * facing, name=f"wing-{pat}")
                outline_only(d, wd, gap=max(1.2, s * 0.01), lw=lw * 0.9)
        with d.group("head"):
            cr = T((0.12, -1.125))
            st = ""
            tops = []
            for a in (-122, -101, -80):
                tp = add((0.12, -1.125), (math.cos(math.radians(a)) * 0.2, math.sin(math.radians(a)) * 0.2))
                st += "M" + pt(cr) + "Q" + pt(T(lerp((0.12, -1.125), tp, .5))) + " " + pt(T(tp))
                tops.append(T(tp))
            d.path(st, fill="none", stroke="ink", stroke_width=lw * 1.2)
            for tp in tops:
                d.path(circle_d(tp, s * 0.026), fill=colors["crest"], stroke="ink", stroke_width=lw)
                d.circle(tp[0], tp[1], s * 0.009, fill="ink")
            bk = runs_d([[T((0.235, -1.075)), T((0.3, -1.06)), T((0.355, -1.035))], [T((0.355, -1.035)), T((0.295, -1.015)), T((0.24, -1.02))]])
            d.path(bk, fill="saffron", stroke="ink", stroke_width=lw)
            e = T((0.165, -1.05))
            d.circle(e[0], e[1], s * 0.072, fill="none", stroke=colors["eye_ring"], stroke_width=s * 0.018,
                     stroke_linecap="round", stroke_dasharray=f"0.01 {fmt(s * 0.03)}")
            d.circle(e[0], e[1], s * 0.045, fill="cream", stroke="ink", stroke_width=lw * 1.3)
            d.circle(e[0] + s * 0.008 * facing, e[1], s * 0.024, fill="ink")
            d.circle(e[0] + s * 0.014 * facing, e[1] - s * 0.008, s * 0.007, fill="cream")
    return T, dict(tail_root=T((-0.22, -0.33)), chest=T((0.2, -0.45)), head=T((0.17, -1.05)))


def _plume_def(d: Doc, L, w, fill, spot, lw):
    """One eye-spot plume pointing +x from 0,0, length L, half-width w (a reusable def)."""
    key = f"plume-{n1(L)}-{n1(w)}-{fill}-{'-'.join(spot)}-{n1(lw)}"
    def build():
        pd = cubics_d([((0, 0), (L * 0.35, -w * 0.35), (L * 0.62, -w * 1.05), (L * 0.86, -w * 0.9)),
                       (None, (L * 1.02, -w * 0.75), (L * 1.04, w * 0.75), (L * 0.86, w * 0.9)),
                       (None, (L * 0.62, w * 1.05), (L * 0.35, w * 0.35), (0, 0))])
        double_outline(d, pd, fill, gap=max(1.2, w * 0.14), lw=lw)
        barbs = f"M{n1(L * 0.04)} 0H{n1(L * 0.62)}"
        for k in range(1, 8):
            u = L * (0.1 + 0.068 * k)
            hw = w * min(0.85, 0.25 + 0.11 * k)
            barbs += f"M{n1(u - L * 0.05)} 0l{n1(L * 0.05)} {n1(-hw)}M{n1(u - L * 0.05)} 0l{n1(L * 0.05)} {n1(hw)}"
        d.path(barbs, fill="none", stroke="ink", stroke_width=lw * 0.8)
        cx = L * 0.8
        for (rx, ry, c) in ((0.17, 0.82, spot[0]), (0.12, 0.58, spot[1]), (0.075, 0.36, spot[2])):
            d.ellipse(cx, 0, L * rx, w * ry, fill=c, stroke="ink", stroke_width=lw)
        d.ellipse(cx + L * 0.01, 0, L * 0.035, w * 0.17, fill="ink")
    return d.define(key, build, name="plume")


def peacock_dancing(d: Doc, x, y, s, facing=1, name="peacock-dancing", colors: Optional[Dict] = None, plumes=15, spread=224):
    """Displayed / dancing peacock, the hero bird.
    (x, y) = feet; s = body height (the fan reaches ~1.5 s above the feet and ~1.1 s to
    each side). A huge fan of double-outlined eye-spot plumes in two tiers radiates from a
    scaled fan base behind a small graceful body; the rim between plume tips is
    scalloped and fine-ribbed. Plumes are ONE reusable def per colourway (<use>)."""
    c = dict(PEACOCK_COLORS, **(colors or {}))
    lw = max(1.0, s * 0.0075)
    C = (x - s * 0.06 * facing, y - s * 0.46)
    Rf = s * 1.08
    a0 = -90 - spread / 2
    with d.group(name):
        with d.group("fan"):
            angs = [a0 + spread * (i + 0.5) / plumes for i in range(plumes)]
            rim = "M" + pt(C) + "L" + pt(polar(C, Rf * 0.86, a0))
            edges = [a0] + [(angs[i] + angs[i + 1]) / 2 for i in range(plumes - 1)] + [a0 + spread]
            for i in range(plumes):
                rim += "Q" + pt(polar(C, Rf * 1.04, angs[i])) + " " + pt(polar(C, Rf * 0.86, edges[i + 1]))
            rim += "Z"
            d.path(rim, fill=c["fan"])
            rays = "".join("M" + pt(polar(C, Rf * 0.3, a0 + spread * k / (plumes * 6))) + "L" + pt(polar(C, Rf * 0.9, a0 + spread * k / (plumes * 6)))
                           for k in range(plumes * 6 + 1))
            d.path(rays, fill="none", stroke="ink", stroke_width=lw * 0.5)
            outline_only(d, rim, gap=max(1.5, s * 0.014), lw=lw)
            p1 = _plume_def(d, Rf * 0.98, Rf * 0.085, c["plume"][0], ("turmeric", "indigo", "vermilion"), lw)
            p2 = _plume_def(d, Rf * 0.98, Rf * 0.085, c["plume"][1], ("turmeric", "leaf", "vermilion"), lw)
            for i, a in enumerate(angs):
                aa = a if facing > 0 else 180 - a
                d.use(p1 if i % 2 == 0 else p2, transform=f"translate({n1(C[0])} {n1(C[1])}) rotate({n1(aa)})")
            q1 = _plume_def(d, Rf * 0.6, Rf * 0.07, "vermilion", ("turmeric", "leaf", "indigo"), lw)
            for i in range(plumes - 1):
                a = (angs[i] + angs[i + 1]) / 2
                aa = a if facing > 0 else 180 - a
                d.use(q1, transform=f"translate({n1(C[0])} {n1(C[1])}) rotate({n1(aa)})")
            base = "M" + pt(polar(C, Rf * 0.34, a0 - 4)) + f"A{n1(Rf * 0.34)} {n1(Rf * 0.34)} 0 1 1 " + pt(polar(C, Rf * 0.34, a0 + spread + 4)) + "Z"
            d.path(base, fill=c["fan_base"])
            pattern_fill(d, base, bbox([polar(C, Rf * 0.34, a) for a in range(0, 360, 30)]), "scales", s * 0.045, "turmeric", lw,
                         name="fan-base-scales")
            outline_only(d, base, gap=max(1.5, s * 0.014), lw=lw)
        _peacock_body(d, x, y, s, facing, c, lw)


def peacock_hanging(d: Doc, x, y, s, facing=1, name="peacock-hanging", colors: Optional[Dict] = None,
                    tail_len=1.5, sway=0.12, feathers=5):
    """Perched peacock whose long train HANGS straight down in stacked, differently
    patterned bands: scaled root band, chevron band, long ribbed feathers with a
    staggered row of eye-spots, and a scalloped hem where every feather ends in an
    eye-spot. (x, y) = feet on the branch; s = body height; tail_len in units of s
    below the tail root; sway bends the train like real cloth/feathers hanging."""
    c = dict(PEACOCK_COLORS, **(colors or {}))
    lw = max(1.0, s * 0.0075)
    T = aff(x, y, 0, s * facing, s)
    r0 = (-0.17, -0.36)
    spine = [(r0, (r0[0] - 0.12, r0[1] + 0.45), (r0[0] + sway, r0[1] + tail_len * 0.7), (r0[0] - sway * 0.4, r0[1] + tail_len))]
    smp = sample_cubics(spine, 14)
    Lu, Ru = ribbon(smp, lambda u: 0.1 + 0.25 * (u ** 0.8))
    Lp, Rp = [T(p) for p in Lu], [T(p) for p in Ru]
    n = len(Lp) - 1
    with d.group(name):
        with d.group("train"):
            b0, b1 = n * 0.14, n * 0.26
            i0, i1 = int(round(b0)), int(round(b1))
            # hem: one scallop per feather, bulging along the spine direction
            tg = Ru[n][0] - Lu[n][0], Ru[n][1] - Lu[n][1]
            down = smp[n][1]
            hem = ""
            ends = [lerp(Lu[n], Ru[n], k / feathers) for k in range(feathers + 1)]
            wf = math.hypot(*tg) / feathers
            for k in range(feathers):
                m = lerp(ends[k], ends[k + 1], .5)
                cpt = add(m, mul(down, wf * 1.1))
                hem += "Q" + pt(T(cpt)) + " " + pt(T(ends[k + 1]))
            rr = smooth_d(list(reversed(Rp)), False)
            outline = smooth_d(Lp, False) + hem + rr[rr.index("C"):] + "Z"
            d.path(outline, fill=c["tail"][1])
            root = ribbon_d(Lp, Rp, 0, i0)
            d.path(root, fill=c["tail"][0])
            pattern_fill(d, root, bbox(Lp[: i0 + 1] + Rp[: i0 + 1]), "scales", _sp(s * 0.055, 7), "cream", lw * 0.9, name="train-scales")
            chev = ribbon_d(Lp, Rp, i0, i1)
            d.path(chev, fill=c["tail"][2])
            pattern_fill(d, chev, bbox(Lp[i0:i1 + 1] + Rp[i0:i1 + 1]), "zigzag", _sp(s * 0.04), "ink", lw * 0.9, amp=_sp(s * 0.02, 3), name="train-chevrons")
            fcols = (c["tail"][1], "saffron")
            for k in range(feathers):
                la = [T(lerp(Lu[i], Ru[i], k / feathers)) for i in range(i1, n, 2)] + [T(ends[k])]
                lb = [T(lerp(Lu[i], Ru[i], (k + 1) / feathers)) for i in range(i1, n, 2)] + [T(ends[k + 1])]
                m = lerp(ends[k], ends[k + 1], .5)
                sd = smooth_d(la) + "Q" + pt(T(add(m, mul(down, wf * 1.1)))) + " " + pt(lb[-1])
                rb = smooth_d(list(reversed(lb)))
                sd += rb[rb.index("C"):] + "Z"
                d.path(sd, fill=fcols[k % 2], stroke="ink", stroke_width=lw * 0.9)
            mb0, mb1 = int(n * 0.44), int(n * 0.49)
            mid = ribbon_d(Lp, Rp, mb0, mb1)
            d.path(mid, fill="cream")
            d.path(smooth_d([lerp(Lp[i], Rp[i], .5) for i in (mb0, mb1)] and [lerp(Lp[(mb0 + mb1) // 2], Rp[(mb0 + mb1) // 2], f / 10) for f in range(11)]),
                   fill="none", stroke="vermilion", stroke_width=s * 0.022, stroke_linecap="round", stroke_dasharray=f"0.01 {fmt(s * 0.04)}")
            outline_only(d, mid, gap=max(1.2, s * 0.008), lw=lw * 0.9)
            barbs = ""
            for k in range(feathers):
                for i in list(range(i1 + 1, mb0 - 1)) + list(range(mb1 + 1, n - 2)):
                    a = T(lerp(Lu[i], Ru[i], (k + 0.5) / feathers))
                    bl = T(lerp(Lu[i + 1], Ru[i + 1], (k + 0.18) / feathers))
                    br = T(lerp(Lu[i + 1], Ru[i + 1], (k + 0.82) / feathers))
                    barbs += "M" + pt(bl) + "L" + pt(a) + "L" + pt(br)
            d.path(barbs, fill="none", stroke="ink", stroke_width=lw * 0.6)
            im = int(n * 0.68)
            for k in range(feathers):
                for (ii, f, rr) in ((n, 0.5, 0.62), (im, 0.5, 0.42)):
                    if ii == n:
                        m = lerp(ends[k], ends[k + 1], .5)
                        cc = T(add(m, mul(down, wf * 0.05)))
                    else:
                        cc = T(lerp(Lu[ii], Ru[ii], (k + f) / feathers))
                    r = wf * s * rr
                    for kk, col in enumerate(("cream", "vermilion", "turmeric")):
                        d.circle(cc[0], cc[1], r * (1, 0.7, 0.42)[kk], fill=col, stroke="ink", stroke_width=lw)
                    d.circle(cc[0], cc[1], r * 0.18, fill="ink")
            sep = "M" + pt(Lp[i0]) + "L" + pt(Rp[i0]) + "M" + pt(Lp[i1]) + "L" + pt(Rp[i1])
            outline_only(d, sep, gap=max(1.2, s * 0.01), lw=lw, closed=False)
            outline_only(d, outline, gap=max(1.5, s * 0.014), lw=lw)
        _peacock_body(d, x, y, s, facing, c, lw)


# ---------------------------------------------------------------------------- pond life
def turtle(d: Doc, x, y, s, angle=0, shell="leaf", rim="turmeric", skin="saffron", name="turtle"):
    """Turtle / tortoise (Kurma) seen from above: longevity, a Kohbar pond dweller.
    Oval shell with a ticked rim band of marginal scutes and a central column of
    hexagonal scutes with costal lines, dotted; four striped flippers, a head with two
    eyes and a pointed tail. (x, y) = shell centre, s = length head-to-tail, head at
    `angle` degrees (0 = up)."""
    lw = max(1.0, s * 0.012)
    T = aff(x, y, angle, s, s)
    with d.group(name):
        with d.group("limbs"):
            for sx_, sy_ in ((1, -1), (-1, -1), (1, 1), (-1, 1)):
                base = (sx_ * 0.24, sy_ * 0.2)
                tipp = (sx_ * 0.44, sy_ * 0.34)
                fd = smooth_d([T(base), T((sx_ * 0.33, sy_ * 0.15)), T(tipp), T((sx_ * 0.3, sy_ * 0.34)), T((sx_ * 0.16, sy_ * 0.26))], True)
                d.path(fd, fill=skin, stroke="ink", stroke_width=lw * 1.4)
                d.path("M" + pt(T(lerp(base, tipp, .45))) + "L" + pt(T(lerp(base, tipp, .8))), fill="none", stroke="ink", stroke_width=lw)
            tl = poly_d([T((-0.05, 0.42)), T((0, 0.56)), T((0.05, 0.42))])
            d.path(tl, fill=skin, stroke="ink", stroke_width=lw * 1.4)
            hd = smooth_d([T((-0.08, -0.4)), T((-0.1, -0.52)), T((0, -0.62)), T((0.1, -0.52)), T((0.08, -0.4))], True)
            d.path(hd, fill=skin, stroke="ink", stroke_width=lw * 1.4)
            for sg in (-1, 1):
                e = T((sg * 0.05, -0.53))
                d.circle(e[0], e[1], s * 0.022, fill="cream", stroke="ink", stroke_width=lw)
                d.circle(e[0], e[1], s * 0.011, fill="ink")
        sh = smooth_d([T((0.3 * math.cos(t * math.pi / 8), 0.44 * math.sin(t * math.pi / 8))) for t in range(16)], True)
        double_outline(d, sh, rim, gap=max(1.5, s * 0.012), lw=lw)
        inner = smooth_d([T((0.24 * math.cos(t * math.pi / 8), 0.36 * math.sin(t * math.pi / 8))) for t in range(16)], True)
        tick = "".join("M" + pt(T((0.24 * math.cos(t * math.pi / 10), 0.36 * math.sin(t * math.pi / 10)))) + "L" +
                       pt(T((0.3 * math.cos(t * math.pi / 10), 0.44 * math.sin(t * math.pi / 10)))) for t in range(20))
        d.path(tick, fill="none", stroke="ink", stroke_width=lw)
        d.path(inner, fill=shell, stroke="ink", stroke_width=lw * 1.3)
        hexes = ""
        cs = []
        for cy in (-0.2, 0, 0.2):
            cs.append((0, cy))
            hexes += poly_d([T((0.09 * math.cos(math.radians(60 * j)), cy + 0.09 * math.sin(math.radians(60 * j)))) for j in range(6)])
        costal = ""
        for cy in (-0.2, 0, 0.2):
            for sg in (-1, 1):
                costal += "M" + pt(T((sg * 0.09, cy))) + "L" + pt(T((sg * 0.235, cy * 1.25)))
        d.path(hexes, fill="turmeric", stroke="ink", stroke_width=lw * 1.2)
        d.path(costal, fill="none", stroke="ink", stroke_width=lw * 1.2)
        dots = "".join("M" + pt(T((px, py))) + "h.01" for px, py in cs + [(sg * 0.16, cy * 1.1 + 0.1) for sg in (-1, 1) for cy in (-0.3, -0.1, 0.1)])
        d.path(dots, fill="none", stroke="vermilion", stroke_width=s * 0.04, stroke_linecap="round")


def snake(d: Doc, pts: Sequence[Point], w, colors=("leaf", "turmeric"), name="snake", head_at_end=True):
    """Snake (naga) along a smooth path through `pts` (page coords), body half-width w:
    guardian of the Kohbar pond. Reads as a living snake, not a banded hose: the body
    swells towards the middle, pinches at the neck and tapers to a fine tail; the belly
    side is scaled (cream scales on the body colour) and the back carries spaced
    chevron saddles in the second colour, with a dotted spine; double outline; almond
    head with two big eyes and a forked red tongue. Head is at pts[-1]. Give pts an S or
    a loop (at least 5 points) - a gentle arc looks like a pipe."""
    lw = max(1.0, w * 0.13)
    smp = sample_cubics(_spine_cubics(list(pts)), 4)
    if not head_at_end:
        smp = [(p, (-t[0], -t[1])) for p, t in reversed(smp)]
    n = len(smp) - 1

    def wf(u):  # fine tail -> swelling middle -> neck pinch
        body = math.sin(math.pi * min(1.0, u / 0.92) ** 0.8) if u < 0.92 else 0.55
        return w * max(0.06, 0.35 + 0.75 * body) * (0.62 if u > 0.93 else 1.0)
    L, R = ribbon(smp, wf)
    hp, ht = smp[n]
    with d.group(name):
        tail = lerp(L[0], R[0], .5)
        bd = runs_d([[tail] + L[1:], [L[n], R[n]], list(reversed(R[1:])) + [tail]])
        d.path(bd, fill=colors[0])
        pattern_fill(d, bd, bbox(L + R), "scales", w * 0.55, "cream", lw * 0.8, name="scales")
        sad = ""
        k = 4
        for i in range(k, n - 3, k):  # chevron saddles across the back
            j = min(n - 2, i + 2)
            m = lerp(L[i + 1], R[i + 1], 0.5)
            sad += "M" + pt(L[i]) + "L" + pt(lerp(m, L[j], 0.1)) + "L" + pt(R[i]) + "L" + pt(R[j]) + "L" + pt(lerp(m, L[min(n - 1, j + 1)], 0.2)) + "L" + pt(L[j]) + "Z"
        if sad:
            d.path(sad, fill=colors[1], stroke="ink", stroke_width=lw * 0.8, stroke_linejoin="round")
        d.path(smooth_d([p for p, _ in smp[2:n - 1]]), fill="none", stroke="ink", stroke_width=w * 0.3, stroke_linecap="round",
               stroke_dasharray=f"0.01 {fmt(w * 0.9)}")
        outline_only(d, bd, gap=max(1.2, w * 0.18), lw=lw)
        a = math.degrees(math.atan2(ht[1], ht[0]))
        Th = aff(hp[0], hp[1], a, w * 1.3, w * 1.3)
        tg = "M" + pt(Th((1.9, 0))) + "L" + pt(Th((2.8, 0))) + "L" + pt(Th((3.3, -0.35))) + "M" + pt(Th((2.8, 0))) + "L" + pt(Th((3.3, 0.35)))
        d.path(tg, fill="none", stroke="vermilion", stroke_width=lw * 1.4, stroke_linecap="round")
        hd = smooth_d([Th((-0.6, -0.9)), Th((0.8, -1.25)), Th((2.0, 0)), Th((0.8, 1.25)), Th((-0.6, 0.9))], True)
        double_outline(d, hd, colors[0], gap=max(1.2, w * 0.18), lw=lw)
        for sg in (-1, 1):
            e = Th((0.75, sg * 0.55))
            d.circle(e[0], e[1], w * 0.36, fill="cream", stroke="ink", stroke_width=lw)
            d.circle(e[0], e[1], w * 0.18, fill="ink")


# -------------------------------------------------------------------------------- faces
EYES = ("fish", "almond", "lotus")


def _eye_profile(d, T, s, lw, eye):
    """The profile eye - always the focal point, ~1/3 of the head height."""
    if eye == "almond":
        e = runs_d([[T((0.26, -0.13)), T((0.1, -0.25)), T((-0.06, -0.22)), T((-0.15, -0.13))],
                    [T((-0.15, -0.13)), T((0.03, -0.05)), T((0.18, -0.07)), T((0.26, -0.13))]])
        pc, pr = T((0.07, -0.145)), 0.068
    else:
        e = runs_d([[T((0.27, -0.12)), T((0.12, -0.27)), T((-0.06, -0.24)), T((-0.16, -0.13))],
                    [T((-0.16, -0.13)), T((0.02, -0.04)), T((0.18, -0.06)), T((0.27, -0.12))]])
        pc, pr = T((0.13, -0.15)), 0.072
    d.path(e, fill="cream", stroke="ink", stroke_width=lw * 1.8)
    d.circle(pc[0], pc[1], s * pr, fill="ink")
    d.circle(pc[0] + (T((0.02, 0))[0] - T((0, 0))[0]), pc[1] - s * 0.02, s * 0.02, fill="cream")
    d.path("M" + pt(T((-0.16, -0.13))) + "Q" + pt(T((-0.24, -0.16))) + " " + pt(T((-0.3, -0.24))), fill="none", stroke="ink", stroke_width=lw * 1.6)
    if eye == "lotus":
        lash = "".join("M" + pt(T((x0, y0))) + "L" + pt(T((x0 + 0.01, y0 - 0.06))) for x0, y0 in ((0.18, -0.235), (0.08, -0.265), (-0.02, -0.255)))
        d.path(lash, fill="none", stroke="ink", stroke_width=lw * 1.2)


def face_profile(d: Doc, x, y, s, facing=1, skin="skin", hair=True, bindi=True, nath=True, earring=True,
                 name="face", lw=None, male=False, moustache=None, headwear=None, tilak=None, eye="fish",
                 tikka=False):
    """Mithila profile head centred on (x, y), height s, looking towards +x (facing=-1
    mirrors). One oversized eye (eye = 'fish' with kohl flick | 'almond' | 'lotus' with
    lashes), long straight nose, small red lips.
    Woman (default): red bindi, nath ring with chain (nath=True | 'stud' | False),
    jhumka (earring=True | 'hoop' | False), hair bun, optional maang-tikka.
    Man (male=True): short hair, curled moustache, vertical red tilak, stud earring,
    headwear = None | 'paag' (Mithila turban) | 'maur' (the groom's tall wedding crown).
    Returns anchor points (nape, throat, crown, ear, chin) in page coords."""
    lw = lw or max(1.1, s * 0.016)
    T = aff(x, y, 0, s * facing, s)
    moustache = male if moustache is None else moustache
    tilak = male if tilak is None else tilak
    if male:
        bindi = False
        nath = False
        earring = "stud" if earring is True else earring
    with d.group(name):
        if hair and not male:
            d.path(circle_d(T((-0.42, 0.12)), s * 0.17), fill="ink")
        face = runs_d([
            [T((-0.18, 0.62)), T((-0.2, 0.42)), T((-0.33, 0.12)), T((-0.3, -0.22)), T((-0.08, -0.47)), T((0.16, -0.44)), T((0.24, -0.32))],
            [T((0.24, -0.32)), T((0.44, 0.09))],
            [T((0.44, 0.09)), T((0.39, 0.15)), T((0.33, 0.15))],
            [T((0.33, 0.15)), T((0.35, 0.2)), T((0.3, 0.235))],
            [T((0.3, 0.235)), T((0.335, 0.27)), T((0.3, 0.32)), T((0.25, 0.4)), T((0.12, 0.45))],
            [T((0.12, 0.46)), T((0.1, 0.62))],
            [T((0.1, 0.62)), T((-0.18, 0.62))]])
        d.path(face, fill=skin, stroke="ink", stroke_width=lw * 1.6)
        if hair:
            if male:
                hd = runs_d([[T((0.2, -0.4)), T((-0.06, -0.48)), T((-0.27, -0.33)), T((-0.33, -0.05)), T((-0.27, 0.22))],
                             [T((-0.27, 0.22)), T((-0.16, 0.12)), T((-0.13, -0.12)), T((0.04, -0.3)), T((0.2, -0.4))]])
            else:
                hd = runs_d([[T((0.2, -0.4)), T((-0.06, -0.47)), T((-0.27, -0.3)), T((-0.31, 0.0)), T((-0.2, 0.3))],
                             [T((-0.2, 0.3)), T((-0.08, 0.02)), T((0.04, -0.24)), T((0.2, -0.4))]])
            d.path(hd, fill="ink")
            d.path("".join("M" + pt(T((-0.08 + 0.05 * k, -0.43 + 0.03 * k))) + "Q" + pt(T((-0.26 + 0.04 * k, -0.2))) + " " + pt(T((-0.2 + 0.02 * k, 0.22)))
                           for k in range(3)), fill="none", stroke="cream", stroke_width=lw * 0.6)
        _eye_profile(d, T, s, lw, eye)
        d.path(smooth_d([T((0.25, -0.31)), T((0.08, -0.38)), T((-0.12, -0.33))]), fill="none", stroke="ink", stroke_width=lw * 2.2)
        lips = runs_d([[T((0.33, 0.17)), T((0.35, 0.2)), T((0.3, 0.235))], [T((0.3, 0.235)), T((0.335, 0.27)), T((0.305, 0.3)), T((0.27, 0.26))],
                       [T((0.27, 0.26)), T((0.33, 0.17))]])
        d.path(lips, fill="vermilion", stroke="ink", stroke_width=lw * 0.8)
        d.path("M" + pt(T((0.4, 0.12))) + "Q" + pt(T((0.37, 0.09))) + " " + pt(T((0.34, 0.12))), fill="none", stroke="ink", stroke_width=lw)
        if moustache:
            md = runs_d([[T((0.39, 0.135)), T((0.3, 0.14)), T((0.22, 0.135)), T((0.165, 0.1)), T((0.15, 0.055))],
                         [T((0.15, 0.055)), T((0.175, 0.13)), T((0.24, 0.175)), T((0.32, 0.18)), T((0.37, 0.172))],
                         [T((0.37, 0.172)), T((0.39, 0.135))]])
            d.path(md, fill="ink")
        if bindi:
            b = T((0.19, -0.34))
            d.circle(b[0], b[1], s * 0.035, fill="vermilion", stroke="ink", stroke_width=lw * 0.7)
        if tilak:
            d.path("M" + pt(T((0.215, -0.29))) + "L" + pt(T((0.19, -0.44))), fill="none", stroke="vermilion", stroke_width=s * 0.03,
                   stroke_linecap="round")
        ear = T((-0.1, 0.06))
        d.path(smooth_d([T((-0.06, -0.02)), T((-0.15, -0.02)), T((-0.16, 0.1)), T((-0.08, 0.14))]), fill="none", stroke="ink", stroke_width=lw * 1.2)
        if earring == "stud":
            c = T((-0.11, 0.16))
            d.circle(c[0], c[1], s * 0.03, fill="turmeric", stroke="ink", stroke_width=lw)
        elif earring == "hoop":
            c = T((-0.1, 0.24))
            d.circle(c[0], c[1], s * 0.08, fill="none", stroke="ink", stroke_width=lw * 2.6)
            d.circle(c[0], c[1], s * 0.08, fill="none", stroke="turmeric", stroke_width=lw * 1.2)
        elif earring:
            jd = runs_d([[T((-0.19, 0.3)), T((-0.1, 0.17)), T((-0.01, 0.3))], [T((-0.01, 0.3)), T((-0.19, 0.3))]])
            d.path("M" + pt(T((-0.1, 0.13))) + "L" + pt(T((-0.1, 0.17))), fill="none", stroke="ink", stroke_width=lw)
            d.path(jd, fill="turmeric", stroke="ink", stroke_width=lw)
            d.path("M" + pt(T((-0.19, 0.34))) + "L" + pt(T((-0.01, 0.34))), fill="none", stroke="vermilion", stroke_width=lw * 1.8,
                   stroke_linecap="round", stroke_dasharray=f"0.01 {fmt(s * 0.045)}")
        if nath == "stud":
            c = T((0.38, 0.1))
            d.circle(c[0], c[1], s * 0.022, fill="turmeric", stroke="ink", stroke_width=lw * 0.8)
        elif nath:
            nc = T((0.29, 0.13))
            d.circle(nc[0], nc[1], s * 0.075, fill="none", stroke="ink", stroke_width=lw * 2.6)
            d.circle(nc[0], nc[1], s * 0.075, fill="none", stroke="turmeric", stroke_width=lw * 1.2)
            d.path(smooth_d([T((0.24, 0.18)), T((0.08, 0.17)), T((-0.06, 0.06))]), fill="none", stroke="turmeric", stroke_width=lw * 1.4,
                   stroke_linecap="round", stroke_dasharray=f"0.01 {fmt(s * 0.035)}")
        if tikka and not male:
            d.path(smooth_d([T((-0.02, -0.46)), T((0.1, -0.44)), T((0.2, -0.39))]), fill="none", stroke="turmeric", stroke_width=lw * 1.6,
                   stroke_linecap="round", stroke_dasharray=f"0.01 {fmt(s * 0.03)}")
            c = T((0.205, -0.385))
            d.circle(c[0], c[1], s * 0.03, fill="turmeric", stroke="ink", stroke_width=lw * 0.8)
        if headwear == "paag":
            pd = runs_d([[T((0.27, -0.3)), T((0.22, -0.5)), T((0.02, -0.62)), T((-0.24, -0.56)), T((-0.36, -0.3)), T((-0.3, -0.12))],
                         [T((-0.3, -0.12)), T((-0.05, -0.3)), T((0.27, -0.3))]])
            d.path(pd, fill="vermilion")
            pattern_fill(d, pd, bbox([T((-0.38, -0.64)), T((0.3, -0.1))]), "hatch", s * 0.05, "turmeric", lw * 1.4, angle=30 * facing, name="paag-folds")
            double_outline(d, pd, None, band="turmeric", gap=s * 0.025, lw=lw)
        elif headwear == "maur":
            md = runs_d([[T((0.27, -0.3)), T((0.2, -0.55)), T((0.08, -0.9)), T((0.0, -1.15))],
                         [T((0.0, -1.15)), T((-0.12, -0.85)), T((-0.28, -0.55)), T((-0.34, -0.3))],
                         [T((-0.34, -0.3)), T((-0.03, -0.32)), T((0.27, -0.3))]])
            d.path(md, fill="turmeric")
            for y0, y1, c in ((-0.42, -0.36, "vermilion"), (-0.66, -0.6, "leaf"), (-0.88, -0.82, "vermilion")):
                band = poly_d([T((-0.5, y0)), T((0.5, y0)), T((0.5, y1)), T((-0.5, y1))])
                with d.group("maur-band", clip_path=clip(d, md, "maur")):
                    d.path(band, fill=c, stroke="ink", stroke_width=lw)
            pattern_fill(d, md, bbox([T((-0.36, -1.16)), T((0.3, -0.3))]), "scales", s * 0.07, "ink", lw * 0.9, name="maur-scales")
            double_outline(d, md, None, band="vermilion", gap=s * 0.022, lw=lw)
            tp = T((0.0, -1.17))
            d.circle(tp[0], tp[1], s * 0.04, fill="vermilion", stroke="ink", stroke_width=lw)
            d.path("".join("M" + pt(T((-0.34 + 0.6 * k / 8, -0.3))) + "l0 " + n1(s * 0.09) for k in range(9)), fill="none",
                   stroke="turmeric", stroke_width=lw * 2, stroke_linecap="round", stroke_dasharray=f"0.01 {fmt(s * 0.03)}")
    return dict(nape=T((-0.18, 0.6)), throat=T((0.1, 0.6)), crown=T((0.0, -0.5)), ear=ear, chin=T((0.25, 0.42)))


def face_frontal(d: Doc, x, y, r, skin="skin", name="face-frontal", eye="almond", bindi=True, third_eye=False,
                 nath=False, earrings=True, hair=True, crown=False, moustache=False, cheeks=True, outline=True, lw=None):
    """Frontal Mithila face centred on (x, y), r = half the face width: two EQUALLY large
    almond eyes with kohl flicks and joined brows, long nose, small red lips, bindi.
    Used by sun_face() (outline=False, hair=False). For a person: hair parted in the
    middle, earrings, optional nath. Deity attributes are OPT-IN only and never for
    decoration: third_eye (vertical eye on the brow), crown (a simple mukut)."""
    lw = lw or lw_for(r * 3)
    with d.group(name):
        if outline:
            if hair:
                hd = smooth_d([(x - r * 1.08, y + r * 0.6), (x - r * 1.12, y - r * 0.4), (x - r * 0.6, y - r * 1.15), (x, y - r * 1.26),
                               (x + r * 0.6, y - r * 1.15), (x + r * 1.12, y - r * 0.4), (x + r * 1.08, y + r * 0.6)], False) + "Z"
                d.path(hd, fill="ink")
            fd = smooth_d([(x, y - r * 1.08), (x + r * 0.8, y - r * 0.8), (x + r * 0.96, y), (x + r * 0.7, y + r * 0.82), (x, y + r * 1.12),
                           (x - r * 0.7, y + r * 0.82), (x - r * 0.96, y), (x - r * 0.8, y - r * 0.8)], True)
            d.path(fd, fill=skin, stroke="ink", stroke_width=lw * 1.6)
            if hair:
                d.path(smooth_d([(x - r * 0.85, y - r * 0.5), (x - r * 0.4, y - r * 0.95), (x, y - r * 1.02)]) +
                       smooth_d([(x, y - r * 1.02), (x + r * 0.4, y - r * 0.95), (x + r * 0.85, y - r * 0.5)])[0:] +
                       "L" + pt((x + r * 0.8, y - r * 0.8)) + "Q" + pt((x, y - r * 1.25)) + " " + pt((x - r * 0.8, y - r * 0.8)) + "Z",
                       fill="ink")
                d.path("M" + pt((x, y - r * 1.04)) + "L" + pt((x, y - r * 0.82)), fill="none", stroke="vermilion", stroke_width=lw * 2.2)
        for sg in (-1, 1):
            Te = aff(x + sg * r * 0.36, y - r * 0.1, 0, sg, 1)
            if eye == "fish":
                e = runs_d([[Te((-r * 0.25, 0)), Te((-r * 0.02, -r * 0.16)), Te((r * 0.25, -r * 0.02))],
                            [Te((r * 0.25, -r * 0.02)), Te((-r * 0.05, r * 0.08)), Te((-r * 0.25, 0))]])
            else:
                e = runs_d([[Te((-r * 0.25, 0)), Te((-r * 0.02, -r * 0.14)), Te((r * 0.25, -r * 0.02))],
                            [Te((r * 0.25, -r * 0.02)), Te((r * 0.02, r * 0.1)), Te((-r * 0.25, 0))]])
            d.path(e, fill="cream", stroke="ink", stroke_width=lw * 1.4)
            c = Te((-r * 0.02, -r * 0.02))
            d.circle(c[0], c[1], r * 0.075, fill="ink")
            d.path("M" + pt(Te((r * 0.25, -r * 0.02))) + "L" + pt(Te((r * 0.36, -r * 0.08))), fill="none", stroke="ink", stroke_width=lw * 1.4)
        brow = smooth_d([(x - r * 0.62, y - r * 0.24), (x - r * 0.36, y - r * 0.42), (x - r * 0.06, y - r * 0.32),
                         (x, y - r * 0.25), (x + r * 0.06, y - r * 0.32), (x + r * 0.36, y - r * 0.42), (x + r * 0.62, y - r * 0.24)])
        d.path(brow, fill="none", stroke="ink", stroke_width=lw * 1.8)
        if third_eye:
            e = runs_d([[(x, y - r * 0.72), (x + r * 0.08, y - r * 0.56), (x, y - r * 0.4)], [(x, y - r * 0.4), (x - r * 0.08, y - r * 0.56), (x, y - r * 0.72)]])
            d.path(e, fill="cream", stroke="ink", stroke_width=lw * 1.2)
            d.circle(x, y - r * 0.56, r * 0.04, fill="ink")
        elif bindi:
            d.circle(x, y - r * 0.5, r * 0.07, fill="vermilion", stroke="ink", stroke_width=lw)
        nose = smooth_d([(x - r * 0.02, y - r * 0.24), (x - r * 0.05, y + r * 0.08), (x - r * 0.1, y + r * 0.2), (x + r * 0.02, y + r * 0.24), (x + r * 0.1, y + r * 0.2)])
        d.path(nose, fill="none", stroke="ink", stroke_width=lw * 1.4)
        if moustache:
            md = smooth_d([(x, y + r * 0.3), (x - r * 0.2, y + r * 0.27), (x - r * 0.36, y + r * 0.34), (x - r * 0.42, y + r * 0.24)])
            d.path(md + smooth_d([(x, y + r * 0.3), (x + r * 0.2, y + r * 0.27), (x + r * 0.36, y + r * 0.34), (x + r * 0.42, y + r * 0.24)]),
                   fill="none", stroke="ink", stroke_width=lw * 2.6, stroke_linecap="round")
        lips = runs_d([[(x - r * 0.26, y + r * 0.38), (x - r * 0.1, y + r * 0.34), (x, y + r * 0.37), (x + r * 0.1, y + r * 0.34), (x + r * 0.26, y + r * 0.38)],
                       [(x + r * 0.26, y + r * 0.38), (x, y + r * 0.56), (x - r * 0.26, y + r * 0.38)]])
        d.path(lips, fill="vermilion", stroke="ink", stroke_width=lw * 1.2)
        d.path(smooth_d([(x - r * 0.22, y + r * 0.42), (x, y + r * 0.46), (x + r * 0.22, y + r * 0.42)]), fill="none", stroke="ink", stroke_width=lw)
        if cheeks:
            for sg in (-1, 1):
                d.circle(x + sg * r * 0.5, y + r * 0.22, r * 0.09, fill="rose")
        if nath:
            nc = (x + r * 0.16, y + r * 0.24)
            d.circle(nc[0], nc[1], r * 0.13, fill="none", stroke="ink", stroke_width=lw * 2.4)
            d.circle(nc[0], nc[1], r * 0.13, fill="none", stroke="turmeric", stroke_width=lw * 1.1)
        if earrings and outline:
            for sg in (-1, 1):
                jx = x + sg * r * 1.0
                jd = runs_d([[(jx - r * 0.13, y + r * 0.42), (jx, y + r * 0.2), (jx + r * 0.13, y + r * 0.42)], [(jx + r * 0.13, y + r * 0.42), (jx - r * 0.13, y + r * 0.42)]])
                d.path(jd, fill="turmeric", stroke="ink", stroke_width=lw)
        if crown and outline:
            cd = poly_d([(x - r * 0.85, y - r * 0.82), (x - r * 0.7, y - r * 1.5), (x - r * 0.35, y - r * 1.15), (x, y - r * 1.7),
                         (x + r * 0.35, y - r * 1.15), (x + r * 0.7, y - r * 1.5), (x + r * 0.85, y - r * 0.82)])
            double_outline(d, cd, "turmeric", band="vermilion", gap=r * 0.06, lw=lw)


# ------------------------------------------------------------------------------- people
def _sleeve(d: Doc, apts, s, fill, band, lw, gap, length=0.5, pattern=None):
    """A short sleeve over the top of an arm tube: it starts inside the blouse/kurta (so it
    grows out of the garment), follows the arm for `length` of the first segment, flares a
    little and ends in a curved hem; double-outlined, optionally dotted. The arm comes OUT
    of the garment instead of sitting on top of it."""
    a, b = apts[0], lerp(apts[0], apts[1], length)
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy, nx, ny = dx / L, dy / L, -dy / L, dx / L
    a0 = (a[0] - ux * s * 0.03, a[1] - uy * s * 0.03)       # tuck into the body
    ha, hb = s * 0.03, s * 0.026                           # full at the shoulder, flared hem
    hem_mid = (b[0] + ux * s * 0.008, b[1] + uy * s * 0.008)
    sl = runs_d([[(a0[0] + nx * ha, a0[1] + ny * ha), (b[0] + nx * hb, b[1] + ny * hb)],
                 [(b[0] + nx * hb, b[1] + ny * hb), hem_mid, (b[0] - nx * hb, b[1] - ny * hb)],
                 [(b[0] - nx * hb, b[1] - ny * hb), (a0[0] - nx * ha * 0.6, a0[1] - ny * ha * 0.6)],
                 [(a0[0] - nx * ha * 0.6, a0[1] - ny * ha * 0.6), (a0[0] + nx * ha, a0[1] + ny * ha)]])
    d.path(sl, fill=fill)
    if pattern:
        pattern_fill(d, sl, bbox([(a0[0] - ha * 2, a0[1] - ha * 2), (b[0] + ha * 2, b[1] + ha * 2)]), "dots",
                     s * 0.016, pattern, lw * 2.0, name="sleeve-dots")
    hem = smooth_d([(b[0] + nx * hb, b[1] + ny * hb), hem_mid, (b[0] - nx * hb, b[1] - ny * hb)])
    d.path(sl, fill="none", stroke="ink", stroke_width=lw * 1.4, stroke_linejoin="round")
    d.path(hem, fill="none", stroke="ink", stroke_width=gap * 1.6 + lw * 2)
    d.path(hem, fill="none", stroke=band, stroke_width=gap * 1.6)


def woman_figure(d: Doc, x, y, s, facing=1, name="woman", skirt=("vermilion", "turmeric", "leaf", "rose", "indigo"),
                 veil="indigo", blouse="vermilion", pot=True, skin="skin", offering="lotus"):
    """Village woman standing; (x, y) = between her feet, height s (the pot adds ~0.18 s).
    Mithila convention: PROFILE head on a FRONTAL torso; skirt in stacked horizontal
    bands (dots, zigzag, buti flowers, hatch, scales, sawtooth hem); a dotted veil
    (odhni) over the head and down the back with a bright border; necklace, bangles,
    armlet, anklets; bare feet; a water pot on her head steadied by the raised arm."""
    lw = max(1.1, s * 0.0028)
    T = aff(x, y, 0, s * facing, s)
    P = lambda a, b: T((a, b))
    gap = s * 0.006
    dot_sp, dot_w = s * 0.02, lw * 2.2
    with d.group(name):
        with d.group("veil-back"):
            vb = runs_d([[P(0.05, -0.985), P(-0.06, -1.0), P(-0.12, -0.93), P(-0.16, -0.8), P(-0.24, -0.6), P(-0.3, -0.38), P(-0.33, -0.2)],
                         [P(-0.33, -0.2), P(-0.2, -0.26), P(-0.12, -0.36)], [P(-0.12, -0.36), P(-0.06, -0.8)], [P(-0.06, -0.8), P(0.05, -0.985)]])
            d.path(vb, fill=veil)
            pattern_fill(d, vb, bbox([P(-0.35, -1.02), P(0.06, -0.18)]), "dots", dot_sp, "cream", dot_w, name="veil-dots")
            double_outline(d, vb, None, band="turmeric", gap=gap * 1.6, lw=lw)
        with d.group("feet"):
            for fx in (-0.07, 0.04):
                fd = runs_d([[P(fx, -0.07), P(fx - 0.005, -0.02), P(fx + 0.01, 0.0)], [P(fx + 0.01, 0.0), P(fx + 0.1, 0.0)],
                             [P(fx + 0.1, 0.0), P(fx + 0.105, -0.012), P(fx + 0.07, -0.025), P(fx + 0.045, -0.07)], [P(fx + 0.045, -0.07), P(fx, -0.07)]])
                d.path(fd, fill=skin, stroke="ink", stroke_width=lw * 1.3)
                d.path("M" + pt(P(fx + 0.003, -0.035)) + "L" + pt(P(fx + 0.05, -0.035)), fill="none", stroke="vermilion",
                       stroke_width=lw * 2.4, stroke_linecap="round", stroke_dasharray=f"0.01 {fmt(s * 0.011)}")
        with d.group("skirt"):
            yw, hem = -0.6, -0.06
            def sx(yv):
                t = (yv - yw) / (hem - yw)
                return 0.085 + (0.25 - 0.085) * (t ** 0.75)
            def band_d(y0, y1):
                ys = [y0 + (y1 - y0) * k / 3 for k in range(4)]
                return runs_d([[P(-sx(v), v) for v in ys], [P(-sx(y1), y1), P(sx(y1), y1)], [P(sx(v), v) for v in reversed(ys)],
                               [P(sx(y0), y0), P(-sx(y0), y0)]])
            bands = [(yw, -0.49, skirt[0], ("dots", 0.022, "turmeric", 2.6)),
                     (-0.49, -0.45, skirt[1], ("zigzag", 0.014, "ink", 1.0)),
                     (-0.45, -0.3, skirt[2], None),
                     (-0.3, -0.26, skirt[1], ("hatch", 0.007, "ink", 0.9)),
                     (-0.26, -0.115, skirt[3], ("scales", 0.034, "ink", 1.0)),
                     (-0.115, hem, skirt[4], None)]
            for i, (y0, y1, fc, pat) in enumerate(bands):
                bd = band_d(y0, y1)
                d.path(bd, fill=fc)
                if pat:
                    pattern_fill(d, bd, bbox([P(-sx(y1), y0), P(sx(y1), y1)]), pat[0], s * pat[1], pat[2], lw * pat[3], name=f"skirt-{pat[0]}")
                if i < len(bands) - 1:
                    outline_only(d, "M" + pt(P(-sx(y1), y1)) + "L" + pt(P(sx(y1), y1)), gap=gap * 0.6, lw=lw, closed=False)
            for k in range(-2, 3):
                c = P(k * 0.075, -0.375)
                rosette(d, c[0], c[1], s * 0.024, petals=6, fill="vermilion" if k % 2 else "turmeric", center="cream", lw=lw * 0.8)
            st = ""
            nn = 11
            for k in range(nn):
                a = -sx(hem) + 2 * sx(hem) * k / nn
                b = -sx(hem) + 2 * sx(hem) * (k + 1) / nn
                st += "M" + pt(P(a, hem)) + "L" + pt(P((a + b) / 2, -0.105)) + "L" + pt(P(b, hem)) + "Z"
            d.path(st, fill="turmeric", stroke="ink", stroke_width=lw)
            outline_only(d, band_d(yw, hem), gap=gap, lw=lw)
            fold = runs_d([[P(0.03, -0.62), P(0.05, -0.4), P(0.09, -0.15)], [P(0.09, -0.15), P(0.15, -0.15)],
                           [P(0.15, -0.15), P(0.1, -0.42), P(0.08, -0.62)], [P(0.08, -0.62), P(0.03, -0.62)]])
            d.path(fold, fill=veil)
            pattern_fill(d, fold, bbox([P(0.02, -0.63), P(0.16, -0.14)]), "dots", dot_sp, "cream", dot_w, name="pallu-dots")
            double_outline(d, fold, None, band="turmeric", gap=gap * 1.2, lw=lw)
        # the arm goes in BEFORE the blouse and veil, so the garments sit over its root
        if pot:
            apts = [P(0.1, -0.79), P(0.17, -0.85), P(0.19, -0.95), P(0.14, -1.04), P(0.092, -1.08)]
            arm_w = s * 0.028
        else:
            apts = [P(0.1, -0.79), P(0.16, -0.72), P(0.19, -0.66), P(0.26, -0.68)]
            arm_w = s * 0.026
        with d.group("arm-under"):
            tube(d, smooth_d(apts), arm_w, skin, lw=lw)
        with d.group("torso"):
            neck = poly_d([P(-0.03, -0.87), P(-0.03, -0.8), P(0.035, -0.8), P(0.035, -0.87)])
            d.path(neck, fill=skin, stroke="ink", stroke_width=lw * 1.3)
            midriff = poly_d([P(-0.1, -0.69), P(-0.09, -0.6), P(0.09, -0.6), P(0.1, -0.69)])
            d.path(midriff, fill=skin, stroke="ink", stroke_width=lw * 1.3)
            bl = runs_d([[P(-0.11, -0.68), P(-0.125, -0.74), P(-0.12, -0.79), P(-0.07, -0.815), P(0.0, -0.8), P(0.07, -0.815), P(0.12, -0.79), P(0.125, -0.74), P(0.11, -0.68)],
                         [P(0.11, -0.68), P(0.0, -0.665), P(-0.11, -0.68)]])
            d.path(bl, fill=blouse)
            pattern_fill(d, bl, bbox([P(-0.13, -0.82), P(0.13, -0.66)]), "dots", s * 0.018, "turmeric", dot_w, name="blouse-dots")
            double_outline(d, bl, None, band="turmeric", gap=gap, lw=lw)
            nk = smooth_d([P(-0.045, -0.805), P(0.0, -0.765), P(0.05, -0.805)])
            d.path(nk, fill="none", stroke="ink", stroke_width=lw * 3.6)
            d.path(nk, fill="none", stroke="turmeric", stroke_width=lw * 3.0, stroke_linecap="round", stroke_dasharray=f"0.01 {fmt(s * 0.013)}")
            vs = runs_d([[P(-0.03, -0.86), P(-0.1, -0.81), P(-0.13, -0.72), P(-0.12, -0.6)], [P(-0.12, -0.6), P(-0.09, -0.6)],
                         [P(-0.09, -0.6), P(-0.08, -0.74), P(-0.02, -0.83)], [P(-0.02, -0.83), P(-0.03, -0.86)]])
            d.path(vs, fill=veil)
            double_outline(d, vs, None, band="turmeric", gap=gap * 1.2, lw=lw)
            _sleeve(d, apts, s, blouse, "turmeric", lw, gap, pattern="turmeric")
        fp = face_profile(d, x + s * 0.012 * facing, y - s * 0.925, s * 0.15, facing=facing, skin=skin, hair=True, name="face", lw=lw)
        with d.group("veil-hood"):
            hood = runs_d([[P(0.05, -0.99), P(-0.03, -1.01), P(-0.1, -0.97), P(-0.13, -0.89), P(-0.1, -0.84)],
                           [P(-0.1, -0.84), P(-0.05, -0.84)], [P(-0.05, -0.84), P(-0.06, -0.9), P(-0.02, -0.96), P(0.05, -0.99)]])
            d.path(hood, fill=veil)
            pattern_fill(d, hood, bbox([P(-0.14, -1.02), P(0.06, -0.83)]), "dots", dot_sp, "cream", dot_w, name="hood-dots")
            double_outline(d, hood, None, band="turmeric", gap=gap * 1.4, lw=lw)
        if pot:
            with d.group("pot"):
                cxp, cyp, rp = 0.02, -1.075, 0.078
                body = smooth_d([P(cxp + rp * math.cos(t * math.pi / 5), cyp + rp * 0.9 * math.sin(t * math.pi / 5)) for t in range(10)], True)
                d.path(body, fill="saffron")
                pattern_fill(d, body, bbox([P(cxp - rp, cyp - rp), P(cxp + rp, cyp + rp)]), "zigzag", s * 0.013, "ink", lw, name="pot-zigzag")
                d.path(smooth_d([P(cxp - rp * 0.98, cyp), P(cxp, cyp + rp * 0.12), P(cxp + rp * 0.98, cyp)]), fill="none", stroke="vermilion", stroke_width=lw * 3)
                outline_only(d, body, gap=gap, lw=lw)
                neck = runs_d([[P(cxp - 0.032, cyp - rp * 0.82), P(cxp - 0.03, cyp - rp * 1.12)], [P(cxp - 0.03, cyp - rp * 1.12), P(cxp + 0.03, cyp - rp * 1.12)],
                               [P(cxp + 0.03, cyp - rp * 1.12), P(cxp + 0.032, cyp - rp * 0.82)], [P(cxp + 0.032, cyp - rp * 0.82), P(cxp - 0.032, cyp - rp * 0.82)]])
                d.path(neck, fill="vermilion", stroke="ink", stroke_width=lw * 1.3)
                ly = cyp - rp * 1.15          # rim in flat profile: a perspective ellipse is not folk drawing
                rim = smooth_d([P(cxp - 0.05, ly), P(cxp - 0.046, ly - 0.011), P(cxp + 0.046, ly - 0.011), P(cxp + 0.05, ly),
                                P(cxp + 0.046, ly + 0.011), P(cxp - 0.046, ly + 0.011)], True)
                d.path(rim, fill="turmeric", stroke="ink", stroke_width=lw * 1.3)
        with d.group("arm"):
            if pot:
                q0, q1 = apts[2], apts[3]
                for k, c in enumerate(("vermilion", "turmeric", "vermilion", "leaf")):
                    q = lerp(q0, q1, 0.3 + k * 0.12)
                    nx, ny = -(q1[1] - q0[1]), (q1[0] - q0[0])
                    Ln = math.hypot(nx, ny)
                    nx, ny = nx / Ln * s * 0.017, ny / Ln * s * 0.017
                    bd = "M" + pt((q[0] + nx, q[1] + ny)) + "L" + pt((q[0] - nx, q[1] - ny))
                    d.path(bd, fill="none", stroke="ink", stroke_width=lw * 3.4)
                    d.path(bd, fill="none", stroke=c, stroke_width=lw * 1.8)
                d.path(smooth_d([P(0.07, -1.075), P(0.085, -1.1), P(0.112, -1.088), P(0.105, -1.06)], True), fill=skin, stroke="ink", stroke_width=lw * 1.2)
                ab = P(0.15, -0.83)
                d.circle(ab[0], ab[1], s * 0.011, fill="turmeric", stroke="ink", stroke_width=lw)

            else:
                for k, c in enumerate(("vermilion", "turmeric", "leaf")):
                    q = lerp(apts[2], apts[3], 0.25 + 0.16 * k)
                    bd = "M" + pt((q[0], q[1] - s * 0.016)) + "L" + pt((q[0], q[1] + s * 0.016))
                    d.path(bd, fill="none", stroke="ink", stroke_width=lw * 3.2)
                    d.path(bd, fill="none", stroke=c, stroke_width=lw * 1.7)
                st = P(0.28, -0.69)
                if offering == "diya":
                    diya(d, st[0], st[1] - s * 0.005, s * 0.11, fill="saffron", name="offering-diya")
                elif offering == "soop":
                    soop(d, st[0] + s * 0.03 * facing, st[1] - s * 0.012, s * 0.23, name="offering-soop")
                elif offering:
                    lotus(d, st[0], st[1] - s * 0.02, s * 0.065, fill="vermilion", name="offering")
                d.path(smooth_d([P(0.255, -0.7), P(0.29, -0.705), P(0.3, -0.68), P(0.26, -0.665)], True), fill=skin, stroke="ink", stroke_width=lw * 1.2)
    return fp


def sari_woman(d: Doc, x, y, s, facing=1, sari="vermilion", border="turmeric", buti="cream", blouse="leaf",
               pallu_over_head=True, name="sari-woman", **kw):
    """Mithila village woman in a SARI. (x, y) = between her feet, height s. One cloth: pleats fanning
    from the waist, a patterned hem, and the pallu sweeping up from the hip over the far shoulder
    and on over the head. Give neighbours their own sari, border, blouse, height and offering.
    pot defaults to False here; other woman_figure kwargs pass through (offering='lotus' | 'diya' |
    'soop' | None, skin=). Returns the face anchor points."""
    kw.setdefault("pot", False)
    veil = kw.pop("veil", "indigo")
    lw = max(1.1, s * 0.0028)
    T = aff(x, y, 0, s * facing, s)
    P = lambda a, b: T((a, b))
    top, foot = -0.625, -0.055

    def sx(v):
        t = max(0.0, (v - top) / (foot - top))
        return 0.103 + 0.157 * (t ** 0.7)
    with d.group(name):
        pts = woman_figure(d, x, y, s, facing=facing, skirt=(sari,) * 5, veil=sari if pallu_over_head else veil, blouse=blouse, **kw)
        with d.group("sari"):
            ys = [top + (foot - top) * k / 8 for k in range(9)]
            hem_pts = [P(-sx(foot), foot), P(-0.12, foot + 0.008), P(0.0, foot), P(0.12, foot + 0.008), P(sx(foot), foot)]
            body = runs_d([[P(-sx(v), v) for v in ys], hem_pts, [P(sx(v), v) for v in reversed(ys)], [P(sx(top), top), P(-sx(top), top)]])
            d.path(body, fill=sari)
            # butis: small five-dot flowers, staggered by hand, clear of the pleats and hem
            dots = ""
            for j in range(6):
                v = -0.545 + j * 0.068
                k, u = 0, -sx(v) + 0.035 + (0.03 if j % 2 else 0)
                while u < sx(v) - 0.03:
                    if not (0.0 < u < 0.05 + 0.075 * (v - top) / (foot - top)):
                        c = (u + d.rng.uniform(-0.006, 0.006), v + d.rng.uniform(-0.007, 0.007))
                        for q in [c] + [(c[0] + 0.0115 * math.cos(a), c[1] + 0.0115 * math.sin(a)) for a in (0.3, 1.56, 2.8, 4.07, 5.33)]:
                            dots += "M" + pt(P(*q)) + "h.01"
                    u += 0.064
            d.path(dots, fill="none", stroke=buti, stroke_width=s * 0.0085, stroke_linecap="round")
            fan = runs_d([[P(0.0, top), P(0.002, -0.4), P(0.0, -0.135)], [P(0.0, -0.135), P(0.125, -0.135)],
                          [P(0.125, -0.135), P(0.085, -0.4), P(0.052, top)], [P(0.052, top), P(0.0, top)]])
            d.path(fan, fill=border, stroke="ink", stroke_width=lw * 1.2)
            for k in range(1, 6):
                u = k / 6
                d.path("M" + pt(P(0.052 * u, top + 0.01)) + "Q" + pt(P(0.085 * u, -0.4)) + " " + pt(P(0.125 * u, -0.135)), fill="none",
                       stroke="ink" if k % 2 else sari, stroke_width=lw * (1.0 if k % 2 else 2.2))
            y0, y1 = -0.135, foot
            hem = runs_d([[P(-sx(y0), y0), P(-0.1, y0 + 0.006), P(0.1, y0 + 0.006), P(sx(y0), y0)], [P(sx(y0), y0), P(sx(y1), y1)], hem_pts[::-1],
                          [P(-sx(y1), y1), P(-sx(y0), y0)]])
            d.path(hem, fill=border)
            pattern_fill(d, hem, bbox([P(-0.27, y0), P(0.27, y1 + 0.01)]), "scales", max(6, s * 0.03), "ink", lw * 0.9, name="hem-scales")
            outline_only(d, hem, gap=s * 0.006, lw=lw)
            outline_only(d, body, gap=s * 0.005, lw=lw)
            # pallu: full width at the waist, narrowing up over the far shoulder into the veil
            edge = [P(0.108, -0.672), P(0.05, -0.72), P(-0.02, -0.78), P(-0.066, -0.838)]
            pallu = runs_d([edge, [edge[-1], P(-0.105, -0.812), P(-0.13, -0.755)], [P(-0.13, -0.755), P(-0.122, -0.68), P(-0.112, -0.605)],
                            [P(-0.112, -0.605), P(0.0, -0.592), P(0.108, -0.605)], [P(0.108, -0.605), edge[0]]])
            d.path(pallu, fill=sari, stroke="ink", stroke_width=lw * 1.4, stroke_linejoin="round")
            for k in range(3):                                    # folds gathering at the shoulder
                d.path("M" + pt(P(0.09 - 0.06 * k, -0.622)) + "Q" + pt(P(-0.01 - 0.045 * k, -0.69)) + " " + pt(P(-0.085 - 0.012 * k, -0.79)),
                       fill="none", stroke="ink", stroke_width=lw * 0.8)
            band = smooth_d(edge)
            d.path(band, fill="none", stroke="ink", stroke_width=s * 0.02 + lw * 2)
            d.path(band, fill="none", stroke=border, stroke_width=s * 0.02)
            d.path(band, fill="none", stroke="ink", stroke_width=s * 0.007, stroke_linecap="round", stroke_dasharray=f"0.01 {fmt(s * 0.016)}")
    return pts


def man_figure(d: Doc, x, y, s, facing=1, name="man", dhoti="turmeric", kurta="vermilion", chadar="leaf",
               headwear="maur", skin="skin", offering="lotus"):
    """Village man / groom standing; (x, y) = between his feet, height s (a maur crown
    adds ~0.12 s). Same Mithila conventions as woman_figure(): PROFILE head (male face:
    moustache, tilak, stud earring) on a FRONTAL torso; knee-length dhoti with a pleated
    front panel and dotted hem band; kurta with buti dots; a chadar (shawl) slung across
    the chest; bead mala; one arm hangs, the forward arm offers a lotus (offering=None
    for an empty open hand). headwear = 'maur' (groom crown) | 'paag' (turban) | None."""
    lw = max(1.1, s * 0.0028)
    T = aff(x, y, 0, s * facing, s)
    P = lambda a, b: T((a, b))
    gap = s * 0.006
    with d.group(name):
        with d.group("legs"):
            for fx in (-0.06, 0.035):
                tube(d, "M" + pt(P(fx + 0.02, -0.3)) + "L" + pt(P(fx + 0.025, -0.06)), s * 0.03, skin, lw=lw)
                fd = runs_d([[P(fx, -0.07), P(fx - 0.005, -0.02), P(fx + 0.01, 0.0)], [P(fx + 0.01, 0.0), P(fx + 0.1, 0.0)],
                             [P(fx + 0.1, 0.0), P(fx + 0.105, -0.012), P(fx + 0.07, -0.025), P(fx + 0.045, -0.07)], [P(fx + 0.045, -0.07), P(fx, -0.07)]])
                d.path(fd, fill=skin, stroke="ink", stroke_width=lw * 1.3)
        with d.group("dhoti"):
            def sx(v):
                t = (v + 0.6) / 0.32
                return 0.092 + 0.058 * t
            ys = [-0.6 + 0.32 * k / 3 for k in range(4)]
            dd = runs_d([[P(-sx(v), v) for v in ys], [P(-sx(-0.28), -0.28), P(sx(-0.28), -0.28)], [P(sx(v), v) for v in reversed(ys)],
                         [P(sx(-0.6), -0.6), P(-sx(-0.6), -0.6)]])
            d.path(dd, fill=dhoti)
            pattern_fill(d, dd, bbox([P(-0.16, -0.61), P(0.16, -0.27)]), "dots", s * 0.03, "vermilion", lw * 2.4, name="dhoti-buti")
            hem = runs_d([[P(-sx(-0.33), -0.33), P(sx(-0.33), -0.33)], [P(sx(-0.33), -0.33), P(sx(-0.28), -0.28)],
                          [P(sx(-0.28), -0.28), P(-sx(-0.28), -0.28)], [P(-sx(-0.28), -0.28), P(-sx(-0.33), -0.33)]])
            d.path(hem, fill="vermilion")
            pattern_fill(d, hem, bbox([P(-0.16, -0.34), P(0.16, -0.27)]), "zigzag", s * 0.014, "ink", lw, name="hem-zigzag")
            # horizontal pattern bands across the dhoti (as rich as the bride's skirt)
            for (v0, v1, fill_, kind, col_, sp_) in ((-0.505, -0.455, "leaf", "zigzag", "cream", 0.016),
                                                     (-0.425, -0.37, "rose", "scales", "ink", 0.024)):
                bd_ = poly_d([P(-sx(v0), v0), P(sx(v0), v0), P(sx(v1), v1), P(-sx(v1), v1)])
                d.path(bd_, fill=fill_)
                pattern_fill(d, bd_, bbox([P(-0.17, v0 - 0.01), P(0.17, v1 + 0.01)]), kind, s * sp_, col_, lw, name="dhoti-band")
                double_outline(d, bd_, None, band="turmeric", gap=gap * 0.8, lw=lw)
            pleat = runs_d([[P(0.0, -0.6), P(0.025, -0.45), P(0.02, -0.29)], [P(0.02, -0.29), P(0.085, -0.29)],
                            [P(0.085, -0.29), P(0.07, -0.45), P(0.05, -0.6)], [P(0.05, -0.6), P(0.0, -0.6)]])
            d.path(pleat, fill="saffron")
            pattern_fill(d, pleat, bbox([P(-0.01, -0.61), P(0.11, -0.26)]), "hatch", s * 0.012, "ink", lw * 0.8, angle=10 * facing, name="pleats")
            double_outline(d, pleat, None, band="cream", gap=gap, lw=lw)
            outline_only(d, dd, gap=gap, lw=lw)
        with d.group("arm-back"):
            tube(d, smooth_d([P(-0.09, -0.8), P(-0.125, -0.7), P(-0.135, -0.58)]), s * 0.03, skin, lw=lw)
        apts = [P(0.09, -0.79), P(0.15, -0.72), P(0.18, -0.66), P(0.25, -0.68)]
        with d.group("arm-under"):  # under the kurta and chadar, which sit over its root
            tube(d, smooth_d(apts), s * 0.028, skin, lw=lw)
        with d.group("torso"):
            neck = poly_d([P(-0.03, -0.87), P(-0.03, -0.8), P(0.035, -0.8), P(0.035, -0.87)])
            d.path(neck, fill=skin, stroke="ink", stroke_width=lw * 1.3)
            kd = runs_d([[P(-0.125, -0.55), P(-0.1, -0.7), P(-0.115, -0.79), P(-0.06, -0.82), P(0.0, -0.805), P(0.06, -0.82), P(0.115, -0.79),
                          P(0.1, -0.7), P(0.125, -0.55)], [P(0.125, -0.55), P(-0.125, -0.55)]])
            d.path(kd, fill=kurta)
            pattern_fill(d, kd, bbox([P(-0.16, -0.83), P(0.16, -0.54)]), "dots", s * 0.024, "turmeric", lw * 2.2, name="kurta-buti")
            double_outline(d, kd, None, band="turmeric", gap=gap, lw=lw)
            ch = runs_d([[P(-0.105, -0.8), P(0.0, -0.7), P(0.115, -0.585)], [P(0.115, -0.585), P(0.11, -0.645)],
                         [P(0.11, -0.645), P(0.02, -0.75), P(-0.06, -0.82)], [P(-0.06, -0.82), P(-0.105, -0.8)]])
            d.path(ch, fill=chadar)
            pattern_fill(d, ch, bbox([P(-0.14, -0.83), P(0.16, -0.57)]), "hatch", s * 0.012, "cream", lw * 0.8, angle=-40 * facing, name="chadar-hatch")
            double_outline(d, ch, None, band="turmeric", gap=gap, lw=lw)
            patka = poly_d([P(-0.128, -0.59), P(0.128, -0.59), P(0.13, -0.545), P(-0.13, -0.545)])  # waist sash
            d.path(patka, fill="turmeric")
            pattern_fill(d, patka, bbox([P(-0.14, -0.6), P(0.14, -0.54)]), "dots", s * 0.016, "vermilion", lw * 2.0, name="patka-dots")
            double_outline(d, patka, None, band="cream", gap=gap * 0.8, lw=lw)
            yoke = smooth_d([P(-0.06, -0.815), P(0.0, -0.765), P(0.06, -0.815)])  # embroidered neck band
            d.path(yoke, fill="none", stroke="ink", stroke_width=lw * 6)
            d.path(yoke, fill="none", stroke="turmeric", stroke_width=lw * 4.4)
            d.path(yoke, fill="none", stroke="vermilion", stroke_width=lw * 2.2, stroke_linecap="round", stroke_dasharray=f"0.01 {fmt(s * 0.01)}")
            _sleeve(d, apts, s, kurta, "turmeric", lw, gap, length=0.6, pattern="turmeric")
            mala = smooth_d([P(-0.04, -0.81), P(0.0, -0.74), P(0.05, -0.81)])
            d.path(mala, fill="none", stroke="ink", stroke_width=lw * 3.4)
            d.path(mala, fill="none", stroke="cream", stroke_width=lw * 2.6, stroke_linecap="round", stroke_dasharray=f"0.01 {fmt(s * 0.012)}")
        fp = face_profile(d, x + s * 0.012 * facing, y - s * 0.93, s * 0.17, facing=facing, skin=skin, male=True, headwear=headwear,
                          name="face", lw=lw)
        with d.group("arm-front"):
            for k, c in enumerate(("vermilion", "turmeric")):
                q = lerp(apts[2], apts[3], 0.35 + 0.18 * k)
                d.path("M" + pt((q[0], q[1] - s * 0.017)) + "L" + pt((q[0], q[1] + s * 0.017)), fill="none", stroke="ink", stroke_width=lw * 3.2)
                d.path("M" + pt((q[0], q[1] - s * 0.017)) + "L" + pt((q[0], q[1] + s * 0.017)), fill="none", stroke=c, stroke_width=lw * 1.7)
            hand_ = smooth_d([P(0.245, -0.7), P(0.28, -0.705), P(0.29, -0.68), P(0.25, -0.665)], True)
            if offering == "diya":
                st = P(0.27, -0.69)
                diya(d, st[0], st[1] - s * 0.005, s * 0.11, fill="saffron", name="offering-diya")
            elif offering == "lotus":
                st = P(0.27, -0.69)
                lotus(d, st[0], st[1] - s * 0.02, s * 0.07, fill="rose", name="offering")
            d.path(hand_, fill=skin, stroke="ink", stroke_width=lw * 1.2)
    return fp


# ---------------------------------------------------------------------------------- sky
# For subjects outside the tradition (space, science, brands) see "Translating modern
# subjects" in SKILL.md: no gradients, compass circles, ellipse rings or tech glyphs.


def sun_face(d: Doc, x, y, r, name="sun", rays=16, tone: str = "turmeric", eye="almond", moustache=False):
    """Madhubani sun as a FACE that can carry a panel: face_frontal() features (two almond
    eyes with kohl, joined brows, bindi, long nose, red lips, rosy cheeks) on a ticked
    disc, a scalloped and dotted halo, alternating long red / short orange rays. tone =
    disc colour (vary it for a stacked triptych of suns); moustache=True for the
    'moustache-mark' sun some painters use."""
    lw = lw_for(r * 3)
    with d.group(name):
        with d.group("rays"):
            for i in range(rays):
                a = 360 * i / rays
                long_ = i % 2 == 1
                pts = [polar((x, y), r * 1.18, a - 180 / rays * 0.92), polar((x, y), r * (1.75 if long_ else 1.55), a),
                       polar((x, y), r * 1.18, a + 180 / rays * 0.92)]
                double_outline(d, pts, "vermilion" if long_ else "saffron", gap=r * 0.035, lw=lw)
        with d.group("halo"):
            n = 24
            sc = "M" + pt(polar((x, y), r * 1.06, 0))
            for i in range(n):
                sc += "Q" + pt(polar((x, y), r * 1.27, 360 * (i + 0.5) / n)) + " " + pt(polar((x, y), r * 1.06, 360 * (i + 1) / n))
            double_outline(d, sc + "Z", "rose", gap=r * 0.04, lw=lw)
            d.circle(x, y, r * 1.12, fill="none", stroke="ink", stroke_width=lw * 2.2, stroke_linecap="round",
                     stroke_dasharray=f"0.01 {fmt(r * 0.16)}")
        double_outline(d, circle_d((x, y), r), tone, gap=r * 0.07, lw=lw, ticks=True)
        face_frontal(d, x, y, r, name="face", eye=eye, outline=False, hair=False, moustache=moustache, lw=lw)


def moon(d: Doc, x, y, r, name="moon", fill="cream", band="turmeric"):
    """Crescent opening to the right, double-outlined with ticked band, small eye."""
    lw = lw_for(r * 3)
    a0, a1 = polar((x, y), r, -60), polar((x, y), r, 60)
    cd = f"M{pt(a0)}A{n1(r)} {n1(r)} 0 1 0 {pt(a1)}A{n1(r)} {n1(r)} 0 0 1 {pt(a0)}Z"
    with d.group(name):
        double_outline(d, cd, fill, band=band, gap=r * 0.09, lw=lw, ticks=True)
        d.ellipse(x - r * 0.55, y - r * 0.1, r * 0.13, r * 0.08, fill="cream", stroke="ink", stroke_width=lw)
        d.circle(x - r * 0.52, y - r * 0.1, r * 0.05, fill="ink")


def wobble_ring_pts(d: Doc, cx, cy, r, amt=0.012, n=None) -> List[Point]:
    """A hand-drawn loop (low-frequency wobble + slight squash), never a compass circle."""
    n = n or max(16, int(r * 0.18))
    p1, p2 = d.rng.uniform(0, 6.28), d.rng.uniform(0, 6.28)
    sq = d.rng.uniform(-amt, amt)
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        rr = r * (1 + amt * math.sin(2 * t + p1) + amt * 0.6 * math.sin(3 * t + p2))
        out.append((cx + rr * math.cos(t) * (1 + sq), cy + rr * math.sin(t) * (1 - sq)))
    return out


def orbit(d: Doc, cx, cy, r, band="cream", gap=3.0, lw=1.0, ticks=True, amt=0.012, name="orbit"):
    """Orbit as a Madhubani double line (ticked band), hand-wobbled, centre re-found by eye.
    Returns at(deg) -> point on this loop."""
    cx += d.rng.uniform(-0.01, 0.01) * r
    cy += d.rng.uniform(-0.01, 0.01) * r
    pts = wobble_ring_pts(d, cx, cy, r, amt)
    double_outline(d, smooth_d(pts, closed=True), None, band=band, gap=gap, lw=lw, ticks=ticks, name=name)
    n = len(pts)

    def at(deg):
        t = (deg % 360) / 360 * n
        i = int(t) % n
        f = t - int(t)
        a, b = pts[i], pts[(i + 1) % n]
        return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
    return at


def planet(d: Doc, x, y, r, fill="turmeric", band="cream", pattern="net", pattern_color="ink", ring=False,
           ring_fill="vermilion", ring_angle=-20, name="planet"):
    """Planet the Mithila way: a double-outlined disc (hand-wobbled) whose inside is a flat
    colour plus a pattern (hatch / net / dots / wave / scales / zigzag). ring=True adds the
    ringed planet's one cue: a double-outlined, ticked lens-shaped BAND laid across the disc
    and out past both sides - never an ellipse ring around a ball."""
    lw = lw_for(r * 3)
    pts = wobble_ring_pts(d, x, y, r, 0.025)
    with d.group(name):
        double_outline(d, smooth_d(pts, closed=True), fill, band=band, gap=max(2.0, r * 0.09), lw=lw)
        if pattern:
            ri = r * 0.8
            pattern_fill(d, smooth_d(wobble_ring_pts(d, x, y, ri, 0.02), closed=True), (x - ri, y - ri, x + ri, y + ri),
                         pattern, max(4.0, r * 0.2), pattern_color, lw * 0.8, angle=0, name=f"{name}-{pattern}")
        if ring:
            a = math.radians(ring_angle)
            L, hw = r * 1.8, r * 0.17
            ux, uy, vx, vy = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
            P = lambda u, v: (x + ux * u + vx * v, y + uy * u + vy * v)
            lens = (f"M{pt(P(-L, 0))}Q{pt(P(0, -hw * 2))} {pt(P(L, 0))}Q{pt(P(0, hw * 2))} {pt(P(-L, 0))}Z")
            double_outline(d, lens, ring_fill, band=band, gap=max(1.6, r * 0.05), lw=lw, ticks=True, name=f"{name}-band")
    return (x, y, r)


# ------------------------------------------------------------------ lamps and offerings
def diya(d: Doc, x, y, s, fill="saffron", band="cream", flame=True, glow=True, name="diya", facing=1):
    """Clay oil lamp (Diwali, Chhath, weddings, aarti). (x, y) = bottom centre of the bowl,
    s = bowl width. Mithila build: a shallow boat-shaped bowl with a pinched spout,
    double-outlined, a dotted band round the rim, the body in flat colour; an almond flame
    rising from the spout in three nested layers (turmeric / vermilion / ink wick line);
    glow=True adds a fan of short ink ticks round the flame (the painter's 'light')."""
    lw = max(1.0, s * 0.018)
    f = 1 if facing >= 0 else -1
    X = lambda u: x + u * s * f
    sx = X(0.42)  # spout tip
    with d.group(name):
        bowl = smooth_d([(X(-0.5), y - s * 0.22), (X(-0.3), y - s * 0.04), (X(0), y), (X(0.28), y - s * 0.06),
                         (sx, y - s * 0.26), (X(0.16), y - s * 0.2), (X(-0.2), y - s * 0.24)], True)
        double_outline(d, bowl, fill, band=band, gap=s * 0.05, lw=lw)
        rim = smooth_d([(X(-0.44), y - s * 0.19), (X(-0.1), y - s * 0.13), (X(0.26), y - s * 0.12)])
        d.path(rim, fill="none", stroke="ink", stroke_width=lw * 2.4, stroke_linecap="round",
               stroke_dasharray=f"0.01 {fmt(s * 0.07)}")
        if flame:
            fx, fy = sx - f * s * 0.04, y - s * 0.27
            h = s * 0.62
            if glow:  # one path for all the ticks
                r0, r1, cx, cy = h * 0.62, h * 0.86, fx, fy - h * 0.48
                g = ""
                for k in range(9):
                    a = math.radians(-90 + (k - 4) * 22)
                    g += "M" + pt((cx + r0 * math.cos(a), cy + r0 * math.sin(a))) + "L" + pt((cx + r1 * math.cos(a), cy + r1 * math.sin(a)))
                d.path(g, fill="none", stroke="ink", stroke_width=lw * 1.1, stroke_linecap="round")
            outer = smooth_d([(fx, fy - h), (fx + h * 0.24, fy - h * 0.42), (fx, fy), (fx - h * 0.24, fy - h * 0.42)], True)
            d.path(outer, fill="turmeric", stroke="ink", stroke_width=lw * 1.2)
            inner = smooth_d([(fx, fy - h * 0.72), (fx + h * 0.12, fy - h * 0.3), (fx, fy - h * 0.06), (fx - h * 0.12, fy - h * 0.3)], True)
            d.path(inner, fill="vermilion", stroke="ink", stroke_width=lw * 0.9)
            d.path("M" + pt((fx, fy - h * 0.05)) + "L" + pt((fx, fy - h * 0.34)), fill="none", stroke="ink",
                   stroke_width=lw, stroke_linecap="round")


def diya_row(d: Doc, x0, x1, y, s, fills=("saffron", "vermilion", "leaf", "rose", "indigo"), name="diya-row", lift=0.12):
    """A row of diyas between x0 and x1 on base line y (the Deepavali 'row of lamps'),
    colours cycling, every other lamp lifted a little so the row reads hand-placed."""
    n = max(1, int((x1 - x0) // (s * 1.35)))
    step = (x1 - x0) / n
    with d.group(name):
        for k in range(n):
            f = fills[k % len(fills)]
            ref = d.define(f"diya-{f}-{n1(s)}", lambda f=f: diya(d, 0, 0, s, fill=f, name="diya"), name=f"diya-{f}")
            d.use(ref, transform=f"translate({n1(x0 + step * (k + 0.5))} {n1(y - (k % 2) * s * lift)})")


def kalash(d: Doc, x, y, s, fill="saffron", topping=True, name="kalash"):
    """Ritual water pot in flat profile. (x, y) = middle of the foot, s = body width. topping=True adds
    the mango leaves and coconut; False leaves the mouth open for a stem to rise from it."""
    lw = max(1.0, s * 0.02)
    P = lambda a, b: (x + a * s, y + b * s)
    with d.group(name):
        if topping:
            for a in (-52, -26, 26, 52):
                p0 = P(0, -0.82)
                leaf(d, p0, polar(p0, s * 0.42, a - 90), s * 0.13, fill="leaf", lw=lw)
            double_outline(d, circle_d(P(0, -1.02), s * 0.17), "umber", gap=s * 0.02, lw=lw)
        body = smooth_d([P(-0.2, 0), P(-0.46, -0.2), P(-0.48, -0.44), P(-0.24, -0.66), P(0, -0.7), P(0.24, -0.66),
                         P(0.48, -0.44), P(0.46, -0.2), P(0.2, 0)], True)
        d.path(body, fill=fill)
        pattern_fill(d, poly_d([P(-0.5, -0.44), P(0.5, -0.44), P(0.5, -0.24), P(-0.5, -0.24)]),
                     bbox([P(-0.5, -0.44), P(0.5, -0.24)]), "zigzag", max(5, s * 0.1), "ink", lw, name="kalash-band")
        double_outline(d, body, None, gap=s * 0.03, lw=lw)
        double_outline(d, poly_d([P(-0.2, -0.66), P(-0.27, -0.82), P(0.27, -0.82), P(0.2, -0.66)]), "vermilion", band="turmeric",
                       gap=s * 0.03, lw=lw)


def soop(d: Doc, x, y, s, name="soop"):
    """Chhath offering: a woven bamboo winnowing tray seen from the side, heaped with bananas, a coconut,
    round thekua and two stalks of sugar cane. (x, y) = middle of its base, s = width."""
    lw = max(0.9, s * 0.012)
    P = lambda a, b: (x + a * s, y + b * s)
    with d.group(name):
        for a0, a1 in ((-0.22, -0.34), (0.2, 0.3)):
            p0, p1 = P(a0, -0.12), P(a1, -0.86)
            tube(d, "M" + pt(p0) + "L" + pt(p1), s * 0.045, "leaf", lw=lw)
            for t in (0.35, 0.65):
                q = lerp(p0, p1, t)
                d.line(q[0] - s * 0.03, q[1], q[0] + s * 0.03, q[1], stroke="ink", stroke_width=lw)
            for da in (-38, 34):
                leaf(d, p1, polar(p1, s * 0.24, -90 + da), s * 0.05, fill="leaf", veins=False, lw=lw)
        d.path(circle_d(P(0.02, -0.32), s * 0.15), fill="umber", stroke="ink", stroke_width=lw * 1.5)
        d.path("".join("M" + pt(P(0.02 + k * 0.05, -0.45)) + "Q" + pt(P(0.02 + k * 0.1, -0.32)) + " " + pt(P(0.02 + k * 0.05, -0.2)) for k in (-1, 0, 1)),
               fill="none", stroke="cream", stroke_width=lw)
        for k in range(4):                                       # a hand of bananas
            b = cubics_d([(P(-0.4 + k * 0.05, -0.13), P(-0.44 + k * 0.05, -0.3), P(-0.34 + k * 0.05, -0.4), P(-0.2 + k * 0.04, -0.42)),
                          (P(-0.2 + k * 0.04, -0.42), P(-0.28 + k * 0.05, -0.32), P(-0.3 + k * 0.05, -0.24), P(-0.29 + k * 0.05, -0.13))])
            d.path(b, fill="turmeric", stroke="ink", stroke_width=lw * 1.2)
        for px, py in ((0.24, -0.18), (0.36, -0.18), (0.3, -0.28)):   # thekua
            d.path(circle_d(P(px, py), s * 0.07), fill="saffron", stroke="ink", stroke_width=lw * 1.2)
            d.circle(*P(px, py), s * 0.02, fill="ink")
        tray = poly_d([P(-0.4, 0), P(-0.52, -0.16), P(0.52, -0.16), P(0.4, 0)])
        d.path(tray, fill="cream")
        pattern_fill(d, tray, bbox([P(-0.52, -0.16), P(0.52, 0)]), "net", max(4, s * 0.045), "umber", lw, name="weave")
        double_outline(d, tray, None, band="turmeric", gap=s * 0.018, lw=lw)


# ------------------------------------------------------------------------------ wedding
def purain(d: Doc, cx, cy, R, stem_top=None, stem_bottom=None, name="purain", wheel_fills=("rose", "vermilion", "saffron"),
           stem_fill="leaf", faces=True, kalash_base=True):
    """The Kohbar PURAIN (lotus pond): SIX lotus circles round a SEVENTH at the centre,
    threaded on one tall vertical stem (the masculine axis through the feminine lotus).
    (cx, cy) = centre wheel, R = distance to the six (the six sit at 0, 60, ... deg, so
    the stem passes between the top and bottom pairs). The stem rises from a root knot
    below to a side-view lotus above. Returns the stem's ends.
    faces=True puts a woman's face in every circle, as on painted Kohbar walls (frontal in the
    centre, profiles around it, no two neighbours alike); kalash_base=True stands the stem in a
    kalash instead of the plain root knot."""
    lw = max(1.2, R * 0.012)
    st = stem_top if stem_top is not None else cy - R * 2.0
    sb = stem_bottom if stem_bottom is not None else cy + R * 2.0
    with d.group(name):
        smp = sample_cubics([((cx, sb), (cx + R * 0.03, sb - (sb - st) * 0.33), (cx - R * 0.03, sb - (sb - st) * 0.66), (cx, st))], 16)
        L, Rr = ribbon(smp, lambda u: R * (0.075 - 0.025 * u))
        bark(d, L, Rr, fill=stem_fill, rings=8, lw=lw, pats=("dots", None), ring_band="turmeric", name="stem", taper_tip=False)
        with d.group("stalks"):
            for sg in (-1, 1):
                pc = (cx + sg * R * 0.62, sb - R * 0.32)
                q0 = (cx, sb - R * 0.15)
                sl, sr = ribbon(sample_cubics([(q0, lerp(q0, pc, .4), lerp(q0, pc, .7), pc)], 6), lambda u: R * 0.025)
                sd = ribbon_d(sl, sr)
                d.path(sd, fill=stem_fill)
                outline_only(d, sd, gap=lw * 1.4, lw=lw * 0.8)
                pad = circle_d(pc, R * 0.26)
                d.path(pad, fill="leaf")
                d.path("".join("M" + pt(pc) + "L" + pt(polar(pc, R * 0.26, 30 * j)) for j in range(12)), fill="none", stroke="cream", stroke_width=lw * 0.8)
                double_outline(d, pad, None, gap=lw * 1.6, lw=lw)
                bud = (cx + sg * R * 0.95, sb - R * 0.75)
                q0 = (cx, sb - R * 0.25)
                sl, sr = ribbon(sample_cubics([(q0, lerp(q0, bud, .3), (bud[0], bud[1] + R * 0.3), bud)], 6), lambda u: R * 0.02)
                sd = ribbon_d(sl, sr)
                d.path(sd, fill=stem_fill)
                outline_only(d, sd, gap=lw * 1.2, lw=lw * 0.8)
                lotus(d, bud[0], bud[1], R * 0.3, fill="vermilion" if sg < 0 else "rose", name="bud")
        for k in range(6):
            p = polar((cx, cy), R, 60 * k)
            fc = wheel_fills[k % len(wheel_fills)]
            wid = d.define(f"wheel-{n1(R)}-{fc}", lambda fc=fc: lotus_wheel(d, 0, 0, R * 0.4, fill=fc, lw=lw, name="lotus-wheel"),
                           name="lotus-wheel")
            d._tap("circle", (p[0], p[1], R * 0.42), dict(fill=fc))   # <use> is not recorded: tell the footprint
            d.use(wid, transform=f"translate({n1(p[0])} {n1(p[1])})")
        lotus_wheel(d, cx, cy, R * 0.56, fill=wheel_fills[0], center="vermilion", lw=lw, name="lotus-wheel-centre")
        if faces:
            with d.group("lotus-faces"):
                for k in range(6):
                    p = polar((cx, cy), R, 60 * k)
                    disc = circle_d(p, R * 0.215)
                    d.path(disc, fill="cream")
                    with d.group("face-in-lotus", clip_path=clip(d, disc, "lotus-disc")):
                        face_profile(d, p[0], p[1] + R * 0.02, R * 0.34, facing=1 if p[0] < cx else -1,
                                     eye=("fish", "almond", "lotus")[k % 3], nath=(True, "stud")[k % 2],
                                     earring=(True, "hoop", "stud")[k % 3], tikka=k % 2 == 0)
                d.path(circle_d((cx, cy), R * 0.325), fill="cream")
                face_frontal(d, cx, cy, R * 0.2, nath=True)
        lotus(d, cx, st + R * 0.05, R * 0.55, fill="rose", name="crown-lotus")
        if kalash_base:
            kalash(d, cx, sb + R * 0.42, R * 0.5, topping=False)
        else:
            with d.group("root"):
                rd = smooth_d([(cx - R * 0.35, sb + R * 0.05), (cx - R * 0.15, sb - R * 0.05), (cx, sb - R * 0.12), (cx + R * 0.15, sb - R * 0.05),
                               (cx + R * 0.35, sb + R * 0.05), (cx, sb + R * 0.12)], True)
                double_outline(d, rd, "saffron", gap=lw * 1.6, lw=lw)
    return (cx, st), (cx, sb)


def palanquin(d: Doc, x, y, s, facing=1, riders=("bride",), cloth="vermilion", roof="turmeric", bearers=True,
              bearer_kurtas=("leaf", "indigo"), name="palanquin"):
    """Wedding palanquin (doli) with its riders' faces at the window, carried on one pole. (x, y) =
    ground under the middle, s = bearer height; spans about 2.1 s with bearers. riders: any of
    'bride', 'groom'. The two bearers wear different clothes;
    give a second palanquin its own bearer_kurtas, cloth and roof so the pair is not a mirror copy."""
    lw = max(1.0, s * 0.005)
    T = aff(x, y, 0, s * facing, s)
    P = lambda a, b: T((a, b))
    with d.group(name):
        if bearers:
            man_figure(d, x - 0.82 * s * facing, y, s, facing=facing, headwear="paag", offering=None, dhoti="cream", kurta=bearer_kurtas[0],
                       chadar="vermilion" if bearer_kurtas[0] != "vermilion" else "leaf", name="bearer-back")
            man_figure(d, x + 0.78 * s * facing, y, s * 0.96, facing=facing, headwear="paag", offering=None, dhoti="turmeric",
                       kurta=bearer_kurtas[1], chadar="saffron", name="bearer-front")
        pole = smooth_d([P(-1.0, -0.77), P(-0.5, -0.82), P(0, -0.93), P(0.5, -0.82), P(1.0, -0.77)])
        tube(d, pole, s * 0.035, "umber", lw=lw)
        box = poly_d([P(-0.4, -0.66), P(0.4, -0.66), P(0.36, -0.2), P(-0.36, -0.2)])
        d.path(box, fill=cloth)
        low = poly_d([P(-0.39, -0.36), P(0.39, -0.36), P(0.36, -0.2), P(-0.36, -0.2)])
        d.path(low, fill="turmeric" if cloth != "turmeric" else "vermilion")
        pattern_fill(d, low, bbox([P(-0.4, -0.36), P(0.4, -0.2)]), "scales", max(6, s * 0.05), "ink", lw, name="box-scales")
        double_outline(d, box, None, band="cream", gap=s * 0.014, lw=lw)
        win = poly_d([P(-0.29, -0.65), P(0.29, -0.65), P(0.29, -0.385), P(-0.29, -0.385)])
        d.path(win, fill="cream")
        with d.group("riders", clip_path=clip(d, win, "window")):
            spots = [0.0] if len(riders) == 1 else [-0.14, 0.14]
            for k, who in enumerate(riders[:2]):
                c = P(spots[k], -0.5)
                f = facing if len(riders) == 1 else (facing if k == 0 else -facing)
                face_profile(d, c[0], c[1], s * 0.22, facing=f, male=who == "groom", headwear="paag" if who == "groom" else None, tikka=who == "bride", name=who)
        double_outline(d, win, None, band="turmeric", gap=s * 0.012, lw=lw)
        rf = runs_d([[P(-0.47, -0.65), P(-0.3, -0.8), P(0, -0.87), P(0.3, -0.8), P(0.47, -0.65)], [P(0.47, -0.65), P(-0.47, -0.65)]])
        d.path(rf, fill=roof)
        pattern_fill(d, rf, bbox([P(-0.47, -0.88), P(0.47, -0.64)]), "zigzag", max(6, s * 0.045), "ink", lw, name="roof-zigzag")
        double_outline(d, rf, None, band="cream", gap=s * 0.014, lw=lw)
        for k in range(9):                                        # tassels under the eave
            c = P(-0.42 + k * 0.105, -0.62)
            d.circle(c[0], c[1], s * 0.016, fill="leaf" if k % 2 else "vermilion", stroke="ink", stroke_width=lw)
        for a in (-0.3, 0.3):
            tube(d, "M" + pt(P(a, -0.2)) + "L" + pt(P(a, -0.13)), s * 0.03, "umber", lw=lw)


# ------------------------------------------------------------------------------ borders
BAND_KINDS = ("rule", "sawtooth", "singada", "checker", "hatch", "scallop", "vine", "dots", "chevron", "petals")


def _band(d: Doc, kind: str, L: float, T: float, cols: Sequence[str], lw: float):
    """Draw one band in local coords: x in [0, L], y in [0, T]. Repeats divide L exactly,
    and all repeats of a band are merged into one or two path elements."""
    c1, c2 = (list(cols) + ["vermilion", "turmeric"])[:2]
    d.rect(0, 0, L, T, fill=c2 if kind != "rule" else c1)
    if kind == "sawtooth":
        n = max(2, round(L / T))
        st = L / n
        d.path("".join(f"M{n1(i * st)} {n1(T)}L{n1((i + 0.5) * st)} 0L{n1((i + 1) * st)} {n1(T)}Z" for i in range(n)),
               fill=c1, stroke="ink", stroke_width=lw)
    elif kind == "singada":
        # water-chestnut triangles: alternating up / down in two colours, a dot in each
        n = max(2, round(L / (T * 1.15)))
        st = L / n
        d.path("".join(f"M{n1(i * st)} {n1(T)}L{n1((i + 0.5) * st)} 0L{n1((i + 1) * st)} {n1(T)}Z" for i in range(n)),
               fill=c1, stroke="ink", stroke_width=lw)
        dots = "".join(f"M{n1((i + 0.5) * st)} {n1(T * 0.64)}h.01" for i in range(n)) + "".join(f"M{n1((i + 1) * st)} {n1(T * 0.3)}h.01" for i in range(n - 1))
        d.path(dots, fill="none", stroke="ink", stroke_width=max(2.4, T * 0.22), stroke_linecap="round")
        d.path(dots, fill="none", stroke="cream", stroke_width=max(1.6, T * 0.15), stroke_linecap="round")
    elif kind == "checker":
        n = max(2, round(L / (T / 2)))
        st = L / n
        d.path("".join(f"M{n1(i * st)} {n1((i % 2) * T / 2)}h{n1(st)}v{n1(T / 2)}h{n1(-st)}Z" for i in range(n)),
               fill=c1, stroke="ink", stroke_width=lw * 0.8)
        d.path(f"M0 {n1(T / 2)}H{n1(L)}", fill="none", stroke="ink", stroke_width=lw * 0.8)
    elif kind == "chevron":
        n = max(2, round(L / (T * 0.9)))
        st = L / n
        for k, f in ((0, c1), (1, "cream")):
            o = k * T * 0.35
            pd = "M0 " + n1(T * 0.15 + o) + "".join(f"L{n1((i + 0.5) * st)} {n1(T * 0.5 + o)}L{n1((i + 1) * st)} {n1(T * 0.15 + o)}" for i in range(n))
            d.path(pd, fill="none", stroke="ink", stroke_width=lw * 3.2)
            d.path(pd, fill="none", stroke=f, stroke_width=lw * 1.4)
    elif kind == "hatch":
        # one dashed stroke = a row of ticks (instead of one subpath per tick)
        k = max(2.5, T * 0.16)
        d.path(f"M0 {n1(T / 2)}H{n1(L)}", fill="none", stroke="ink", stroke_width=T, stroke_linecap="butt",
               stroke_dasharray=f"{fmt(lw * 0.9)} {fmt(k - lw * 0.9)}")
    elif kind == "scallop":
        n = max(2, round(L / (T * 1.3)))
        st = L / n
        pd = f"M0 {n1(T)}" + "".join(f"C{n1(i * st)} {n1(-T * 0.1)} {n1((i + 1) * st)} {n1(-T * 0.1)} {n1((i + 1) * st)} {n1(T)}" for i in range(n))
        d.path(pd + "Z", fill=c1)
        outline_only(d, pd, gap=T * 0.1, lw=lw, closed=False)
        d.path("".join(f"M{n1((i + 0.5) * st)} {n1(T * 0.6)}h.01" for i in range(n)), fill="none", stroke="ink",
               stroke_width=T * 0.24, stroke_linecap="round")
    elif kind == "vine":
        n = max(2, round(L / (T * 1.6)))
        st = L / n
        A = T * 0.18
        d.path(f"M0 {n1(T / 2)}q{n1(st / 4)} {n1(-2 * A)} {n1(st / 2)} 0" + f"t{n1(st / 2)} 0" * (2 * n - 1), fill="none", stroke="ink", stroke_width=lw * 2)
        for i in range(n):
            for sg, off in ((-1, 0.25), (1, 0.75)):
                bx = (i + off) * st
                by = T / 2 + (-A if off == 0.25 else A)
                leaf(d, (bx, by), (bx + st * 0.28, by + sg * T * 0.32), T * 0.12, fill=c1, veins=False, lw=lw)
        d.path("".join(f"M{n1((i + 0.5) * st)} {n1(T / 2)}h.01" for i in range(n)), fill="none", stroke="ink",
               stroke_width=T * 0.14, stroke_linecap="round")
    elif kind == "dots":
        n = max(2, round(L / (T * 0.9)))
        st = L / n
        dd = "".join(f"M{n1((i + 0.5) * st)} {n1(T / 2)}h.01" for i in range(n))
        d.path(dd, fill="none", stroke="ink", stroke_width=T * 0.52 + 2 * lw, stroke_linecap="round")
        d.path(dd, fill="none", stroke=c1, stroke_width=T * 0.52, stroke_linecap="round")
        d.path(dd, fill="none", stroke="ink", stroke_width=T * 0.16, stroke_linecap="round")
    elif kind == "petals":
        n = max(2, round(L / (T * 0.7)))
        st = L / n
        for i in range(n):
            leaf(d, ((i + 0.05) * st, T * 0.9), ((i + 0.95) * st, T * 0.1), T * 0.16, fill=c1 if i % 2 else "cream", veins=False, lw=lw)
    d.path(f"M0 0H{n1(L)}M0 {n1(T)}H{n1(L)}", fill="none", stroke="ink", stroke_width=lw * 1.4)


def border_strip(d: Doc, x, y, length, bands, name="border-strip", lw=1.4):
    """Horizontal strip: bands = [(kind, thickness, (colour1, colour2)), ...] top to bottom."""
    with d.group(name, transform=f"translate({n1(x)} {n1(y)})"):
        yy = 0.0
        for i, (k, t, c) in enumerate(bands):
            with d.group(f"band-{i+1}-{k}", transform=f"translate(0 {n1(yy)})"):
                _band(d, k, length, t, c, lw)
            yy += t


def border_frame(d: Doc, x, y, w, h, bands, name="border", lw=1.4):
    """Rectangular multi-band border, outer band first. Each band is drawn on all four
    sides (strips rotated so the pattern faces inward); corners get an ink square with
    a dot-flower so pattern seams never show. Returns the inner rectangle (x, y, w, h)."""
    with d.group(name):
        o = 0.0
        for i, (k, t, c) in enumerate(bands):
            with d.group(f"band-{i+1}-{k}"):
                L_h = w - 2 * o - 2 * t
                L_v = h - 2 * o - 2 * t
                x0, y0 = x + o, y + o
                # opposite sides are identical: each strip is defined once and reused
                for tr, L in ((f"translate({n1(x0+t)} {n1(y0)})", L_h),
                              (f"translate({n1(x0+w-2*o-t)} {n1(y0+h-2*o)}) rotate(180)", L_h),
                              (f"translate({n1(x0)} {n1(y0+h-2*o-t)}) rotate(-90)", L_v),
                              (f"translate({n1(x0+w-2*o)} {n1(y0+t)}) rotate(90)", L_v)):
                    sid = d.define(f"band-{k}-{n1(L)}-{n1(t)}-{'.'.join(c)}-{n1(lw)}",
                                   lambda k=k, L=L, t=t, c=c: _band(d, k, L, t, c, lw), name=f"band-{k}")
                    d.use(sid, transform=tr)
                def corner(t=t, c=c):
                    d.rect(0, 0, t, t, fill=(list(c) + ["vermilion"])[0], stroke="ink", stroke_width=lw * 1.4)
                    if t > 10:
                        for k2 in range(4):
                            a = math.pi / 2 * k2 + math.pi / 4
                            d.circle(t / 2 + math.cos(a) * t * 0.2, t / 2 + math.sin(a) * t * 0.2, t * 0.12, fill="cream", stroke="ink", stroke_width=lw)
                        d.circle(t / 2, t / 2, t * 0.09, fill="ink")
                cid = d.define(f"corner-{n1(t)}-{'.'.join(c)}-{n1(lw)}", corner, name="corner")
                for cx, cy in ((x0, y0), (x0 + w - 2 * o - t, y0), (x0, y0 + h - 2 * o - t), (x0 + w - 2 * o - t, y0 + h - 2 * o - t)):
                    d.use(cid, transform=f"translate({n1(cx)} {n1(cy)})")
            o += t
        return (x + o, y + o, w - 2 * o, h - 2 * o)


def plate_frame(d: Doc, cx, cy, r, teeth=60, colors=("vermilion", "turmeric"), scallops=30, name="plate-frame",
                lw=1.6, ground: Optional[str] = None, scallop_fill="indigo") -> float:
    """Circular plate rim, outside in: zigzag teeth pointing outwards, ink rule, a ring
    of radial hatch ticks, then scallops whose bumps face the centre. `ground` paints
    the plate face. Returns the inner radius left for the medallion."""
    c1, c2 = colors
    t_out = r * 0.06
    with d.group(name):
        d.path(circle_d((cx, cy), r), fill=c2, stroke="ink", stroke_width=lw * 1.6)
        zz = ""
        for i in range(teeth):
            a0, a1, am = 360 * i / teeth, 360 * (i + 1) / teeth, 360 * (i + 0.5) / teeth
            zz += "M" + pt(polar((cx, cy), r - t_out, a0)) + "L" + pt(polar((cx, cy), r - lw, am)) + "L" + pt(polar((cx, cy), r - t_out, a1)) + "Z"
        d.path(zz, fill=c1, stroke="ink", stroke_width=lw)
        r1 = r - t_out
        r2 = r1 - r * 0.035
        d.path(circle_d((cx, cy), (r1 + r2) / 2), fill="none", stroke="ink", stroke_width=r1 - r2, stroke_linecap="butt",
               stroke_dasharray=f"{fmt(lw * 0.9)} {fmt(r * 0.011)}")
        d.path(circle_d((cx, cy), r1) + circle_d((cx, cy), r2), fill="none", stroke="ink", stroke_width=lw * 1.8)
        if ground:
            d.path(circle_d((cx, cy), r2), fill=ground)
        r3 = r2 - r * 0.075
        sc = "M" + pt(polar((cx, cy), r2, 0))
        for i in range(scallops):
            a0, a1 = 360 * i / scallops, 360 * (i + 1) / scallops
            k0 = polar((cx, cy), r3 - r * 0.015, a0 + 360 / scallops * 0.08)
            k1 = polar((cx, cy), r3 - r * 0.015, a1 - 360 / scallops * 0.08)
            sc += "C" + pt(k0) + " " + pt(k1) + " " + pt(polar((cx, cy), r2, a1))
        d.path(sc + "Z" + circle_d((cx, cy), r2), fill=scallop_fill, fill_rule="evenodd")
        outline_only(d, sc + "Z", band="turmeric", gap=r * 0.008, lw=lw * 0.8)
        dots = "".join("M" + pt(polar((cx, cy), r2 - r * 0.028, 360 * (i + 0.5) / scallops)) + "h.01" for i in range(scallops))
        d.path(dots, fill="none", stroke="cream", stroke_width=r * 0.018, stroke_linecap="round")
        d.path(circle_d((cx, cy), r2), fill="none", stroke="ink", stroke_width=lw * 1.8)
    return r3


# ------------------------------------------------------------------ small living things
LIFE_KINDS = ("fish", "bud", "flower", "bird")


def _flower_def(d: Doc, r: float, fill: str) -> str:
    return d.define(f"life-flower-{n1(r)}-{fill}", lambda: _rosette_body(d, 0, 0, r, 6, fill, "turmeric", max(0.9, r * 0.09)),
                    name="life-flower")


def _bird_def(d: Doc, L: float, fill: str) -> str:
    """Small bird in flight, built so it can't be mistaken for a fish: a round head with a
    pointed beak, a plump body, BOTH wings raised in a V above the back (double-outlined,
    with feather lines), and a forked tail. L = beak-to-tail length; faces +x."""
    def build():
        lw = max(0.9, L * 0.03)
        hx, hy, hr = L * 0.3, -L * 0.04, L * 0.12
        body = smooth_d([(L * 0.24, -L * 0.1), (L * 0.05, -L * 0.13), (-L * 0.22, -L * 0.05), (-L * 0.3, 0.0),
                         (-L * 0.18, L * 0.08), (L * 0.1, L * 0.09), (L * 0.26, L * 0.03)], True)
        tail = poly_d([(-L * 0.26, -L * 0.02), (-L * 0.52, -L * 0.14), (-L * 0.42, 0.0), (-L * 0.52, L * 0.12), (-L * 0.24, L * 0.04)])
        far = smooth_d([(L * 0.08, -L * 0.1), (L * 0.16, -L * 0.42), (L * 0.02, -L * 0.48), (-L * 0.06, -L * 0.12)], True)
        near = smooth_d([(L * 0.02, -L * 0.1), (-L * 0.08, -L * 0.5), (-L * 0.24, -L * 0.46), (-L * 0.14, -L * 0.08)], True)
        d.path(far, fill="turmeric", stroke="ink", stroke_width=lw)
        d.path(tail, fill="indigo" if fill != "indigo" else "leaf", stroke="ink", stroke_width=lw)
        d.path(body, fill=fill, stroke="ink", stroke_width=lw)
        d.circle(hx, hy, hr, fill=fill, stroke="ink", stroke_width=lw)
        d.path(poly_d([(hx + hr * 0.85, hy - hr * 0.3), (hx + hr * 2.1, hy + hr * 0.1), (hx + hr * 0.85, hy + hr * 0.4)]),
               fill="vermilion", stroke="ink", stroke_width=lw * 0.8)
        d.circle(hx + hr * 0.25, hy - hr * 0.15, hr * 0.42, fill="cream", stroke="ink", stroke_width=lw * 0.7)
        d.circle(hx + hr * 0.32, hy - hr * 0.15, hr * 0.2, fill="ink")
        d.path(near, fill="turmeric", stroke="ink", stroke_width=lw)
        d.path(f"M{n1(-L * 0.06)} {n1(-L * 0.14)}L{n1(-L * 0.12)} {n1(-L * 0.4)}M{n1(-L * 0.11)} {n1(-L * 0.13)}L{n1(-L * 0.19)} {n1(-L * 0.36)}",
               fill="none", stroke="ink", stroke_width=lw * 0.8)
    return d.define(f"life-bird-{n1(L)}-{fill}", build, name="life-bird")


def fill_life(d: Doc, reg, keepout: Sequence = (), size: float = 40, kinds: Sequence[str] = LIFE_KINDS,
              spacing: float = 2.4, colors: Sequence[str] = ("vermilion", "rose", "leaf", "saffron", "indigo"),
              name: str = "life", water_y: Optional[float] = None):
    """Fill the leftover ground of a dense MULTI-MOTIF panel with SMALL LIVING THINGS - the Mithila way of
    packing a sparse middle (Kohbar, tree of life, wedding panels). Places little fish, lotus
    buds, flowers and birds (kinds) about `spacing` x `size` apart in every free spot of reg,
    keeping clear of the main motifs (keepout: a Footprint from draw_behind, circles, rects),
    with varied size, tilt and colour so it reads painted, not tiled. Each kind is drawn once
    and placed with <use>, so a full panel costs a few KB.
    Not for single-hero pieces (labels, emblems, one big fish): there, keep the ground calm.
    Choose kinds that belong where they land: fish and buds near water, birds and flowers in
    the sky - call it once per zone with its own kinds (a fish next to the moon reads wrong).
    water_y does the zoning in one call: birds and flowers above that line, fish and buds below.
    size ~3-4% of the panel's short side reads as living things; smaller reads as confetti.
    Call it in the ground step of draw_behind, AFTER the field (net/water/leaves):
        M.draw_behind(d, motifs, lambda fp: (M.field(d, "net", reg, keepout=[fp]),
                                             M.fill_life(d, reg, keepout=[fp], size=36)))"""
    dd, box, inside = _region_geom(reg)
    spots = [p for p in _scatter(d, inside, box, keepout, size * spacing, size * 0.75, jitter=0.3)
             if box[0] + size * 0.6 < p[0] < box[2] - size * 0.6 and box[1] + size * 0.5 < p[1] < box[3] - size * 0.5]  # clear of the border
    with d.group(name):
        for k, (px, py) in enumerate(spots):
            here = kinds
            if water_y is not None:
                here = [q for q in kinds if q in (("fish", "bud") if py > water_y else ("bird", "flower"))] or kinds
            kind = here[(k * 7 + int(px * 0.13) + int(py * 0.07)) % len(here)]
            c = colors[(k * 3 + int(px * 0.05)) % len(colors)]
            sz = size * d.rng.uniform(0.85, 1.15)
            a = d.rng.uniform(-25, 25)
            if kind == "fish":
                ref = mini_fish_def(d, round(size * 1.1), body=c, tail="indigo" if c != "indigo" else "turmeric")
                a += 180 if d.rng.random() < 0.5 else 0
            elif kind == "bud":
                ref = lotus_bud_def(d, round(size * 0.9), fill=c if c in ("rose", "vermilion") else "rose")
                a *= 0.4
            elif kind == "flower":
                ref = _flower_def(d, round(size * 0.32), c if c != "leaf" else "rose")
            else:
                ref = _bird_def(d, round(size * 1.1), c)
                a *= 0.5
            sc = sz / size
            flip = -1 if (kind in ("fish", "bird") and d.rng.random() < 0.5) else 1
            d.use(ref, transform=f"translate({n1(px)} {n1(py)}) rotate({n1(a)}) scale({fmt(round(sc * flip, 2))} {fmt(round(sc, 2))})")
    return len(spots)
