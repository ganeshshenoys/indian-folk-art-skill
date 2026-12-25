# Changelog

## Unreleased
- Licensed under GPL 3.0.
- Removed helpers that newer ones had replaced. Warli: `figure()` (use `person()`),
  `tarpa_circle()` (use `tarpa_spiral()` or `dance_ring()`), `bird()` and `bird_flying()`
  (use `bird_comb()`). Madhubani: `peacock()` (use `peacock_dancing()` or
  `peacock_hanging()`), `filler()` and `field("dots")` (use another field kind).
- Fixed: dots now survive a Figma import. Figma drew `0 N` round dashes as solid lines and
  dropped `h0` dots, which turned sari patterns into stripes and emptied dotted borders.
  Dots now have a length of 0.01, all samples are rebuilt, and `figma_check.py` reports
  zero-length dots as errors.
- `field()` raises an error for an unknown kind.
- Warli `color=` now reaches every part of a figure, including riders and drivers.
- `stars()` gives the same output on every run.
- Every sample carries the credit `<desc>` the skill asks for.
- `figma_check.py --flatten` takes one file at a time.
- Sample PNGs are no longer stored in the repo; `render.py` makes them.

## v1.3 (Dec 2026)
- `SKILL.md`: the researched rewrite (hard gates, sourced facts per tradition, line rules),
  with its paste-in recipes moved into the library so nothing has to be copied.
- New Warli helpers: `horse()` with a seated rider or groom, `peacock()`, `snake()`,
  `basket(fill=)`, `nachni()`, `musal_pair()`, `khala()`; `person(on=)` rests a figure on
  its ground line; `sit_ground` pose; `maur` prop.
- New Madhubani helpers: `sari_woman()` (draped pallu, pleats, readable butis), `soop()`,
  `kalash()`, `palanquin()`, `NATURAL` palette, `field("strokes")` for open skies.
- `purain()` now carries women's faces and rises from a kalash (`faces=False`,
  `kalash_base=False` for the old look). Kohbar sample redrawn to the corrected layout.
- Fixed: net threads clumping on tall panels, fish and birds spilling over borders,
  `fill_life()` putting fish in the sky (`water_y=`), boxy sleeves, the pot's ellipse rim.
- 3 new samples and 2 new test briefs.

## v1.2 (Dec 2026)
- `figma_check.py --print`: 1.6× size budget for invites, posters and packaging.
- Hand-strung net threads now bend and drift slightly, so the ground no longer reads
  as an even grid.
- `fill_life()` is for multi-motif panels only; single-hero pieces (labels, emblems)
  keep a calm ground with a few companions. Its small bird was redrawn (round head,
  beak, raised wings, forked tail) so it no longer reads as a flying fish.
- Icons: send / receive drawn as a flipped pair; rewards as a garland object, not a
  figure wearing one; the handover says which icons need text labels.

## v1.1 (Dec 2026)
- New: diyas for both traditions, `fill_life()` density helper, `field_plot()`, Warli
  `animal_s()` size table and `set_weight()` for icons, `tile_check.py`, `render.py --thumb`.
- Better drawing: flowing Warli arms with waist overlap; Madhubani arms come out from
  under sleeves; almond fish eyes; scaled snakes; banded groom's dhoti and sash;
  hand-strung net field; background texture off at UI sizes and out of copy zones.
- New rules in `SKILL.md`: regional fit, translation table for modern subjects, app/UI
  pieces, icons, strips, copy zones, brand product, no mirrored people, density and
  quiet ground.
- `figma_check.py` budgets file size by canvas area instead of a flat 150 KB.
- Fixed: `W.person(wobble=)` used the wrong units and distorted figures.
- Added `evals/` (9 test briefs + trigger queries). All 15 samples rebuilt.
