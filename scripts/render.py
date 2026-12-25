"""render.py - SVG -> PNG and a contact sheet, for eyeballing output.

    python3 scripts/render.py samples/*.svg            # writes PNG next to each SVG
    python3 scripts/render.py samples/*.svg --sheet samples/contact-sheet.jpg
    python3 scripts/render.py icons.svg --thumb 48       # also writes icons-48px.png: the
                                                         # sheet shrunk so each 240 px tile is 48 px

Uses cairosvg if installed (pip install cairosvg), else rsvg-convert, else inkscape.
The contact sheet needs Pillow.
"""

import argparse
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET


def to_png(svg: str, png: str, width=None):
    """Render svg to png, `width` px wide (default: the SVG's own size). Returns png."""
    try:
        import cairosvg

        cairosvg.svg2png(url=svg, write_to=png, output_width=width)
        return png
    except ImportError:
        pass
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", *(["-w", str(width)] if width else []), "-o", png, svg], check=True)
    elif shutil.which("inkscape"):
        subprocess.run(
            [
                "inkscape",
                svg,
                "--export-type=png",
                f"--export-filename={png}",
                *([f"--export-width={width}"] if width else []),
            ],
            check=True,
        )
    else:
        sys.exit("No renderer: pip install cairosvg, or install librsvg / inkscape")
    return png


def sheet(pngs, out, cols=3, cell=600, pad=24, bg=(250, 247, 240)):
    """Paste the PNGs into one labelled contact sheet and save it to `out`."""
    from PIL import Image, ImageDraw, ImageFont

    rows = (len(pngs) + cols - 1) // cols
    W = cols * cell + (cols + 1) * pad
    H = rows * (cell + 36) + (rows + 1) * pad
    img = Image.new("RGB", (W, H), bg)
    dr = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default(size=22)
    except TypeError:  # Pillow before 10.1 has one fixed size
        font = ImageFont.load_default()
    for i, p in enumerate(pngs):
        im = Image.open(p).convert("RGB")
        im.thumbnail((cell, cell))
        r, c = divmod(i, cols)
        x = pad + c * (cell + pad) + (cell - im.width) // 2
        y = pad + r * (cell + 36 + pad) + (cell - im.height) // 2
        img.paste(im, (x, y))
        dr.text(
            (pad + c * (cell + pad), pad + r * (cell + 36 + pad) + cell + 6),
            os.path.basename(p),
            fill=(60, 40, 30),
            font=font,
        )
    if out.lower().endswith((".jpg", ".jpeg")):
        img.save(out, quality=84, optimize=True, progressive=True)  # keeps the sheet ~1 MB
    else:
        img.save(out, optimize=True)
    return out


def main():
    ap = argparse.ArgumentParser(description="Render SVGs to PNG and a contact sheet.")
    ap.add_argument("svgs", nargs="+")
    ap.add_argument("--width", type=int, default=1200)
    ap.add_argument("--sheet", help="contact sheet path; .jpg keeps it small")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--cell", type=int, default=440)
    ap.add_argument(
        "--thumb", type=int, help="icon check: also render at the scale where a --tile px tile becomes THUMB px"
    )
    ap.add_argument("--tile", type=int, default=240, help="tile size in the SVG for --thumb (default 240)")
    a = ap.parse_args()
    pngs = [to_png(s, os.path.splitext(s)[0] + ".png", a.width) for s in a.svgs]
    if a.thumb:
        for s in a.svgs:
            w = float(ET.parse(s).getroot().get("viewBox").split()[2])
            out = to_png(s, os.path.splitext(s)[0] + f"-{a.thumb}px.png", max(1, round(w * a.thumb / a.tile)))
            print(out, "<- open this at 100% zoom: every icon must still read")
    for p in pngs:
        print(p)
    if a.sheet:
        print(sheet(pngs, a.sheet, cols=a.cols, cell=a.cell))


if __name__ == "__main__":
    main()
