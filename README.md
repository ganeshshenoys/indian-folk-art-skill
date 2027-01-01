# Indian Folk Art SVG

A skill for AI coding agents such as Claude Code, Cursor and Codex. Ask for a picture in
plain words and it draws **Warli-inspired** or **Madhubani-inspired** art as clean SVG
that you can edit in Figma or Illustrator.

| | |
| --- | --- |
| ![Two women and a child offering baskets to the sun at a river, Madhubani-inspired](samples/madhubani-chhath.svg) | ![A dancing peacock with its tail fanned out, Madhubani-inspired](samples/madhubani-dancing-peacock.svg) |
| ![A village harvest scene in white on red ochre, Warli-inspired](samples/warli-harvest-scene.svg) | ![Twenty Warli-inspired icons on red ochre tiles](samples/warli-icon-set.svg) |

It makes scenes, icons, app empty states, borders, patterns, banners, invitations and
packaging, in the traditional colours or your own. [See all 18 samples](samples/contact-sheet.jpg).

## Install

Run this in your project's folder:
```bash
npx skills add ganeshshenoys/indian-folk-art-skill
```
It finds the coding agents on your computer, such as Claude Code, Cursor and Codex, and asks
where to add the skill. Add `-g` to install it for all your projects. The command uses the
open source [skills](https://github.com/vercel-labs/skills) tool and needs Node.js 22.20 or newer.

### Install with git instead

**Claude Code** (personal, all projects):
```bash
git clone https://github.com/ganeshshenoys/indian-folk-art-skill ~/.claude/skills/indian-folk-art-svg
```
For one project, clone into `<repo>/.claude/skills/indian-folk-art-svg/` instead.
Claude picks it up automatically from the `description` in `SKILL.md`; you can also
say "use the indian-folk-art-svg skill".

**Cursor:** clone into `<repo>/.cursor/skills/indian-folk-art-svg/` (or
`~/.cursor/skills/`), or reference `SKILL.md` from a project rule.

**Codex / other agents:** clone into the repo (e.g. `skills/indian-folk-art-svg/`)
and add a line to `AGENTS.md`: "For Warli or Madhubani art, follow
skills/indian-folk-art-svg/SKILL.md."

Then ask for something, for example "a Warli harvest scene, 1200×800".

## Use it as a Python library
You don't need an agent. Save this as `field.py` in the repo folder and run `python3 field.py`:
```python
import sys

sys.path.insert(0, "scripts")
import warli as W
from svgkit import Doc

d = Doc(800, 500, title="Warli-inspired field", palette=W.PALETTE, seed=1)
W.background(d, "ochre")
W.sun(d, 110, 100, 34)
W.tree_spray(d, 180, 420, 230)
W.person(d, 400, 0, 90, on=420, pose="dance", sex="f")
W.bullock(d, 610, 360, 130)
d.save("field.svg")
```
Drawing needs only Python 3.8 or newer. PNG previews also need
`pip install cairosvg pillow`. To rebuild every sample, preview and check them:
```bash
python3 scripts/examples_warli.py && python3 scripts/examples_madhubani.py
python3 scripts/render.py samples/*.svg --sheet samples/contact-sheet.jpg
python3 scripts/figma_check.py samples/*.svg
```
`references/warli.md` and `references/madhubani.md` list every motif and the helper that draws it.

## Example prompts
- "Make a Warli-style empty-state illustration for our farming app: three women
  harvesting paddy, 800×600, transparent background, 2 px safe margin."
- "Generate 12 Warli icons (sun, hut, well, bullock cart, school, phone…) on a 96 px
  grid, one SVG per icon, named `warli-icon-<name>.svg`."
- "Madhubani fish pair for a wedding invite, Kachni style - black and vermilion only,
  1080×1350."
- "A seamless Madhubani border strip 1440×120 for our Pongal landing page, using our
  palette: #0B3D2E, #F2A900, #E4572E, #FFF6E5."
- "Tree of life with two peacocks, portrait 4:5, for an Instagram Holi post."
- "A Madhubani Kohbar for our wedding-invite hero: purain, bamboo, sun and moon, the
  couple in palanquins, 1000×1400."
- "Warli tarpa dance circle as a loading animation: export each ring as a separate
  group so I can rotate them in Figma."
- "Instagram post for Diwali, 1080×1080, Madhubani style, for our jewellery brand. No
  text please, we'll add the greeting in Figma."
- "Six Warli-style icons for our UPI app: send, receive, scan QR, bill pay, savings,
  rewards. 240 px tiles, distinct at small size."
- "I'm giving a talk on cloud computing. Make me a Warli-style illustration of 'the
  cloud' and data centres for my title slide, 1920×1080."

## What you get
- **Named layers** such as `sky` and `tarpa-spiral`, so parts are easy to find and move.
- **Vectors only:** no embedded images, filters or fonts, so files open cleanly in Figma,
  Illustrator, Inkscape and browsers.
- **Small files:** about 120 KB for a dense 1000×1000 panel. `figma_check.py` warns when a
  file goes over its budget; `--print` allows 1.6× for invitations, posters and packaging.

## How the skill behaves
- **Regional fit first.** A festival from another region (Pongal, Onam, Bihu, Durga
  Puja) gets a note that its own folk art isn't Warli or Madhubani, and Claude asks
  which style you want before drawing.
- **Modern subjects are translated, not decorated.** A QR code becomes a figure holding
  up a square of dots, "the cloud" becomes a granary of pots reached by a ladder. No
  phones, server racks, wifi arcs or speech bubbles. A translation table is in `SKILL.md`.
- **App and product pieces.** Empty states have big figures and a cue that names the
  screen. Icons have one bold shape and one object each, with thicker strokes, checked at
  48 px. Heroes, slides and social posts keep a calm copy zone for your text.
  Invitations, labels and ritual panels stay full.
- **Brand briefs show the product** (jewellery on the women for a jewellery brand).
- **Painted, not tiled.** People are never mirror copies; Madhubani panels fill every
  gap with small living things; the ground is always quieter than the hero, and
  single-hero pieces (labels, emblems) keep calm space around the subject.
- **Icons need their labels.** Opposite actions (send / receive) are drawn as a pair
  from the same parts with the direction flipped; ideas with no clear folk object
  (rewards) are flagged in the handover as needing a text label.

## Limits
- Only Warli and Madhubani. It doesn't do Gond, Pattachitra, Kalamkari, rangoli or truck art.
- It leaves text out unless you ask, so you can add greetings and headlines in your design tool.
- It doesn't replace a practising artist. See the cultural note below.

## Cultural note
Warli Painting (GI, 2014) and Madhubani Paintings (GI, 2007) are Geographical
Indications belonging to their communities. Art made with this skill is digital
work **inspired by** those traditions - please label it that way, don't sell it as
authentic or handmade, and consider commissioning or crediting a practising artist.
See `references/*.md`.

## What's inside
| Path | What it is |
| --- | --- |
| `SKILL.md` | The skill: when to use it, hard rules, facts per tradition, workflow |
| `references/` | Palette, motif catalogue, composition rules, common mistakes and sources for each tradition |
| `scripts/svgkit.py` | Small SVG builder: named layers, palette tokens, reusable groups |
| `scripts/warli.py` | Warli motifs: people, animals, trees, huts, tarpa dance, fishing net, chauk, sky |
| `scripts/madhubani.py` | Madhubani motifs: fish, peacocks, trees, faces and figures, kohbar, borders, fields |
| `scripts/figma_check.py` | Checks that a file imports cleanly into Figma and stays inside its size budget |
| `scripts/render.py` | SVG to PNG, plus a contact sheet; `--thumb 48` shows icons at real size |
| `scripts/tile_check.py` | Checks that a border or pattern repeats without a seam |
| `scripts/examples_*.py` | The code behind every sample |
| `samples/` | 18 finished SVGs and a contact sheet |
| `evals/` | 11 test briefs with pass/fail checks, and 20 trigger queries |

## Tests
`evals/` has 11 test briefs, each with a `prompt.md` and one file per pass/fail check in
`graders/`, in the layout `claude plugin eval` reads. `evals/trigger-eval-set.json` has 20
requests, half of which should start the skill, for testing the description in `SKILL.md`.
If the skill is already installed, switch it off before testing the description.

The first 9 briefs were last graded before v1.3: 68 of 70 checks passed in round 3, and the
three briefs re-run in round 4 passed 26 of 26. They have not been graded since.

## Contributing
Run these before opening a pull request, and commit the rebuilt samples:
```bash
pip install ruff cairosvg pillow
ruff check scripts && ruff format --check scripts
python3 scripts/examples_warli.py && python3 scripts/examples_madhubani.py
python3 scripts/figma_check.py samples/*.svg
```
Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## Support
The skill is free. If it helps you, you can support it by buying the
[Indian Folk Art Prints and Skill](https://checkout.dodopayments.com/buy/pdt_0NvI69n3sDrZTnhPAAhzi?quantity=1)
download: 15 Warli- and Madhubani-inspired prints plus a copy of the skill. Pay what you
want, from $10. The prints are for personal use and have their own terms, separate from the
license below.

## License
[GNU General Public License v3.0](LICENSE).
