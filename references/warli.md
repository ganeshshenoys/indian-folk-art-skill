# Warli - visual grammar reference

Warli painting is the wall-painting tradition of the Warli (Varli) Adivasi community
of the Sahyadri foothills - chiefly Thane and Palghar districts (Dahanu, Jawhar,
Talasari, Mokhada) in Maharashtra, extending into Gujarat, Dadra & Nagar Haveli and
Daman. It was traditionally painted by women on the inner walls of mud houses for
weddings and harvests. Jivya Soma Mashe (Padma Shri, 2011) carried it onto paper and
canvas from the 1970s.

## Materials → digital equivalents
| Traditional | Digital rule |
| --- | --- |
| Wall of mud + cow-dung plaster, washed with *geru* (red ochre) | Flat ground: `ochre` `#8E3B1F` or `mud` `#6A4329`. Optional faint blotch texture (`background(texture=True)`), never gradients. |
| White paint of ground rice paste + water + gum | ONE paint colour: `paste` `#F3EBDD` (warm off-white, not pure `#FFFFFF`). |
| Chewed bamboo-twig brush | Round caps/joins; strokes ~4–5% of figure height; slight vertex wobble (`wobble=0.02`). |
| The act of painting is *lihane* ("writing") | Think in marks: dots, dashes, short lines, filled small shapes. |

## Palette
| Token | Hex | Use |
| --- | --- | --- |
| `ochre` | `#8E3B1F` | default ground (geru) |
| `mud` | `#6A4329` | alternate ground (dung/mud plaster) |
| `earth` | `#A4552F` | lighter terracotta for UI tiles/cards |
| `paste` | `#F3EBDD` | the only paint colour |
| `paste_shade` | `#E3D6C1` | optional second white for distant motifs |
| `kohl` | `#221B17` | contemporary ground: cloth dyed near-black (108 of 238 study pieces tagged Black) |
| `indigo` | `#24365A` | contemporary ground: indigo/cobalt cloth (a whole series by Dilip Bahotha) |

Rule: **one paint colour on one ground**, plus at most one accent in contemporary
work (a pale moon disc, a red-orange termite mound). Traditional = `ochre` or `mud`;
modern but faithful = `kohl`, or the inversion (paint `#3B1A0E` on a `paste` ground).
Figures always stay white/paint. Never add hues inside figures.

## Shape vocabulary
The tradition is built from three shapes (Wikipedia; Impart; Ministry of Textiles
handicrafts portal):
- **Circle** - sun and moon (from observing nature).
- **Triangle** - mountains and conical trees; also the human/animal body.
- **Square** - human-made: the sacred enclosure (*chauk*) or a piece of land.
Plus lines, dots and dashes for limbs, fields, borders and rhythm.

## Motif catalogue (meaning → when to use → construction → helper)
| Motif | Meaning / when used | Construction | Helper |
| --- | --- | --- | --- |
| **Person** | Everyone in every scene. | Head = filled circle. Torso = inverted triangle, pelvis = upright triangle **meeting at a point** (the waist). Stick limbs bent once at elbow/knee, foot ticks. No face, no fingers. Man: broad shoulders; woman: wider skirt triangle + bun. | `person(pose=, prop=, sex=, facing=, angle=, vary=)` |
| Pose library | Alive = no two neighbours share an arm/leg pair; torso tilt 0-60°; one arm often high; figures at different heights; ±10% scale. | Each pose is a set of joint angles (facing-right frame: 0 = down, 90 = forward, 180 = up) or a hand target solved by two-bone IK, so props line up with hands. `vary=` adds a few degrees of jitter. | `pose_names()`: stand, walk, stride, joy, dance, dance_hop, dance_dip, wave, talk, sit, carry_head, carry_both, akimbo_pot, hip_child, kavad, herd, drive, drum, tarpa, archer, reap, reap_low, transplant, sow, plough, cast_net, climb, climb_side, squat_cook, drive_seat, sit_ground. Pass `on=<ground y>` to rest the figure on its ground |
| Props | What a person is doing. | Combine with `+`: `pot`, `pots`, `basket`, `sheaf`, `firewood`, `sickle`, `stick`, `whip`, `kavad` (pole + two loads), `herd_stick` (wrists hooked over a stick behind the neck), `drum`, `tarpa`, `bow`, `child`, `pot_hand`. | `prop="sheaf"`, `prop="child+pot"` |
| **Tarpa dance** | Joy at harvest, weddings, festivals; described as a snake led by the tarpakar. | **One continuous Archimedean spiral** of small linked dancers, heads outward, sexes alternating, hop/dip legs, arms linked to both neighbours; musicians (tarpa, drummer) larger in an oval clearing at the centre; village vignettes in the corners. `dance_ring()` draws one closed ring, for a dance round a sun, tree or fire. | `tarpa_spiral(cx, cy, r0, r1, s)` → dancer count; `dance_ring(cx, cy, R, s)` |
| **Harvest** | Paddy cycle: the commonest work subject. | **Scattered narrative**, not rows: ploughing pair, transplanters, reapers at varied tilts, sheaf and kavad carriers, mother with child, overseer, cart laden with sheaves, hut with cooking, haystacks, dog/goat, fields as **top-down plots** packed with tufts. | `plough_team`, `bullock_cart`, `grass`, `haystack`, `hut_open`, `hearth` |
| **Bullock** (ox) | Farming, abundance, journeys, wedding processions. Usually a **yoked pair** with a plough or cart. | Bow-tie body with a **front triangle deeper than the hind** (deep chest), a **hump** grown out of the withers, short thick neck carried **low and forward**, blunt muzzle, dewlap, ear tick, **short lyre horns**, sturdy legs, hanging tail with a tassel. | `bullock(gait=walk/stand/pull)`, `yoke_pair` |
| **Horse** | With the bull the commonest animal; carries the groom. | Bow-tie body, thick **arched neck with a comb mane**, long wedge head hanging forward, loose-stroke tail. | `horse(rider="groom"/"m"/"f", gait=)` |
| Peacock, snake | Forest, monsoon; gap fillers beside paths. | Train of strokes ending in ringed eyes; one winding line that thins to the tail. | `peacock(display=)`, `snake()` |
| Finger millet, pounding, threshing floor, basket | The Warli grain cycle. | Curled spike "hand" on a stalk; two women with long pestles; bullocks round a pole; woven basket, empty or heaped. | `nachni()`, `nachni_plot()`, `musal_pair()`, `khala()`, `basket(fill=)` |
| Cow (Gaaye Mata) | Mother, nourishment; often with a calf. | As the bullock, lighter, no hump. | `cow(calf=True)` |
| Goat | Village filler, herding. | Small; short neck; small horns curving **back**; beard tick; stub tail **up**. | `goat()` |
| Dog | Village life, children playing. | Pointed muzzle, **pricked ears**, tail **curled over the back**, running legs. | `dog()` |
| Deer / blackbuck | Forest, hunting scenes. | **Long thin neck raised high**, small head, antlers or swept-back buck horns, long legs, often **leaping** (front legs folded, hind extended). | `deer(leap=, horns="antler"/"buck")` |
| Birds | Sky fill; a flock in a circle = birth, growth, death, rebirth. Flocks of 10-60. | Filled body and neck, fan tail, wings as **two combs of parallel strokes** from the shoulder (one up-back, one down-back). | `bird_comb()` |
| Fish | Water, livelihood. | Leaf body + fork tail, schools in arcs. | `fish()` |
| **Fisherman's net** | Livelihood and restraint (Giraah, god of the waters: "don't be greedy with your catch"). A genre of its own (~20 study pieces). | One fisherman on a bank line; a **giant cone net** spreads down from his hands: radial ribs, interlocking diamond mesh, scalloped hem with sinker dots, fish inside and in the water; water as short wave dashes. Dark (`kohl`) grounds suit it. | `fishing_net(ax, ay, w, h)` + `person(pose="cast_net")` |
| Sun / moon | Time, day and night; a pair in opposite top corners. | Disc + ray ring (no face); crescent cut from a disc. | `sun()`, `moon()` |
| **Trees** | Provider, home of all creatures; the hub of village pieces. | **Leaf-spray**: tapering filled trunk, gripping roots, curving branches with almond leaf pairs and a tip leaf. **Palm/toddy**: ridged trunk, drooping fronds with comb ticks, a **climber** beside it (frog-shaped, knees and elbows out) and squirrels. Older dot/conical trees still available. | `tree_spray()`, `palm_climber(climber=, squirrels=)`, `tree(kind=)` |
| Field plot | Cultivated land seen from above. | Irregular four-sided plot, corners set by eye, sides slightly bowed, dotted or thin edge, rows of tufts following its slant; neighbouring plots differ. Never a perfect rectangle. | `field_plot()` |
| Hills | Landscape band. | A wavy hill line (optionally hatched), not triangles in a row. Triangle mountains remain for icons. | `hill_line()`, `mountain_row()` |
| **Hut** | Home, usually off-centre with people inside. | Square body, **trapezoid roof filled with crosshatch** (woven thatch), open front so the cook shows; door/ladder detail. | `hut_open(wall_at=)`, older `hut()` |
| Cart (bail gadi) | Harvest home, journeys, weddings. | Box bed with hatched sides and corner posts, **one big spoked wheel**, shaft to the yoke, seated driver with a whip, riders and sheaves. | `bullock_cart(load=)` |
| Plough | Sowing season. | Beam to the yoke, angled stilt and share, ploughman with one hand on the stilt. | `plough_team()` |
| **Lagna chauk** | **Wedding only.** Painted the day before the wedding by *savasinis* (married women), with songs. | Square of concentric bands (sawtooth triangles, dots, chevrons, rules) round an inner field; **Palaghata** (fertility goddess) as an **hourglass of two triangles joined at the tips**, arms raised with bent elbows; emblems around her: ladder, crescent moon, comb, tarpa horn. Up to seven bands, each a wedding object (INTACH). | `chauk(emblems=True)` |
| Diya (lamp) | Diwali, festivals, worship at the threshold. | Filled half-disc bowl with a pointed spout, teardrop flame, a few stroke rays; rows spaced by eye. Contemporary Warli painters show Diwali as villagers carrying and placing lamps, not as fireworks. | `diya()`, `diya_row()`, `person(prop="diya")` |
| Borders | Framing. | Dotted rules, zigzag, sawtooth, double rule with dots. | `frame`, `border_*` |

## Symbols: meaning and when to use them
| Symbol | Meaning | Use when |
| --- | --- | --- |
| Circle | sun, moon, cyclical life | sky, dance and flock layouts |
| Triangle | mountain, tree, the human/animal body | everywhere |
| Square / chauk | sacred enclosure; human-made land | lagna chauk for wedding/ritual only; plots for fields |
| Palaghata | fertility, union of masculine and feminine | inside a wedding chauk only |
| Tarpa spiral | joy, community, the snake | harvest, wedding, festival |
| Tree of life | provider, home to all creatures | centre of nature and village pieces |
| Fishing net | livelihood, restraint (Giraah) | water pieces |
| Bullock and cart | farming, abundance, journey | harvest and wedding processions |
| Flock in a circle | birth, growth, death, rebirth | sky fill or a standalone piece |
| Tiger (Waghoba) | protector god | shrine/worship scenes only, with care (no helper yet) |

## Relative sizes
Each helper's `s` is its own unit. Keep proportions with `animal_s(kind, person_s)`
(`REL_SIZE`): bullock 1.05, cow 0.95 (with calf spans ~2.2 s), deer 0.8, bird 0.7,
goat 0.55, dog 0.5. A person drawn at `s` is about 1.5 s tall.

## Composition rules
1. **Flat, frontal, 2-D.** No perspective, no foreshortening, figures don't overlap.
2. **Pick one of the six layouts the study shows:**
   - *Spiral/circle*: tarpa, flocks, a net seen as a radial circle (`warli-tarpa-dance`).
   - *Central motif + satellites*: a big tree, chauk or net with village vignettes around it (`warli-fisherman-net`).
   - *Scattered narrative* (the commonest): small groups doing different things, joined by a path or river, edge to edge; big things (tree, cart) off-centre, small things (grass, birds, animals) fill gaps (`warli-harvest-scene`).
   - *Loose bands*: sky, hills and trees, village, fields, water. Each band holds figures at **varying heights**; never one rigid ground line.
   - *Panels/triptych*: seasons, morning to evening.
   - *Disc inset*: a contrasting circle holds the main subject (tree of life).
3. **Variety inside repetition.** Repeat figures for rhythm but vary poses, props and tilt; mix sexes; no neighbour pair identical.
4. **Breathing ground** in traditional work (~25-40% paint coverage); Anil Wangad-style panels go edge to edge. Fill gaps with birds, grass tufts, animals, never texture.
5. **Scale = importance.** Musicians, goddess, chauk, the big tree larger; crowds small.
6. Contemporary subjects (train, bus, phone) are accepted, drawn with the same triangles and lines.

## Translating any subject (space, science, brands)
The full rules are in SKILL.md; the Warli specifics:
- Everything is a circle, triangle, line, dot or stick figure in the one paint colour; a
  planet is a hand-drawn circle filled with Warli marks (`planet(fill="dots"|"ticks"|"rings"|
  "hatch"|"spiral"|"half"|"solid")`), the ringed one a circle crossed by a band of dots
  (`ring=True`). Never an ellipse ring, a gradient or a modern icon.
- The story is the villagers'. They dance round the sun (`dance_ring`), walk the paths
  (`dance_ring(arc=...)`), and listen to a storyteller with a tarpa under the sky.
- Loops are drawn by eye: `orbit_radii` (uneven gaps) + `orbit` (wobble, drifting centre,
  dotted Warli line). The lunar calendar is a frieze of phases (`moon_cycle`, `moon_phase`).
- Stars are sparse small crosses and dots (`stars`); constellations are faint stick
  figures with stars at head, hands and feet (`constellation`); a comet is a dot with thin
  triangle streams (`comet`). Sun variants: `sun(style="rays"|"petal"|"rings"|"wheel")`.
- Fill gaps with people, animals, trees and birds; a night piece suits `kohl` or `indigo`.
- Do/don't, from a real failure: planets drawn as flat modern icons (striped Jupiter,
  Saturn with an ellipse ring) on perfect, evenly spaced compass orbits round an empty
  middle read as a space diagram wearing Warli clothes. See `warli-solar-system`.

## Common mistakes (reject your own output if you see these)
- Extra colours, gradients, drop shadows, coloured fills inside figures.
- Figures with faces, hands, clothes, or curvy bodies; torso as a rectangle or a
  single triangle; triangles not meeting at a point.
- Pure white `#FFFFFF` on bright orange `#FF6600` (reads as clip art).
- Perfectly mechanical copies (zero wobble) at large sizes - looks like a font.
- Overlapping figures; perspective; ground shading.
- **A bullock that reads as a goat/deer**: thin neck rising up, tiny head, long thin
  legs, no hump. Use `bullock()`: hump, deep chest, low neck, short horns, tassel.
- Rows of identical stiff figures on one ground line (the old "frieze" look).
- Tarpa as neat separate rings with gaps; the study shows one packed spiral.
- Mixing in Madhubani double outlines, Gond dot-fill or mandala geometry.
- Using Palghat Devi / a full lagna chauk as decoration on products where a ritual
  image would be disrespectful.

## Cultural respect
- **GI tag:** "Warli Painting" is a registered Geographical Indication (GI Registry
  application no. 239, applicant Adivasi Yuva Seva Sangh, Dahanu; certificate dated
  31 March 2014; area: Maharashtra, Gujarat, Dadra & Nagar Haveli, Daman & Diu).
  Only authorised producers from that area can sell goods as "Warli Painting".
- Call generated work **"Warli-inspired"** or "in the style of Warli art". Never
  "authentic Warli", "handmade", "tribal-made".
- Credit the tradition and the community in product copy ("inspired by the Warli
  painting tradition of the Warli community, Maharashtra").
- For commercial ranges, commission or co-create with a Warli artist and share
  revenue; the GI applicant, Adivasi Yuva Seva Sangh (AYUSH, Dahanu), works with
  Warli artists and is a sensible first contact.
- Keep the chauk/goddess generic and avoid it on disposable or footwear items.

## Study references (looked at, never traced or copied)
238 contemporary Warli paintings and their descriptions, studied online on 30 Nov 2026:
pieces by Dilip (Rama) Bahotha (185), Anil Wangad (35), Krushna Sadashiv Bhusare (10)
and Sayli Prasad Dadoda (8). What it taught: the tarpa spiral, scattered narrative,
the zebu bullock vs goat/deer anatomy, yoked pairs with a spoked-wheel cart, leaf-spray
trees, crosshatched roofs, the fisherman's-net genre, the hourglass Palaghata chauk,
and contemporary kohl/indigo grounds. Nothing from those works is in this repo; the
helpers are drawn from the grammar, not from any one painting.

## Sources
- GI Registry, Govt. of India - application 239 "Warli Painting":
  https://search.ipindia.gov.in/GIRPublicSearch/Application/Details/239
- Impart, "Warli Painting": https://imp-art.org/articles/warli-painting/
- INTACH ICH archive, "Cultural Mapping: The Warli People" (tarpa dance, lagna/dev chowk bands).
- Wikipedia, "Warli painting": https://en.wikipedia.org/wiki/Warli_Painting
- Ministry of Textiles (Handicrafts), Warli Painting craft page.
- MTDC heritage villages brochure (Jivya Soma Mashe; rice-paste pigment).
