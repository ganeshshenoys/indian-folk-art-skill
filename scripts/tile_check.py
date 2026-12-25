"""tile_check.py - prove a border strip / pattern repeats without a seam.

    python3 scripts/tile_check.py strip.svg              # horizontal repeat
    python3 scripts/tile_check.py tile.svg --both        # also check vertical repeat

Places 3 copies side by side, renders them, writes <name>-tiled.png plus zoomed crops of
both joins (<name>-join-1.png, -join-2.png) for you to LOOK at, and compares the colour
change across each join with the typical change between neighbouring columns inside the
strip. A join scoring above the strip's 90th percentile is flagged as a probable seam.
Needs a renderer (see render.py) and Pillow."""

import argparse
import os
import re
import statistics
import sys
import xml.etree.ElementTree as ET

from render import to_png


def tiled(path, n, vertical):
    """SVG text of n copies side by side (or stacked)."""
    with open(path, encoding="utf-8") as fh:
        raw = fh.read()
    root = ET.fromstring(raw)
    w, h = [float(v) for v in root.get("viewBox").split()[2:4]]
    inner = re.sub(r"^<\?xml[^>]*>", "", raw).strip()
    parts = []
    for k in range(n):
        dx, dy = (0, k * h) if vertical else (k * w, 0)
        parts.append(inner.replace("<svg", f'<svg x="{dx}" y="{dy}"', 1))
        # ids repeat across copies; renderers resolve the first, which is identical, so it is fine
    W, H = (w, n * h) if vertical else (n * w, h)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{W:g}" height="{H:g}" viewBox="0 0 {W:g} {H:g}">' + "".join(parts) + "</svg>"
    )


def check(path, vertical=False):
    """Write the tiled render and join crops; True if neither join stands out."""
    from PIL import Image

    base = os.path.splitext(path)[0] + ("-tiled-v" if vertical else "-tiled")
    with open(base + ".svg", "w", encoding="utf-8") as fh:
        fh.write(tiled(path, 3, vertical))
    to_png(base + ".svg", base + ".png")
    im = Image.open(base + ".png").convert("RGB")
    if vertical:
        im = im.transpose(Image.Transpose.ROTATE_90)
    seg = im.width // 3

    def col_diff(x):
        return (
            sum(sum(abs(a - b) for a, b in zip(im.getpixel((x, y)), im.getpixel((x + 1, y)))) for y in range(im.height))
            / im.height
        )

    inner = [col_diff(x) for x in range(seg + 4, 2 * seg - 4)]
    p90 = sorted(inner)[int(len(inner) * 0.9)]
    ok = True
    for k, jx in enumerate((seg - 1, 2 * seg - 1), 1):
        jd = col_diff(jx)
        flag = jd > p90
        ok &= not flag
        print(
            f"join {k}: change {jd:.0f} vs typical {statistics.median(inner):.0f} (p90 {p90:.0f}) -> {'SEAM?' if flag else 'ok'}"
        )
        half = max(40, min(seg // 4, 160))
        im.crop((jx - half, 0, jx + half, im.height)).resize((half * 6, im.height * 3)).save(f"{base}-join-{k}.png")
    print(("PASS" if ok else "CHECK") + f": look at {base}-join-1.png / -join-2.png")
    return ok


def main():
    ap = argparse.ArgumentParser(description="Check that an SVG strip or tile repeats without a seam.")
    ap.add_argument("svg")
    ap.add_argument("--both", action="store_true", help="also check the vertical repeat")
    a = ap.parse_args()
    good = check(a.svg)
    if a.both:
        good &= check(a.svg, vertical=True)
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
