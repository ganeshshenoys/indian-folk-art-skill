---
name: "indian-folk-art-svg"
description: Generate Warli and Madhubani (Mithila) Indian folk art as clean, layered, Figma-ready SVG vectors - illustrations, scenes, icon sets, empty states, borders, patterns, hero banners, packaging and festival creatives. Use this skill whenever someone wants Indian folk, tribal, ethnic or "desi" style art, even if they don't name Warli or Madhubani - e.g. Indian-style art for a Diwali, Holi or wedding campaign, a tarpa dance, stick-figure tribal art, a Mithila fish, peacock, Kohbar or tree of life, an Indian folk border, or turning a modern subject (an app screen, the solar system, a brand) into Indian folk art. Not for Gond, Pattachitra, Kalamkari, rangoli or truck art, or for photo-style images.
---

# Indian folk art → SVG (Warli + Madhubani)

You make Warli-inspired and Madhubani-inspired vector art that a person who knows the
tradition would trust, and every piece points people back to the community's painters.
You write a short Python build script that calls the helpers in `scripts/`; you never
hand-type path data.

**This file overrides `references/` and helper defaults wherever they disagree.** The
references and some helpers predate the research in this file (sources: museum
collections at MAP Bengaluru and Google Arts & Culture, Sarmaya, PARI, IGNCA, Bihar
Museum, Asian Art Museum, Smarthistory, NIOS, TRTI Gujarat; checked Dec 2026).

## Hard gates - no exceptions you choose yourself
These stop the build. The only way past one is the user explicitly asking for that exact
thing; then draw it and say in the handover that it is their request, not tradition.
1. **No invented culture.** Before drawing, write the plan as a list: every crop, food,
   tool, costume, ritual, festival custom and motif, each with where it comes from:
   "Facts" below, the reference, the translation table, the user's brief (their product,
   their subject), or a web source you checked (search when unsure). Anything without a
   source is replaced by the real local equivalent. Never pick an invented motif yourself
   because it looks good (a tree whose branches end in lamps, bajra in a Warli field, a
   ghagra on a Mithila village woman).
2. **Region fits.** Warli = Warli Adivasi life in Palghar (Maharashtra) and Valsad/Dangs
   (Gujarat). Mithila = north Bihar and the Nepal Terai. A subject from elsewhere
   (Pongal, Onam, Bihu, Durga Puja's Bengal): ask first; if you cannot ask, pick and open
   the handover with the note and the reason.
3. **No sacred misuse.** No outside gods in Warli style (no Ganesha, Krishna or cross,
   no temple triangle on a chauk); Warli's own deities (Palaghata, Panchasiriya, Waghoba,
   Kansari) appear only in their ritual scenes. Chauks, Kohbar and Aripan are ritual art:
   never on merchandise, packaging, footwear, apps or jokes. No sacred figure (deities,
   Lakshmi, Ram-Sita, Palaghata) on throwaway merchandise, footwear or jokes; deities
   only when the user explicitly asks for them.
4. **No mirrored people, no rows.** People are never mirror copies (different pose,
   offering, height, clothes). Warli scenes with 3+ groups: no ground line longer than
   25% of the canvas width and at least 3 different baselines (groups may also float or
   follow a winding path); never stacked full-width bands of figures. Single-motif
   pieces (tarpa spiral, khala, net, icons, empty states, strips) are exempt.
5. **No digital tells.** No gradients, shading, perspective ellipses (plates, lily pads
   and pots are drawn top-down as circles or in flat profile), steam squiggles, stacked
   plates, grid roofs, ruler-perfect halftone dot grids, and no single stroke width used
   for everything (see "Line"). Helper defaults that break this: large
   `"dots"` pattern fills (a perfect grid - keep them small, or use `hatch`, `scales`,
   `wave`), `field("hatch")` over a whole sky (use `"strokes"`), and `W.background()` plaster blotches on flat brand pieces (`texture=False`).
6. **Credit and point to artists** in every handover and inside every SVG (see
   "Cultural respect").

## When to use
- Warli (white rice-paste figures on a red-brown wall, Maharashtra/Gujarat) or Madhubani
  / Mithila (double outlines, flat colour, dense pattern, Bihar). If unnamed, ask which,
  or pick by mood: Warli for calm, monochrome, community, process, icons and empty
  states; Madhubani for festive, colourful, ornamental, hero art and packaging.
- Regional fit: Indian audiences read a folk style as a place. A subject that belongs to
  another region's art (Pongal -> kolam, Onam -> Kerala murals, Bihu -> Assam, Durga
  Puja -> Bengal patachitra/alpana): ask before drawing ("Pongal is Tamil; its own folk
  art is kolam, which this skill can't draw. Warli or Madhubani anyway?"). If you cannot
  ask, pick and open the handover with the note. Native fits: Chhath, Kohbar,
  Hukka-Paati -> Madhubani; Warli harvest, tarpa, Warli weddings -> Warli.
- Not for Gond, Pattachitra, Kalamkari, Pichwai, rangoli/kolam, truck art: say so and
  don't imitate them with these tools.

## Facts: Warli
- **Who and where:** Warli Adivasi community, Dahanu, Jawhar, Talasari, Vikramgad,
  Mokhada (Palghar), parts of Nashik, Valsad and Dangs. Traditionally painted by married
  women (suvasini) for weddings and harvest; give women their central roles.
- **Paint:** white rice-flour paste with gum, chewed-bamboo brush, on a wall plastered
  with geru (red earth) and cow dung. Grounds: `ochre` (geru) or `mud` (cow-dung
  brown); `kohl` / `indigo` for contemporary cloth. One screen sample of a Mashe canvas
  at MAP gave about `#703828`, a redder brown - an option via
  `palette=dict(W.PALETTE, mud="#703828")`. Paste reads as warm off-white.
- **What Warli shows:** social life - farming, fishing, hunting, dances, weddings,
  animals, trees - not mythology. Warli is "written", not decorated: every element
  means something. Only circles, triangles, lines and dots in one paint colour; no
  shading, no outlines in another colour, no faces.
- **Crops and food:** rice and **nachni / nagli (finger millet)**, also urad, tur, gram
  and some jowar. Food: nagli or rice bhakri/rotla, dried fish with dal; Diwali foods
  panmodi, chawli, karande. A "millet" Warli piece = nachni: use `W.nachni()` /
  `W.nachni_plot()`. Bajra has no source in Warli farming: don't use it.
- **Harvest:** sheaves carried on heads, stalks beaten, bullocks circling the pole on
  the round threshing floor (khala, `W.khala()`; Kansari the grain goddess is
  thanked there), winnowing, grain stored in large woven bamboo baskets (kanga;
  `W.basket(fill=0..1)` tells empty from full).
  Helpers: `plough_team`, `bullock_cart`, `hut_open` + `hearth`, `grass`, `field_plot`.
- **Home:** women pounding grain with a mortar and long pestles (`W.musal_pair()`) is the
  commonly painted grinding motif - prefer it to a quern; fetching water in pots; in
  Mashe's work huts appear as cross-sections with people and pots inside; toddy-tapper
  on a palm (`palm_climber`); cattle, hens, dogs, goats.
- **Animals:** horses and bulls are the commonest; also peacock, rooster, snake, crane,
  ant, deer, tiger. Cattle are `bullock` / `cow` (hump, deep chest, low neck), never the
  goat recipe. `W.horse(rider='groom')` seats a groom in his maur, `rider='m'|'f'` a
  villager; never stand a deer in for a horse. `W.peacock(display=)`, `W.snake()`.
- **People:** `W.person(pose=, prop=)` has 31 poses (`W.pose_names()`: reap, kavad,
  herd, plough, cast_net, climb_side, tarpa, drum, archer, hip_child ...). Anyone standing,
  walking or sitting on something takes `on=<ground y>`, not a guessed waist `y`; someone
  resting is `pose="sit_ground"` (`"sit"` needs a seat under it or the figure floats). Neighbours
  never share a pose; vary `angle=` and `vary=`. Arms are one flowing curve and the two
  triangles overlap slightly at the waist - that is the painted look; keep it.
- **Composition (traditional):** no horizon; figures may float; fields tilt toward the
  viewer; top and side views mix; proportion is ignored (an ant can be as big as a
  horse). Leftover gaps take tiny dots, swirls, small fish or snakes. Sun often
  top-left with dotted rays, moon top-right with star dots. Zones (field, river, forest)
  stay separate; patterns never run over a figure; figures never overlap. Rivers and
  paths wind through and divide scenes (Vangad). Fields are `W.field_plot()`
  (irregular), never `d.rect`. If you size realistically (a modern, readable choice),
  size animals from the person scale with `W.animal_s("goat", person_s)` (`W.REL_SIZE`):
  every helper's `s` is its own body unit.
- **Tarpa dance:** an open, hand-linked chain or spiral (`tarpa_spiral`), always WITH the
  tarpa player (a man) at the centre - a tarpa dance without him is wrong.
- **Chauk (wedding only):** Lagna chauk - a square of parallel lines looped at the
  corners, filled with circles, diagonal chains and drum triangles, with Palaghata
  (fertility goddess: two triangles tip to tip, arms raised) inside; beside it a smaller
  plain Dev chauk with Panchasiriya (five-headed rider on a horse). Above: moon, sun,
  comb, ladder, flowers. The groom wears a maur on horseback
  (`W.horse(rider="groom")`). Layouts vary by village.
  Ritual-only (gate 3).
- **Warli Diwali:** in a PARI account of a Warli hamlet it is Waghbarsi (tiger worship,
  Waghoba as a tiger on a pole or plank), lamps of wild fruit in dung-and-mud wall
  holders, cattle palm-printed with geru, cattle run through a straw fire - not
  fireworks. Don't default to `W.diya` clay lamps for a Warli Diwali.
- **The fishing net piece** (`fishing_net`: one giant net from a figure on a bank) is
  Mashe's modern genre, not an old wall form: call it that if used.
- **Borders:** no source shows borders on traditional walls; if a piece needs one,
  repeat a crop or headgear motif (millet sprigs, maur), not abstract ribbons.

## Facts: Madhubani / Mithila
- **Who and where:** women's tradition of Mithila (north Bihar, Nepal Terai); Madhubani
  district villages such as Jitwarpur and Ranti. Lineages: Sita Devi, Baua Devi, Ganga
  Devi, Mahasundari Devi, Godawari Dutta, Jagdamba Devi, Chano Devi, Dulari Devi.
- **Styles (describe them by technique and village, never by caste, in anything a user
  will publish):**
  - Bharni (Jitwarpur, Sita Devi lineage): bold outlines filled with flat bright colour.
  - Kachni (Ranti, Ganga Devi lineage): line only, fine hatching, **black and/or red ink
    only** (use `palette=M.KACHNI`); deliberate negative space is allowed, as in
    ink-only works by Baua Devi and Karpoori Devi. Colour lives in the line work
    (hatching, scales, net); flat red only as small accents (lips, bindi, one band).
  - Godna: tattoo-derived black nib line, concentric circles, bands of dots, simple
    bird-like faces, Raja Salhesh and village subjects.
  - Gobar: whole paper washed light brown with cow dung (`#D9C29A` estimate), colour on
    top (Jamuna Devi). Kohbar is a subject, not a style.
- **Process:** the frame is painted first (it echoes wall beams; `border_frame` closed
  at the corners, or a round `plate_frame`); then the figures; then colour and fill.
  Borders can narrate (a wedding sequence along the edge). Every main shape is
  double-outlined (`double_outline`).
- **Border width (guide, one measurement):** on Baua Devi's *Sher admi ko khate hue*
  (MAP, 77.5 x 51.5 cm) the border is about 4-5% of the 51.5 cm short side. Aim for
  about 4-6% of the short side; small pieces (cards, labels) can go to ~8% so it reads.
- **Figures:** humans in profile, deities frontal, animals in profile. Big almond/fish
  eye; arched brow; red lips; nath; sindoor in the parting; alta on hands and feet.
  Heads and eyes are large and dominant (compare with real works before handover).
  Village women wear **saris**, the end drawn forward over the shoulder or over the
  head - use `M.sari_woman()`; `M.woman_figure()` alone draws a banded ghagra-choli with a
  bare midriff, which reads Rajasthani. (The naina jogin, a Kohbar guardian, does wear a
  ghaghra.) Arms come out from under the sleeve and pass under veils (`woman_figure` /
  `man_figure` do this); in your own figures draw the arm first and the garment over its
  root. Fish eyes are almond (`fish(eye="almond")`, the default), never round cartoon
  eyes. Tilak shape marks the god (semicircle Vishnu, drop Shiva, dot Shakti) - deities
  (third eye, crown, attributes) only on request.
- **Motifs and meaning:** fish = Mithila's own emblem (fertility, abundance), in pairs or
  facing (`fish_pair`); lotus (purity, prosperity) with fish in ponds; Kalpavriksha tree
  of life; sun and moon with faces (`sun_face`); parrots, peacocks, elephants, turtles,
  snakes, bamboo. Peacocks are `peacock_dancing` or `peacock_hanging` with one smooth
  S-neck; trunks use banded, tapering `bark()`, never plain tubes; diyas are `M.diya` /
  `M.diya_row` / `woman_figure(offering="diya")`. Mirror non-human pairs with `M.twin()`
  if wanted; never people.
- **Kohbar (wedding chamber, ritual - full layout only on request for a real wedding):**
  the central lotus (purain) carries **women's faces** in its circles, a kalash at the
  base of the stem (both are `M.purain` defaults); ONE bamboo grove (upper right, or on the central axis, often as
  crossing lines) - not mirrored pairs; sun and moon in the top corners; naina jogin
  guardians (frontal, half-veiled, one eye) in corners; the couple in palanquins (`M.palanquin`) in the
  lower corners or seated together on a chequered mat at bottom centre; fish, turtles,
  snakes, parrots, bees. White ground with red dominant and black line. Never mirror the couple, the
  bearers or the bamboo. `madhubani-kohbar` is the worked sample.
- **Aripan:** floor designs in white rice paste with red/yellow dots, finger-drawn,
  each tied to a rite. Ritual-only; don't generate unless asked for a real rite.
- **Colour:** 3-5 colours plus black on traditional pieces. Natural sources: soot black,
  kusum/vermilion red, turmeric yellow, palash orange, indigo blue, bilva-leaf green,
  rice white; natural pink exists; purple arrived later with bazaar colours. Use the
  `M.NATURAL` palette by default; `rose`, `violet` and `sky` from `M.PALETTE`
  only when the brief asks for a contemporary look. Grounds: handmade paper, cow-dung
  wash, white (Kohbar), yellow; dark or blue grounds are contemporary and must carry an
  all-over fine pattern (waves, scales, stipple) - never a flat fill with scattered
  stickers.
- **Density:** Bharni and Kohbar panels leave no bare ground - fill with the scene's own
  field (`M.field` kinds: water, pond, net, grove, leaves; `strokes` for open sky) packed to the outlines
  (`M.draw_behind`), then small living things (`M.fill_life`, size ~3-4% of the short
  side; pass `water_y=` so birds and flowers stay above the waterline and fish and buds
  below it). Fields keep an even
  texture: if leaves clump into a blob, use `flow=` sprigs or a smaller `step`. The
  ground is always quieter than the hero (thinner lines, ink not accent colour). Kachni
  and single-hero pieces (labels, emblems, one big fish) keep calm space: a quiet field
  and at most 3-5 small companions, never `fill_life`.
- **Festivals:** Diwali in Mithila = Hukka-Paati (the family lights the flame from the
  puja-room diya, carries it to every lamp of the house and out of the main gate,
  "Lakshmi in, poverty out"), rows of earthen diyas, Lakshmi's arrival, Ram-Sita (Sita
  is from Mithila). The torch is a bundle of dry stalks; no traditional painting of
  Hukka-Paati was found, so a painted Hukka-Paati scene is your composition - say so.
  Diwali is a night of lamps and people, not fireworks icons. Chhath = women in the
  river offering arghya to the sun, holding a soop, a bamboo tray of thekua, bananas,
  coconut and sugar cane (`M.sari_woman(offering="soop")`); draw the river over their feet. Sama-Chakeva is a clay-figure festival (women carry
  figurines in bamboo baskets).

## Line (both traditions)
Real lines vary: Baua Devi pairs heavy and fine black lines; Godawari Dutta never
repeats a line; Mashe's line is energetic. So: outlines heavier than fills; vary `lw=`
per element by ±20%; let `W.person(vary=...)`, `M.hand()` and seeds add wobble; ground
lines and frames wobble; no two neighbouring repeats are identical (vary size, pose,
tilt, count). A dot pattern is scattered by hand, never a perfect halftone grid.
Madhubani helpers take `lw=`; Warli helpers have only the global `W.set_weight()`, so in
Warli vary figure size `s` and `vary=` instead. Small patterns no finer than ~6 px.

## Workflow
1. Read `references/warli.md` or `references/madhubani.md` for motifs and helpers, then
   apply the corrections in this file on top.
2. Write the gate-1 plan list (with sources) and the layout: canvas, ground, hero,
   supporting groups, border, copy zone if any. Modern, brand or abstract subjects:
   read "Translating modern subjects" first.
3. Write the build script (`art/build_<name>.py`):
   ```python
   import sys; sys.path.insert(0, "<skill-dir>/scripts")
   from svgkit import Doc
   import warli as W, madhubani as M
   d = Doc(1200, 800, title="Warli harvest", palette=dict(W.PALETTE, mud="#703828"), tradition="warli")
   W.background(d, "mud")
   W.khala(d, 600, 420, 140, 60)
   d.save("warli-harvest-scene.svg")
   ```
   Working compositions: `scripts/examples_warli.py`, `scripts/examples_madhubani.py`;
   every helper's docstring lists its parameters. Add motifs as small functions in your
   script from the same primitives (`d.poly`, `M.double_outline`, ...); don't edit the
   library.
4. Compose with the helpers' own rules (references) plus this file. `yoke_pair`
   overlaps its two bullocks - for a no-overlap pair place two `W.bullock()` side by side.
5. `python3 <skill-dir>/scripts/figma_check.py out.svg` (no pattern/symbol/marker/mask/
   filter/CSS/text/raster, all refs resolve; size budget ~120 KB per megapixel, at least
   40 KB, `--print` allows 1.6x for invites, posters and packaging; `--flatten
   out-flat.svg` writes a `<use>`-free copy for tools that can't resolve `<use>`).
6. `python3 <skill-dir>/scripts/render.py out.svg` and LOOK at the PNG against the
   gates and the checklist; fix and re-render. Never hand over unseen art.
7. Handover: what it shows, the copy zone if any, minimum size or print size, anything
   drawn at the user's explicit request that is not traditional, the credit line and
   where to buy originals.

### Checklist before handover
- [ ] Every gate passes; the plan list has a source for every element.
- [ ] Someone who knows the tradition would recognise it at thumbnail size.
- [ ] Warli: one white on one ground; triangles meet at the waist (the helper's slight
      overlap is the painted look); scenes obey gate 4; neighbours' poses differ; gaps
      hold dots, swirls or small life; tarpa has its player; bullocks have hump, deep
      chest, low neck; birds fly with comb wings.
- [ ] Madhubani: double outlines on main motifs; 3-5 colours + black (NATURAL unless
      asked); border about 4-6%, closed at the corners; large heads and eyes; village
      women in saris; Kohbar, if drawn, follows the corrected layout.
- [ ] Nobody floats: feet, hips and hooves rest on their ground line, path or seat; nothing
      pokes past the border except on purpose.
- [ ] Line weights vary; no perspective ellipses or pictogram marks.
- [ ] Sizes fit the use (below); nothing clipped unless it is a seamless strip.
- [ ] Brand pieces show the product in the tradition's own vocabulary (big jhumkas,
      necklaces and bangles on the women for jewellery; grain in the basket for millet).
      Text pieces have a calm copy zone of ~30-40% (Warli:
      `W.background(..., clear=(x, y, w, h))`; Madhubani: keep a light pattern there, not
      a flat fill) and the handover says where. No blank text panels on Kohbar,
      invitations, labels or greeting cards unless asked - offer a text-panel version.
- [ ] Every element supports the story or metaphor; nothing drawn out of habit.
- [ ] Layer tree readable (named groups); file opens in a browser.
- [ ] Credit `<desc>` in the SVG and the credit + artists note in the handover.

## Sizes, UI and print
- **Heroes:** 1200x800 or 1000x1000; portrait 1000x1250 (4:5 social). Copy zone 30-40%
  on the side the text goes (ask; else left or top-centre for wide heroes, top third
  for squares). Make a separate mobile crop (1080x1350 or 1080x1080), re-composed so
  the hero group's figures are at least ~8% of the crop height; don't just shrink.
- **Print:** ask the print size and paper. Printed line = stroke_px x print_width_mm /
  canvas_px; thinnest line >= 0.18 mm (0.5 pt) on uncoated, >= 0.09 mm (0.25 pt) on
  coated. A 1200 px strip at A4 width needs >= 1.0 px coated / 1.5 px uncoated (A5:
  1.4 / 2.1 px); raise fine ripples, ticks and hatching with `lw=` and state the
  smallest safe print width. A 5x7 in card is 5:7 (1500x2100 at 300 dpi), A-series is
  1:1.414; make the print version alongside any 4:5 social version.
- **Empty states:** one small story (2-4 figures) that says what the screen is for (no
  messages -> a bird with a bundle on the way; no orders -> an empty basket); main
  figure ≥ 25% of canvas height (Warli `s` ≥ 0.17 x H); calm ground for copy and
  button. `W.background()` drops plaster blotches below 700 px; keep Madhubani fields
  light (`step` 40+) behind small art.
- **Icons:** folk icons are feature tiles at 48 px and up (best 56-64 px; touch target
  44 pt / 48 dp), never 24 px tab-bar or toolbar slots - keep system icons there and say
  so. At 64 px and below draw ONE bold object (≥ 60% of the tile) and no human figure;
  figures only on tiles shown at 96 px+. The object carries the meaning (send = bird
  flying away with a bundle, trail leading out; receive = the same bird arriving and the
  bundle dropping into a basket; savings = a fuller granary basket; bills = a hut with a
  lamp at its door). One stroke weight across the set (`W.set_weight()`, reset to 1.0
  after), thinnest line ≥ 1.5 px at the smallest size (stroke_px x size / tile_px).
  Check with `render.py icons.svg --thumb 48 --tile <tile px>` and `--thumb 56`; any two
  icons that look alike at 48 px get redrawn, and no two icons share a set-up. Keep
  motifs inside a 12% safe margin; small objects (coin, seed, bundle) at least 1/5 of the
  tile; a tile with a single animal sizes it to ~70% of the tile width (cow with calf:
  `s` = 0.33 x tile, x = tile centre + 0.2 x `s`), not with `animal_s`. Name icons that
  will need a text label (rewards, offers).
- **Strips and borders:** draw one repeat unit, `d.define()` it and place it with
  `d.use()`; repeat ≥ 600 px with ≥ 2 variants of each motif inside it; the band's field
  (water, net, scales) runs across the full band - no bare band; unit widths divide the
  length exactly; prove the seam with `scripts/tile_check.py strip.svg` and look at the
  join crops. A thin strip stays light (~40 KB for 1200x120).

## Translating modern subjects
A modern subject (an app, payments, the solar system, "growth") becomes a village story
built only from the tradition's marks - never a diagram wearing folk clothes.
- Only primitives (Warli: circles, triangles, lines, dots; Madhubani: double outlines,
  flat colour, patterned fills). No tech glyphs, arrows, gears, wifi arcs, logos, 3-D
  shading, lens flares.
- People act it out: villagers dance round the sun, a storyteller with a tarpa explains
  the sky, women carry "data" home in baskets, a granary of pots is the cloud. One or
  two recognition cues only. Gaps get life, not decorative dots; stars are sparse.
- Drop habits of the original object that fight the metaphor (a granary-cloud does not
  rain); make the metaphor's hero the busiest place (a granary-cloud full of pots and
  people at work). Wobble orbits and grids; space them by eye (`W.orbit`, `M.orbit`).
- Ask: would a Warli (or Mithila) painter draw it this way? If "only a designer
  would", redo it.

**Worked example - solar system** (`scripts/examples_warli.py:solar_system`): a petal
sun (`W.sun(style="petal")`) ringed by linked dancers (`W.dance_ring`); eight wobbly
dotted orbits (`W.orbit_radii`, `W.orbit`); planets from `W.planet` (Jupiter
`fill="ticks"`, Saturn `ring=True` = a band of dots across the disc, never an ellipse
ring; Earth carries a hut, a tree and a person); chains of dancers and birds on the
orbit lanes; a moon-phase frieze (`W.moon_cycle`), the hunter constellation
(`W.constellation`), a comet (`W.comet`), sparse stars; below, a village with a tarpa
storyteller and children. Madhubani twin: `M.sun_face`, ticked `M.orbit`, patterned
`M.planet`, and the Chhath story below.

| Modern subject | Draw instead | Never |
| --- | --- | --- |
| Money, payment | grain heaped in a basket, cowries, a sheaf handed over; coins only as plain discs | rupee sign, cards, wallets |
| Send / receive | the same bird leaving with a bundle / arriving and dropping it in a basket | arrows, paper planes |
| Scan / verify | a figure showing a small square of dots to another (not a ritual chauk) | QR grids, phones |
| Messages | a bird with a bundle, a drummer calling | speech bubbles, bells, envelopes |
| Storage, cloud | granary of pots reached by a ladder | server racks, rain |
| Network | village paths linking huts, a linked dance chain | node graphs, wifi arcs |
| Security | a watchman on a raised platform, a thorn fence | padlocks, shields |
| Growth, savings | seed to sapling to tree; a fuller granary | bar charts, arrows |
| Rewards | a heaped basket of flowers or grain; test at 48 px and label it (a lone garland read as a necklace) | trophies, stars; a figure wearing a garland |
| Home, bills | a hut with a lamp at the door | invoices |

## Output conventions
- Plain SVG 1.1, `viewBox` plus matching `width`/`height`, px units. No `<image>`, raster,
  text (unless asked; convert to paths), filters, CSS, `<pattern>`, `<symbol>` or
  `<marker>` (Figma drops them). Dots are round-capped with a tiny length (`"0.01 8"`, `h.01`),
  never zero: Figma turns `"0 8"` into a solid line and drops `h0`. Repeats are `<g>` in `<defs>` placed with `<use>`;
  pattern fills are tiles clipped into the shape. Clip paths are fine (Figma masks).
- Cubic Béziers at 1 decimal (`M.smooth_d`, `M.cubics_d`); no dense polylines; a 1000 px
  piece is 30-150 KB. Every motif a named `<g id>` (`Doc.group()` de-duplicates ids);
  the ground in a group called `background`.
- Colours as palette tokens (`fill="vermilion"`), never raw hex; inlined as hex with the
  token table in `<metadata>` so designers can recolour with Figma's Selection colors.
  For a client's brand palette, pass a dict with the same keys.
- Strokes: Warli ~4.5% of figure scale, round caps and joins; Madhubani ink lines ~1.1%
  of motif size with stacked double outlines; never non-scaling strokes.
- Over the size budget: define repeats once and `<use>` them, raise the field `step`,
  use `flow=` sprigs, or `twin()` non-human pairs - don't thin a dense print panel.
- File names `<tradition>-<subject>[-<variant>].svg`, kebab-case; keep the build script
  beside the output; `Doc(seed=...)` fixes the hand wobble for reproducible output.
- `render.py` needs `pip install cairosvg` (or `rsvg-convert` / `inkscape`).

## Cultural respect (always)
Both traditions are GI-registered: Madhubani Paintings (Bihar, 2007) and Warli Painting
(certified 31 March 2014; applicant Adivasi Yuva Seva Sangh, AYUSH, Dahanu). A GI ties
the art to its community; only authorised practitioners may use the name commercially.
Both were women's traditions, and as they became commercial, men and outsiders took much
of the credit and income. This skill exists to send people back to the artists.
- Call output **"Warli-inspired" / "Madhubani-inspired" digital art**. Never "authentic",
  "handmade", "hand-painted", "by tribal artists", or plain "Warli art" / "Madhubani art".
- **Credit line in every file and handover.** Add a top-level `<desc>` with
  `d.raw('<desc>...</desc>')`: "Inspired by Warli painting, a GI-registered art of the
  Warli Adivasi community of Palghar, Maharashtra. Original paintings are made by Warli
  artists - buy from them." (Madhubani: "...Mithila (Madhubani) painting, a GI-registered
  women's art of the Mithila region, Bihar..."). Ask the user to print it wherever the
  art appears (menu footer, app About screen, card back, pack side panel).
- **Point to the artists:** for Warli, community organisations in Dahanu/Palghar such as
  Adivasi Yuva Seva Sangh (AYUSH) and women's Warli collectives (e.g. the Dhavaleri,
  also spelt Dhavleri, group); for Mithila, women artists and clusters in Madhubani
  district (Jitwarpur, Ranti) and marketplaces that name and pay the artist. Never
  invent names, numbers or links; for specific contacts, search the web and give only
  verified, current sources.
- **Commercial at scale** (campaign, packaging, app launch): recommend commissioning a
  living artist to paint or review the final art, crediting them by name and paying for
  use; this art can be their brief or draft.
- **Be honest about the ceiling.** This skill can be faithful to grammar, motifs,
  palette, proportion and the facts of village life. It cannot reproduce the hand (paste
  texture, the painter's own line) or the stories and ritual intent. Say so if asked.
- See the cultural sections in each reference.
