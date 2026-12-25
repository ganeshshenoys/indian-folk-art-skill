"""warli.py - Warli visual-grammar primitives (Maharashtra / Gujarat tribal wall art).

Everything is drawn in one off-white "rice paste" colour on a red-ochre or mud-brown
ground, from circles, triangles, lines and dots only. See references/warli.md for the
rules these helpers encode.

Conventions
- Every helper takes the Doc first and draws into its current group.
- `s` is the motif's own body unit, so equal `s` is not equal size: scale animals from the
  people in the scene with animal_s("goat", person_s).
- For people, (x, y) is the waist, where the two triangles meet; pass on=<ground y> to
  stand a figure on something instead. A standing figure is about 1.4 * s tall.
- `color` is the paint and `ground` the wall colour behind it. Scene helpers all accept
  `ground`; only those that cut marks out of the paint use it.
- facing=1 looks right, facing=-1 mirrors.

Sections: ground and borders, people, dances, animals, trees and land, crops, village,
ritual and festival, sky.
"""
from __future__ import annotations

import math
from typing import List, Optional, Sequence

from svgkit import Doc, Point, fmt, rot

# Palette tokens. Traditional: rice-paste white on geru (red ochre) over a cow-dung
# and mud plaster. Keep to ONE ground + ONE paint colour per piece.
PALETTE = {
    "ochre": "#8E3B1F",      # geru / red-ochre wall (default ground)
    "mud": "#6A4329",        # cow-dung + mud plaster brown
    "earth": "#A4552F",      # lighter terracotta (for tiles / UI cards)
    "paste": "#F3EBDD",      # rice-paste off-white (the only paint colour)
    "paste_shade": "#E3D6C1",# 2nd-tier white for distant / background motifs
    # contemporary grounds (still ONE paint colour on top)
    "kohl": "#221B17",       # cloth dyed near-black (108 of 238 pieces tagged Black)
    "indigo": "#24365A",     # indigo / cobalt cloth (Dilip Bahotha's blue series)
}
WEIGHT = 1.0  # global stroke multiplier; set_weight(1.6-2.0) for icons read at 24-48 px


def set_weight(k: float = 1.0):
    """Thicken (or thin) every Warli stroke. Icons shown at 24-48 px need ~1.6-2.0: at
    the default a limb that is 3 px on a 240 px tile is 0.6 px at 48 px and vanishes."""
    global WEIGHT
    WEIGHT = k


# ---------------------------------------------------------------------- drawing helpers
def _sw(s: float) -> float:
    """Stroke width for a figure of scale s: chunky like a chewed-bamboo brush."""
    return max(1.2, s * 0.045 * WEIGHT)


def _f1(v: float) -> str:
    """Number for path data: 1 decimal, trailing zeros stripped."""
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _pd(pts: Sequence[Point], close: bool = False) -> str:
    """Path data at 1 dp (smaller files; plenty for brush marks)."""
    d = "M" + " ".join(f"{_f1(x)} {_f1(y)}" for x, y in pts)
    return d + ("Z" if close else "")


def _quad(a: Point, c: Point, b: Point) -> str:
    """Path data for one brush curve from a to b, pulled towards c."""
    return f"M{_f1(a[0])} {_f1(a[1])}Q{_f1(c[0])} {_f1(c[1])} {_f1(b[0])} {_f1(b[1])}"


def _brush(color: str, width: float) -> dict:
    """Attributes of an unfilled brush stroke with round caps and joins."""
    return dict(stroke=color, stroke_width=width, stroke_linecap="round", stroke_linejoin="round", fill="none")


def _place(x: float, y: float, facing: int = 1, angle: float = 0) -> str:
    """Transform that puts a motif drawn around 0,0 at (x, y), turned and mirrored."""
    tf = f"translate({_f1(x)} {_f1(y)})"
    if angle:
        tf += f" rotate({_f1(angle)})"
    if facing < 0:
        tf += " scale(-1 1)"
    return tf


def _dir(a: float) -> Point:
    """Unit vector for a limb angle: 0 = straight down, +90 = forward, 180 = up, -90 = back."""
    r = math.radians(a)
    return (math.sin(r), math.cos(r))


def _ik(sh: Point, tgt: Point, l1: float, l2: float, bend: float = 1) -> Point:
    """Two-bone reach: elbow/knee position so a limb from `sh` ends at `tgt`."""
    dx, dy = tgt[0] - sh[0], tgt[1] - sh[1]
    dist = max(1e-6, min(math.hypot(dx, dy), (l1 + l2) * 0.999))
    a = math.atan2(dy, dx)
    c = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
    b = math.acos(max(-1, min(1, c)))
    return (sh[0] + l1 * math.cos(a + bend * b), sh[1] + l1 * math.sin(a + bend * b))


def _wobble_ring(d: Doc, cx, cy, r, amt=0.015, n=None, squash=None):
    """Points of a hand-drawn closed loop: low-frequency wobble (+ a touch of squash), so
    it reads as a line drawn by eye with a stick, not a compass circle."""
    rng = d.rng
    n = n or max(28, int(r * 0.45))
    p1, p2, p3 = (rng.uniform(0, 6.28) for _ in range(3))
    a1, a2 = rng.uniform(0.5, 1) * amt, rng.uniform(0.3, 0.7) * amt
    sq = squash if squash is not None else rng.uniform(-amt, amt) * 1.5
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        rr = r * (1 + a1 * math.sin(2 * t + p1) + a2 * math.sin(3 * t + p2) + amt * 0.25 * math.sin(7 * t + p3))
        pts.append((cx + rr * math.cos(t) * (1 + sq), cy + rr * math.sin(t) * (1 - sq)))
    return pts


# ------------------------------------------------------------------- ground and borders
def background(d: Doc, tone: str = "ochre", texture="auto", clear=None):
    """Flat ground plus a few very faint plaster blotches so a big wall piece doesn't read
    as a flat UI colour. texture='auto' (default) turns them on only for canvases at least
    700 px on the short side (scenes, heroes); at app/UI sizes (empty states, cards, icons) they read as
    stains, so they stay off. Pass True/False to force. clear=(x, y, w, h) keeps a copy
    zone free of blotches so a headline sits on a clean ground."""
    if texture == "auto":
        texture = min(d.w, d.h) >= 700
    with d.group("background"):
        d.rect(0, 0, d.w, d.h, fill=tone)
        if texture:
            for _ in range(int(d.w * d.h / 14000)):
                x, y = d.rng.uniform(0, d.w), d.rng.uniform(0, d.h)
                if clear and clear[0] - 40 <= x <= clear[0] + clear[2] + 40 and clear[1] - 30 <= y <= clear[1] + clear[3] + 30:
                    continue
                d.ellipse(x, y, d.rng.uniform(10, 46), d.rng.uniform(6, 24),
                          fill="#000000", opacity=round(d.rng.uniform(0.012, 0.03), 3))


def frame(d: Doc, inset: float, color="paste", name="frame"):
    """Thin double rule with a dotted line between: the common modern Warli frame."""
    with d.group(name):
        sw = max(1.5, d.w * 0.003)
        for k, ins in enumerate((inset, inset + sw * 6)):
            d.rect(ins, ins, d.w - 2 * ins, d.h - 2 * ins, fill="none", stroke=color, stroke_width=sw if k == 0 else sw * 0.7)
        m = inset + sw * 3
        d.rect(m, m, d.w - 2 * m, d.h - 2 * m, fill="none", stroke=color, stroke_width=sw * 1.1,
               stroke_dasharray=f"0.01 {fmt(sw*3)}", stroke_linecap="round")


def border_dots(d: Doc, x0, y0, x1, y1, gap, r, color="paste", name="border-dots"):
    with d.group(name):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(L / gap))
        for i in range(n + 1):
            t = i / n
            d.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, fill=color)


def border_zigzag(d: Doc, x0, y, x1, h, step, color="paste", sw=2, name="border-zigzag"):
    pts = []
    x, up = x0, True
    while x <= x1 + 0.01:
        pts.append((x, y - h / 2 if up else y + h / 2))
        x += step / 2
        up = not up
    d.poly(pts, close=False, fill="none", stroke=color, stroke_width=sw, stroke_linejoin="round", id=d.uid(name))


def border_sawtooth(d: Doc, x0, y, x1, h, step, color="paste", name="border-sawtooth"):
    with d.group(name):
        x = x0
        while x + step <= x1 + 0.01:
            d.poly([(x, y), (x + step, y), (x + step / 2, y - h)], fill=color)
            x += step


# ------------------------------------------------------------------------------- people
# Neighbours never share the same arm/leg pair, torsos tilt 0-70 degrees for work, and
# props carry the story (see the pose library in references/warli.md).
# Angles are absolute, in a facing-right frame (mirror with facing=-1).
#   fa / ba = front / back arm  (upper, fore) or ("to", x, y[, bend]) hand target in units of s
#   fl / bl = front / back leg  (thigh, shin)
#   tilt    = lean of the upper body about the waist (+ = forward)
POSES = {
    "stand":      dict(fa=(28, 8), ba=(-28, -8), fl=(10, 6), bl=(-10, -6), toe="out"),
    "walk":       dict(fa=(40, 75), ba=(-38, -15), fl=(32, 6), bl=(-30, -12)),
    "stride":     dict(fa=(55, 95), ba=(-50, -25), fl=(42, 12), bl=(-42, -22), tilt=6),
    "joy":        dict(fa=(140, 175), ba=(-140, -175), fl=(70, 5), bl=(-12, -6), toe="out"),
    "dance":      dict(fa=(110, 160), ba=(-70, -125), fl=(24, 40), bl=(-38, -4), toe="out"),
    "dance_hop":  dict(fa=(95, 140), ba=(-95, -140), fl=(80, -5), bl=(-8, -4), toe="out"),
    "dance_dip":  dict(fa=(70, 110), ba=(-120, -160), fl=(45, -10), bl=(-45, 10), toe="out", tilt=-8),
    "wave":       dict(fa=(155, 190), ba=(-30, -5), fl=(14, 4), bl=(-14, -4), toe="out"),
    "reap":       dict(fa=(25, 10), ba=(-70, -35), fl=(30, -6), bl=(-26, -20), tilt=58),
    "reap_low":   dict(fa=(5, -15), ba=(-30, 10), fl=(40, -8), bl=(-30, -24), tilt=72),
    "transplant": dict(fa=(8, 0), ba=(-6, 8), fl=(28, 2), bl=(-28, -2), tilt=76, toe="out"),
    "sow":        dict(fa=(80, 120), ba=(-35, 30), fl=(34, 8), bl=(-30, -14), tilt=18),
    "carry_head": dict(fa=("to", 0.05, -0.68), ba=(-40, 10), fl=(28, 4), bl=(-26, -10)),
    "carry_both": dict(fa=("to", 0.07, -0.68), ba=("to", -0.07, -0.68, -1), fl=(26, 4), bl=(-24, -10)),
    "akimbo_pot": dict(fa=("to", 0.05, -0.68), ba=("to", -0.15, -0.12, 1), fl=(30, 4), bl=(-28, -10)),
    "hip_child":  dict(fa=(35, 70), ba=("to", -0.26, -0.18, 1), fl=(26, 4), bl=(-24, -10)),
    "kavad":      dict(fa=("to", 0.3, -0.42), ba=(-40, -10), fl=(36, 8), bl=(-34, -16), tilt=4),
    "herd":       dict(fa=(90, 8), ba=(-90, -8), fl=(36, 8), bl=(-34, -16)),
    "plough":     dict(fa=("to", 0.5, -0.12), ba=(-150, -120), fl=(42, 10), bl=(-40, -26), tilt=24),
    "drive":      dict(fa=(70, 105), ba=(-155, -175), fl=(34, 6), bl=(-30, -14), tilt=8),
    "drum":       dict(fa=("to", 0.32, -0.12), ba=(-150, 170), fl=(30, 50), bl=(-30, -6), toe="out"),
    "tarpa":      dict(fa=("to", 0.34, -0.2), ba=("to", 0.2, -0.3, 1), fl=(28, 46), bl=(-26, -4), tilt=-10),
    "archer":     dict(fa=(92, 92), ba=("to", 0.04, -0.5, 1), fl=(44, 10), bl=(-48, -40), tilt=4),
    "cast_net":   dict(fa=(70, 45), ba=(50, 25), fl=(26, 4), bl=(-24, -8), tilt=22),
    "climb_side": dict(fa=("to", 0.3, -0.5), ba=("to", 0.3, -0.2, 1), fl=(95, 10), bl=(60, -20), tilt=-4),
    "climb":      dict(fa=(150, 110), ba=(-150, -110), fl=(70, -20), bl=(-70, 20), toe="out"),
    "squat_cook": dict(fa=(70, 100), ba=(30, 70), fl=(85, -15), bl=(70, -35), tilt=24),
    "drive_seat": dict(fa=(70, 105), ba=(-160, -175), fl=(90, 4), bl=(80, -4), tilt=6),
    "sit":        dict(fa=(40, 80), ba=(-20, 10), fl=(90, 4), bl=(80, -4)),
    # seated on the ground: hips on the floor, one knee up, the other leg stretched out
    "sit_ground": dict(fa=("to", 0.3, -0.02), ba=(-34, -12), fl=(97, 86), bl=(125, 20), tilt=6),
    "talk":       dict(fa=(60, 120), ba=(-30, -6), fl=(14, 6), bl=(-14, -6)),
}
_L_ARM, _L_FORE, _L_THIGH, _L_SHIN = 0.24, 0.24, 0.2, 0.2
ARM_FLOW = True      # arms as one smooth brush curve through the elbow (painted), not a stiff kinked line
WAIST_OVERLAP = 0.035  # torso and pelvis triangles cross a little at the waist, as painted


def person(d: Doc, x: float, y: float, s: float, pose="stand", sex: str = "m", facing: int = 1,
           prop: Optional[str] = None, angle: float = 0, vary: float = 0, color: str = "paste",
           name: Optional[str] = None, wobble: float = 0.0, on: Optional[float] = None, **over):
    """Parametric Warli human. (x, y) = waist (the point where the two triangles meet).

    on      y of the ground, seat or path under the figure. When given it replaces y, and the
            lowest part of the pose (feet, or hips for sit_ground) rests exactly on it.
            Prefer it to y whenever the figure stands, walks or sits on something.

    pose    a POSES key or a dict of the same fields; **over overrides single fields
            (e.g. tilt=40, fa=(30, 10)). vary=deg adds hand-made scatter to every joint.
            Arms are drawn as one flowing curve through the elbow (flow=False for a
            kinked line); torso and pelvis triangles overlap slightly at the waist
            (overlap=0 for tips that just touch).
    prop    'pot' 'pots' 'basket' 'sheaf' 'firewood' 'sickle' 'stick' 'whip' 'kavad'
            'herd_stick' 'drum' 'tarpa' 'bow' 'child' 'pot_hand' 'diya' 'maur' (the
            groom's wedding crown; weddings only). Combine with '+'.
    Returns a dict of world points: head, hand_f, hand_b, foot_f, foot_b, top (head top).
    """
    P = dict(POSES[pose] if isinstance(pose, str) else pose)
    P.update(over)
    rng = d.rng
    f = 1 if facing >= 0 else -1
    tilt = P.get("tilt", 0) + (rng.uniform(-vary, vary) * 0.5 if vary else 0)
    sh, hip, tor, pel = (0.21, 0.15, 0.44, 0.30) if sex == "m" else (0.16, 0.22, 0.40, 0.33)
    sw = _sw(s)
    if on is not None:
        low = pel
        for key in ("fl", "bl"):
            kn_y = pel + _dir(P[key][0])[1] * _L_THIGH
            low = max(low, kn_y, kn_y + _dir(P[key][1])[1] * _L_SHIN)
        y = on - low * s - sw / 2

    def J(a):  # jitter an angle spec
        if not vary or a[0] == "to":
            return a
        return tuple(v + rng.uniform(-vary, vary) for v in a)

    def T(p):  # upper-body point (units) -> tilted
        return rot(p, tilt)

    def W(p):  # units, facing-right -> px in figure group
        return (p[0] * f * s, p[1] * s)

    def jit(pts):
        return d.jitter(pts, wobble) if wobble else pts  # pts are in body units (W() scales by s)

    pts = {}
    props = set((prop or "").split("+")) - {""}
    tf = []
    if x or y:
        tf.append(f"translate({_f1(x)} {_f1(y)})")
    if angle:
        tf.append(f"rotate({_f1(angle)})")
    st = _brush(color, sw)
    with d.group(name or ("woman" if sex == "f" else "man"), transform=" ".join(tf) or None):
        # legs
        for side, key in ((1, "fl"), (-1, "bl")):
            hp = (side * hip * 0.55, pel)
            th, sn = J(P[key])
            kn = (hp[0] + _dir(th)[0] * _L_THIGH, hp[1] + _dir(th)[1] * _L_THIGH)
            ft = (kn[0] + _dir(sn)[0] * _L_SHIN, kn[1] + _dir(sn)[1] * _L_SHIN)
            tx = 0.07 * (side if P.get("toe") == "out" else 1)
            pts["foot_f" if side > 0 else "foot_b"] = ft
            d.path(_pd([W(q) for q in jit([hp, kn, ft, (ft[0] + tx, ft[1])])]), **st)
        # pelvis + torso
        ov = P.get("overlap", WAIST_OVERLAP)
        d.path(_pd([W(q) for q in jit([(0, -ov), (-hip, pel), (hip, pel)])], True), fill=color)
        d.path(_pd([W(q) for q in jit([T((-sh, -tor)), T((sh, -tor)), (0, ov)])], True), fill=color)
        # arms
        for side, key in ((1, "fa"), (-1, "ba")):
            s0 = T((side * sh * 0.92, -tor + 0.02))
            spec = P[key]
            if spec[0] == "to":
                tgt = (spec[1], spec[2]) if P.get("hands_world") else T((spec[1], spec[2]))
                bend = spec[3] if len(spec) > 3 else -side
                el = _ik(s0, tgt, _L_ARM, _L_FORE, bend)
                hd = tgt
            else:
                u, fo = J(spec)
                el = (s0[0] + _dir(u)[0] * _L_ARM, s0[1] + _dir(u)[1] * _L_ARM)
                hd = (el[0] + _dir(fo)[0] * _L_FORE, el[1] + _dir(fo)[1] * _L_FORE)
            pts["hand_f" if side > 0 else "hand_b"] = hd
            pts["elbow_f" if side > 0 else "elbow_b"] = el
            if P.get("flow", ARM_FLOW):
                # quadratic whose control point makes the curve pass through the elbow:
                # the arm reads as one flowing stroke of the brush
                a, e, h = (W(q) for q in jit([s0, el, hd]))
                c = (2 * e[0] - (a[0] + h[0]) / 2, 2 * e[1] - (a[1] + h[1]) / 2)
                d.path(_quad(a, c, h), **st)
            else:
                d.path(_pd([W(q) for q in jit([s0, el, hd])]), **st)
        # head (+ bun at the back for women)
        hc = T((0, -tor - 0.17))
        pts["head"] = hc
        top = T((0, -tor - 0.29))
        pts["top"] = top
        d.circle(*W(hc), 0.12 * s, fill=color)
        if sex == "f":
            on_head = props & {"pot", "pots", "basket", "sheaf", "firewood"}
            b = T((-0.12, -tor - 0.12)) if on_head else T((-0.12, -tor - 0.21))
            d.circle(*W(b), 0.055 * s, fill=color)
        _props(d, props, pts, T, W, s, sw, st, color, tor, f)
    # world coordinates of key points
    out = {}
    for k, p in pts.items():
        q = W(p)
        if angle:
            q = rot(q, angle)
        out[k] = (x + q[0], y + q[1])
    return out


def _props(d, props, pts, T, W, s, sw, st, color, tor, f):
    hf, hb, top = pts["hand_f"], pts["hand_b"], pts["top"]
    if "pot" in props or "pots" in props:
        r = 0.15
        cy = top[1] - r * 0.8
        d.path(_pot_d(*W((top[0], top[1] + 0.01)), r * s), fill=color)
        if "pots" in props:
            d.path(_pot_d(*W((top[0], cy - r * 0.95)), r * 0.75 * s), fill=color)
    if "basket" in props:
        c = (top[0], top[1] - 0.06)
        x0, x1 = W((c[0] - 0.26, c[1])), W((c[0] + 0.26, c[1]))
        lo = W((c[0], c[1] + 0.02))
        d.path(f"M{_f1(x0[0])} {_f1(x0[1] - 0.1 * s)}Q{_f1(lo[0])} {_f1(lo[1] + 0.12 * s)} {_f1(x1[0])} {_f1(x1[1] - 0.1 * s)}Z",
               fill=color)
        for k in (-0.12, 0, 0.12):  # heaped produce
            d.circle(*W((c[0] + k, c[1] - 0.12)), 0.06 * s, fill=color)
    if "sheaf" in props:
        b = (top[0], top[1] - 0.02)
        for k in range(-3, 4):
            e = (b[0] + k * 0.07, b[1] - 0.42 + abs(k) * 0.03)
            d.path(_pd([W(b), W(e)]), **dict(st, stroke_width=sw * 0.8))
            d.circle(*W(e), 0.03 * s, fill=color)
        d.path(_pd([W((b[0] - 0.09, b[1] - 0.12)), W((b[0] + 0.09, b[1] - 0.12))]), **dict(st, stroke_width=sw * 1.4))
    if "firewood" in props:
        for k in range(4):
            yy = top[1] - 0.03 - k * 0.045
            d.path(_pd([W((top[0] - 0.34, yy + 0.02 * (k % 2))), W((top[0] + 0.36, yy))]), **dict(st, stroke_width=sw * 0.9))
    if "sickle" in props:
        a, b = W(hf), W((hf[0] + 0.03, hf[1] + 0.1))
        d.path(_pd([a, b]), **st)
        c = W((hf[0] + 0.2, hf[1] + 0.02))
        d.path(f"M{_f1(b[0])} {_f1(b[1])}Q{_f1(c[0])} {_f1(b[1] + 0.06 * s)} {_f1(c[0])} {_f1(c[1] - 0.08 * s)}", **st)
    if "stick" in props:
        d.path(_pd([W((hf[0] - 0.04, hf[1] - 0.28)), W((hf[0] + 0.06, hf[1] + 0.5))]), **st)
    if "whip" in props:
        a, b = W(hb), W((hb[0] + 0.2, hb[1] - 0.36))
        d.path(_pd([a, b]), **st)
        c = W((hb[0] + 0.62, hb[1] - 0.3))
        d.path(f"M{_f1(b[0])} {_f1(b[1])}Q{_f1(b[0] + f * 0.25 * s)} {_f1(b[1] - 0.12 * s)} {_f1(c[0])} {_f1(c[1])}",
               **dict(st, stroke_width=sw * 0.6))
    if "kavad" in props:
        p0, p1 = T((-0.55, -tor - 0.06)), T((0.62, -tor - 0.1))
        d.path(_pd([W(p0), W(p1)]), **dict(st, stroke_width=sw * 1.1))
        for p in (p0, p1):  # a load hanging from each end
            a, b = (p[0], p[1] + 0.02), (p[0], p[1] + 0.16)
            d.path(_pd([W(a), W(b)]), **dict(st, stroke_width=sw * 0.6))
            d.path(_pd([W((b[0] - 0.11, b[1])), W((b[0] + 0.11, b[1])), W((b[0] + 0.07, b[1] + 0.2)),
                        W((b[0] - 0.07, b[1] + 0.2))], True), fill=color)
    if "herd_stick" in props:
        y_ = -tor - 0.02
        d.path(_pd([W(T((-0.62, y_))), W(T((0.62, y_)))]), **dict(st, stroke_width=sw * 1.1))
    if "drum" in props:
        c = T((0.1, -0.12))
        L, H = 0.24, 0.1
        a, b = W((c[0] - L, c[1])), W((c[0] + L, c[1]))
        d.path(_pd([W((c[0] - L, c[1] - H)), W((c[0] + L, c[1] - H)), W((c[0] + L, c[1] + H)),
                    W((c[0] - L, c[1] + H))], True), fill=color, stroke=color, stroke_width=sw * 0.6,
               stroke_linejoin="round")
        for k in (-1, 1):
            e = W((c[0] + k * (L + 0.03), c[1]))
            d.ellipse(e[0], e[1], 0.035 * s, H * 1.15 * s, fill=color)
        d.path(_pd([W(hb), W((hb[0] + 0.12, hb[1] + 0.18))]), **st)  # drum stick
    if "tarpa" in props:
        m = T((0.1, -tor - 0.12))
        g = T((0.66, -tor + 0.38))
        c1 = T((0.5, -tor - 0.2))
        wm, wg, wc = W(m), W(g), W(c1)
        d.path(_quad(wm, wc, wg),
               **dict(st, stroke_width=sw * 1.5))
        d.circle(wg[0], wg[1], 0.12 * s, fill=color)  # gourd
        bell = W(T((0.74, -tor + 0.5)))
        d.ellipse(bell[0], bell[1], 0.1 * s, 0.05 * s, fill=color,
                  transform=f"rotate({_f1(f * 35)} {_f1(bell[0])} {_f1(bell[1])})")
    if "bow" in props:
        c = hf
        tp, bt = (c[0] - 0.08, c[1] - 0.36), (c[0] - 0.08, c[1] + 0.36)
        mid = W((c[0] + 0.12, c[1]))
        a, b = W(tp), W(bt)
        d.path(f"M{_f1(a[0])} {_f1(a[1])}Q{_f1(mid[0] + f * 0.12 * s)} {_f1(mid[1])} {_f1(b[0])} {_f1(b[1])}", **st)
        d.path(_pd([a, W(hb), b]), **dict(st, stroke_width=sw * 0.45))
        tip = W((c[0] + 0.3, c[1] - 0.02))
        d.path(_pd([W(hb), tip]), **dict(st, stroke_width=sw * 0.7))
        d.path(_pd([W((c[0] + 0.22, c[1] - 0.07)), tip, W((c[0] + 0.22, c[1] + 0.04))]), **dict(st, stroke_width=sw * 0.7))
    if "child" in props:
        c = (hb[0] - 0.02, hb[1] - 0.04)
        k = 0.38
        d.path(_pd([W((c[0], c[1])), W((c[0] - 0.12 * k * 2, c[1] - 0.3 * k * 2)), W((c[0] + 0.12 * k * 2, c[1] - 0.3 * k * 2))], True),
               fill=color)
        d.path(_pd([W(c), W((c[0] - 0.1, c[1] + 0.12)), W((c[0] + 0.1, c[1] + 0.12))], True), fill=color)
        d.circle(*W((c[0], c[1] - 0.32)), 0.08 * s, fill=color)
    if "pot_hand" in props:
        d.path(_pot_d(*W((hb[0], hb[1] + 0.2)), 0.11 * s), fill=color)
    if "maur" in props:  # tall banded wedding crown with tassels beside the face
        T0 = lambda a, b: W((top[0] + a, top[1] + b))
        d.path(_pd([T0(-0.13, 0.05), T0(0.13, 0.05), T0(0, -0.36)], True), fill=color)
        for k in (-1, 0, 1):
            e = T0(k * 0.09, -0.4 + abs(k) * 0.07)
            d.path(_pd([T0(0, -0.3), e]), **dict(st, stroke_width=sw * 0.6))
            d.circle(e[0], e[1], 0.028 * s, fill=color)
        for k in (-1, 1):
            d.path(_pd([T0(k * 0.15, 0.06), T0(k * 0.17, 0.24)]), **dict(st, stroke_width=sw * 0.6))
    if "diya" in props:  # a lamp held up on the forward palm
        c = W((hf[0], hf[1] - 0.02))
        _diya_marks(d, c[0], c[1], 0.26 * s, color)


def _pot_d(cx: float, top: float, r: float) -> str:
    """Round water pot (handa) whose base sits at y=top (the top of the head)."""
    cy = top - r * 0.85
    return (f"M{fmt(cx - r*0.3)} {fmt(cy - r*0.85)} h{fmt(r*0.6)} v{fmt(r*0.2)} "
            f"A{fmt(r)} {fmt(r*0.9)} 0 1 1 {fmt(cx - r*0.3)} {fmt(cy - r*0.65)} Z")


def pose_names() -> List[str]:
    return list(POSES)


# ------------------------------------------------------------------------------- dances
def _dancer_defs(d: Doc, s, gap, color):
    """Eight linked dancers (2 sexes x 4 hop poses), hands meeting neighbours `gap` apart."""
    variants = []
    cycle = ["stand", "dance_hop", "dance", "dance_dip"]
    for sex in ("m", "f"):
        for k, pz in enumerate(cycle):
            P = dict(POSES[pz])
            P["fa"] = ("to", gap / s * 0.5, -0.4, -1)
            P["ba"] = ("to", -gap / s * 0.5, -0.4, 1)
            P["tilt"] = 0
            def build(P=P, sex=sex):
                person(d, 0, 0, s, pose=P, sex=sex, color=color, name="dancer")
            variants.append(d.define(f"dancer-{sex}-{k}-{_f1(s)}-{_f1(gap)}-{color}", build, f"dancer-{sex}"))
    return variants


def _pick_dancer(variants, i: int) -> str:
    """Def id for the i-th dancer in a chain: sexes alternate, neighbours differ in pose."""
    return variants[(i % 2) * 4 + (i // 2 + (i * 7) % 3) % 4]


def tarpa_spiral(d: Doc, cx, cy, r0, r1, s, pitch=None, gap=None, color="paste", ground="mud",
                 name="tarpa-spiral", musicians=True, turns_dir=1):
    """Tarpa dance as the study pieces paint it: ONE continuous spiral line of dancers, linked
    hand to hand, heads out, winding in to a small clearing where the tarpa player (and a
    drummer) stand. Dancers come from 8 defs (sex x hop cycle) placed with <use>, so 300+
    dancers stay light; neighbours never repeat a pose."""
    pitch = pitch or s * 1.6
    gap = gap or s * 0.92
    b = pitch / (2 * math.pi)
    variants = _dancer_defs(d, s, gap, color)
    with d.group(name):
        th = r0 / b
        acc = 0
        i = 0
        prev = None
        with d.group("dancers"):
            while True:
                r = b * th
                if r > r1:
                    break
                x, y = cx + r * math.cos(turns_dir * th), cy + r * math.sin(turns_dir * th)
                if prev is not None:
                    acc += math.hypot(x - prev[0], y - prev[1])
                prev = (x, y)
                if acc >= gap or i == 0:
                    acc = 0
                    ang = math.degrees(turns_dir * th) + 90
                    v = _pick_dancer(variants, i)
                    d.use(v, transform=f"translate({_f1(x)} {_f1(y)}) rotate({_f1(ang)})")
                    i += 1
                th += 0.6 / max(r, 1)
        if musicians:
            with d.group("musicians"):
                ms = min(s * 1.7, r0 * 0.5)
                person(d, cx - 0.32 * r0, cy + 0.12 * r0, ms, pose="tarpa", prop="tarpa", name="tarpakar")
                person(d, cx + 0.42 * r0, cy + 0.16 * r0, ms * 0.85, pose="drum", prop="drum", facing=-1, name="drummer")
    return i


def dance_ring(d: Doc, cx, cy, R, s, color="paste", gap=None, wobble=0.012, heads="out", name="dance-ring",
               arc=None):
    """One closed ring of linked dancers around a centre (sun, tree, fire, chauk): heads out,
    sexes alternate, hop-cycle legs, radius wobbles slightly. arc=(deg0, deg1) draws only a
    chain along that arc (a line of dancers travelling a path). Returns the dancer count."""
    gap = gap or s * 0.92
    n = max(6, int(round(2 * math.pi * R / gap)))
    n -= n % 2
    gap = 2 * math.pi * R / n
    v = _dancer_defs(d, s, gap, color)
    pts = _wobble_ring(d, cx, cy, R, wobble, n=n)
    if arc:
        a0, a1 = arc
        def inside(p):
            a = math.degrees(math.atan2(p[1] - cy, p[0] - cx)) % 360
            return (a - a0) % 360 <= (a1 - a0) % 360
        pts = [p for p in pts if inside(p)]
    with d.group(name):
        for i, (x, y) in enumerate(pts):
            th = math.atan2(y - cy, x - cx)
            ang = math.degrees(th) + (90 if heads == "out" else -90)
            d.use(_pick_dancer(v, i), transform=f"translate({_f1(x)} {_f1(y)}) rotate({_f1(ang)})")
    return len(pts)


# ------------------------------------------------------------------------------ animals
# Every quadruped is two triangles meeting mid-body (wide ends at shoulder and haunch).
# Species are told apart by neck, head, horns, tail, legs and bulk - see references/warli.md.
def _qlegs(d, pts_list, st):
    for pts in pts_list:
        d.path(_pd(pts), **st)


def bullock(d: Doc, x, y, s, color="paste", name="bullock", facing=1, gait="walk", hump=True,
            head="low", tail="hang", yoke=False):
    """Draught ox / bullock. (x, y) = belly point; hooves at about y + 0.5*s. Size against people with animal_s("bullock", person_s).
    Heavy front triangle (deep chest) with a hump at the withers, short thick neck carried
    forward and low, blunt muzzle, dewlap, short crescent horns, tasselled tail that hangs.
    hump=False gives a cow (lighter, no hump). gait: 'walk' | 'stand' | 'pull' (head lower,
    legs braced)."""
    sw = _sw(s) * 1.15
    st = _brush(color, sw)
    k = 1 if hump else 0.85   # cow is lighter in the chest
    lowr = 0.06 if head == "low" else -0.06
    if gait == "pull":
        lowr += 0.05
    tf = _place(x, y, facing)
    with d.group(name, transform=tf):
        S = lambda p: (p[0] * s, p[1] * s)
        hind = [(-0.5, -0.22), (-0.47, 0.13), (0.02, -0.02)]
        front = [(0.46, -0.3 * k), (0.5, 0.2 * k), (0.02, -0.02)]
        d.path(_pd([S(p) for p in hind], True), fill=color)
        d.path(_pd([S(p) for p in front], True), fill=color)
        if hump:  # hump rises out of the front triangle's top edge (one silhouette)
            a, b, c = S((0.17, -0.115)), S((0.33, -0.52)), S((0.5, -0.29))
            d.path(f"M{_f1(a[0])} {_f1(a[1])}Q{_f1(b[0])} {_f1(b[1])} {_f1(c[0])} {_f1(c[1])}L{_f1(0.46*s)} {_f1(-0.3*s)}Z",
                   fill=color)
        # neck + head as one filled silhouette, forward and low
        nk = [(0.42, -0.27 * k), (0.68, -0.15 + lowr), (0.76, -0.12 + lowr), (0.86, 0.06 + lowr),
              (0.8, 0.12 + lowr), (0.66, 0.07 + lowr), (0.5, 0.1 * k)]
        d.path(_pd([S(p) for p in nk], True), fill=color)
        # dewlap
        d.path(_pd([S((0.5, 0.08 * k)), S((0.64, 0.05 + lowr)), S((0.55, 0.2 * k + 0.02))], True), fill=color)
        # short crescent horns splaying out from the poll (a lyre), + ear pointing back
        poll = (0.7, -0.14 + lowr)
        for (bx, cx_, cy_, ex, ey) in ((-0.03, -0.14, -0.04, -0.1, -0.2), (0.03, 0.15, -0.03, 0.12, -0.19)):
            a = S((poll[0] + bx, poll[1]))
            c = S((poll[0] + cx_, poll[1] + cy_))
            e = S((poll[0] + ex, poll[1] + ey))
            d.path(_quad(a, c, e), **dict(st, stroke_width=sw * 1.15))
        ea = S((poll[0] - 0.06, poll[1] + 0.04))
        d.path(_pd([ea, S((poll[0] - 0.2, poll[1] + 0.0)), S((poll[0] - 0.1, poll[1] + 0.09))], True), fill=color)
        # legs: sturdy, short; hind hock bends back
        if gait == "stand":
            legs = [[(0.4, 0.15), (0.41, 0.5), (0.47, 0.5)], [(0.3, 0.12), (0.3, 0.5), (0.36, 0.5)],
                    [(-0.42, 0.1), (-0.47, 0.3), (-0.42, 0.5), (-0.36, 0.5)], [(-0.32, 0.08), (-0.36, 0.3), (-0.3, 0.5), (-0.24, 0.5)]]
        elif gait == "pull":
            legs = [[(0.42, 0.15), (0.56, 0.36), (0.6, 0.5), (0.66, 0.5)], [(0.3, 0.12), (0.32, 0.32), (0.26, 0.5), (0.32, 0.5)],
                    [(-0.42, 0.1), (-0.5, 0.28), (-0.6, 0.5), (-0.54, 0.5)], [(-0.32, 0.08), (-0.3, 0.3), (-0.36, 0.5), (-0.3, 0.5)]]
        else:
            legs = [[(0.42, 0.15), (0.5, 0.34), (0.5, 0.5), (0.56, 0.5)], [(0.3, 0.12), (0.26, 0.32), (0.22, 0.5), (0.28, 0.5)],
                    [(-0.42, 0.1), (-0.52, 0.3), (-0.46, 0.5), (-0.4, 0.5)], [(-0.32, 0.08), (-0.3, 0.3), (-0.22, 0.5), (-0.16, 0.5)]]
        _qlegs(d, [[S(p) for p in L] for L in legs], st)
        # tail: hangs with a tassel (cattle), not flicked up (goat/deer)
        if tail == "hang":
            a, c, e = S((-0.5, -0.2)), S((-0.64, -0.05)), S((-0.6, 0.3))
        else:
            a, c, e = S((-0.5, -0.2)), S((-0.72, -0.2)), S((-0.76, 0.06))
        d.path(_quad(a, c, e), **dict(st, stroke_width=sw * 0.7))
        d.ellipse(e[0], e[1] + 0.05 * s, 0.035 * s, 0.075 * s, fill=color)  # tassel
        if yoke:  # the yoke bar sits on the neck just ahead of the hump
            a, b = S((0.5, -0.5)), S((0.5, 0.02))
            d.path(_pd([a, b]), **dict(st, stroke_width=sw * 1.3))


def cow(d: Doc, x, y, s, color="paste", name="cow", facing=1, calf=True):
    """Gaaye Mata: like the bullock but no hump, lighter chest; optional calf suckling.
    With the calf the group spans about 2.2*s - size with animal_s("cow", person_s)."""
    bullock(d, x, y, s, color=color, name=name, facing=facing, gait="stand", hump=False, head="up")
    if calf:
        f = 1 if facing >= 0 else -1
        goat(d, x - f * 1.02 * s, y + 0.27 * s, s * 0.42, color=color, name="calf", facing=facing, horns=False, kind="calf")


def horse(d: Doc, x, y, s, color="paste", name="horse", facing=1, gait="walk", rider=None, person_s=None,
          pose="drive_seat"):
    """Horse, with the bull the commonest animal on Warli walls. (x, y) = belly point, hooves at
    about y + 0.62*s. Told apart from deer and bullock by a thick ARCHED neck with a comb mane,
    a long wedge head hanging forward, and a full tail of loose strokes.
    rider = None | 'm' | 'f' | 'groom' (wears the maur: weddings only); person_s is the
    scene's person scale (default s / 1.15). gait: 'walk' | 'stand' | 'prance'."""
    sw = _sw(s)
    st = _brush(color, sw)
    tf = _place(x, y, facing)
    with d.group(name + ("-and-rider" if rider else "")):
        with d.group(name, transform=tf):
            S = lambda p: (p[0] * s, p[1] * s)
            d.path(_pd([S(p) for p in [(-0.54, -0.25), (-0.5, 0.13), (0.03, -0.04)]], True), fill=color)
            d.path(_pd([S(p) for p in [(0.5, -0.27), (0.5, 0.14), (-0.03, -0.04)]], True), fill=color)
            q = [S(p) for p in [(0.3, -0.2), (0.44, -0.62), (0.66, -0.78), (0.76, -0.66), (0.66, -0.52), (0.5, 0.02)]]
            # neck: thick at the chest, arched along the crest
            d.path(f"M{_f1(q[0][0])} {_f1(q[0][1])}Q{_f1(q[1][0])} {_f1(q[1][1])} {_f1(q[2][0])} {_f1(q[2][1])}"
                   f"L{_f1(q[3][0])} {_f1(q[3][1])}Q{_f1(q[4][0])} {_f1(q[4][1])} {_f1(q[5][0])} {_f1(q[5][1])}Z", fill=color)
            d.path(_pd([S(p) for p in [(0.62, -0.79), (0.78, -0.73), (1.0, -0.47), (0.93, -0.4), (0.68, -0.58)]], True), fill=color)
            for ex in (0.64, 0.71):                                    # pricked ears
                d.path(_pd([S((ex - 0.03, -0.77)), S((ex + 0.01, -0.92)), S((ex + 0.05, -0.75))], True), fill=color)
            mane = ""
            for k in range(8):
                t = k / 7
                a, c, b = (0.3, -0.2), (0.44, -0.62), (0.64, -0.79)
                px = (1 - t) ** 2 * a[0] + 2 * t * (1 - t) * c[0] + t * t * b[0]
                py = (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * c[1] + t * t * b[1]
                p0, p1 = S((px, py)), S((px - 0.13 + 0.03 * t, py - 0.03 - 0.07 * t))
                mane += f"M{_f1(p0[0])} {_f1(p0[1])}L{_f1(p1[0])} {_f1(p1[1])}"
            d.path(mane, **dict(st, stroke_width=sw * 0.75))
            for k in range(4):                                         # loose tail
                a, c, e = S((-0.53, -0.23)), S((-0.74 - 0.03 * k, -0.24 + 0.05 * k)), S((-0.8 + 0.06 * k, 0.26 + 0.05 * k))
                d.path(_quad(a, c, e), **dict(st, stroke_width=sw * 0.75))
            hind = [[(-0.45, 0.1), (-0.54, 0.34), (-0.48, 0.62), (-0.42, 0.62)], [(-0.36, 0.06), (-0.32, 0.36), (-0.24, 0.62), (-0.18, 0.62)]]
            fore = {"walk": [[(0.45, 0.1), (0.6, 0.32), (0.55, 0.58), (0.61, 0.58)], [(0.35, 0.07), (0.32, 0.36), (0.28, 0.62), (0.34, 0.62)]],
                    "stand": [[(0.44, 0.1), (0.44, 0.62), (0.5, 0.62)], [(0.34, 0.07), (0.34, 0.62), (0.4, 0.62)]],
                    "prance": [[(0.45, 0.1), (0.72, 0.16), (0.68, 0.38), (0.74, 0.4)], [(0.35, 0.07), (0.36, 0.36), (0.32, 0.62), (0.38, 0.62)]]}[gait]
            _qlegs(d, [[S(p) for p in L] for L in hind + fore], st)
            if rider:                                                  # rein from the muzzle to the hand
                a, c, e = S((0.9, -0.5)), S((0.62, -0.3)), S((0.36, -0.42))
                d.path(_quad(a, c, e), **dict(st, stroke_width=sw * 0.6))
        if rider:
            ps = person_s or s / 1.15
            f = 1 if facing >= 0 else -1
            seat = y - 0.16 * s
            hand = ((0.36 * s) / ps, (-0.42 * s - (seat - 0.3 * ps - y)) / ps)
            person(d, x, seat - 0.3 * ps, ps, pose=pose, sex="f" if rider == "f" else "m", facing=f, color=color,
                   prop="maur" if rider == "groom" else None, name="groom" if rider == "groom" else "rider",
                   fa=("to", hand[0], hand[1]), ba=(-35, 35), hands_world=True, fl=(38, -14), bl=(30, -22), tilt=0)


def goat(d: Doc, x, y, s, color="paste", name="goat", facing=1, horns=True, kind="goat"):
    """Small: short neck held up, small head, horns curving BACK, a beard tick, stub tail UP.
    kind='calf' drops the beard and horns (use for calves)."""
    sw = _sw(s) * 1.1
    st = _brush(color, sw)
    tf = _place(x, y, facing)
    with d.group(name, transform=tf):
        S = lambda p: (p[0] * s, p[1] * s)
        d.path(_pd([S(p) for p in [(-0.45, -0.2), (-0.42, 0.1), (0.02, -0.04)]], True), fill=color)
        d.path(_pd([S(p) for p in [(0.42, -0.22), (0.44, 0.1), (0.02, -0.04)]], True), fill=color)
        d.path(_pd([S(p) for p in [(0.34, -0.2), (0.52, -0.5), (0.6, -0.46), (0.46, -0.12)]], True), fill=color)
        d.path(_pd([S(p) for p in [(0.5, -0.52), (0.74, -0.42), (0.58, -0.4)]], True), fill=color)
        if horns and kind == "goat":
            a, c, e = S((0.53, -0.53)), S((0.46, -0.74)), S((0.32, -0.7))
            d.path(_quad(a, c, e), **st)
            d.path(_pd([S((0.66, -0.42)), S((0.66, -0.3))]), **dict(st, stroke_width=sw * 0.7))  # beard
        for L in ([(0.36, 0.08), (0.42, 0.3), (0.38, 0.5)], [(0.26, 0.06), (0.22, 0.3), (0.26, 0.5)],
                  [(-0.36, 0.06), (-0.44, 0.28), (-0.38, 0.5)], [(-0.26, 0.04), (-0.24, 0.28), (-0.18, 0.5)]):
            d.path(_pd([S(p) for p in L]), **st)
        d.path(_pd([S((-0.44, -0.18)), S((-0.52, -0.36))]), **st)  # stub tail, up


def dog(d: Doc, x, y, s, color="paste", name="dog", facing=1, run=True):
    """Pointed muzzle, pricked ears, tail CURLED up over the back, busy legs."""
    sw = _sw(s) * 1.1
    st = _brush(color, sw)
    tf = _place(x, y, facing)
    with d.group(name, transform=tf):
        S = lambda p: (p[0] * s, p[1] * s)
        d.path(_pd([S(p) for p in [(-0.45, -0.18), (-0.42, 0.06), (0.02, -0.05)]], True), fill=color)
        d.path(_pd([S(p) for p in [(0.4, -0.2), (0.42, 0.08), (0.02, -0.05)]], True), fill=color)
        d.path(_pd([S(p) for p in [(0.34, -0.18), (0.5, -0.36), (0.78, -0.3), (0.52, -0.2)]], True), fill=color)
        d.path(_pd([S(p) for p in [(0.46, -0.32), (0.5, -0.5), (0.56, -0.34)]], True), fill=color)  # ear
        a, c, e = S((-0.44, -0.16)), S((-0.62, -0.62)), S((-0.3, -0.42))
        d.path(_quad(a, c, e), **st)
        legs = ([(0.36, 0.05), (0.6, 0.26), (0.66, 0.36)], [(0.26, 0.04), (0.36, 0.3), (0.3, 0.42)],
                [(-0.36, 0.04), (-0.58, 0.22), (-0.7, 0.3)], [(-0.26, 0.02), (-0.3, 0.26), (-0.2, 0.4)]) if run else \
               ([(0.36, 0.05), (0.38, 0.42)], [(0.26, 0.04), (0.24, 0.42)], [(-0.36, 0.04), (-0.4, 0.42)], [(-0.26, 0.02), (-0.24, 0.42)])
        for L in legs:
            d.path(_pd([S(p) for p in L]), **st)


def deer(d: Doc, x, y, s, color="paste", name="deer", facing=1, leap=False, horns="antler"):
    """Long thin neck held HIGH, small head, long thin legs; horns='antler' (branched) or
    'buck' (long swept-back blackbuck spirals); tail short and flicked up. leap=True folds
    the forelegs and stretches the hind legs (the springing deer of the forest scenes)."""
    sw = _sw(s)
    st = _brush(color, sw)
    tf = _place(x, y, facing)
    with d.group(name, transform=tf):
        S = lambda p: (p[0] * s, p[1] * s)
        d.path(_pd([S(p) for p in [(-0.5, -0.24), (-0.5, 0.08), (0.0, -0.06)]], True), fill=color)
        d.path(_pd([S(p) for p in [(0.48, -0.26), (0.5, 0.08), (0.0, -0.06)]], True), fill=color)
        d.path(_pd([S((0.46, -0.2)), S((0.66, -0.62))]), **dict(st, stroke_width=sw * 1.6))  # long neck
        d.path(_pd([S(p) for p in [(0.6, -0.7), (0.86, -0.58), (0.66, -0.56)]], True), fill=color)
        if horns == "buck":
            for dx in (0.0, 0.05):
                a, c, e = S((0.64 + dx, -0.7)), S((0.62 + dx, -1.0)), S((0.4 + dx, -1.02))
                d.path(_quad(a, c, e), **st)
        else:
            for side in (-1, 1):
                d.path(_pd([S((0.66, -0.7)), S((0.66 + side * 0.1, -0.92)), S((0.66 + side * 0.2, -0.98))]), **st)
                d.path(_pd([S((0.66 + side * 0.1, -0.92)), S((0.66 + side * 0.02, -1.04))]), **st)
        if leap:
            legs = ([(0.42, 0.04), (0.66, 0.08), (0.58, 0.24)], [(0.34, 0.04), (0.6, 0.16), (0.5, 0.3)],
                    [(-0.44, 0.04), (-0.66, 0.26), (-0.86, 0.34)], [(-0.36, 0.04), (-0.58, 0.3), (-0.76, 0.42)])
        else:
            legs = ([(0.42, 0.06), (0.46, 0.34), (0.44, 0.6)], [(0.34, 0.06), (0.3, 0.34), (0.34, 0.6)],
                    [(-0.44, 0.06), (-0.5, 0.34), (-0.46, 0.6)], [(-0.36, 0.06), (-0.34, 0.34), (-0.4, 0.6)])
        for L in legs:
            d.path(_pd([S(p) for p in L]), **st)
        d.path(_pd([S((-0.5, -0.22)), S((-0.6, -0.36))]), **st)


def peacock(d: Doc, x, y, s, color="paste", name="peacock", facing=1, display=False):
    """Peacock. (x, y) = feet, s = body height to the crest. Two small triangles for the body, one
    thin S-neck, three crest dots; the train is long strokes, each ending in a ringed eye.
    display=False trails it behind and down, display=True raises it as a fan."""
    sw = _sw(s) * 0.9
    st = _brush(color, sw)
    tf = _place(x, y, facing)
    with d.group(name, transform=tf):
        S = lambda a, b: (a * s, b * s)
        n = 11 if display else 7
        for k in range(n):
            t = k / (n - 1)
            if display:
                a = math.radians(-196 + 212 * t)
                L = 0.92 + 0.05 * (k % 2)
                e = S(-0.06 + math.cos(a) * L, -0.34 + math.sin(a) * L)
                c = S(-0.06 + math.cos(a) * L * 0.5, -0.36 + math.sin(a) * L * 0.55)
            else:
                e = S(-1.25 + 0.05 * k + 0.1 * (k % 2), -0.42 + 0.075 * k)
                c = S(-0.6, -0.56 + 0.06 * k)
            o = S(-0.12, -0.34)
            d.path(_quad(o, c, e), **dict(st, stroke_width=sw * 0.6))
            d.circle(e[0], e[1], s * 0.052, fill="none", stroke=color, stroke_width=sw * 0.55)
            d.circle(e[0], e[1], s * 0.02, fill=color)
        d.path(_pd([S(-0.26, -0.42), S(-0.2, -0.22), S(0.06, -0.33)], True), fill=color)
        d.path(_pd([S(0.24, -0.48), S(0.2, -0.22), S(0.0, -0.33)], True), fill=color)
        a, b, c, e = S(0.18, -0.38), S(0.36, -0.54), S(0.12, -0.7), S(0.26, -0.86)
        d.path(f"M{_f1(a[0])} {_f1(a[1])}C{_f1(b[0])} {_f1(b[1])} {_f1(c[0])} {_f1(c[1])} {_f1(e[0])} {_f1(e[1])}", **dict(st, stroke_width=sw * 1.7))
        d.circle(*S(0.28, -0.87), 0.055 * s, fill=color)
        d.path(_pd([S(0.32, -0.9), S(0.44, -0.85), S(0.32, -0.84)], True), fill=color)
        for k in (-1, 0, 1):
            p, q = S(0.27, -0.91), S(0.25 + k * 0.06, -1.02)
            d.path(_pd([p, q]), **dict(st, stroke_width=sw * 0.5))
            d.circle(q[0], q[1], s * 0.018, fill=color)
        for lx in (-0.04, 0.08):
            d.path(_pd([S(lx, -0.27), S(lx + 0.03, -0.12), S(lx - 0.01, 0), S(lx + 0.08, 0)]), **dict(st, stroke_width=sw * 0.75))


def bird_comb(d: Doc, x, y, s, color="paste", name=None, facing=1, angle=0):
    """Flying bird as painted on the walls: slim body with a stretched neck and beak, two
    wings raised in a V, each a panel of parallel comb strokes, and a fan tail.
    One def per size; place many with rotation and facing for a flock. name= gives this bird
    its own layer id."""
    sw = max(1.0, s * 0.045)

    def build():
        st = dict(stroke=color, stroke_width=sw, stroke_linecap="round", fill="none")
        # body + neck + head + beak, one filled silhouette
        d.path(_pd([(-0.42 * s, 0.02 * s), (-0.1 * s, -0.07 * s), (0.22 * s, -0.05 * s), (0.42 * s, -0.2 * s),
                    (0.5 * s, -0.2 * s), (0.62 * s, -0.17 * s), (0.5 * s, -0.14 * s), (0.26 * s, 0.03 * s),
                    (-0.1 * s, 0.07 * s)], True), fill=color)
        d.path(_pd([(-0.38 * s, 0.02 * s), (-0.66 * s, -0.12 * s), (-0.6 * s, 0.03 * s), (-0.66 * s, 0.17 * s)], True),
               fill=color)
        # wings: two fans of feathers radiating from the shoulder - one swept up and back,
        # one swept down and back (the spread, side-on bird of the study pieces)
        root = (0.04 * s, -0.04 * s)
        for (a0, a1, L0, L1) in ((-172, -112, 0.66, 0.42), (-78, -48, 0.4, 0.28)):
            n = 6
            segs = []
            for k in range(n):
                t = k / (n - 1)
                a = math.radians(a0 + (a1 - a0) * t)
                L = (L0 + (L1 - L0) * t) * s
                bx = root[0] - t * 0.14 * s
                segs.append(f"M{_f1(bx)} {_f1(root[1])}l{_f1(math.sin(a) * L)} {_f1(math.cos(a) * L)}")
            d.path("".join(segs), **st)
    ref = d.define(f"bird-comb-{color}-{_f1(s)}", build, "bird-comb")
    d.use(ref, transform=_place(x, y, facing, angle), id=d.uid(name) if name else None)


def fish(d: Doc, x, y, s, color="paste", angle=0, facing=1):
    """Leaf-shaped fish with a fork tail and an eye dot in ground colour. One def per size."""
    def build():
        d.path(f"M{_f1(-0.5*s)} 0Q0 {_f1(-0.32*s)} {_f1(0.5*s)} 0Q0 {_f1(0.32*s)} {_f1(-0.5*s)} 0Z", fill=color)
        d.path(_pd([(-0.42 * s, 0), (-0.72 * s, -0.2 * s), (-0.64 * s, 0), (-0.72 * s, 0.2 * s)], True), fill=color)
    ref = d.define(f"fish-{color}-{_f1(s)}", build, "fish")
    tf = _place(x, y, facing, angle)
    d.use(ref, transform=tf)


def squirrel(d: Doc, x, y, s, color="paste", angle=-70, name="squirrel"):
    """Climbing squirrel: teardrop body, round head, a big bushy tail (filled plume curling
    back over the body). Lay it along a trunk with angle ~ -70..-110."""
    with d.group(name, transform=f"translate({_f1(x)} {_f1(y)}) rotate({_f1(angle)})"):
        d.path(f"M{_f1(-0.3*s)} 0Q0 {_f1(-0.22*s)} {_f1(0.36*s)} {_f1(-0.04*s)}Q0 {_f1(0.16*s)} {_f1(-0.3*s)} 0Z", fill=color)
        d.circle(0.38 * s, -0.06 * s, 0.09 * s, fill=color)
        d.path(f"M{_f1(-0.26*s)} {_f1(-0.02*s)}C{_f1(-0.7*s)} {_f1(-0.1*s)} {_f1(-0.62*s)} {_f1(-0.62*s)} {_f1(-0.22*s)} {_f1(-0.46*s)}"
               f"C{_f1(-0.42*s)} {_f1(-0.4*s)} {_f1(-0.46*s)} {_f1(-0.14*s)} {_f1(-0.16*s)} {_f1(-0.08*s)}Z", fill=color)
        for lx in (0.18, -0.12):
            d.path(_pd([(lx * s, 0.06 * s), ((lx + 0.06) * s, 0.2 * s)]), stroke=color, stroke_width=0.05 * s,
                   stroke_linecap="round", fill="none")


def snake(d: Doc, x, y, length, waves=3, amp=None, color="paste", name="snake", facing=1, angle=0):
    """Snake: one winding line that thins towards the tail, a triangle head and a forked tongue, with
    dots riding in the bends. (x, y) = middle. Fills long gaps beside paths and trees."""
    amp = amp or length * 0.09
    n = waves * 8
    pts = [(-length / 2 + length * k / n, math.sin(k / 8 * math.tau) * amp * (0.55 + 0.45 * k / n)) for k in range(n + 1)]
    tf = _place(x, y, facing, angle)
    w0 = max(1.6, length * 0.03 * WEIGHT)
    with d.group(name, transform=tf):
        left, right = [], []
        for k, p in enumerate(pts):
            a, b = pts[max(0, k - 1)], pts[min(n, k + 1)]
            L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
            nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
            hw = w0 * (0.15 + 0.35 * min(1, k / n * 1.6))
            left.append((p[0] + nx * hw, p[1] + ny * hw))
            right.append((p[0] - nx * hw, p[1] - ny * hw))
        ring = left + right[::-1]
        dd = f"M{_f1(ring[0][0])} {_f1(ring[0][1])}"
        for i in range(1, len(ring) - 1):
            mx, my = (ring[i][0] + ring[i + 1][0]) / 2, (ring[i][1] + ring[i + 1][1]) / 2
            dd += f"Q{_f1(ring[i][0])} {_f1(ring[i][1])} {_f1(mx)} {_f1(my)}"
        d.path(dd + "Z", fill=color)
        hx, hy = pts[-1]
        d.path(_pd([(hx - w0 * 0.3, hy - w0 * 1.1), (hx - w0 * 0.3, hy + w0 * 1.1), (hx + w0 * 2.6, hy)], True), fill=color,
               stroke=color, stroke_width=w0 * 0.3, stroke_linejoin="round")
        d.path(f"M{_f1(hx + w0 * 2.6)} {_f1(hy)}l{_f1(w0)} 0l{_f1(w0 * 0.7)} {_f1(-w0 * 0.6)}m{_f1(-w0 * 0.7)} {_f1(w0 * 0.6)}l{_f1(w0 * 0.7)} {_f1(w0 * 0.6)}",
               fill="none", stroke=color, stroke_width=w0 * 0.3, stroke_linecap="round")
        for k in range(waves * 2):
            cx = -length / 2 + length * (k + 0.5) / (waves * 2)
            d.circle(cx, (1 if k % 2 else -1) * -amp * 0.35, w0 * 0.24, fill=color)


# Every helper's `s` is its OWN body unit, so equal s does NOT mean equal size: at the same s a
# goat or dog comes out as tall as a bullock. Multiply a scene's person s by these to keep
# people and animals in believable proportion (measured from the renders).
REL_SIZE = {
    "person": 1.0,
    "bullock": 1.05,   # withers about at the person's chest; ~1.6 s wide
    "yoke_pair": 1.0,
    "cow": 0.95,       # with calf=True the group is ~2.1 s wide, centred ~0.2 s left of x
    "deer": 0.8,
    "horse": 1.15,     # rider=True seats a person of person_s on it
    "peacock": 0.6,
    "goat": 0.55,
    "dog": 0.5,
    "bird_comb": 0.7,
    "fish": 0.45,
    "squirrel": 0.4,
}


def animal_s(kind: str, person_s: float) -> float:
    """s to pass to an animal helper so it sits in proportion with people drawn at person_s.
    e.g. W.goat(d, x, y, W.animal_s('goat', 50))."""
    return person_s * REL_SIZE.get(kind, 1.0)


# ----------------------------------------------------------------------- trees and land
def tree(d: Doc, x: float, y: float, h: float, kind: str = "leafy", color: str = "paste", name: str = "tree"):
    """(x, y) is the foot of the trunk.
    leafy: trunk with forked branches, every twig ending in a cluster of dot-leaves.
    cone:  stacked triangles (mountain/conifer reading - Warli 'triangle = tree').
    palm:  tall trunk with drooping frond strokes (tadi / date palm, common in Dahanu)."""
    sw = max(1.2, h * 0.025)
    st = dict(stroke=color, stroke_width=sw, stroke_linecap="round", fill="none")
    with d.group(f"{name}-{kind}"):
        if kind == "cone":
            for i in range(3):
                yy = y - h * (0.18 + i * 0.22)
                ww = h * (0.32 - i * 0.07)
                d.poly([(x - ww, yy), (x + ww, yy), (x, yy - h * 0.36)], fill=color)
            d.line(x, y, x, y - h * 0.2, **dict(st, stroke_width=sw * 1.6))
        elif kind == "palm":
            d.path(f"M{fmt(x)} {fmt(y)} q {fmt(h*0.06)} {fmt(-h*0.5)} {fmt(-h*0.02)} {fmt(-h*0.9)}",
                   **dict(st, stroke_width=sw * 1.8))
            top = (x - h * 0.02, y - h * 0.9)
            for i in range(9):
                a = math.radians(-170 + i * 20)
                L = h * 0.32
                ex, ey = top[0] + math.cos(a) * L, top[1] + math.sin(a) * L * 0.6 + h * 0.08
                cx_, cy_ = top[0] + math.cos(a) * L * 0.5, top[1] + math.sin(a) * L * 0.6 - h * 0.05
                d.path(f"M{fmt(top[0])} {fmt(top[1])} Q{fmt(cx_)} {fmt(cy_)} {fmt(ex)} {fmt(ey)}", **st)
                for t in (0.35, 0.55, 0.75):  # leaflets
                    px = top[0] + (ex - top[0]) * t
                    py = top[1] + (ey - top[1]) * t - h * 0.03
                    d.line(px, py, px + math.cos(a + 1.2) * h * 0.04, py + h * 0.05, **dict(st, stroke_width=sw * 0.6))
        else:  # leafy
            d.line(x, y, x, y - h * 0.55, **dict(st, stroke_width=sw * 2))
            twigs: List[Point] = []

            def branch(px, py, ang, length, depth):
                ex, ey = px + math.cos(ang) * length, py + math.sin(ang) * length
                d.line(px, py, ex, ey, **dict(st, stroke_width=sw * (0.6 + depth * 0.35)))
                if depth == 0:
                    twigs.append((ex, ey))
                    return
                for da in (-0.45, 0.45):
                    branch(ex, ey, ang + da + d.rng.uniform(-0.1, 0.1), length * 0.68, depth - 1)

            for a in (-math.pi / 2 - 0.55, -math.pi / 2, -math.pi / 2 + 0.55):
                branch(x, y - h * 0.5, a, h * 0.22, 2)
            for tx, ty in twigs:
                for k in range(5):
                    a = 2 * math.pi * k / 5
                    d.ellipse(tx + math.cos(a) * h * 0.035, ty + math.sin(a) * h * 0.035,
                              h * 0.022, h * 0.012, fill=color,
                              transform=f"rotate({fmt(math.degrees(a))} {fmt(tx + math.cos(a)*h*0.035)} {fmt(ty + math.sin(a)*h*0.035)})")


def tree_spray(d: Doc, x: float, y: float, h: float, color: str = "paste", ground: str = "ochre",
               branches: int = 7, leaf: float = None, roots: bool = True, name: str = "tree-spray"):
    """The commonest tree in the study pieces: a solid trunk tapering from a wide foot (roots
    spreading into a mound), curving branches, and ALMOND LEAVES IN PAIRS along every branch
    with a leaf at each tip (a 'leaf spray'). One leaf def, rotated with <use>, keeps it light.
    (x, y) = foot of the trunk."""
    leaf = leaf or h * 0.1
    lq = round(leaf)

    def build():
        d.path(f"M0 0Q{_f1(lq*0.5)} {_f1(-lq*0.32)} {_f1(lq)} 0Q{_f1(lq*0.5)} {_f1(lq*0.32)} 0 0Z", fill=color)
    ref = d.define(f"leaf-{color}-{lq}", build, "leaf")
    sw = max(1.2, h * 0.012)
    with d.group(name):
        tw = h * 0.05
        top = y - h * 0.42
        d.path(f"M{_f1(x - tw * 1.6)} {_f1(y)}Q{_f1(x - tw * 0.5)} {_f1(y - h * 0.08)} {_f1(x - tw * 0.4)} {_f1(top)}"
               f"L{_f1(x + tw * 0.4)} {_f1(top)}Q{_f1(x + tw * 0.5)} {_f1(y - h * 0.08)} {_f1(x + tw * 1.6)} {_f1(y)}Z", fill=color)
        if roots:
            segs = "".join(f"M{_f1(x + k * tw * 0.5)} {_f1(y - 2)}q{_f1(k * tw * 0.9)} {_f1(tw * 0.5)} {_f1(k * tw * 1.8)} {_f1(tw * 0.9)}"
                           for k in (-3, -2, -1, 1, 2, 3))
            d.path(segs, stroke=color, stroke_width=sw, fill="none", stroke_linecap="round")
        uses = []
        for b in range(branches):
            t = b / max(1, branches - 1)
            a0 = math.radians(-90 + (t - 0.5) * 120)
            by = top + h * 0.06 * abs(t - 0.5) * 2
            L = h * (0.42 - 0.12 * abs(t - 0.5) * 2) * d.rng.uniform(0.9, 1.08)
            bend = (t - 0.5) * 0.6
            pts = []
            for k in range(9):
                u = k / 8
                a = a0 + bend * u
                pts.append((x + math.cos(a0) * L * u * 0.15 + math.cos(a) * L * u, by + math.sin(a) * L * u))
            d.path(_pd(pts), stroke=color, stroke_width=sw * (1.6 - 0.4 * abs(t - 0.5)), fill="none", stroke_linecap="round",
                   stroke_linejoin="round")
            for k in range(3, 9):
                p, q = pts[k - 1], pts[k]
                ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
                for side in (-1, 1):
                    uses.append((q[0], q[1], ang + side * (38 + 4 * (k % 2))))
            uses.append((pts[-1][0], pts[-1][1], math.degrees(math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]))))
        with d.group("leaves"):
            for (lx, ly, la) in uses:
                d.use(ref, transform=f"translate({_f1(lx)} {_f1(ly)}) rotate({_f1(la)})")


def palm_climber(d: Doc, x, y, h, color="paste", ground="ochre", name="palm-with-climber", climber=True,
                 squirrels=1):
    """Toddy palm with a ridged trunk (climbing notches) and a wheel crown of fan fronds;
    a climber hugs the trunk, knees and elbows out (the frog pose), and squirrels run up."""
    sw = max(1.4, h * 0.02)
    with d.group(name):
        tx = lambda t: x + h * 0.06 * math.sin(t * 2.2)
        pts = [(tx(t / 10), y - h * 0.82 * t / 10) for t in range(11)]
        d.path(_pd(pts), stroke=color, stroke_width=sw * 3.2, fill="none", stroke_linecap="round", stroke_linejoin="round")
        segs = []
        for k in range(2, 14):  # ridges in ground colour across the trunk
            t = k / 15
            px, py = tx(t), y - h * 0.82 * t
            segs.append(f"M{_f1(px - sw*1.4)} {_f1(py)}L{_f1(px + sw*1.4)} {_f1(py - sw*0.8)}")
        d.path("".join(segs), stroke=ground, stroke_width=sw * 0.7, fill="none")
        cx, cy = tx(1.0), y - h * 0.82
        fr = []
        for k in range(9):  # fronds arch up and droop at the tips, leaflets as comb ticks
            a = math.radians(-180 + k * 22.5)
            L = h * 0.26
            ex, ey = cx + math.cos(a) * L, cy + math.sin(a) * L * 0.55 + h * 0.07
            mx, my = cx + math.cos(a) * L * 0.55, cy + math.sin(a) * L * 0.55 * 0.9 - h * 0.04
            fr.append(f"M{_f1(cx)} {_f1(cy)}Q{_f1(mx)} {_f1(my)} {_f1(ex)} {_f1(ey)}")
            for j in (0.35, 0.55, 0.75, 0.92):
                u = 1 - j
                px = u * u * cx + 2 * u * j * mx + j * j * ex
                py = u * u * cy + 2 * u * j * my + j * j * ey
                fr.append(f"M{_f1(px)} {_f1(py)}l{_f1(math.cos(a) * h * 0.02)} {_f1(h * 0.055)}")
        d.path("".join(fr), stroke=color, stroke_width=sw * 0.9, fill="none", stroke_linecap="round")
        d.circle(cx, cy, h * 0.035, fill=color)
        if climber:
            t = 0.5
            px, py = tx(t), y - h * 0.82 * t
            person(d, px + sw * 3.4, py, h * 0.17, pose="climb_side", facing=-1, color=color, name="toddy-climber")
        for q in range(squirrels):
            t = 0.25 + 0.35 * q
            squirrel(d, tx(t) - sw * 2.6, y - h * 0.82 * t - h * 0.1, h * 0.12, color=color, angle=-95)


def grass(d: Doc, x, y, h, color="paste", n=5):
    """Small fan of strokes: the tuft that fills gaps between figures. One def per size."""
    hq = max(4, round(h / 2) * 2)

    def build():
        for k in range(n):
            a = math.radians(-90 + (k - (n - 1) / 2) * (70 / max(1, n - 1)))
            L = hq * (1 - abs(k - (n - 1) / 2) * 0.12)
            d.path(_pd([(0, 0), (math.cos(a) * L, math.sin(a) * L)]), stroke=color,
                   stroke_width=max(1, hq * 0.09), stroke_linecap="round", fill="none")
    ref = d.define(f"grass-{color}-{hq}-{n}", build, "grass")
    d.use(ref, transform=f"translate({_f1(x)} {_f1(y)})")


def hill_line(d: Doc, x0, x1, y, amp, waves=4, color="paste", name="hill-line", hatch=0):
    """Wavy ground or hill edge. hatch>0 adds short vertical strokes below (the field/grass
    texture in Dilip Bahotha's pieces); keep hatch sparse to stay light."""
    pts = []
    n = waves * 8
    for i in range(n + 1):
        t = i / n
        pts.append((x0 + (x1 - x0) * t, y - amp * abs(math.sin(math.pi * waves * t)) ** 0.8))
    with d.group(name):
        sw = max(1.5, amp * 0.06)
        d.path(_pd(pts), fill="none", stroke=color, stroke_width=sw, stroke_linecap="round", stroke_linejoin="round")
        if hatch:
            segs = []
            x = x0 + hatch / 2
            while x < x1:
                t = (x - x0) / (x1 - x0)
                top = y - amp * abs(math.sin(math.pi * waves * t)) ** 0.8 + sw * 2
                hh = d.rng.uniform(0.5, 1.0) * hatch * 1.4
                segs.append(f"M{_f1(x)} {_f1(top)}v{_f1(hh)}")
                x += hatch * d.rng.uniform(0.8, 1.2)
            d.path("".join(segs), stroke=color, stroke_width=sw * 0.6, stroke_linecap="round", fill="none")
    return pts


def mountain_row(d: Doc, x: float, y: float, w: float, h: float, n: int = 5, color="paste", name="mountains"):
    """Row of triangle peaks (outline + inner hatching) - Warli 'triangle = mountain'."""
    with d.group(name):
        step = w / n
        for i in range(n):
            hh = h * (0.7 + 0.3 * ((i * 7) % 3) / 2)
            p = [(x + i * step, y), (x + (i + 0.5) * step, y - hh), (x + (i + 1) * step, y)]
            d.poly(p, fill="none", stroke=color, stroke_width=max(1.2, h * 0.04), stroke_linejoin="round")
            for t in (0.35, 0.6, 0.85):  # rows of dots inside, like rice-paste dabs
                y_ = y - hh * (1 - t)
                half = step * 0.5 * t * 0.8
                k = max(1, int(half * 2 / (h * 0.09)))
                for j in range(k + 1):
                    d.circle(x + (i + 0.5) * step - half + 2 * half * j / k, y_ + h * 0.04, max(1, h * 0.018), fill=color)


# -------------------------------------------------------------------------------- crops
def field_plot(d: Doc, x, y, w, h, color="paste", tuft=16, rows=None, slant=0.0, edge="dots", name="field-plot"):
    """A cultivated plot seen from above, painted, not boxed: an IRREGULAR four-sided outline
    (corners pushed in and out by eye, sides slightly bowed) in dots or a thin line, with rows
    of grass tufts that follow the plot's own slant. Plots side by side should differ in size
    and angle. (x, y) = top-left of the plot's bounding box. edge='dots'|'line'|None.
    A perfect dotted rectangle reads as a UI box - never use d.rect for a field."""
    r = d.rng
    j = lambda k: r.uniform(-k, k)
    c = [(x + j(w * 0.06), y + j(h * 0.08)), (x + w + j(w * 0.06), y + h * slant * 0.3 + j(h * 0.08)),
         (x + w + j(w * 0.05), y + h + j(h * 0.06)), (x + j(w * 0.05), y + h - h * slant * 0.3 + j(h * 0.06))]
    with d.group(name):
        if edge:
            # bow each side a little
            seg = ""
            for i in range(4):
                a, b = c[i], c[(i + 1) % 4]
                m = ((a[0] + b[0]) / 2 + j(w * 0.02), (a[1] + b[1]) / 2 + j(h * 0.03))
                seg += (f"M{_f1(a[0])} {_f1(a[1])}" if i == 0 else "") + f"Q{_f1(m[0])} {_f1(m[1])} {_f1(b[0])} {_f1(b[1])}"
            kw = dict(stroke_dasharray="0.01 9") if edge == "dots" else {}
            d.path(seg, fill="none", stroke=color, stroke_width=2.2 if edge == "dots" else 1.6, stroke_linecap="round", **kw)
        n = rows or max(2, int(h / (tuft * 1.7)))
        for i in range(n):
            t = (i + 0.6) / (n + 0.2)
            left = (c[0][0] + (c[3][0] - c[0][0]) * t, c[0][1] + (c[3][1] - c[0][1]) * t)
            right = (c[1][0] + (c[2][0] - c[1][0]) * t, c[1][1] + (c[2][1] - c[1][1]) * t)
            k = max(2, int((right[0] - left[0]) / (tuft * 1.6)))
            for q in range(k):
                u = (q + 0.5 + (0.5 if i % 2 else 0) * 0.5) / k
                if u >= 0.97:
                    continue
                px, py = left[0] + (right[0] - left[0]) * u + j(3), left[1] + (right[1] - left[1]) * u + j(2)
                grass(d, px, py, tuft * r.uniform(0.85, 1.15), color=color, n=r.choice((4, 5)))


def rice_row(d: Doc, x0, x1, y, h, step=None, color="paste", name="paddy"):
    """Row of paddy tufts: 5 short splayed strokes each, the Warli harvest-field shorthand."""
    step = step or h * 0.9
    with d.group(name):
        x = x0
        while x <= x1:
            for k in range(5):
                a = math.radians(-90 + (k - 2) * 16)
                d.line(x, y, x + math.cos(a) * h, y + math.sin(a) * h, stroke=color,
                       stroke_width=max(1, h * 0.07), stroke_linecap="round")
                if k in (0, 4):
                    d.circle(x + math.cos(a) * h, y + math.sin(a) * h, h * 0.06, fill=color)
            x += step


def nachni(d: Doc, x, y, h, lean=0.0, fingers=5, name="nachni", color="paste"):
    """Finger millet (nachni / nagli / ragi), the Warli millet. Knee-to-waist high plant,
    base at (x, y), height h. Thin stalk, 3 blade leaves from the base, and the head:
    `fingers` curved spikes from one point, curling inward like a loosely closed hand,
    each a row of grains."""
    r = d.rng
    sw = max(1.4, h * 0.03)
    top = (x + lean * h, y - h)
    with d.group(name):
        d.path(f"M{_f1(x)} {_f1(y)}Q{_f1(x + lean * h * 0.3)} {_f1(y - h * 0.5)} {_f1(top[0])} {_f1(top[1])}",
               stroke=color, stroke_width=sw, fill="none", stroke_linecap="round")
        for k in range(3):                       # blades from the base clump
            side = -1 if k % 2 else 1
            L = h * r.uniform(0.32, 0.5)
            a = math.radians(90 - side * (18 + 14 * k) + r.uniform(-6, 6))
            tip = (x + math.cos(a) * L * side * 0.9, y - math.sin(a) * L)
            c = (x + (tip[0] - x) * 0.3, y - L * 0.75)
            w = h * 0.035
            d.path(f"M{_f1(x)} {_f1(y)}Q{_f1(c[0] - w)} {_f1(c[1])} {_f1(tip[0])} {_f1(tip[1])}"
                   f"Q{_f1(c[0] + w)} {_f1(c[1] + w)} {_f1(x + w * side)} {_f1(y)}Z", fill=color)
        dr = max(1.3, h * 0.022)
        for i in range(fingers):                 # the hand of spikes
            a0 = math.radians(-90 + (i - (fingers - 1) / 2) * 30 + r.uniform(-5, 5))
            L = h * r.uniform(0.3, 0.38)
            bend = -1.0 * (1 if i >= fingers / 2 else -1)   # fingers curl inward
            n = 8
            for j in range(1, n + 1):
                t = j / n
                a = a0 + bend * 0.5 * t * t
                px = top[0] + math.cos(a) * L * t
                py = top[1] + math.sin(a) * L * t
                d.circle(px, py, dr * (1.05 - 0.3 * t), fill=color)


def nachni_plot(d: Doc, x0, y0, x1, y1, h, step=None, name="nachni-plot", color="paste"):
    """A tilted field of nachni: rows offset by eye, plants bending slightly differently."""
    step = step or h * 0.9
    r = d.rng
    with d.group(name):
        row = 0
        y = y0
        while y <= y1:
            x = x0 + (step * 0.5 if row % 2 else 0) + r.uniform(-4, 4)
            while x <= x1:
                nachni(d, x + r.uniform(-3, 3), y + r.uniform(-3, 3), h * r.uniform(0.88, 1.1),
                       lean=r.uniform(-0.08, 0.08), fingers=r.choice((4, 5, 5, 6)), color=color)
                x += step * r.uniform(0.9, 1.1)
            y += step * 0.95
            row += 1


def haystack(d: Doc, x, y, w, h, color="paste", ground="ochre", name="haystack"):
    """Conical paddy stack with horizontal binding bands left in ground colour."""
    with d.group(name):
        d.poly([(x - w / 2, y), (x + w / 2, y), (x, y - h)], fill=color)
        for t in (0.3, 0.55, 0.78):
            d.line(x - w / 2 * (1 - t) + 2, y - h * t, x + w / 2 * (1 - t) - 2, y - h * t,
                   stroke=ground, stroke_width=max(1.5, h * 0.035), stroke_dasharray=f"{fmt(h*0.05)} {fmt(h*0.03)}")
        d.line(x, y - h, x, y - h * 1.12, stroke=color, stroke_width=max(1.2, h * 0.04), stroke_linecap="round")


def basket(d: Doc, x, y, w, h=None, fill=0.0, color="paste", ground="ochre", name="basket"):
    """Woven bamboo basket (a small kanga). (x, y) = middle of its foot, w = rim width.
    fill = 0 (empty: open rim, only the weave shows) to 1 (grain heaped over the rim), so an
    empty and a full basket read differently at a glance."""
    h = h or w * 0.62
    r = d.rng
    sw = max(1.4, w * 0.03 * WEIGHT)
    st = dict(stroke=color, stroke_width=sw, fill="none", stroke_linecap="round", stroke_linejoin="round")
    half = lambda t: w * (0.3 + 0.2 * math.sin(t * math.pi / 2))      # half-width, 0 = foot, 1 = rim
    with d.group(name):
        if fill > 0:
            top = h * 0.55 * fill
            n = max(6, int(26 * fill))
            d.path(f"M{_f1(x - w * 0.46)} {_f1(y - h)}Q{_f1(x)} {_f1(y - h - top * 1.7)} {_f1(x + w * 0.46)} {_f1(y - h)}Z", fill=color)
            for _ in range(n):
                u = r.uniform(-0.9, 0.9)
                d.circle(x + u * w * 0.46, y - h - top * 0.95 * (1 - u * u) - r.uniform(0, w * 0.03), w * 0.022, fill=color)
        side = [(x - half(k / 6), y - h * k / 6) for k in range(7)]
        other = [(x + half(k / 6), y - h * k / 6) for k in range(6, -1, -1)]
        d.path(_pd(side + other, True), **st)
        weave = ""
        rows, cols = 5, 9
        for i in range(rows):                       # bamboo strips: short dashes, over and under
            t0, t1 = i / rows, (i + 1) / rows
            for c in range(cols):
                if (i + c) % 2:
                    continue
                u0, u1 = (2 * c / cols - 1) * 0.96, (2 * (c + 1) / cols - 1) * 0.96
                tm = (t0 + t1) / 2
                weave += f"M{_f1(x + u0 * half(tm))} {_f1(y - h * tm)}H{_f1(x + u1 * half(tm))}"
        d.path(weave, **dict(st, stroke_width=sw * 1.5))
        d.path(f"M{_f1(x - w * 0.53)} {_f1(y - h)}H{_f1(x + w * 0.53)}", **dict(st, stroke_width=sw * 1.8))


def musal_pair(d: Doc, x, y, s, name="pounding-grain", color="paste"):
    """Two women pounding grain in one mortar (ukhal) with long pestles (musal), one pestle up
    and one down - the classic Warli grinding motif. (x, y) = mortar foot; s = person scale."""
    with d.group(name):
        mw, mh = s * 0.34, s * 0.3                      # mortar: a short waisted drum
        d.poly([(x - mw / 2, y), (x + mw / 2, y), (x + mw * 0.3, y - mh * 0.5),
                (x + mw / 2, y - mh), (x - mw / 2, y - mh), (x - mw * 0.3, y - mh * 0.5)], fill=color)
        for k, (fx, fc, up) in enumerate(((x - s * 0.62, 1, True), (x + s * 0.62, -1, False))):
            # pestle: a long pole held in both hands, its foot in (or above) the mortar
            px = x + fc * -s * 0.05
            foot = y - mh - (s * 0.42 if up else 0)
            top = foot - s * 1.25
            d.line(px, foot, px, top, stroke=color, stroke_width=max(2.4, s * 0.06), stroke_linecap="round")
            hy1, hy2 = (top + s * 0.18, top + s * 0.38) if up else (top + s * 0.42, top + s * 0.62)
            sk = s * (1.0 if k == 0 else 0.92)              # two different women, not a mirror pair
            wy = y - 0.66 * sk
            ux = (px - fx) * fc / sk
            person(d, fx, wy, sk, pose="stand", sex="f", facing=fc, tilt=(10 if up else -4) * fc,
                     fa=("to", ux, (hy1 - wy) / sk), ba=("to", ux - 0.02, (hy2 - wy) / sk, 1), hands_world=True, color=color,
                     vary=3 + 2 * k, name="woman-pounding" if k == 0 else "woman-pounding-2")
        for _ in range(9):                              # grain spilling at the foot
            a = d.rng.uniform(0, math.pi)
            d.circle(x + math.cos(a) * mw * 0.9, y + 3 - math.sin(a) * 4, 1.8, fill=color)


def khala(d: Doc, cx, cy, r, s, n=3, name="khala-threshing-floor", color="paste"):
    """Round threshing floor seen from above: a ring of beaten earth, the pole (medh) in the
    middle, heaped sheaves, and n bullocks walking round it on a tether, each turned to the
    path (Warli mixes top and side views). r = floor radius; s = person scale."""
    with d.group(name):
        d.circle(cx, cy, r, fill="none", stroke=color, stroke_width=max(2, s * 0.05))
        d.circle(cx, cy, r + s * 0.09, fill="none", stroke=color, stroke_width=max(1.6, s * 0.035),
                 stroke_dasharray=f"0.01 {_f1(s * 0.12)}", stroke_linecap="round")
        rr = d.rng
        for _ in range(40):                              # heaped ears on the floor
            a = rr.uniform(0, math.tau)
            q = r * math.sqrt(rr.uniform(0.04, 0.5))
            d.line(cx + math.cos(a) * q, cy + math.sin(a) * q, cx + math.cos(a) * (q + s * 0.12),
                   cy + math.sin(a) * (q + s * 0.12), stroke=color, stroke_width=max(1.4, s * 0.03),
                   stroke_linecap="round")
        d.circle(cx, cy, s * 0.09, fill=color)         # the pole seen from above
        bs = animal_s("bullock", s) * 0.8
        for k in range(n):
            a = k * 360 / n + rr.uniform(-8, 8)
            ar = math.radians(a)
            bx, by = cx + math.cos(ar) * r * 0.66, cy + math.sin(ar) * r * 0.66
            d.line(cx, cy, cx + math.cos(ar) * r * 0.4, cy + math.sin(ar) * r * 0.4, stroke=color,
                   stroke_width=max(1.2, s * 0.025))     # tether
            with d.group(f"bullock-{k + 1}", transform=f"rotate({_f1(a + 90)} {_f1(bx)} {_f1(by)})"):
                bullock(d, bx, by - bs * 0.15, bs, color=color, facing=1, gait="walk")


# ------------------------------------------------------------------------------ village
def hut(d: Doc, x: float, y: float, w: float, h: float, color="paste", ground="ochre", name="hut"):
    """(x, y) bottom-left. Square body = human-made space; triangle roof with thatch ticks."""
    sw = max(1.2, w * 0.03)
    with d.group(name):
        body_h = h * 0.55
        d.rect(x, y - body_h, w, body_h, fill="none", stroke=color, stroke_width=sw)
        d.poly([(x - w * 0.12, y - body_h), (x + w * 1.12, y - body_h), (x + w * 0.5, y - h)],
               fill=color)
        d.rect(x + w * 0.38, y - body_h * 0.62, w * 0.24, body_h * 0.62, fill=color)  # doorway
        for i in range(1, 6):  # wall dots
            d.circle(x + w * i / 6, y - body_h * 0.82, sw * 0.6, fill=color)
        # roof thatch strokes in ground colour
        for i in range(1, 7):
            px = x - w * 0.12 + (w * 1.24) * i / 7
            d.line(px, y - body_h - sw, x + w * 0.5 + (px - x - w * 0.5) * 0.35, y - h + h * 0.1,
                   stroke=ground, stroke_width=sw * 0.5)


def hut_open(d: Doc, x, y, w, h, color="paste", ground="ochre", name="hut", walls="half", wall_at=0.62):
    """Village house as in the study pieces: posts and an open front so life inside shows,
    a TRAPEZOID roof filled with crosshatch (woven thatch). (x, y) = bottom-left."""
    sw = max(1.4, w * 0.022)
    st = _brush(color, sw)
    with d.group(name):
        eave = y - h * 0.58
        rx0, rx1 = x - w * 0.12, x + w * 1.12
        tx0, tx1 = x + w * 0.22, x + w * 0.78
        top = y - h
        d.path(_pd([(rx0, eave), (rx1, eave), (tx1, top), (tx0, top)], True), **st)
        segs = []
        n = max(5, int(w / 14))
        for k in range(1, n):
            t = k / n
            segs.append(f"M{_f1(rx0 + (rx1-rx0)*t)} {_f1(eave)}L{_f1(tx0 + (tx1-tx0)*t)} {_f1(top)}")
        for k in range(1, 4):
            t = k / 4
            yy = eave + (top - eave) * t
            a = rx0 + (tx0 - rx0) * t
            b = rx1 + (tx1 - rx1) * t
            segs.append(f"M{_f1(a)} {_f1(yy)}H{_f1(b)}")
        d.path("".join(segs), **dict(st, stroke_width=sw * 0.6))
        for px in (x, x + w):
            d.path(_pd([(px, eave), (px, y)]), **st)
        if walls == "half":
            d.path(_pd([(x + w * wall_at, y), (x + w * wall_at, eave + h * 0.2), (x + w, eave + h * 0.2)]), **st)
            for k in range(1, 4):
                yy = eave + h * 0.2 + (y - eave - h * 0.2) * k / 4
                d.path(_pd([(x + w * (wall_at + 0.04), yy), (x + w * 0.96, yy)]), **dict(st, stroke_width=sw * 0.5))
        d.path(_pd([(x - w * 0.1, y), (x + w * 1.1, y)]), **st)


def hearth(d: Doc, x, y, s, color="paste", ground="ochre", name="hearth"):
    """Three-stone chula with a round pot and three wavy smoke lines rising."""
    with d.group(name):
        for k in (-1, 0, 1):
            d.circle(x + k * 0.2 * s, y - 0.06 * s, 0.07 * s, fill=color)
        d.path(_pot_d(x, y - 0.14 * s, 0.17 * s), fill=color)
        for k in (-1, 0, 1):
            x0 = x + k * 0.1 * s
            y0 = y - 0.5 * s
            d.path(f"M{_f1(x0)} {_f1(y0)}q{_f1(0.08*s)} {_f1(-0.1*s)} 0 {_f1(-0.2*s)}t0 {_f1(-0.2*s)}",
                   stroke=color, stroke_width=max(1, s * 0.03), fill="none", stroke_linecap="round")


def wheel(d: Doc, x, y, r, color="paste", spokes=10):
    """Big side-on cart wheel: rim, hub, spokes. One def per radius."""
    def build():
        sw = max(1.5, r * 0.09)
        d.circle(0, 0, r, fill="none", stroke=color, stroke_width=sw)
        d.circle(0, 0, r * 0.16, fill=color)
        segs = "".join(f"M0 0L{_f1(math.cos(2*math.pi*k/spokes)*r)} {_f1(math.sin(2*math.pi*k/spokes)*r)}" for k in range(spokes))
        d.path(segs, stroke=color, stroke_width=sw * 0.55, fill="none", stroke_linecap="round")
    ref = d.define(f"wheel-{color}-{_f1(r)}", build, "wheel")
    d.use(ref, transform=f"translate({_f1(x)} {_f1(y)})")


def yoke_pair(d: Doc, x, y, s, facing=1, color="paste", gait="walk", name="bullock-pair"):
    """Two bullocks under one yoke, drawn one ABOVE the other (Warli never overlaps them).
    (x, y) = belly of the lower bullock. Returns (hitch_x, hitch_y): where the shaft or plough
    beam meets the yoke, to connect a cart or a plough behind."""
    f = 1 if facing >= 0 else -1
    dy = 0.8 * s
    with d.group(name):
        bullock(d, x + f * 0.16 * s, y - dy, s * 0.94, color=color, facing=facing, gait=gait, name="bullock-far")
        bullock(d, x, y, s, color=color, facing=facing, gait=gait, name="bullock-near")
        yx = x + f * 0.52 * s
        d.path(_pd([(yx + f * 0.12 * s, y - dy - 0.2 * s), (yx, y + 0.04 * s)]), stroke=color,
               stroke_width=_sw(s) * 1.5, stroke_linecap="round", fill="none")
    return (yx, y - dy * 0.45)


def bullock_cart(d: Doc, x, y, s, facing=1, color="paste", ground="mud", load="sheaves",
                 riders=2, driver=True, name="bullock-cart"):
    """Bail gadi: yoke pair + long shaft + box bed with hatched sides and corner posts, one
    big spoked wheel side-on. (x, y) = belly of the near bullock. load: 'sheaves' | 'people' |
    None. Returns the cart's bed box (x0, y0, x1, y1)."""
    f = 1 if facing >= 0 else -1
    sw = _sw(s)
    st = _brush(color, sw)
    with d.group(name):
        hx, hy = yoke_pair(d, x, y, s, facing=facing, color=color, gait="pull")
        bx1 = x - f * 0.75 * s            # front of the bed
        bx0 = bx1 - f * 1.45 * s          # back of the bed
        by1 = y + 0.02 * s                # bed bottom
        by0 = by1 - 0.42 * s
        d.path(_pd([(hx, hy), (bx1, by1 - 0.12 * s), (bx0 - f * 0.1 * s, by1 - 0.12 * s)]), **dict(st, stroke_width=sw * 1.2))
        lo, hi = min(bx0, bx1), max(bx0, bx1)
        d.path(_pd([(lo, by0), (hi, by0), (hi, by1), (lo, by1)], True), **st)
        n = 9
        segs = "".join(f"M{_f1(lo + (hi-lo)*k/n)} {_f1(by1)}L{_f1(lo + (hi-lo)*(k+0.6)/n)} {_f1(by0)}" for k in range(n))
        d.path(segs, **dict(st, stroke_width=sw * 0.5))
        for px in (lo, hi, (lo + hi) / 2):
            d.path(_pd([(px, by0), (px, by0 - 0.22 * s)]), **st)
        d.path(_pd([(lo, by0 - 0.2 * s), (hi, by0 - 0.2 * s)]), **dict(st, stroke_width=sw * 0.7))
        wheel(d, (lo + hi) / 2 + f * 0.05 * s, by1 + 0.12 * s, 0.4 * s, color=color)
        if load == "sheaves":
            for k in range(5):
                cx = lo + (hi - lo) * (k + 0.5) / 5
                base = by0 - 0.02 * s
                d.path(_pd([(cx - 0.12 * s, base), (cx, base - 0.42 * s), (cx + 0.12 * s, base)], True), fill=color)
                d.path(_pd([(cx - 0.07 * s, base - 0.14 * s), (cx + 0.07 * s, base - 0.14 * s)]), stroke=ground,
                       stroke_width=sw * 0.7, fill="none")
        seats = []
        if driver:
            seats.append(("drive_seat", "m", "whip"))
        for k in range(riders):
            seats.append(("sit" if k % 2 == 0 else "wave", "f" if k % 2 == 0 else "m", None))
        for k, (pz, sx, pr) in enumerate(seats):
            # driver at the front of the bed, riders behind him
            t = 0.18 + 0.32 * k
            cx = hi - (hi - lo) * t if f > 0 else lo + (hi - lo) * t
            ss = s * 0.6
            person(d, cx, by0 - 0.36 * ss, ss, pose=pz, sex=sx, facing=facing, prop=pr, color=color,
                   name="driver" if pz == "drive_seat" else "rider")
    return (lo, by0, hi, by1)


def plough_team(d: Doc, x, y, s, facing=1, color="paste", name="ploughing"):
    """Yoke pair + plough beam + stilt and share, ploughman behind, hand on the stilt, stick up."""
    f = 1 if facing >= 0 else -1
    sw = _sw(s)
    st = _brush(color, sw * 1.2)
    with d.group(name):
        hx, hy = yoke_pair(d, x, y, s, facing=facing, color=color, gait="pull")
        sx, sy = x - f * 1.05 * s, y + 0.44 * s       # share point in the soil
        d.path(_pd([(hx, hy), (sx + f * 0.08 * s, sy - 0.08 * s)]), **st)            # beam
        d.path(_pd([(sx, sy), (sx - f * 0.24 * s, sy - 0.5 * s)]), **st)             # stilt
        d.path(_pd([(sx - f * 0.12 * s, sy + 0.02 * s), (sx + f * 0.16 * s, sy + 0.02 * s), (sx + f * 0.04 * s, sy - 0.1 * s)], True),
               fill=color)                                                             # share
        hand = (sx - f * 0.26 * s, sy - 0.52 * s)
        man_x = hand[0] - f * 0.48 * s
        man_y = y + 0.05 * s
        person(d, man_x, man_y, s * 0.82, pose="plough", facing=facing,
               fa=("to", f * (hand[0] - man_x) / (s * 0.82), (hand[1] - man_y) / (s * 0.82)),
               hands_world=True, color=color, name="ploughman")
        for k in range(4):  # furrow ticks behind the plough
            fx = sx - f * (0.4 + k * 0.32) * s
            d.path(_pd([(fx, sy + 0.04 * s), (fx - f * 0.18 * s, sy + 0.04 * s)]), stroke=color,
                   stroke_width=sw * 0.6, fill="none", stroke_linecap="round")


def fishing_net(d: Doc, ax, ay, w, h, color="paste", ribs=16, rows=22, name="fishing-net", fish_in=10):
    """The fisherman's cast net from the study pieces: a fan hanging from (ax, ay) - the
    caster's hands - spreading down to a scalloped hem of width w at depth h. Radial ribs,
    diamond mesh rows (each row one zigzag path), sinker dots on the hem, a few fish caught."""
    sw = max(1.0, w * 0.0035)
    with d.group(name):
        half = math.radians(36)
        # rescale x so the hem width is w
        sx = (w / 2) / (math.cos(math.pi / 2 - half) * h)
        def Q(t, r):
            a = math.pi / 2 + half * (1 - 2 * t)
            return (ax + math.cos(a) * r * h * sx, ay + math.sin(a) * r * h)
        segs = []
        for i in range(ribs + 1):
            t = i / ribs
            p = Q(t, 1.0)
            segs.append(f"M{_f1(ax)} {_f1(ay)}L{_f1(p[0])} {_f1(p[1])}")
        d.path("".join(segs), stroke=color, stroke_width=sw * 1.4, fill="none", stroke_linecap="round")
        mesh = []
        j0 = max(2, int(rows * 0.12))       # leave the throat open so the apex doesn't clot
        for j in range(j0, rows):
            cols = ribs * 2 if j > rows * 0.35 else ribs
            pts = []
            for i in range(cols + 1):
                up = (i + j) % 2 == 0        # alternate phase row to row -> interlocking diamonds
                pts.append(Q(i / cols, (j + (0 if up else 1)) / rows))
            mesh.append(_pd(pts))
        d.path("".join(mesh), stroke=color, stroke_width=sw * 0.7, fill="none", stroke_linejoin="round")
        hem = []
        for i in range(ribs):
            a, b = Q(i / ribs, 1.0), Q((i + 1) / ribs, 1.0)
            m = Q((i + 0.5) / ribs, 1.07)
            hem.append(_quad(a, m, b))
        d.path("".join(hem), stroke=color, stroke_width=sw * 2.2, fill="none", stroke_linecap="round")
        for i in range(ribs * 2 + 1):
            p = Q(i / (ribs * 2), 1.0 + (0.035 if i % 2 else 0))
            d.circle(p[0], p[1], sw * 1.6, fill=color)
        for _ in range(fish_in):
            t = d.rng.uniform(0.15, 0.85)
            r = d.rng.uniform(0.45, 0.92)
            p = Q(t, r)
            fish(d, p[0], p[1], w * 0.035, color=color, angle=d.rng.uniform(-50, 50), facing=d.rng.choice((-1, 1)))
    return Q


# ------------------------------------------------------------------ ritual and festival
def chauk(d: Doc, cx, cy, size, color="paste", ground="ochre", name="lagna-chauk", emblems=True):
    """Lagna chauk (marriage square), as in the wedding pieces of the study: concentric bands
    (sawtooth triangles, dots, chevrons, rule) round an inner field in ground colour, where
    PALAGHATA, goddess of fertility, stands as an HOURGLASS of two triangles joined at the tips,
    arms raised with bent elbows, with wedding emblems around her (ladder, crescent moon, comb,
    tarpa horn). Ritual image: painted the day before a wedding by married women. Use it only
    for wedding/ritual subjects, never as filler or on throwaway products (see warli.md)."""
    half = size / 2
    sw = max(1.4, size * 0.01)
    st = _brush(color, sw)
    with d.group(name):
        band = size * 0.055
        x0, y0, L = cx - half, cy - half, size
        for b in range(4):
            ins = b * band
            d.rect(x0 + ins, y0 + ins, L - 2 * ins, L - 2 * ins, fill="none", stroke=color, stroke_width=sw)
            a0, a1 = x0 + ins, x0 + L - ins          # band runs between rule b and rule b+1
            if b == 0:   # sawtooth triangles pointing in, all four sides
                n = max(6, int((a1 - a0) / (band * 0.9)))
                tri = []
                for side in range(4):
                    for k in range(n):
                        u0, u1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
                        um = (u0 + u1) / 2
                        pts = [(u0, y0 + ins), (u1, y0 + ins), (um, y0 + ins + band * 0.8)]
                        tri.append(_pd([rot(p, 90 * side, (cx, cy)) for p in pts], True))
                d.path("".join(tri), fill=color)
            elif b == 1:  # dot band
                m = ins + band * 0.5
                d.rect(x0 + m, y0 + m, L - 2 * m, L - 2 * m, fill="none", stroke=color, stroke_width=band * 0.36,
                       stroke_dasharray=f"0.01 {_f1(band * 0.7)}", stroke_linecap="round")
            elif b == 2:  # chevrons
                m = ins + band * 0.5
                n = max(6, int((L - 2 * m) / (band * 0.7)))
                seg = []
                for side in range(4):
                    pts = []
                    for k in range(n * 2 + 1):
                        u = x0 + m + (L - 2 * m) * k / (n * 2)
                        pts.append(rot((u, y0 + m + (band * 0.28 if k % 2 else -band * 0.28)), 90 * side, (cx, cy)))
                    seg.append(_pd(pts))
                d.path("".join(seg), **st)
        inner = L - 2 * 4 * band
        d.rect(cx - inner / 2, cy - inner / 2, inner, inner, fill="none", stroke=color, stroke_width=sw)
        g = inner * 0.4
        with d.group("palaghata"):
            top, waist, foot = cy - g * 0.42, cy + g * 0.08, cy + g * 0.56
            d.path(_pd([(cx - g * 0.32, top), (cx + g * 0.32, top), (cx, waist)], True), fill=color)
            d.path(_pd([(cx, waist), (cx - g * 0.36, foot), (cx + g * 0.36, foot)], True), fill=color)
            d.circle(cx, top - g * 0.16, g * 0.12, fill=color)
            for side in (-1, 1):
                d.path(_pd([(cx + side * g * 0.28, top + g * 0.04), (cx + side * g * 0.56, top + g * 0.1),
                            (cx + side * g * 0.58, top - g * 0.26), (cx + side * g * 0.5, top - g * 0.3)]), **dict(st, stroke_width=sw * 1.5))
                d.path(_pd([(cx + side * g * 0.14, foot), (cx + side * g * 0.18, foot + g * 0.16), (cx + side * g * 0.3, foot + g * 0.16)]),
                       **dict(st, stroke_width=sw * 1.3))
        if emblems:
            with d.group("wedding-emblems"):
                e = inner * 0.09
                lx, ly = cx - inner * 0.36, cy + inner * 0.06       # ladder
                d.path(f"M{_f1(lx - e*0.4)} {_f1(ly - e*2)}V{_f1(ly + e*2)}M{_f1(lx + e*0.4)} {_f1(ly - e*2)}V{_f1(ly + e*2)}"
                       + "".join(f"M{_f1(lx - e*0.4)} {_f1(ly - e*2 + k*e*0.8)}H{_f1(lx + e*0.4)}" for k in range(1, 5)), **st)
                mx, my = cx + inner * 0.33, cy - inner * 0.3        # crescent moon
                d.circle(mx, my, e * 0.9, fill=color)
                d.circle(mx + e * 0.4, my - e * 0.2, e * 0.78, fill=ground)
                kx, ky = cx + inner * 0.34, cy + inner * 0.18       # comb
                d.path(_pd([(kx - e, ky - e * 0.5), (kx + e, ky - e * 0.5)]), **dict(st, stroke_width=sw * 1.6))
                d.path("".join(f"M{_f1(kx - e + k*e*0.4)} {_f1(ky - e*0.5)}v{_f1(e*1.1)}" for k in range(6)), **st)
                hx, hy = cx - inner * 0.34, cy - inner * 0.3        # tarpa horn
                d.path(f"M{_f1(hx - e)} {_f1(hy + e*0.6)}Q{_f1(hx)} {_f1(hy - e*0.9)} {_f1(hx + e*1.1)} {_f1(hy)}", **dict(st, stroke_width=sw * 1.8))
                d.circle(hx + e * 1.1, hy + e * 0.1, e * 0.36, fill=color)


def _diya_marks(d: Doc, x, y, s, color="paste", rays=True):
    """Warli lamp in primitives: a filled half-disc bowl with a pointed spout, a teardrop
    flame on the spout, a few stroke rays. (x, y) = bottom of the bowl, s = bowl width."""
    sw = max(1.0, s * 0.07)
    bowl = (f"M{_f1(x - s * 0.5)} {_f1(y - s * 0.22)}Q{_f1(x - s * 0.1)} {_f1(y + s * 0.12)} {_f1(x + s * 0.3)} {_f1(y - s * 0.08)}"
            f"L{_f1(x + s * 0.5)} {_f1(y - s * 0.3)}L{_f1(x + s * 0.22)} {_f1(y - s * 0.22)}Z")
    d.path(bowl, fill=color)
    fx, fy, h = x + s * 0.4, y - s * 0.34, s * 0.55
    d.path(f"M{_f1(fx)} {_f1(fy - h)}Q{_f1(fx + h * 0.32)} {_f1(fy - h * 0.25)} {_f1(fx)} {_f1(fy)}"
           f"Q{_f1(fx - h * 0.32)} {_f1(fy - h * 0.25)} {_f1(fx)} {_f1(fy - h)}Z", fill=color)
    if rays:
        r0, r1, cy = h * 0.75, h * 1.1, fy - h * 0.45
        g = ""
        for k in range(5):
            a = math.radians(-90 + (k - 2) * 34)
            g += _pd([(fx + r0 * math.cos(a), cy + r0 * math.sin(a)), (fx + r1 * math.cos(a), cy + r1 * math.sin(a))])
        d.path(g, fill="none", stroke=color, stroke_width=sw, stroke_linecap="round")


def diya(d: Doc, x, y, s, color="paste", name="diya", rays=True):
    """Clay oil lamp for Diwali / festival pieces. (x, y) = bottom of the bowl, s = bowl width.
    Only Warli primitives: filled bowl, teardrop flame, stroke rays. One paint colour."""
    with d.group(name):
        _diya_marks(d, x, y, s, color, rays)


def diya_row(d: Doc, x0, x1, y, s, color="paste", name="diya-row"):
    """A row of lamps on a base line, spaced by eye (uneven) and alternately lifted."""
    n = max(1, int((x1 - x0) // (s * 1.5)))
    step = (x1 - x0) / n
    with d.group(name):
        for k in range(n):
            _diya_marks(d, x0 + step * (k + 0.5) + d.rng.uniform(-0.12, 0.12) * s, y - (k % 2) * s * 0.1, s, color)


# ---------------------------------------------------------------------------------- sky
# For subjects outside the tradition (space, science, brands) see "Translating modern
# subjects" in SKILL.md: no gradients, compass circles, ellipse rings or tech glyphs.


def sun(d: Doc, x: float, y: float, r: float, color: str = "paste", name: str = "sun", style: str = "rays",
        ground: str = "ochre"):
    """Warli sun: a circle, never a face. Styles (all hand-made marks, no gradients):
    rays     solid disc, dashed halo, ring of short ray strokes (default)
    petal    disc + ring of filled triangle rays (the triangle is Warli's other primitive)
    rings    disc + 2 hand-wobbled dotted rings + long/short alternating rays
    wheel    hollow sun: ring line, a dot ring and spokes, centre dot (big "cosmos" centre)"""
    if style != "rays":
        return _sun_style(d, x, y, r, color, name, style)
    with d.group(name):
        d.circle(x, y, r, fill=color)
        d.circle(x, y, r * 1.28, fill="none", stroke=color, stroke_width=r * 0.07, stroke_dasharray=f"{fmt(r*0.12)} {fmt(r*0.16)}")
        n = 16
        for i in range(n):
            a = 2 * math.pi * i / n
            p1 = (x + math.cos(a) * r * 1.5, y + math.sin(a) * r * 1.5)
            p2 = (x + math.cos(a) * r * 1.95, y + math.sin(a) * r * 1.95)
            d.line(*p1, *p2, stroke=color, stroke_width=r * 0.09, stroke_linecap="round")


def _sun_style(d, x, y, r, color, name, style):
    sw = max(1.4, r * 0.07)
    st = dict(fill="none", stroke=color, stroke_linecap="round", stroke_linejoin="round")
    with d.group(name):
        if style == "petal":
            d.path(_pd(_wobble_ring(d, x, y, r, 0.012), True), fill=color)
            n = 14
            tri = []
            for i in range(n):
                a = 2 * math.pi * (i + d.rng.uniform(-0.06, 0.06)) / n
                w = math.pi / n * 0.62
                L = r * d.rng.uniform(1.72, 1.9)
                tri.append(_pd([(x + r * 1.16 * math.cos(a - w), y + r * 1.16 * math.sin(a - w)),
                                (x + L * math.cos(a), y + L * math.sin(a)),
                                (x + r * 1.16 * math.cos(a + w), y + r * 1.16 * math.sin(a + w))], True))
            d.path("".join(tri), fill=color)
        elif style == "rings":
            d.path(_pd(_wobble_ring(d, x, y, r, 0.012), True), fill=color)
            for k, rr in enumerate((1.22, 1.44)):
                d.path(_pd(_wobble_ring(d, x, y, r * rr, 0.015), True), stroke_width=sw * (1.3 if k else 1),
                       stroke_dasharray=f"0.01 {_f1(r * 0.13)}", **st)
            n = 24
            ray = []
            for i in range(n):
                a = 2 * math.pi * i / n
                L = r * (2.05 if i % 2 == 0 else 1.78) * d.rng.uniform(0.96, 1.04)
                ray.append(_pd([(x + r * 1.6 * math.cos(a), y + r * 1.6 * math.sin(a)), (x + L * math.cos(a), y + L * math.sin(a))]))
            d.path("".join(ray), stroke_width=sw * 1.3, **st)
        elif style == "wheel":
            d.path(_pd(_wobble_ring(d, x, y, r, 0.01), True), stroke_width=sw * 1.8, **st)
            d.path(_pd(_wobble_ring(d, x, y, r * 0.78, 0.015), True), stroke_width=sw * 1.5,
                   stroke_dasharray=f"0.01 {_f1(r * 0.11)}", **st)
            d.circle(x, y, r * 0.2, fill=color)
            n = 16
            sp, ray = [], []
            for i in range(n):
                a = 2 * math.pi * (i + 0.5) / n
                sp.append(_pd([(x + r * 0.3 * math.cos(a), y + r * 0.3 * math.sin(a)), (x + r * 0.64 * math.cos(a), y + r * 0.64 * math.sin(a))]))
                b = 2 * math.pi * i / n
                ray.append(_pd([(x + r * 1.15 * math.cos(b), y + r * 1.15 * math.sin(b)),
                                (x + r * 1.42 * math.cos(b), y + r * 1.42 * math.sin(b))]))
            d.path("".join(sp), stroke_width=sw, **st)
            d.path("".join(ray), stroke_width=sw * 1.4, **st)
        else:
            raise ValueError("sun style: rays | petal | rings | wheel")


def moon(d: Doc, x: float, y: float, r: float, color: str = "paste", ground: str = "ochre", name="moon"):
    with d.group(name):
        d.circle(x, y, r, fill=color)
        d.circle(x + r * 0.45, y - r * 0.2, r * 0.85, fill=ground)


def _lune_d(x, y, r, o, waxing=True):
    """Crescent/gibbous outline: disc of radius r minus an equal disc offset by o (0<o<2r),
    as ONE path (it never paints over neighbours, unlike cutting with a ground disc)."""
    h = math.sqrt(max(r * r - (o / 2) ** 2, 0.01))
    sgn = 1 if waxing else -1
    p1 = (x - sgn * o / 2, y - h)
    p2 = (x - sgn * o / 2, y + h)
    sw1 = 1 if waxing else 0
    return (f"M{_f1(p1[0])} {_f1(p1[1])}A{_f1(r)} {_f1(r)} 0 1 {sw1} {_f1(p2[0])} {_f1(p2[1])}"
            f"A{_f1(r)} {_f1(r)} 0 0 {1 - sw1} {_f1(p1[0])} {_f1(p1[1])}Z")


def moon_phase(d: Doc, x, y, r, phase=0.25, color="paste", name="moon", halo=None):
    """Moon at a phase: 0 new, 0.25 waxing crescent-half, 0.5 full, 0.75 waning. New moon is a
    dotted ring (the dark moon is still 'drawn'); full moon is a disc, by default with a
    dotted halo. Lit part is one path, so nothing behind is painted over."""
    sw = max(1.2, r * 0.1)
    lit = 1 - abs(2 * phase - 1)            # 0 new .. 1 full
    with d.group(name):
        if lit < 0.08:
            d.path(_pd(_wobble_ring(d, x, y, r, 0.02), True), fill="none", stroke=color, stroke_width=sw,
                   stroke_linecap="round", stroke_dasharray=f"0.01 {_f1(r * 0.32)}")
        elif lit > 0.92:
            d.circle(x, y, r, fill=color)
            if halo is None or halo:
                d.path(_pd(_wobble_ring(d, x, y, r * 1.3, 0.02), True), fill="none", stroke=color, stroke_width=sw * 0.8,
                       stroke_linecap="round", stroke_dasharray=f"0.01 {_f1(r * 0.28)}")
        else:
            o = r * (0.35 + 1.6 * lit)          # offset of the cutting disc: small = thin crescent
            d.path(_lune_d(x, y, r, min(o, 1.92 * r), waxing=phase < 0.5), fill=color)


def moon_cycle(d: Doc, x0, y, x1, r, n=7, color="paste", name="moon-cycle"):
    """A row of moons from new to full to new (the Warli calendar is lunar): a frieze for a sky."""
    with d.group(name):
        for i in range(n):
            ph = i / (n - 1)
            moon_phase(d, x0 + (x1 - x0) * i / (n - 1), y, r, phase=ph if ph < 1 else 0.999, color=color,
                       name="moon", halo=False)


def _star_def(d: Doc, kind, s, color):
    sw = max(1.0, s * 0.22)
    st = dict(fill="none", stroke=color, stroke_width=sw, stroke_linecap="round")
    def build():
        if kind == "cross":
            d.path(f"M{_f1(-s)} 0H{_f1(s)}M0 {_f1(-s)}V{_f1(s)}", **st)
        elif kind == "x":
            k = s * 0.75
            d.path(f"M{_f1(-k)} {_f1(-k)}L{_f1(k)} {_f1(k)}M{_f1(-k)} {_f1(k)}L{_f1(k)} {_f1(-k)}", **st)
        elif kind == "spark":
            k = s * 0.55
            d.path(f"M{_f1(-s * 1.3)} 0H{_f1(s * 1.3)}M0 {_f1(-s * 1.3)}V{_f1(s * 1.3)}"
                   f"M{_f1(-k)} {_f1(-k)}L{_f1(k)} {_f1(k)}M{_f1(-k)} {_f1(k)}L{_f1(k)} {_f1(-k)}",
                   **dict(st, stroke_width=sw * 0.8))
        else:  # dot
            d.circle(0, 0, s * 0.42, fill=color)
    return d.define(f"star-{kind}-{_f1(s)}-{color}", build, name=f"star-{kind}")


def stars(d: Doc, box, n=60, s=5.0, color="paste", keepout=(), mix=(("dot", 5), ("cross", 3), ("x", 1), ("spark", 1)),
          min_gap=None, name="stars"):
    """Scatter stars in box=(x0,y0,x1,y1): small crosses, x's, dots and a few sparks, spaced by
    a dart-throw so they never clump or form a grid. keepout = circles (x, y, r) or rects
    (x0, y0, x1, y1) to avoid (planets, figures). Returns the placed points."""
    x0, y0, x1, y1 = box
    min_gap = min_gap or s * 4
    kinds = [k for k, w in mix for _ in range(w)]
    ids = {k: _star_def(d, k, s, color) for k in dict.fromkeys(kinds)}   # a set would change the file on every run
    big = {k: _star_def(d, k, s * 1.5, color) for k in ("cross", "spark")}
    rng = d.rng
    placed = []

    def blocked(x, y):
        for k in keepout:
            if len(k) == 3:
                if math.hypot(x - k[0], y - k[1]) < k[2] + s * 1.6:
                    return True
            elif k[0] - s <= x <= k[2] + s and k[1] - s <= y <= k[3] + s:
                return True
        return any(math.hypot(x - px, y - py) < min_gap for px, py in placed)
    tries = 0
    with d.group(name):
        while len(placed) < n and tries < n * 60:
            tries += 1
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
            if blocked(x, y):
                continue
            placed.append((x, y))
            k = rng.choice(kinds)
            ref = big[k] if k in big and rng.random() < 0.2 else ids[k]
            d.use(ref, transform=f"translate({_f1(x)} {_f1(y)})")
    return placed


def orbit_radii(r0, r1, n, rng, spread=0.35):
    """n radii from r0 to r1 spaced BY EYE: gaps vary +-spread and loosely widen outward."""
    w = [(1 + 0.04 * i) * rng.uniform(1 - spread, 1 + spread) for i in range(n - 1)]
    tot = sum(w)
    out, acc = [r0], r0
    for g in w:
        acc += (r1 - r0) * g / tot
        out.append(acc)
    return out


def orbit(d: Doc, cx, cy, r, color="paste", style="dots", sw=None, wobble=0.018, drift=0.012, name="orbit"):
    """Hand-drawn orbit: a slightly wobbly, slightly squashed loop (never a compass circle),
    drawn as a Warli dotted line (default), a dash line or a plain line. Returns at(deg) ->
    (x, y), the point on THIS wobbly loop, for placing a planet exactly on its path."""
    # a painter re-finds the centre by eye for every loop: drift it a little
    cx += d.rng.uniform(-drift, drift) * r
    cy += d.rng.uniform(-drift, drift) * r
    pts = _wobble_ring(d, cx, cy, r, wobble)
    sw = sw or max(1.4, r * 0.006 + 1.2)
    kw = dict(fill="none", stroke=color, stroke_width=sw, stroke_linecap="round", stroke_linejoin="round")
    if style == "dots":
        kw["stroke_dasharray"] = f"0.01 {_f1(sw * 3.2)}"
    elif style == "dash":
        kw["stroke_dasharray"] = f"{_f1(sw * 3)} {_f1(sw * 3)}"
    with d.group(name):
        d.path(_pd(pts, True), **kw)
    n = len(pts)

    def at(deg):
        t = (deg % 360) / 360 * n
        i = int(t) % n
        f = t - int(t)
        a, b = pts[i], pts[(i + 1) % n]
        return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
    return at


def planet(d: Doc, x, y, r, fill="dots", ring=False, ring_angle=-18, color="paste", ground="indigo",
           name="planet", wobble=0.03):
    """A planet the Warli way: a hand-drawn circle filled with Warli marks.
    fill: solid | dots (dot grid) | ticks (bands of short slanted ticks, the 'striped' giant)
          | rings (concentric wobbly rings + centre dot) | half (one half filled) | spiral
          | hatch (crosshatch, as on hut roofs)
    ring=True: the ringed planet's ONE cue - a straight band of dots crossing the disc and
    running out past both edges, with a short stroke at each end. Never an ellipse ring.
    The disc is first painted in `ground` so orbit lines behind it are interrupted."""
    sw = max(1.4, r * 0.1)
    st = dict(fill="none", stroke=color, stroke_width=sw, stroke_linecap="round", stroke_linejoin="round")
    rng = d.rng
    out = _wobble_ring(d, x, y, r, wobble, n=max(18, int(r * 0.9)))
    with d.group(name):
        d.path(_pd(out, True), fill=ground if fill != "solid" else color, stroke=color, stroke_width=sw,
               stroke_linejoin="round")
        ri = r - sw * 1.6
        if fill == "dots":
            step = max(r * 0.27, sw * 2.4)
            dots = []
            j = 0
            yy = y - ri
            while yy <= y + ri:
                half = math.sqrt(max(ri * ri - (yy - y) ** 2, 0))
                xx = x - half + (step / 2 if j % 2 else 0) + step * 0.25
                while xx <= x + half - step * 0.25:
                    dots.append(f"M{_f1(xx)} {_f1(yy)}h.01")
                    xx += step
                yy += step * 0.87
                j += 1
            d.path("".join(dots), fill="none", stroke=color, stroke_width=r * 0.12, stroke_linecap="round")
        elif fill == "ticks":
            # banded giant: hand-drawn rules across the disc; alternate bands carry a row of
            # short upright ticks (a Warli ladder band), the others a row of dots
            nb = 7
            gap = 2 * ri / nb
            seg, dots = [], []
            for k in range(1, nb):
                yy = y - ri + k * gap + rng.uniform(-0.08, 0.08) * gap
                half = math.sqrt(max(ri * ri - (yy - y) ** 2, 0))
                seg.append(_pd([(x - half, yy), (x, yy + rng.uniform(-0.05, 0.05) * gap), (x + half, yy)]))
            for k in range(nb):
                yc = y - ri + (k + 0.5) * gap
                half = math.sqrt(max(ri * ri - (yc - y) ** 2, 0)) - gap * 0.35
                if half <= 0:
                    continue
                xx = x - half
                step = gap * 0.42
                while xx <= x + half:
                    if k % 2 == 0:
                        seg.append(_pd([(xx, yc - gap * 0.28), (xx + gap * 0.06, yc + gap * 0.28)]))
                    else:
                        dots.append(f"M{_f1(xx)} {_f1(yc)}h.01")
                    xx += step * (1 if k % 2 == 0 else 1.25)
            d.path("".join(seg), **dict(st, stroke_width=sw * 0.6))
            if dots:
                d.path("".join(dots), fill="none", stroke=color, stroke_width=gap * 0.3, stroke_linecap="round")
        elif fill == "rings":
            for f in (0.72, 0.45):
                d.path(_pd(_wobble_ring(d, x, y, r * f, wobble * 1.4, n=24), True), **dict(st, stroke_width=sw * 0.8))
            d.circle(x, y, r * 0.16, fill=color)
        elif fill == "half":
            a = math.radians(rng.uniform(-25, 25))
            ux, uy = math.cos(a), math.sin(a)
            p1 = (x - uy * ri, y + ux * ri)
            p2 = (x + uy * ri, y - ux * ri)
            d.path(f"M{_f1(p1[0])} {_f1(p1[1])}A{_f1(ri)} {_f1(ri)} 0 0 1 {_f1(p2[0])} {_f1(p2[1])}Z", fill=color)
        elif fill == "spiral":
            pts = []
            turns = 2.6
            for i in range(60):
                t = i / 59
                rr = ri * 0.95 * t
                th = t * turns * 2 * math.pi
                pts.append((x + rr * math.cos(th), y + rr * math.sin(th)))
            d.path(_pd(pts), **dict(st, stroke_width=sw * 0.8))
        elif fill == "hatch":
            seg = []
            step = r * 0.26
            for sgn in (1, -1):
                c = -2 * ri
                while c <= 2 * ri:
                    # line x - sgn*y = c through the disc
                    ox, oy = c / 2, -sgn * c / 2
                    dist = abs(c) / math.sqrt(2)
                    if dist < ri:
                        hl = math.sqrt(ri * ri - dist * dist)
                        dx, dy = 1 / math.sqrt(2), sgn / math.sqrt(2)
                        seg.append(_pd([(x + ox - dx * hl, y + oy - dy * hl), (x + ox + dx * hl, y + oy + dy * hl)]))
                    c += step * math.sqrt(2)
            d.path("".join(seg), **dict(st, stroke_width=sw * 0.55))
        if ring:
            a = math.radians(ring_angle)
            ux, uy = math.cos(a), math.sin(a)
            L = r * 1.75
            n = 15
            dots_in, dots_out = [], []
            for i in range(n):
                t = -L + 2 * L * i / (n - 1)
                px, py = x + ux * t, y + uy * t
                (dots_in if abs(t) < r - sw else dots_out).append(f"M{_f1(px)} {_f1(py)}h.01")
            dw = r * 0.15
            if fill in ("solid", "half"):
                d.path("".join(dots_in), fill="none", stroke=ground, stroke_width=dw, stroke_linecap="round")
            else:
                # clear a lane across the fill, then dots in paint
                p1 = (x - ux * (r - sw), y - uy * (r - sw))
                p2 = (x + ux * (r - sw), y + uy * (r - sw))
                d.path(_pd([p1, p2]), fill="none", stroke=ground, stroke_width=dw * 2.2, stroke_linecap="butt")
                d.path("".join(dots_in), fill="none", stroke=color, stroke_width=dw, stroke_linecap="round")
            d.path("".join(dots_out), fill="none", stroke=color, stroke_width=dw, stroke_linecap="round")
            ends = []
            for sgn in (-1, 1):
                ex, ey = x + ux * sgn * (L + r * 0.22), y + uy * sgn * (L + r * 0.22)
                ends.append(_pd([(ex - uy * r * 0.2, ey + ux * r * 0.2), (ex + uy * r * 0.2, ey - ux * r * 0.2)]))
            d.path("".join(ends), **dict(st, stroke_width=sw * 0.9))
    return dict(top=(x, y - r), r=r)


def comet(d: Doc, x, y, r, angle=200, tail=None, color="paste", name="comet"):
    """Comet: a dot head with a fan of long thin TRIANGLES streaming back (angle = direction
    the tail points, degrees, 0 = right, 90 = down) and a few dots in the tail."""
    tail = tail or r * 9
    with d.group(name):
        d.circle(x, y, r, fill=color)
        tri = []
        dots = []
        for k, (da, lf, wf) in enumerate(((-11, 0.78, 0.5), (-4, 1.0, 0.75), (4, 0.92, 0.7), (11, 0.66, 0.45))):
            a = math.radians(angle + da)
            b = math.radians(angle + da + 90)
            L = tail * lf * d.rng.uniform(0.92, 1.05)
            w = r * wf
            bx, by = x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6
            tri.append(_pd([(bx + math.cos(b) * w, by + math.sin(b) * w), (x + math.cos(a) * L, y + math.sin(a) * L),
                            (bx - math.cos(b) * w, by - math.sin(b) * w)], True))
            for f in (0.45, 0.7):
                if k in (0, 3):
                    q = math.radians(angle + da * 1.9)
                    dots.append(f"M{_f1(x + math.cos(q) * L * f)} {_f1(y + math.sin(q) * L * f)}h.01")
        d.path("".join(tri), fill=color)
        d.path("".join(dots), fill="none", stroke=color, stroke_width=r * 0.55, stroke_linecap="round")


def constellation(d: Doc, x, y, s, pose="archer", prop="bow", facing=1, color="paste_shade", star="paste",
                  name="constellation"):
    """A constellation as the village would see it: a faint stick figure (default the hunter -
    Mriga / Orion is a hunter and his deer in Indian sky-lore) with a star at the head, hands
    and feet. Returns the star points."""
    with d.group(name):
        p = person(d, x, y, s, pose=pose, prop=prop, facing=facing, color=color, name="figure")
        pts = [p["head"], p["hand_f"], p["hand_b"], p["foot_f"], p["foot_b"]]
        ref = _star_def(d, "spark", s * 0.09, star)
        for (px, py) in pts:
            d.use(ref, transform=f"translate({_f1(px)} {_f1(py)})")
    return pts
