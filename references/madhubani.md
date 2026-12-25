# Madhubani (Mithila) - visual grammar reference

Madhubani or Mithila painting comes from the Mithila region of north Bihar (and the
Nepal Terai). Traditionally women painted it on freshly plastered mud walls and on
floors (*aripan*) for weddings and festivals; after the 1966–68 Bihar drought it moved
onto paper, and artists such as Sita Devi, Ganga Devi, Baua Devi and Chano Devi
(Godna) became widely known.

## Defining features
- **Double contour**: forms are outlined twice; the space between the two lines is
  filled with fine hatching, cross-hatching, dots or a band of colour (Indian
  Culture portal; Zenodo "Flowers in Madhubani Art").
- **No empty space (horror vacui)**: the whole surface is filled with figures,
  flowers, leaves, birds and pattern; borders are dense and geometric.
- **Frontal figures with large eyes**: big almond/fish-shaped eyes with black
  pupils looking at the viewer; profile views of faces show one big eye.
- **Bright flat natural colours** (Bharni) or **ink-only line work** (Kachni), no
  shading, no perspective.

## Styles (pick one per piece and say which)
| Style | Look | Digital rule |
| --- | --- | --- |
| **Bharni** ("filling") | Bold double outlines filled with solid bright colour; mythological themes. Historically Brahmin and Kayastha women. | `M.PALETTE`, flat fills + `double_outline` |
| **Kachni** ("line") | Fine parallel lines, hatching, stippling; monochrome or two colours (black + red). Historically Kayastha. | `M.KACHNI` palette, `ticks=True`, pattern fills instead of colour |
| **Godna** ("tattoo") | Tattoo-derived motifs: concentric circles, dots, lines in rows; restricted palette; Dalit (Dusadh) artists, Chano Devi brought it to paper in the 1970s; Raja Salhes themes. | No helpers for it - do not fake |
| **Tantrik** | Tantric deities, yantras, mandalas, symbolic geometry. | Avoid generating deities/yantras for commercial decoration |
| **Kohbar** | A *theme*, not a technique: the nuptial-chamber painting - lotus pond, bamboo, fish, parrots, turtles, sun and moon as fertility symbols. | Fish pair + lotus + parrots + sun/moon compositions |

Caste-linked styles have blurred among younger artists, but some artists still feel
strongly about them (Vermeylen & Daga, 2022) - don't label a piece "Godna" unless it
follows Godna conventions.

## Palette (Bharni)
| Token | Hex | Traditional source |
| --- | --- | --- |
| `paper` | `#F4E6C4` | handmade paper / lime-washed wall (ground) |
| `ink` | `#1C1512` | lamp-black (soot) outline |
| `vermilion` | `#D3272B` | sindoor / kusum red |
| `turmeric` | `#F3B21B` | haldi yellow |
| `indigo` | `#1E4C9A` | indigo blue |
| `leaf` | `#2E8F45` | bean-leaf green |
| `rose` | `#E0507A` | palash/rose pink |
| `saffron` | `#EE7C1E` | marigold orange |
| `cream` | `#FBF3DF` | band inside double outlines |
| `skin` | `#F6DCC0` | faces, arms (wheat/flesh tone, never pink-orange) |
| `sky` | `#BFE3E4` | pale ground behind a figure scene (use sparingly) |
| `violet` | `#5E3F95` | purple border bands, veils |
| `umber` | `#8A4B2A` | *geru* / earth brown: tree bark, pots (Ambika Devi's brown trunks) |

Kachni: `ink` + `vermilion` (`#B81E22`) on `paper` only. Use at most 5–6 hues in a
Bharni piece; neighbouring areas must contrast (red next to yellow/green, never red
next to pink without an ink line).

## Motif catalogue (with construction notes → helper)
| Motif | Meaning | Construction | Helper |
| --- | --- | --- | --- |
| **Fish** (*machh*) | fertility, prosperity, good luck; key Kohbar motif | Almond body, big almond eye (pointed at both ends, black pupil, kohl flick) near the snout, curved gill line (double), body split into 2–4 bands each with a different pattern (scales, cross-hatch net, stripes), fan tail with stripes, hatched fins, ticked double outline. | `fish()` |
| **Fish pair** | marriage, union | Two fish bent along one circle, **mouths meeting at the top, tails crossing in an X at the bottom** so the pair closes into a ring (the interlock); contrasting colourways; rosette or lotus at the centre. | `fish_pair()` |
| **Kohbar fish ring** | marriage, unity (wedding plates) | 6-10 fish radiating around a central rosette, all heads in (mouths at the rosette) or all out, alternating colourways, a small floral in every wedge gap, inside a circular plate frame. | `fish_ring()`, `plate_frame()` |
| **Dancing peacock** (*mayur*, displayed) | love, romance, conjugal bliss; rain (peacocks dance before the monsoon); eye-plumes protect against the evil eye. Often the hero of a contemporary panel | Small graceful body in profile in front of a HUGE fan (≈1.1× body height to each side, ~220°): an outer tier of long double-outlined plumes, each with a barbed rachis and a 4-ring eye-spot (turmeric / blue-or-green / red / ink), a shorter inner tier between them, a scalloped and fine-ribbed rim, and a scaled half-disc fan base the plumes spring from. | `peacock_dancing()` |
| **Hanging-tail peacock** (perched) | the same, as a vertical-panel or tree-of-life bird | Bird perched on a branch; the train HANGS straight down below the perch, ~1.3-2× body height, swaying a little, in stacked bands: scaled root band → chevron band → long ribbed feathers in alternating colours with a dotted cream mid-band and a staggered row of eye-spots → a scalloped hem where every feather ends in a big eye-spot. | `peacock_hanging()` |
| **Peacock body** (both plans) | - | ONE smooth outline from breast up an S-neck (concave throat, swelling nape) to a small head; neck scales and bigger breast scales split by a dotted collar; a wing of three NESTED chevron bands (scales / dots / hatch), each band a smaller copy toward the wing tip; big eye ringed with red dots; three dotted crest stalks; slight hand wobble. | `_peacock_body()` |
| **Parrot** (*suga*) | love, messenger | Green body, red hooked beak, ticked wing, round eye. Perch on branches. | `parrot()` |
| **Tree of life** | continuity, family, harmony | Trunk that FLARES at the root and tapers to the crown, with banded bark (see "Bark" below); near-symmetric curling branches that taper to a point, hand-varied in length and lift; leaves alternating colours; rosettes at the tips; parrots; peacocks perched on the branches with trains hanging either side of the trunk. Returns the branch tips for perching. | `tree_of_life()` |
| **Lotus** (*kamal*) | purity, the feminine, Kohbar centre | Side view: five petals fanning from a striped cup, each petal double-outlined and hatched. Top view: rosette. | `lotus()`, `rosette()` |
| **Sun** (*surya*) / **moon** | cosmic witnesses at weddings | Sun with a face - fish-shaped eyes, long nose, red lips, red bindi, smile - inside a ticked disc with a halo ring and alternating triangular rays. Crescent moon, often with an eye. | `sun_face()`, `moon()` |
| **Profile face** (woman) | most village women, brides | One huge eye that fills the upper face (a frontal eye on a profile head), long straight nose, small red lips, bindi, hair bun. Variety: `eye='fish'` (kohl flick) / `'almond'` / `'lotus'` (lashes); `nath=True` (ring + chain) / `'stud'`; `earring=True` (jhumka) / `'hoop'` / `'stud'`; `tikka=True` (maang-tikka). | `face_profile()` |
| **Profile face** (man) | grooms, villagers, musicians | Same eye and nose; short hair, a curled moustache over the upper lip, vertical red tilak, stud earring; `headwear='paag'` (Mithila turban with folds) or `'maur'` (the groom's tall banded wedding crown with a bead fringe). | `face_profile(male=True)` |
| **Frontal face** | suns, some couples; deities ONLY on request | Two EQUALLY large almond eyes with kohl flicks and joined brows, long nose, small red lips, bindi, rosy cheeks; hair parted with red sindoor, jhumkas, optional nath. Deity attributes are opt-in flags (`third_eye`, `crown`) - never use them for decoration. | `face_frontal()` (also inside `sun_face()`) |
| **Woman in banded skirt** (`woman_figure`; reads as ghagra-choli, prefer `sari_woman`) | daily life, water, harvest; the bride in a Kohbar | Profile face, veil (*orhni*) with dotted edge over head and back, blouse, skirt in horizontal bands each with a different pattern, bare feet. `pot=True`: raised arm with bangles steadying a round *kalash*; `pot=False`: forward arm offering a lotus (bride). | `woman_figure()` |
| **Woman in a sari** | the default village woman | Pleats fanning from the waist, hand-set butis, a scaled hem, the pallu sweeping from hip to far shoulder and on over the head. `offering='soop'` for Chhath, `'diya'`, `'lotus'`. | `sari_woman()` |
| **Soop, kalash, palanquin** | Chhath arghya; ritual pot; the wedding journey | Woven tray heaped with bananas, coconut, thekua and sugar cane; round pot with mango leaves and coconut; domed doli on one curved pole with faces at the window. | `soop()`, `kalash()`, `palanquin()` |
| **Village man / groom** | the groom in a Kohbar; daily life | Profile male head on a frontal torso; knee-length dhoti in patterned bands (buti dots, a zigzag band, a scales band) with a pleated front panel and zigzag hem; a dotted patka sash at the waist; an embroidered neck band; kurta with buti dots; a chadar slung across the chest; bead mala; one arm hangs, the forward arm offers a lotus. Wears the maur as a groom. | `man_figure()` |
| **Bower tree** | shade, the tree beside a figure | One continuous trunk that flares at the root, arcs over the scene and tapers to a point, with a tapering side branch, banded bark (`bark_fill='umber'` for Ambika Devi's brown), leaf sprays along both; a bird perched on the bough (returns perch points). | `bower_tree()` |
| **Bamboo** (*baans*) | lineage, the masculine principle; always in a Kohbar | Slightly tapering segmented culms with pale double node-rings and two grain lines, fans of narrow pointed leaves at alternate nodes and a leaf tuft at the tip; 3 stalks fanning from one clump. | `bamboo()`, `bamboo_grove()` |
| **Turtle / tortoise** (*Kurma*) | longevity, the pond; Kohbar dweller | Seen from above: oval shell with a ticked rim band (marginal scutes) round a central column of hexagonal scutes with costal lines and red dots; four striped flippers, head with two eyes, pointed tail. | `turtle()` |
| **Snake** (*naag*) | guardian of the Kohbar pond, fertility | A living snake, not a banded hose: the body swells to the middle, pinches at the neck and tapers to a fine tail; scaled body with spaced chevron saddles in a second colour, dotted spine, double outline; almond head with two big eyes and a forked red tongue. Give it an S-curve or a loop. | `snake()` |
| **Lotus wheel** | the Kohbar circle; medallion centres | Top-view lotus as a wheel: 14-petal rosette ring, ticked band, net-filled disc, rosette centre. | `lotus_wheel()` |
| **Purain** (Kohbar lotus pond) | union: the lotus (feminine) threaded on the stem (masculine); fertility | SIX lotus wheels round a SEVENTH, threaded on ONE tall vertical banded stem that rises from a root knot in the pond to a side-view lotus at the top; lotus pads and buds branch off near the base. | `purain()` |
| **Diya** (lamp) | light, auspiciousness; Diwali, Chhath, weddings, aarti | Shallow boat-shaped clay bowl with a pinched spout, double-outlined, flat colour, a dotted rim band; an almond flame in three nested layers (turmeric, vermilion, ink wick) with a fan of short ink ticks for the glow. In figure scenes a woman holds it on her forward palm. | `diya()`, `diya_row()`, `woman_figure(offering="diya")`, `man_figure(offering="diya")` |
| **Borders** | frame every painting | Concentric bands: sawtooth triangles, hatch, scallops (half-lotus), leaf vine, dots, chevrons, petal rows, **singada** (water-chestnut: interlocking two-colour triangles), checker, separated by ink rules. Corners resolved with squares/flowers. | `border_frame()`, `border_strip()` (band kinds incl. `singada`, `checker`) |
| **Plate frame** | round works, wedding plates | Concentric rings: ink rule, sawtooth teeth in two colours, scallop ring, inner rule; content is clipped inside. | `plate_frame()` (returns the inner radius) |
| **Small living things** | horror vacui with life | After the main motifs, every leftover gap gets a small bird, fish, lotus bud or flower, chosen by zone (sky: birds/flowers; water: fish/buds), varied in size, tilt and colour, ~3-4% of the short side. | `fill_life()` |
| **Fields** (ground) | horror vacui *with meaning* | The ground says where the scene is: water lines + tiny fish + lotus buds for a pond; a fish net; packed single-vein leaves for a grove. See "Fields" below. | `field()` |

## The ritual Kohbar layout (`madhubani-kohbar` sample)
Meaning: painted on the wall of the *kohbar ghar* (nuptial chamber) where the wedding
rites happen, and for the Kohbar festival, to bless the couple with union, fertility and
lineage. It is a ritual object, so keep it dignified (no jokes, no throwaway merch).
Layout:
1. **Purain** on the vertical axis (`purain()`): women's faces in the lotus circles
   (`faces=True`), the stem rising from a **kalash** (`kalash_base=True`).
2. **Sun and moon** (eternal witnesses) in the top corners.
3. ONE **bamboo grove** (lineage), upper right or on the axis; a guardian **snake**;
   **turtles**, **parrots** (love, messengers) and a pair of **fish** (fertility).
4. The **couple** in **palanquins** in the lower corners (`palanquin(riders=("bride",))`,
   `("groom",)`; give each its own cloth, roof and `bearer_kurtas`), or seated together on
   a chequered mat at bottom centre.
5. **Net** (`field('net')`) over every remaining gap; a **singada** border.
6. **Density**: packed and a little chaotic. After the main symbols, fill the gaps with
   small living things: `fill_life(water_y=...)` keeps birds and flowers above the
   waterline, fish and buds below it. The net is the last layer, not a substitute.
Don't mirror the panel: one grove, two different palanquins, no two faces alike.

## Bark: never a plain tube
`bark(d, L, R, ...)` turns any ribbon (edges from `ribbon()`) into a Mithila trunk:
pale double **ring-bands**, slightly bowed like rings round a cylinder, divide it into
sections, each with its own texture - `grain` (fine lines along the wood), `zigzag`,
`dots`, `hatch` (across) or `None` - and the trunk flares at the root and tapers to a
point. `tree_of_life`, `bower_tree`, `bamboo` and the purain stem all use it.

## Hand-drawn irregularity
Mechanical symmetry reads as clip-art. `hand(d, pts, amt)` nudges outline points by a
seeded ±amt (≈0.5% of the motif) - used on peacock bodies and wings; tree branches vary
their length and lift a little side to side; grove leaves vary angle. Keep the overall
composition symmetric (that is traditional) but let the drawing breathe.

## Fields: fill the ground with the scene, not with confetti
Real Mithila painters do not sprinkle random dots, which read as wallpaper; the ground
is a *place*. Pick the field by scene:

| `field(kind=...)` | Use for | Look |
| --- | --- | --- |
| `water` | fish, pond, Kohbar purain | Parallel wave lines (Kachni) |
| `net` | behind fish pairs | Fine diagonal net, like a fishing net |
| `pond` | around fish/lotus heroes | Water lines + tiny fish + lotus buds |
| `leaves` / `grove` | trees, peacocks, figure scenes | Packed single-vein leaves in alternating colours; pass `flow=(cx, cy)` and they become V-shaped **leaf sprigs** radiating from the hero (one `<use>` per pair - half the bytes) instead of random single leaves |
| `hatch` | small secondary areas | Parallel lines |

Fields must *hug* the motifs. Draw the motifs inside `M.draw_behind(d, motifs, ground)`:
it records the motifs' footprint and paints the field underneath so leaves pack right
up to every outline with no halo of bare paper.

## Construction notes (what makes it read as Madhubani)
- **Fish interlock.** Build each fish on a curved spine (`arc_spine`) so the body
  bends; draw both tails first, then both bodies, so the tails cross under the bodies
  in an X. Keep the tail long (`tail_len` ≈ 0.27) and fanned, fins big and hatched.
- **Kohbar ring.** Fit each body to its wedge (the helper does it), give heads a
  contrasting colour from the ground (rose/saffron on cream), and keep tails off the
  frame scallops.
- **Faces.** The eye is the face. Make it ~⅓ of head height, fish-shaped, with a
  large black pupil. Lips red and small; the *nath* sits on the cheek, never over the
  mouth. A man's moustache is a horizontal bar over the upper lip whose outer end curls
  up - never a crescent up the cheek (reads as a crease).
- **Peacock grace.** The neck is ONE S-curve (concave throat, swelling nape), not a
  stack of segments; body small against the fan; the fan or train is the subject.
- **Pattern scale.** Repeats inside small motifs need a floor (~6 px): tiny scales read
  as grey and bloat the file.
- **Line weight.** Main outline ~0.85% of the motif length; pattern lines thinner.
  Heavy ink everywhere makes the piece look like a colouring book.
- **Kachni colour.** In Kachni, `indigo` maps to ink: don't make two overlapping
  areas (e.g. crossed tails) both solid ink; use vermilion/paper for one.

## Composition rules
1. **Always framed.** Start with a border on all four sides (2–6 bands), outer band
   boldest. Strips used on web must repeat an integer number of times.
2. **Central motif, symmetric support.** One hero motif (fish pair, tree, deity-free
   Kohbar lotus) in the centre; mirrored or rotational supporting motifs; sun top-left,
   moon top-right is a common convention.
3. **Fill outward.** Main motifs → secondary motifs (birds, flowers) → filler until no
   bare ground larger than a small motif remains.
4. **Every enclosed area gets a treatment**: flat colour, or one of scales / net /
   parallel hatch / dots. Adjacent areas get different treatments.
5. **Line hierarchy**: outer double outline heaviest, internal dividers double but
   lighter, pattern lines thinnest. Everything in `ink`.
6. **Eyes are big** and placed high; pupils solid black with a highlight dot.

## Translating any subject (space, science, brands)
The full rules are in SKILL.md; the Madhubani specifics:
- Every body is double-outlined and pattern-filled: `planet(fill=, pattern="hatch"|"net"|
  "dots"|"wave"|"scales"|"zigzag")`; the ringed planet gets a ticked, double-outlined lens
  BAND across the disc (`ring=True`), never an ellipse ring round a ball.
- Celestial bodies may carry faces, as Mithila suns always do (`sun_face`, `moon`); give
  planets patterns, not faces. The nine planets as deities (Navagraha) are a real Tantrik
  subject: opt-in only, when the user asks for it.
- Orbits are hand-drawn ticked double lines with the centre re-found by eye (`orbit`).
- Tell it through a Mithila story: Chhath, when women stand in the river at dawn and offer
  water to the sun, is the natural one for a sun or sky piece (`madhubani-solar-system`).
- Fill the ground with the scene's own field (night hatch, river pond), not with confetti.

## Common mistakes (reject your own output if you see these)
- Random 5-dot "confetti" as the main ground (use a scene field).
- A bare halo of paper around motifs (draw the field with `draw_behind`).
- Fish pairs that just sit side by side (they must interlock into a closed ring).
- Tree trunks as plain tubes (flare, taper, ring-bands and textured sections).
- A peacock with a stiff segmented neck, or a fan of a few separate feathers.
- A "Kohbar" that is only a fish ring: the ritual layout needs the purain, bamboo,
  sun and moon (the fish plate is a commercial shorthand, keep both).
- Deity features (third eye, crown, blue skin of Krishna/Shiva) on decorative pieces.
- Single-line outlines on main motifs; outlines in a colour other than black.
- Large plain areas of ground; "minimal" Madhubani is a contradiction.
- Gradients, shadows, 3-D shading, realistic proportions, perspective.
- Neon or pastel UI colours (`#FF00FF`, `#A0E7E5`) instead of the earthy-bright palette.
- Small, realistic eyes.
- Mandala/zentangle doodles or Gond-style dot fills passed off as Madhubani.
- Borders whose corners don't resolve (bands overlapping or gaps at corners).
- Gods and goddesses (Radha-Krishna, Durga, Mahavidyas) on commercial throwaway
  items, or Tantrik yantras as decoration.

## Cultural respect
- **GI tag:** "Madhubani Paintings" is a registered Geographical Indication (GI
  Registry application no. 37, Govt. of Bihar, certificate dated 16 May 2007; area:
  Bihar). The registry shows a renewal notice (Nov 2024); check the live record if a
  client asks about status.
- Call generated work **"Madhubani-inspired"** / "Mithila-inspired". Never
  "authentic Madhubani", "hand-painted", "made by Mithila artists".
- Credit the tradition and its women artists in product copy.
- Recommend commissioning a practising Mithila artist for flagship work, published
  credit and revenue share; organisations in Madhubani/Ranti/Jitwarpur villages and
  the Mithila Art Institute train and represent artists.
- Avoid sacred imagery as decoration; prefer nature motifs (fish, peacock, lotus, tree).

## Study references (looked at, never traced or copied)
Construction notes above were refined in Nov 2026 by studying these works, as
reference only. No image, tracing or path data from them is in this repo:
- Priti Karn, Kohbar fish plate: radial fish ring, florals between fish,
  intertwined zigzag borders.
- Priti Karn, peacock-fish mandala: circular frame, rings of motifs.
- Ambika Devi, woman with peacock on the tree of life: profile face with a
  large eye and jewellery, banded attire, purple/yellow triangle border; brown trunk
  with fine texture and pale ring-bands (the model for `bark()`).
- An unattributed golden-orange hanging-tail peacock panel: nested
  chevron feather-bands on the body and wing, eye ringed with red dots, a long train of
  ribbed feathers ending in eye-spots (the model for `peacock_hanging()`).
- Kohbar *purain* layout (six circles round a seventh on a stem, bamboo, snakes,
  turtles, sun and moon, the couple) as described in notes on works by
  Pratima Bharti, Ambika Devi and Priti Karn.
- An unattributed Madhubani peacock panel and an Ardhanarishvara painting (study of
  line density and Kachni + Bharni mixing only; deities are not generated).

## Sources
- GI Registry, Govt. of India - application 37 "Madhubani Paintings":
  https://search.ipindia.gov.in/GIRPublicSearch/Application/Details/37
- Indian Culture portal (Ministry of Culture), "Madhubani Paintings":
  https://www.indianculture.gov.in/paintings/portfoliopaintings/title=Madhubani_Paintings/nid=2541562
- Bihar Bhawan, GI Tags of Bihar (PDF): https://biharbhawan.gov.in/Docs/ArtArtist/GITags.pdf
- "Flowers in Madhubani Art", Zenodo: https://doi.org/10.5281/zenodo.20143231
- Vermeylen & Daga (2022), "Caught in the Wheels of Commerce? The Commercialization of
  Madhubani painting in India", in *Creative Industries in India*, Routledge.
- Madhubani Canvas, "Types": https://www.madhubanicanvas.com/types.html
