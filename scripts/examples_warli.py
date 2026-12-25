"""Build the Warli samples in ../samples/.

    python3 scripts/examples_warli.py                 # all
    python3 scripts/examples_warli.py tarpa_dance     # one, by name

Compositions follow the layouts described in references/warli.md:
scattered narrative for harvest, one continuous spiral for the tarpa, a single giant cast net
for the fisherman genre. Every figure is a parametric W.person() with a named pose + props.
"""

import math
import os
import sys

import warli as W
from madhubani import smooth_d
from svgkit import Doc

OUT = os.path.join(os.path.dirname(__file__), "..", "samples")

CREDIT = (
    "<desc>Inspired by Warli painting, a GI-registered art of the Warli Adivasi community of Palghar, "
    "Maharashtra. Original paintings are made by Warli artists - buy from them.</desc>"
)


def harvest_scene():
    """Harvest as a scattered narrative (after the farming / village-life pieces): no single
    ground line; groups at different heights doing different work, joined by a path."""
    d = Doc(1200, 800, title="Warli-inspired harvest scene", palette=W.PALETTE, seed=3, tradition="warli")
    d.raw(CREDIT)
    G = "ochre"
    W.background(d, G)
    W.frame(d, 22)
    with d.group("sky"):
        W.sun(d, 100, 104, 30)
        W.moon(d, 958, 92, 26, ground=G)
        for i, (x, y, a) in enumerate(
            [
                (300, 92, -8),
                (372, 70, -4),
                (446, 96, 6),
                (520, 66, -2),
                (590, 92, 8),
                (668, 70, 0),
                (742, 100, 6),
                (816, 76, -6),
            ]
        ):
            W.bird_comb(d, x, y, 46, facing=1 if i % 3 else -1, angle=a)
    with d.group("hills-and-trees"):
        W.hill_line(d, 60, 1140, 270, 46, waves=5, hatch=0)
        W.tree_spray(d, 250, 262, 220, ground=G, name="mango")
        W.palm_climber(d, 1088, 300, 240, ground=G, squirrels=1)
        W.tree_spray(d, 500, 236, 110, ground=G, branches=5, roots=False, name="sapling")
        W.tree(d, 760, 236, 120, "leafy", name="flowering")
    with d.group("home"):
        W.hut_open(d, 790, 430, 160, 160, ground=G, wall_at=0.74)
        W.hearth(d, 828, 424, 58, ground=G)
        W.person(d, 880, 384, 44, pose="squat_cook", sex="f", facing=-1, name="cook")
        W.haystack(d, 650, 430, 80, 112, ground=G)
        W.haystack(d, 722, 430, 54, 78, ground=G)
    with d.group("cart"):
        W.bullock_cart(d, 290, 392, 70, facing=1, ground=G, riders=2)
        W.dog(d, 80, 412, 38, facing=1)
    with d.group("carriers"):
        W.person(d, 410, 372, 50, pose="carry_head", sex="f", prop="sheaf", facing=-1, vary=6)
        W.person(d, 480, 374, 50, pose="hip_child", sex="f", prop="child+pot", facing=-1, vary=6)
        W.person(d, 560, 372, 52, pose="kavad", sex="m", prop="kavad", facing=-1, vary=4)
    with d.group("field"):
        # paddy plots seen from above: hand-drawn irregular plots packed with tufts
        for k, (x0, y0, w, h) in enumerate(((60, 590, 220, 150), (300, 610, 200, 130), (520, 600, 170, 140))):
            W.field_plot(d, x0, y0, w, h, tuft=16, slant=(-0.15, 0.1, -0.05)[k])
        W.person(d, 110, 548, 48, pose="reap", sex="m", prop="sickle", vary=6)
        W.person(d, 205, 556, 46, pose="reap_low", sex="f", prop="sickle", vary=6)
        W.person(d, 300, 540, 48, pose="carry_head", sex="f", prop="sheaf", vary=6, facing=-1)
        W.person(d, 395, 556, 46, pose="transplant", sex="f", vary=6)
        W.person(d, 490, 548, 48, pose="reap", sex="m", prop="sickle", facing=-1, vary=8, tilt=44)
        W.person(d, 590, 540, 46, pose="wave", sex="m", prop="stick", vary=6, name="overseer")
        W.plough_team(d, 1040, 610, 70, facing=1)
        W.goat(d, 760, 720, 40, facing=-1)
        W.person(d, 860, 700, 46, pose="herd", prop="herd_stick", vary=5)
    with d.group("dance"):
        for k in range(4):
            W.person(
                d,
                690 + k * 42,
                506,
                36,
                pose=["joy", "dance_hop", "dance", "wave"][k],
                sex="m" if k % 2 else "f",
                vary=6,
                name="celebrant",
            )
        W.person(d, 870, 506, 40, pose="drum", prop="drum", facing=-1)
    with d.group("grass"):
        for x, y in (
            (600, 470),
            (380, 452),
            (240, 470),
            (150, 458),
            (980, 470),
            (1110, 470),
            (930, 760),
            (980, 755),
            (1110, 760),
            (680, 755),
            (610, 760),
        ):
            W.grass(d, x, y, 18)
    d.save(os.path.join(OUT, "warli-harvest-scene.svg"))


def tarpa_dance():
    """Tarpa dance as a single spiral (after the tarpa spirals in the study), with village
    life going on in the four corners while the dance goes round."""
    d = Doc(1000, 1000, title="Warli-inspired tarpa dance", palette=W.PALETTE, seed=11, tradition="warli")
    d.raw(CREDIT)
    G = "mud"
    W.background(d, G)
    W.frame(d, 20)
    W.tarpa_spiral(d, 500, 490, 92, 370, s=26, ground=G)
    with d.group("corner-top-left"):
        W.sun(d, 92, 92, 24)
        for x, y, a in ((180, 70, -6), (230, 96, 4), (150, 130, -10)):
            W.bird_comb(d, x, y, 34, angle=a)
    with d.group("corner-top-right"):
        W.moon(d, 905, 88, 22, ground=G)
        W.tree_spray(d, 912, 262, 150, ground=G, branches=6, name="mango")
        W.person(d, 806, 150, 30, pose="hip_child", sex="f", prop="child", vary=5)
    with d.group("corner-bottom-left"):
        W.hut_open(d, 50, 960, 120, 130, ground=G, wall_at=0.7)
        W.person(d, 92, 932, 30, pose="squat_cook", sex="f", facing=1)
        W.hearth(d, 124, 958, 34, ground=G)
        W.person(d, 200, 930, 32, pose="akimbo_pot", sex="f", prop="pots", facing=1, vary=5)
        W.dog(d, 50, 790, 30)
    with d.group("corner-bottom-right"):
        W.palm_climber(d, 930, 965, 200, ground=G, squirrels=0)
        W.cow(d, 790, 935, 56, facing=-1, calf=False)
        W.person(d, 860, 920, 30, pose="talk", sex="m", prop="stick", facing=-1)
        W.person(d, 140, 300, 32, pose="joy", sex="m", vary=5, name="onlooker")
        W.person(d, 85, 320, 30, pose="wave", sex="f", facing=1, name="onlooker")
    with d.group("grass"):
        for x, y in ((260, 960), (320, 965), (640, 962), (700, 958), (40, 600), (960, 520), (960, 600), (50, 450)):
            W.grass(d, x, y, 16)
    d.save(os.path.join(OUT, "warli-tarpa-dance.svg"))


def fisherman_net():
    """The fisherman's net genre (about 20 of the 238 study pieces): one man on the bank, one
    huge cast net fanning down into the water, fish in and around it. Dark 'kohl' cloth ground,
    the contemporary variant of white on black."""
    d = Doc(800, 1100, title="Warli-inspired fisherman's net", palette=W.PALETTE, seed=21, tradition="warli")
    d.raw(CREDIT)
    G = "kohl"
    W.background(d, G)
    W.frame(d, 20)
    with d.group("sky"):
        W.moon(d, 560, 92, 28, ground=G)
        for x, y, a in (
            (120, 90, -8),
            (180, 70, -4),
            (240, 104, 4),
            (300, 80, -2),
            (160, 140, 6),
            (360, 120, 0),
            (430, 92, -6),
        ):
            W.bird_comb(d, x, y, 36, angle=a, facing=1)
    with d.group("bank"):
        W.tree_spray(d, 120, 300, 190, ground=G, branches=7, name="tree")
        W.palm_climber(d, 690, 300, 200, ground=G, climber=False, squirrels=1)
        d.path("M40 300H760", stroke="paste", stroke_width=3, fill="none")
        d.path(
            "M40 309H760",
            stroke="paste",
            stroke_width=2.2,
            stroke_dasharray="0.01 8",
            stroke_linecap="round",
            fill="none",
        )
        for x in (220, 250, 290, 520, 560, 600):
            W.grass(d, x, 298, 18)
        W.person(d, 530, 258, 40, pose="carry_head", sex="f", prop="basket", facing=-1, vary=5, name="wife")
    with d.group("fisherman"):
        pts = W.person(d, 372, 244, 54, pose="cast_net", facing=1, name="fisherman")
    ax, ay = pts["hand_f"]
    with d.group("water"):
        rip = []
        for _ in range(70):
            x = d.rng.uniform(50, 750)
            y = d.rng.uniform(330, 1060)
            # keep ripples off the net
            t = (y - ay) / (1010 - ay)
            if abs(x - ax) < 330 * max(0, min(1, t)) + 30 and y < 1040:
                continue
            L = d.rng.uniform(14, 30)
            rip.append(f"M{x:.0f} {y:.0f}q{L / 4:.0f} -4 {L / 2:.0f} 0t{L / 2:.0f} 0")
        d.path("".join(rip), stroke="paste", stroke_width=1.6, fill="none", stroke_linecap="round", opacity=0.9)
        for k in range(16):
            side = -1 if k % 2 else 1
            y = 380 + (k // 2) * 80 + d.rng.uniform(-14, 14)
            t = (y - ay) / (1010 - ay)
            x = ax + side * (330 * t + 60 + d.rng.uniform(0, 40))
            if 40 < x < 760:
                W.fish(d, x, y, 26, angle=d.rng.uniform(-25, 25), facing=-side)
    W.fishing_net(d, ax, ay + 4, 660, 1010 - ay, ribs=18, rows=26, fish_in=12)
    d.save(os.path.join(OUT, "warli-fisherman-net.svg"))


def icon_set():
    """20 single motifs on ochre tiles: a starter kit for UI / product use."""
    d = Doc(1200, 900, title="Warli-inspired icon set", palette=W.PALETTE, seed=5, tradition="warli")
    d.raw(CREDIT)
    G = "ochre"
    with d.group("background"):
        d.rect(0, 0, 1200, 900, fill="#F6EFE4")
    names = [
        "sun",
        "moon",
        "tree",
        "palm-climber",
        "hut-cooking",
        "woman-pots",
        "tarpa-player",
        "drummer",
        "archer",
        "reaper",
        "kavad-carrier",
        "dancers",
        "bullock",
        "goat",
        "dog",
        "deer",
        "bird",
        "fishing-net",
        "cow-calf",
        "lagna-chauk",
    ]
    cols, cw, ch = 5, 240, 225
    for i, n in enumerate(names):
        r, c = divmod(i, cols)
        x0, y0 = c * cw, r * ch
        cx, cy = x0 + cw / 2, y0 + ch / 2
        with d.group(f"icon-{n}"):
            d.rect(x0 + 14, y0 + 12, cw - 28, ch - 24, rx=20, fill=G)
            if n == "sun":
                W.sun(d, cx, cy, 30)
            elif n == "moon":
                W.moon(d, cx - 6, cy, 42, ground=G)
            elif n == "tree":
                W.tree_spray(d, cx, cy + 80, 150, ground=G, branches=6)
            elif n == "palm-climber":
                W.palm_climber(d, cx + 10, cy + 92, 170, ground=G, squirrels=0)
            elif n == "hut-cooking":
                W.hut_open(d, cx - 70, cy + 70, 140, 140, ground=G, wall_at=0.74)
                W.hearth(d, cx - 40, cy + 64, 46, ground=G)
                W.person(d, cx + 6, cy + 30, 36, pose="squat_cook", sex="f", facing=-1)
            elif n == "woman-pots":
                W.person(d, cx, cy + 22, 70, pose="akimbo_pot", sex="f", prop="pots")
            elif n == "tarpa-player":
                W.person(d, cx - 22, cy + 14, 76, pose="tarpa", prop="tarpa")
            elif n == "drummer":
                W.person(d, cx, cy + 16, 76, pose="drum", prop="drum")
            elif n == "archer":
                W.person(d, cx - 18, cy + 14, 76, pose="archer", prop="bow")
            elif n == "reaper":
                W.person(d, cx - 10, cy + 30, 74, pose="reap", prop="sickle")
                for k in range(3):
                    W.grass(d, cx + 40 + k * 18, cy + 84, 22)
            elif n == "kavad-carrier":
                W.person(d, cx, cy + 16, 74, pose="kavad", prop="kavad")
            elif n == "dancers":
                for k, pz in enumerate(("joy", "dance_hop", "dance", "dance_dip")):
                    W.person(d, cx - 75 + k * 50, cy + 20, 48, pose=pz, sex="m" if k % 2 else "f")
            elif n == "bullock":
                W.bullock(d, cx - 16, cy + 6, 120)
            elif n == "goat":
                W.goat(d, cx - 10, cy + 20, 110)
            elif n == "dog":
                W.dog(d, cx - 6, cy + 24, 110)
            elif n == "deer":
                W.deer(d, cx + 4, cy + 30, 84, leap=True, horns="buck")
            elif n == "bird":
                W.bird_comb(d, cx + 4, cy + 18, 112)
            elif n == "fishing-net":
                p = W.person(d, cx - 10, cy - 52, 32, pose="cast_net")
                W.fishing_net(
                    d, p["hand_f"][0], p["hand_f"][1] + 2, 150, cy + 88 - p["hand_f"][1], ribs=10, rows=10, fish_in=3
                )
            elif n == "cow-calf":
                W.cow(d, cx + 4, cy + 14, 84, facing=1)
            elif n == "lagna-chauk":
                W.chauk(d, cx, cy, 180, ground=G)
    d.save(os.path.join(OUT, "warli-icon-set.svg"))


def figures_and_animals():
    """Pose + animal sheet: every named pose with its usual prop, then the animals side by side
    so the species differences (hump, neck, horns, tail) are easy to compare."""
    d = Doc(1200, 960, title="Warli-inspired figures and animals", palette=W.PALETTE, seed=8, tradition="warli")
    d.raw(CREDIT)
    G = "mud"
    W.background(d, G)
    W.frame(d, 18)
    props = {
        "carry_head": "pot",
        "carry_both": "basket",
        "akimbo_pot": "pots",
        "hip_child": "child",
        "kavad": "kavad",
        "herd": "herd_stick",
        "drive": "whip",
        "drum": "drum",
        "tarpa": "tarpa",
        "archer": "bow",
        "reap": "sickle",
        "reap_low": "sickle",
        "walk": "stick",
        "stride": "firewood",
        "sow": None,
        "talk": "stick",
        "wave": None,
    }
    order = [
        "stand",
        "walk",
        "stride",
        "joy",
        "dance",
        "dance_hop",
        "dance_dip",
        "wave",
        "talk",
        "sit",
        "carry_head",
        "carry_both",
        "akimbo_pot",
        "hip_child",
        "kavad",
        "herd",
        "drive",
        "drum",
        "tarpa",
        "archer",
        "reap",
        "reap_low",
        "transplant",
        "sow",
        "plough",
        "cast_net",
        "climb",
        "climb_side",
        "squat_cook",
        "drive_seat",
    ]
    with d.group("poses"):
        for i, pz in enumerate(order):
            r, c = divmod(i, 10)
            x, y = 78 + c * 112, 200 + r * 195
            W.person(
                d,
                x,
                y,
                66,
                pose=pz,
                sex="f"
                if pz
                in (
                    "carry_head",
                    "carry_both",
                    "akimbo_pot",
                    "hip_child",
                    "squat_cook",
                    "transplant",
                    "dance_hop",
                    "wave",
                )
                else "m",
                prop=props.get(pz),
                vary=3,
                name=pz,
            )
    with d.group("animals"):
        y = 790
        W.bullock(d, 160, y, 104, name="bullock")
        W.cow(d, 400, y + 8, 92, name="cow", calf=True)
        W.goat(d, 580, y + 26, 80)
        W.dog(d, 720, y + 34, 74)
        W.deer(d, 880, y + 14, 88, leap=True)
        W.deer(d, 1070, y + 6, 88, horns="buck", facing=-1)
    with d.group("sky"):
        for k in range(5):
            W.bird_comb(d, 380 + k * 110, 86 + (k % 2) * 10, 40, angle=(-1) ** k * 5)
    d.save(os.path.join(OUT, "warli-figures-and-animals.svg"))


def solar_system():
    """The solar system told as a Warli night: the village dances round the sun, chains of
    dancers and birds travel the planets' hand-drawn paths, and under the tree a storyteller
    with a tarpa tells the children about them. Every object is a circle, triangle, line, dot
    or person (see 'Translating modern subjects' in SKILL.md)."""
    W_, H_ = 1100, 1450
    d = Doc(W_, H_, title="Warli-inspired solar system", palette=W.PALETTE, seed=21, tradition="warli")
    d.raw(CREDIT)
    G = "indigo"
    W.background(d, G)
    W.frame(d, 18)
    cx, cy = 550, 575
    keep = [(cx, cy, 205)]
    with d.group("cosmos"):
        with d.group("orbits"):
            radii = W.orbit_radii(226, 470, 8, d.rng, spread=0.45)
            styles = ["dots", "dots", "dash", "dots", "dots", "dash", "dots", "dots"]
            paths = [
                W.orbit(d, cx, cy, r, style=st, sw=1.5 + 0.25 * (i % 3), name=f"orbit-{i + 1}")
                for i, (r, st) in enumerate(zip(radii, styles))
            ]
        with d.group("travellers"):
            # life on the paths: dancer chains and a flock follow the orbit lanes
            mid = lambda i: (radii[i] + radii[i + 1]) / 2
            for i, (a0, a1) in ((4, (122, 168)), (2, (262, 298)), (5, (356, 386))):
                for a in range(a0, a1 + 1, 6):
                    t = math.radians(a)
                    keep.append((cx + mid(i) * math.cos(t), cy + mid(i) * math.sin(t), 18))
            W.dance_ring(d, cx, cy, mid(4) - 10, 19, arc=(122, 168), name="dancers-on-the-path")
            W.dance_ring(d, cx, cy, mid(2) - 9, 16, arc=(262, 298), name="children-on-the-path")
            W.dance_ring(d, cx, cy, mid(5) - 10, 19, arc=(356, 26), name="dancers-on-the-path")
            with d.group("flock-on-the-path"):
                R = mid(6)
                for k in range(6):
                    t = math.radians(60 + k * 5.2)
                    W.bird_comb(
                        d,
                        cx + R * math.cos(t),
                        cy + R * math.sin(t) + (k % 2) * 6,
                        22,
                        angle=math.degrees(t) + 90 - 180 + 12,
                        facing=-1,
                    )
        with d.group("planets"):
            spec = [
                ("mercury", 11, "solid", False, 200),
                ("venus", 16, "rings", False, 228),
                ("earth", 22, "dots", False, 318),
                ("mars", 17, "hatch", False, 92),
                ("jupiter", 44, "ticks", False, 200),
                ("saturn", 31, "solid", True, 322),
                ("uranus", 22, "rings", False, 112),
                ("neptune", 21, "spiral", False, 236),
            ]
            P = {}
            for (nm, r, f, ring, ang), at in zip(spec, paths):
                x, y = at(ang)
                W.planet(d, x, y, r, fill=f, ring=ring, ring_angle=-22, ground=G, name=nm)
                P[nm] = (x, y, r)
                keep.append((x, y, r * (1.9 if ring else 1.25)))
            # Earth is home: a hut, a tree and a person stand on it; its moon rides beside
            ex, ey, er = P["earth"]
            with d.group("earth-home"):
                W.hut(d, ex - 21, ey - er - 17, 18, 17, ground=G)
                W.tree(d, ex + 12, ey - er + 2, 28, kind="leafy")
                W.person(d, ex + 1, ey - er - 11, 9, pose="joy")
                W.moon_phase(d, ex + er + 17, ey + 8, 7, phase=0.3, name="earths-moon")
            keep.append((ex, ey - er - 14, 36))
        with d.group("sun-and-dance"):
            W.sun(d, cx, cy, 66, style="petal", ground=G, name="sun")
            W.dance_ring(d, cx, cy, 160, 24, name="dance-round-the-sun")
    with d.group("sky"):
        W.moon_cycle(d, 250, 64, 850, 15, n=9)
        W.constellation(d, 108, 220, 60, pose="archer", prop="bow", name="hunter-constellation")
        W.comet(d, 940, 200, 8, angle=-40, tail=95)
        keep += [(30, 110, 230, 330), (870, 120, 1010, 260), (200, 30, 900, 95)]
        W.stars(d, (40, 40, 1060, 1040), n=80, s=4.2, keepout=keep, min_gap=30)
    with d.group("village"):
        W.hill_line(d, 30, 1070, 1062, 20, waves=5)
        W.palm_climber(d, 92, 1405, 300, ground=G, squirrels=1)
        W.tree_spray(d, 255, 1400, 270, ground=G, branches=7)
        with d.group("storyteller"):
            W.person(d, 478, 1318, 54, pose="tarpa", prop="tarpa", facing=-1, name="tarpakar")
            for k, (lx, pz, ly) in enumerate([(318, "sit", 1356), (356, "sit", 1352), (394, "sit", 1356)]):
                W.person(d, lx, ly, 30, pose=pz, sex="f" if k % 2 else "m", facing=1, vary=4, name="child")
        with d.group("looking-up"):
            W.person(d, 575, 1318, 46, pose="hip_child", sex="f", prop="child", name="mother")
            W.person(d, 645, 1326, 44, pose="wave", facing=-1, name="father-pointing")
            W.dog(d, 520, 1378, 48)
        with d.group("dance-at-the-fire"):
            W.hearth(d, 600, 1222, 44, ground=G)
            for k, (fx, pz) in enumerate(((520, "dance"), (552, "joy"), (650, "dance_hop"), (682, "dance_dip"))):
                W.person(
                    d,
                    fx,
                    1196 + (k % 2) * 6,
                    26,
                    pose=pz,
                    sex="m" if k % 2 else "f",
                    facing=1 if fx < 600 else -1,
                    name="dancer",
                )
        W.hut_open(d, 700, 1400, 190, 175, ground=G, wall_at=0.74)
        W.hearth(d, 750, 1392, 60, ground=G)
        W.person(d, 818, 1352, 40, pose="squat_cook", sex="f", facing=-1, name="cook")
        W.cow(d, 1000, 1330, 70, facing=-1, calf=False)
        W.person(d, 860, 1170, 40, pose="carry_head", sex="f", prop="pot", facing=-1, name="water-carrier")
        W.goat(d, 985, 1200, 54, facing=-1)
        for gx in (160, 440, 700, 905, 1060):
            W.grass(d, gx, 1410, 18)
        for gx, gy in ((440, 1120), (760, 1120), (930, 1105), (160, 1140)):
            W.grass(d, gx, gy, 14)
    d.save(os.path.join(OUT, "warli-solar-system.svg"))


def _dotted_path(d, pts, sw=2.2):
    d.path(
        smooth_d(pts), fill="none", stroke="paste", stroke_width=sw, stroke_linecap="round", stroke_dasharray="0.01 8"
    )


def wedding_procession():
    """Wedding procession: the groom in his maur on horseback, musicians ahead, carriers behind, all on one
    winding path to the bride's home, where grain is pounded and food cooks."""
    d = Doc(1200, 800, title="Warli wedding procession", palette=W.PALETTE, tradition="warli", seed=11)
    d.raw(CREDIT)
    W.background(d, "ochre")
    s = 66
    P = W.person
    W.sun(d, 95, 95, 34)
    W.moon(d, 1110, 85, 30)
    # winding path from the groom's side to the bride's hut
    with d.group("path"):
        for o in (0, 26):
            _dotted_path(
                d,
                [
                    (20, 330 + o),
                    (230, 318 + o),
                    (430, 352 + o),
                    (660, 335 + o),
                    (850, 372 + o),
                    (985, 455 + o),
                    (1000, 540 + o),
                ],
            )
    W.horse(d, 470, 270, 118, rider="groom", person_s=s)
    P(d, 325, 0, s, on=325, pose="carry_both", prop="basket", sex="f", vary=4)
    P(d, 240, 0, s * 0.94, on=322, pose="akimbo_pot", prop="pot", sex="f", vary=4)
    P(d, 160, 0, s * 1.04, on=326, pose="walk", sex="m", prop="stick", vary=4)
    P(d, 655, 0, s, on=335, pose="drum", prop="drum", vary=2)
    P(d, 765, 0, s * 1.05, on=346, pose="tarpa", prop="tarpa", vary=2)
    P(d, 890, 0, s * 0.95, on=385, pose="joy", sex="f", vary=4)
    # bride's hut, women pounding grain for the feast
    with d.group("bride-home"):
        W.hut_open(d, 800, 735, 240, 165, ground="ochre")
        W.hearth(d, 850, 728, 40)
        P(d, 905, 0, s * 0.72, on=732, pose="squat_cook", sex="f", facing=-1)
        P(d, 1100, 0, s, on=735, pose="hip_child", prop="child", sex="f", facing=-1)
        W.basket(d, 1160, 735, 48, fill=1)
        d.line(770, 737, 1190, 737, stroke="paste", stroke_width=2.4, stroke_linecap="round")
    W.musal_pair(d, 630, 712, 58)
    # guests arriving by cart, tree with children
    W.bullock_cart(d, 265, 520, W.animal_s("bullock", s * 0.95), facing=1, ground="ochre", load="people")
    W.tree_spray(d, 130, 765, 185)
    P(d, 235, 0, s * 0.75, on=765, pose="sit_ground", sex="m", facing=-1)
    P(d, 310, 0, s * 0.8, on=752, pose="talk", sex="f", facing=-1)
    W.goat(d, 420, 720, W.animal_s("goat", s))
    W.dog(d, 560, 520, W.animal_s("dog", s))
    W.palm_climber(d, 1105, 470, 250)
    W.peacock(d, 480, 600, 52, facing=-1)
    for x, y, f in (
        (255, 85, 1),
        (320, 120, 1),
        (390, 75, 1),
        (690, 95, 1),
        (760, 60, 1),
        (830, 105, 1),
        (610, 130, 1),
    ):
        W.bird_comb(d, x, y, 34, facing=f)
    W.tree_spray(d, 960, 270, 150)
    W.snake(d, 740, 480, 150)
    W.snake(d, 430, 775, 110, facing=-1)
    for x, y in (
        (60, 440),
        (60, 560),
        (640, 560),
        (700, 775),
        (1165, 560),
        (560, 420),
        (880, 500),
        (360, 430),
        (1090, 620),
        (560, 775),
    ):
        W.grass(d, x, y, 18)
    d.save(os.path.join(OUT, "warli-wedding-procession.svg"))


def no_orders():
    """Empty state for 'No orders yet': an empty woven basket, a woman waiting beside it, someone looking
    out for a visitor. Big figures, calm ground above for the app's own heading."""
    d = Doc(800, 600, title="No orders yet", palette=W.PALETTE, tradition="warli", seed=4)
    d.raw(CREDIT)
    W.background(d, "mud")
    s = 122
    g = 470
    W.tree_spray(d, 112, g - 4, 235)
    W.person(d, 285, 0, s, on=g, pose="sit_ground", sex="f", name="farmer", fa=("to", 0.5, -0.2, 1), tilt=4)
    W.basket(d, 450, g, 150)
    W.person(d, 640, 0, s * 0.9, on=g, pose="wave", sex="m", facing=1, name="looking-out")
    for x in (565, 715):
        W.grass(d, x, g, 26)
    W.bird_comb(d, 420, 150, 60)
    W.bird_comb(d, 520, 105, 50)
    d.path(
        smooth_d([(50, g + 3), (250, g + 1), (480, g + 4), (690, g + 1)]),
        fill="none",
        stroke="paste",
        stroke_width=3.4,
        stroke_linecap="round",
    )
    d.save(os.path.join(OUT, "warli-no-orders.svg"))


JOBS = (
    harvest_scene,
    tarpa_dance,
    icon_set,
    fisherman_net,
    figures_and_animals,
    solar_system,
    wedding_procession,
    no_orders,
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
