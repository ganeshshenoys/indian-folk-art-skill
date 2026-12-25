"""Build the Madhubani samples in ../samples/.

    python3 scripts/examples_madhubani.py             # all
    python3 scripts/examples_madhubani.py kohbar      # one, by name

Each function is a complete, commented composition: border first, then the scene-aware
ground, then the hero, then supporting motifs (the order a Mithila painter works in)."""

import math
import os
import sys

import madhubani as M
from svgkit import Doc

OUT = os.path.join(os.path.dirname(__file__), "..", "samples")

CREDIT = (
    "<desc>Inspired by Mithila (Madhubani) painting, a GI-registered women's art of the Mithila region, "
    "Bihar. Original paintings are made by Mithila artists - buy from them.</desc>"
)
PANEL = [
    ("rule", 4, ("ink",)),
    ("singada", 42, ("vermilion", "turmeric")),
    ("rule", 3, ("ink",)),
    ("hatch", 9, ("ink", "cream")),
]

FRAME = [
    ("rule", 6, ("ink",)),
    ("sawtooth", 26, ("vermilion", "turmeric")),
    ("rule", 4, ("ink",)),
    ("hatch", 14, ("ink", "cream")),
    ("vine", 34, ("leaf", "cream")),
    ("rule", 4, ("ink",)),
]


def fish_pair(kachni=False):
    """Wedding medallion: two fish locked in one circle (mouths meet, tails cross) on a
    rippled water disc, inside a pond of tiny fish and lotus buds."""
    pal = M.KACHNI if kachni else M.PALETTE
    name = "madhubani-fish-pair-kachni" if kachni else "madhubani-fish-pair"
    d = Doc(
        1000,
        1000,
        title="Madhubani fish pair" + (" (Kachni)" if kachni else ""),
        palette=pal,
        seed=4,
        tradition="madhubani-kachni" if kachni else "madhubani",
    )
    d.raw(CREDIT)
    M.background(d)
    frame = (
        FRAME
        if not kachni
        else [
            ("rule", 5, ("ink",)),
            ("hatch", 18, ("ink", "cream")),
            ("scallop", 42, ("vermilion", "paper")),
            ("rule", 4, ("ink",)),
        ]
    )
    ix, iy, iw, ih = M.border_frame(d, 20, 20, 960, 960, frame)
    cx, cy, R = 500, 500, 365
    corners = [
        (ix + 62, iy + 62, 52),
        (ix + iw - 62, iy + 62, 52),
        (ix + 62, iy + ih - 62, 52),
        (ix + iw - 62, iy + ih - 62, 52),
    ]
    # ground outside the medallion: a living pond (tiny fish + lotus buds on ripples)
    M.field(d, "pond", ("rect", ix, iy, iw, ih), keepout=[(cx, cy, R + 12)] + corners, step=30)
    with d.group("medallion"):
        M.double_outline(d, M.circle_d((cx, cy), R), "cream", band="vermilion", gap=10, lw=2)
        M.field(d, "water", ("circle", cx, cy, R - 7), step=34, name="medallion-water")
        M.fish_pair(
            d,
            cx,
            cy,
            212,
            **(
                {}
                if not kachni
                else dict(
                    colors1=dict(head="paper", a="vermilion", b="ink", c="paper", tail="vermilion", fin="vermilion"),
                    colors2=dict(head="vermilion", a="paper", b="vermilion", c="paper", tail="paper", fin="paper"),
                )
            ),
        )
        M.rosette(d, cx, cy, 70, petals=10, fill="vermilion", center="turmeric")
        M.rosette(d, cx, cy, 34, petals=8, fill="turmeric", center="vermilion")
    with d.group("corners"):
        for x, y, _ in corners:
            M.rosette(d, x, y, 44, petals=10, fill="rose")
    d.save(os.path.join(OUT, name + ".svg"))


def fish_ring_plate():
    """'Kohbar' fish plate: eight fish with mouths joined on a central rosette, a flower
    between every pair, on a net-hatched yellow face; zigzag rim outside, scallops inside."""
    d = Doc(1000, 1000, title="Madhubani Kohbar fish ring plate", palette=M.PALETTE, seed=21, tradition="madhubani")
    d.raw(CREDIT)
    M.background(d)
    cx = cy = 500
    r_in = M.plate_frame(d, cx, cy, 480, ground="turmeric")
    M.field(d, "net", ("circle", cx, cy, r_in + 2), step=34, name="plate-net")
    M.fish_ring(d, cx, cy, 78, r_in - 24, n=8)
    d.save(os.path.join(OUT, "madhubani-fish-ring-plate.svg"))


def border_pattern():
    d = Doc(1200, 600, title="Madhubani border pattern", palette=M.PALETTE, seed=8, tradition="madhubani")
    d.raw(CREDIT)
    M.background(d)
    bands = [
        ("rule", 5, ("ink",)),
        ("singada", 30, ("violet", "turmeric")),
        ("rule", 3, ("ink",)),
        ("dots", 24, ("indigo", "cream")),
        ("hatch", 12, ("ink", "cream")),
        ("scallop", 44, ("rose", "turmeric")),
        ("rule", 3, ("ink",)),
        ("vine", 50, ("leaf", "cream")),
        ("rule", 3, ("ink",)),
        ("checker", 24, ("vermilion", "cream")),
        ("petals", 40, ("vermilion", "turmeric")),
        ("hatch", 12, ("ink", "cream")),
        ("chevron", 32, ("leaf", "saffron")),
        ("rule", 3, ("ink",)),
        ("dots", 24, ("vermilion", "cream")),
        ("sawtooth", 28, ("indigo", "turmeric")),
        ("rule", 5, ("ink",)),
    ]
    total = sum(t for _, t, _ in bands)
    M.border_strip(d, 0, (600 - total) / 2, 1200, bands, name="border-strip")
    d.save(os.path.join(OUT, "madhubani-border-pattern.svg"))


def peacock_tree():
    """Tree of life with two perched peacocks whose long trains HANG down either side of
    the banded trunk (body plan 2); faced sun and moon as witnesses. The ground is a
    grove of packed single-vein leaves radiating from the crown and hugging every motif."""
    d = Doc(1000, 1250, title="Madhubani tree of life with peacocks", palette=M.PALETTE, seed=12, tradition="madhubani")
    d.raw(CREDIT)
    M.background(d)
    ix, iy, iw, ih = M.border_frame(d, 20, 20, 960, 1210, FRAME)
    tx, ty, th = 500, 1080, 860

    def motifs():
        M.sun_face(d, ix + 98, iy + 98, 52)
        M.moon(d, ix + iw - 95, iy + 95, 50)
        info = M.tree_of_life(d, tx, ty, th, birds=False)
        tips = info["tips"]
        # perch on the second branch of each side; the pair is drawn once and mirrored
        tip = tips[5]
        M.twin(
            d,
            "peacocks",
            lambda: M.peacock_hanging(
                d, tip[0] - tx - 40, tip[1] + 6, 175, facing=-1, name="peacock", tail_len=2.05, sway=0.1
            ),
            tx,
        )
        for sx_, fc in ((-1, "leaf"), (1, "rose")):
            M.parrot(d, tx + sx_ * th * 0.13, ty - th * 0.69, th * 0.08, facing=sx_, fill=fc)

    M.draw_behind(
        d,
        motifs,
        lambda fp: M.field(d, "grove", ("rect", ix, iy, iw, ty - iy), keepout=[fp], step=40, flow=(tx, ty - th * 0.55)),
    )
    with d.group("ground"):
        M.border_strip(
            d,
            ix,
            ty,
            iw,
            [
                ("rule", 3, ("ink",)),
                ("scallop", 40, ("leaf", "turmeric")),
                ("hatch", 12, ("ink", "cream")),
                ("rule", 3, ("ink",)),
            ],
            name="earth",
        )
        M.field(d, "water", ("rect", ix, ty + 58, iw, iy + ih - ty - 58), step=30, name="pond-strip")
    d.save(os.path.join(OUT, "madhubani-peacock-tree-of-life.svg"))


def dancing_peacock():
    """The hero peacock: a dancing bird whose huge fan of eye-spot plumes fills the panel
    (body plan 1). Peacocks dance before the rain, so the ground is a leaf grove with
    lotus plants; the faced sun watches. Vine-and-sawtooth frame."""
    W, H = 1000, 1250
    d = Doc(W, H, title="Madhubani dancing peacock", palette=M.PALETTE, seed=44, tradition="madhubani")
    d.raw(CREDIT)
    M.background(d)
    ix, iy, iw, ih = M.border_frame(
        d,
        20,
        20,
        W - 40,
        H - 40,
        [
            ("rule", 6, ("ink",)),
            ("sawtooth", 26, ("leaf", "turmeric")),
            ("rule", 4, ("ink",)),
            ("vine", 34, ("vermilion", "cream")),
            ("rule", 4, ("ink",)),
        ],
    )
    gy = iy + ih - 120
    px, s = W / 2 + 10, 360

    def motifs():
        M.peacock_dancing(d, px, gy, s, facing=1)
        M.sun_face(d, ix + 92, iy + 92, 48)
        M.moon(d, ix + iw - 88, iy + 88, 46)
        for k, x in enumerate((ix + 70, ix + iw - 70)):
            top = (x, gy - 250 - 40 * k)
            M.leaf_spray(d, (x, gy), top, bend=0.05 * (1 if k else -1), pairs=6, leaf_len=34, lw=1.3, name="plant")
            M.lotus(d, top[0], top[1], 50, fill=["vermilion", "rose"][k], name="plant-lotus")

    M.draw_behind(
        d,
        motifs,
        lambda fp: M.field(d, "grove", ("rect", ix, iy, iw, gy - iy), keepout=[fp], step=36, flow=(px, gy - s * 0.46)),
    )
    with d.group("ground"):
        M.border_strip(
            d,
            ix,
            gy,
            iw,
            [
                ("rule", 3, ("ink",)),
                ("scallop", 40, ("leaf", "turmeric")),
                ("hatch", 12, ("ink", "cream")),
                ("rule", 3, ("ink",)),
            ],
            name="earth",
        )
        M.field(d, "pond", ("rect", ix, gy + 58, iw, iy + ih - gy - 58), step=30, name="pond-strip")
    d.save(os.path.join(OUT, "madhubani-dancing-peacock.svg"))


def kohbar():
    """KOHBAR (nuptial-chamber) card, portrait: the purain with women's faces in its lotus circles rising from a
    kalash, ONE bamboo grove, sun and moon in the top corners, snake, turtles, parrots and fish, and the
    bride and groom arriving in palanquins in the lower corners. Net ground, singada border."""
    d = Doc(1000, 1400, title="Kohbar", palette=M.NATURAL, tradition="madhubani", seed=5)
    d.raw(CREDIT)
    M.background(d, "cream")
    ix, iy, iw, ih = M.border_frame(d, 16, 16, 968, 1368, PANEL)
    cx, cy, rr = 450, 470, 185

    def mot():
        M.purain(d, cx, cy, rr, stem_top=205, stem_bottom=850)
        M.sun_face(d, 165, 165, 54)
        M.moon(d, 850, 160, 48)
        M.bamboo_grove(d, 808, 860, 550, n=3)
        M.snake(d, [(105, 905), (165, 845), (100, 770), (160, 700), (110, 630)], 13)
        M.turtle(d, 142, 385, 92, angle=20)
        M.turtle(d, 745, 955, 88, angle=-60)
        M.parrot(d, 300, 960, 74)
        M.parrot(d, 690, 250, 62, facing=-1)
        M.fish(d, 150, 995, 135, angle=-10)
        M.fish(d, 590, 985, 125, angle=190, colors=dict(M.FISH_COLORS, head="saffron", a="leaf", b="vermilion"))
        M.palanquin(d, 274, 1320, 196, riders=("bride",))
        M.palanquin(
            d,
            722,
            1320,
            196,
            facing=-1,
            riders=("groom",),
            cloth="indigo",
            roof="vermilion",
            bearer_kurtas=("vermilion", "leaf"),
        )

    def gr(fp):
        M.field(d, "net", ("rect", ix, iy, iw, ih), keepout=[fp], step=78, lw=1.1)
        M.fill_life(d, ("rect", ix + 22, iy + 22, iw - 44, ih - 44), keepout=[fp], size=40, spacing=2.15, water_y=800)

    M.draw_behind(d, mot, gr)
    d.save(os.path.join(OUT, "madhubani-kohbar.svg"))


def chhath():
    """Chhath: three women in the river, each in her own sari, offer soops of fruit and a lamp to the sun.
    The top third stays quiet for a headline; the river comes up over their feet."""
    d = Doc(1080, 1350, title="Chhath", palette=M.NATURAL, tradition="madhubani", seed=5)
    d.raw(CREDIT)
    M.background(d)
    ix, iy, iw, ih = M.border_frame(d, 16, 16, 1048, 1318, PANEL)
    wy = 820
    b = iy + ih

    def mot():
        M.sun_face(d, 540, 535, 104)
        M.sari_woman(d, 278, 1268, 585, facing=1, offering="soop")
        M.sari_woman(
            d,
            812,
            1268,
            540,
            facing=-1,
            sari="turmeric",
            border="vermilion",
            buti="vermilion",
            blouse="indigo",
            offering="soop",
        )
        M.sari_woman(d, 545, 1270, 392, facing=1, sari="leaf", border="saffron", blouse="vermilion", offering="diya")

    def gr(fp):
        M.field(d, "strokes", ("rect", ix, iy, iw, wy - iy), keepout=[fp], step=38, lw=1.3)
        M.fill_life(
            d,
            ("rect", ix + 10, 430, iw - 20, wy - 440),
            keepout=[fp],
            size=44,
            kinds=("bird", "flower"),
            colors=("vermilion", "leaf", "saffron", "indigo"),
        )
        M.field(d, "pond", ("rect", ix, wy, iw, b - wy), keepout=[fp], step=46)

    M.draw_behind(d, mot, gr)
    # the river comes up over their feet, lamps afloat on it
    fy = 1185
    bank = [(ix, fy + 6), (ix + 200, fy - 4), (ix + 480, fy + 8), (ix + 760, fy - 5), (ix + iw, fy + 4)]
    w = M.runs_d([bank, [(ix + iw, fy + 4), (ix + iw, b)], [(ix + iw, b), (ix, b)], [(ix, b), (ix, fy + 6)]])
    with d.group("river-front"):
        d.path(w, fill="indigo")
        M.pattern_fill(d, w, (ix, fy - 8, ix + iw, b), "wave", 15, "cream", 1.6, name="river-waves")
        M.outline_only(d, M.smooth_d(bank), gap=5, lw=1.6, closed=False)
        for x, y, c in (
            (130, 1262, "saffron"),
            (330, 1282, "vermilion"),
            (540, 1264, "turmeric"),
            (750, 1284, "leaf"),
            (950, 1262, "vermilion"),
        ):
            M.diya(d, x, y, 62, fill=c)
    d.save(os.path.join(OUT, "madhubani-chhath.svg"))


def woman_under_tree():
    """A village woman carrying a pot under an arching tree, a peacock on the bough, the
    faced sun watching; singada triangle border; open light-blue ground (the contemporary
    variant the reference allows) with flowering plants at her feet."""
    W, H = 1000, 1300
    d = Doc(W, H, title="Madhubani woman under a tree", palette=M.PALETTE, seed=31, tradition="madhubani")
    d.raw(CREDIT)
    M.background(d)
    ix, iy, iw, ih = M.border_frame(
        d,
        18,
        18,
        W - 36,
        H - 36,
        [
            ("rule", 5, ("ink",)),
            ("singada", 44, ("violet", "turmeric")),
            ("rule", 4, ("ink",)),
            ("hatch", 10, ("ink", "cream")),
            ("rule", 3, ("ink",)),
        ],
    )
    gy = iy + ih - 70
    panel = M.clip(d, M.poly_d([(ix, iy), (ix + iw, iy), (ix + iw, iy + ih), (ix, iy + ih)]), "panel")
    with d.group("panel", clip_path=panel):
        d.rect(ix, iy, iw, ih, fill="sky")
        perch = M.bower_tree(
            d,
            ix + iw * 0.8,
            gy,
            ih * 0.76,
            reach=0.7,
            side=-1,
            bark_fill="umber",
            bark_pats=("grain", "dots", "grain", "zigzag"),
        )
        M.sun_face(d, ix + iw - 105, iy + 108, 58, eye="fish")
        px, py = perch[1]
        M.peacock_hanging(
            d,
            px + 10,
            py + 4,
            120,
            facing=1,
            name="peacock-on-bough",
            tail_len=1.3,
            sway=0.18,
            colors=dict(body="indigo", wing=("turmeric", "rose", "leaf"), tail=("vermilion", "turmeric", "indigo")),
        )
    with d.group("ground"):
        M.border_strip(
            d,
            ix,
            gy,
            iw,
            [
                ("rule", 3, ("ink",)),
                ("scallop", 34, ("leaf", "sky")),
                ("hatch", 10, ("ink", "cream")),
                ("rule", 3, ("ink",)),
            ],
            name="earth",
        )
        M.field(d, "leaves", ("rect", ix, gy + 50, iw, iy + ih - gy - 50), step=26, name="earth-leaves")
    with d.group("plants"):
        for k, (x, hgt) in enumerate(((ix + 64, 250), (ix + 168, 120), (ix + iw - 58, 300))):
            top = (x + (8 if k % 2 else -8), gy - hgt)
            M.leaf_spray(d, (x, gy + 2), top, bend=0.05, pairs=4 if hgt < 200 else 7, leaf_len=34, lw=1.3, name="plant")
            M.lotus(d, top[0], top[1], 44, fill=["rose", "vermilion", "rose"][k], name="plant-lotus")
    M.sari_woman(d, ix + iw * 0.4, gy - 6, 560, facing=1, pot=True)
    d.save(os.path.join(OUT, "madhubani-woman-under-tree.svg"))


def solar_system():
    """The solar system told the Mithila way: the faced sun at the centre (as in every
    Madhubani sky), eight double-outlined, pattern-filled planets on hand-drawn ticked
    orbits over a hatched indigo night, and below, the Chhath story - two women standing in
    the river at dawn, offering water to the sun. See 'Translating modern subjects' in SKILL.md."""
    W, H = 1000, 1300
    d = Doc(W, H, title="Madhubani-inspired solar system", palette=M.PALETTE, seed=12, tradition="madhubani")
    d.raw(CREDIT)
    M.background(d)
    ix, iy, iw, ih = M.border_frame(d, 18, 18, W - 36, H - 36, FRAME)
    gy = iy + ih - 300  # river bank
    cx, cy = W / 2, iy + (gy - iy) / 2 - 4
    panel = M.clip(d, M.poly_d([(ix, iy), (ix + iw, iy), (ix + iw, gy), (ix, gy)]), "sky")
    with d.group("sky", clip_path=panel):
        d.rect(ix, iy, iw, gy - iy, fill="indigo")
        M.field(d, "hatch", ("rect", ix, iy, iw, gy - iy), step=60, ink="violet", lw=1.0, angle=45, name="night-hatch")
        with d.group("orbits"):
            rr = [134, 166, 203, 238, 279, 312, 343, 376]
            ats = [
                M.orbit(d, cx, cy, r, band="turmeric" if i % 2 else "cream", gap=2.6, lw=1.0, name=f"orbit-{i + 1}")
                for i, r in enumerate(rr)
            ]
        keep = [(cx, cy, 128)]
        with d.group("planets"):
            spec = [
                ("mercury", 12, "saffron", "dots", 210),
                ("venus", 18, "rose", "scales", 320),
                ("earth", 24, "sky", "wave", 35),
                ("mars", 19, "vermilion", "hatch", 140),
                ("jupiter", 42, "turmeric", "zigzag", 215),
                ("saturn", 31, "leaf", "net", 318),
                ("uranus", 24, "sky", "dots", 105),
                ("neptune", 24, "indigo", "scales", 250),
            ]
            for (nm, r, f, pat, a), at in zip(spec, ats):
                x, y = at(a)
                M.planet(d, x, y, r, fill=f, pattern=pat, ring=(nm == "saturn"), ring_fill="vermilion", name=nm)
                keep.append((x, y, r * (1.9 if nm == "saturn" else 1.3)))
                if nm == "earth":
                    M.moon(d, x + r + 18, y - 10, 11, name="earths-moon")
                    keep.append((x + r + 18, y - 10, 16))
        with d.group("stars"):
            placed = []
            for _ in range(500):
                if len(placed) >= 34:
                    break
                x, y = d.rng.uniform(ix + 20, ix + iw - 20), d.rng.uniform(iy + 20, gy - 20)
                if any(math.hypot(x - k[0], y - k[1]) < k[2] + 12 for k in keep + [(px, py, 40) for px, py in placed]):
                    continue
                placed.append((x, y))
                M.rosette(d, x, y, d.rng.choice((5, 6, 8)), petals=5, fill="turmeric", center="vermilion", name="star")
        M.sun_face(d, cx, cy, 68, eye="fish")
    with d.group("river"):
        M.border_strip(
            d,
            ix,
            gy,
            iw,
            [("rule", 3, ("ink",)), ("scallop", 30, ("leaf", "indigo")), ("rule", 3, ("ink",))],
            name="bank",
        )
        M.field(
            d,
            "pond",
            ("rect", ix, gy + 36, iw, iy + ih - gy - 36),
            step=30,
            name="river-pond",
            keepout=[("rect", ix + 150, gy + 30, 200, 270), ("rect", ix + iw - 350, gy + 30, 200, 270)],
        )
    with d.group("chhath"):
        # two different women (never one drawing mirrored), offering their soops to the sun
        M.sari_woman(d, ix + 250, gy + 250, 250, facing=1, offering="soop")
        M.sari_woman(
            d,
            ix + iw - 250,
            gy + 256,
            236,
            facing=-1,
            sari="turmeric",
            border="vermilion",
            buti="vermilion",
            blouse="indigo",
            offering="soop",
        )
    d.save(os.path.join(OUT, "madhubani-solar-system.svg"))


def fish_pair_kachni():
    """The same medallion in ink and one red."""
    fish_pair(kachni=True)


JOBS = (
    fish_pair,
    fish_pair_kachni,
    fish_ring_plate,
    border_pattern,
    peacock_tree,
    dancing_peacock,
    kohbar,
    chhath,
    woman_under_tree,
    solar_system,
)


if __name__ == "__main__":
    jobs = {job.__name__: job for job in JOBS}
    names = sys.argv[1:] or list(jobs)
    unknown = [name for name in names if name not in jobs]
    if unknown:
        sys.exit(f"unknown sample {', '.join(unknown)}; choose from {', '.join(jobs)}")
    for name in names:
        jobs[name]()
        print("built", name)
