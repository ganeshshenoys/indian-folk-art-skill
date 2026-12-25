"""figma_check.py - lint SVGs for a clean Figma import, optionally flatten <use>.

    python3 scripts/figma_check.py samples/*.svg
    python3 scripts/figma_check.py art.svg --flatten art-flat.svg   # expand every <use>
    python3 scripts/figma_check.py invite.svg --print               # print piece: 1.6x size budget

Checks (stdlib only):
- root has xmlns, viewBox, width and height;
- only elements Figma imports as editable vectors: svg g path rect circle ellipse line
  polyline polygon defs clipPath use title desc metadata (+ our palette tokens);
- none of the features Figma drops or rasterises: pattern, symbol, marker, mask,
  filter, style/CSS, image, text, foreignObject, gradients (not used by this skill);
- no class= or style= attributes (Figma ignores CSS);
- no zero-length dots: Figma draws a "0 N" dash as a solid line and drops "h0" dots, so
  dots need a tiny length (stroke-dasharray="0.01 8", "h.01") with round caps;
- every url(#id) and xlink:href resolves, <use> only points at a <g>/<path> in <defs>;
- reports bytes, element count and the element count after <use> expansion, and warns
  when the file is over its size budget (~120 KB per megapixel, min 40 KB; --print 1.6x).
Exit code 1 if any file has an error. --flatten writes a copy with every <use>
replaced by an inline <g transform> clone, for tools that do not resolve <use>.
"""

import argparse
import copy
import os
import re
import sys
import xml.etree.ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
XL = "http://www.w3.org/1999/xlink"
OK = {
    "svg",
    "g",
    "path",
    "rect",
    "circle",
    "ellipse",
    "line",
    "polyline",
    "polygon",
    "defs",
    "clipPath",
    "use",
    "title",
    "desc",
    "metadata",
    "palette",
    "token",
}
BAD = {
    "pattern": "Figma drops <pattern> fills",
    "symbol": "Figma does not import <symbol>",
    "marker": "Figma drops markers",
    "mask": "masks import unreliably",
    "filter": "filters are not editable",
    "style": "Figma ignores CSS",
    "image": "raster image",
    "text": "live text depends on fonts",
    "foreignObject": "not supported",
    "linearGradient": "skill palette is flat",
    "radialGradient": "skill palette is flat",
}


ZERO_DASH = re.compile(r"\s*0*\.?0+(?![\d.])")
ZERO_DOT = re.compile(r"[hv]\s*-?0*\.?0+(?![\d.])|l\s*0+[ ,]0+(?![\d.])")


def local(tag):
    return tag.split("}")[-1]


# Print pieces (invites, posters, packaging) are opened once and printed, so density
# matters more than a fast Figma canvas.
PRINT_FACTOR = 1.6


def budget_kb(w: float, h: float, print_piece: bool = False) -> float:
    """File-size budget scaled by area: ~120 KB per megapixel, never below 40 KB (a thin
    border strip should be light) and never above 250 KB. print_piece=True (--print)
    allows 1.6x, up to 400 KB, for dense print art such as a Kohbar invite."""
    base = max(40.0, 120.0 * w * h / 1e6)
    return min(400.0, base * PRINT_FACTOR) if print_piece else min(250.0, base)


def _href(el):
    return (el.attrib.get(f"{{{XL}}}href") or el.attrib.get("href") or "").lstrip("#")


def check(path, print_piece=False):
    """Lint one file. Returns (errors, warnings, stats)."""
    errs, warns = [], []
    with open(path, encoding="utf-8") as fh:
        raw = fh.read()
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        return [f"XML parse error: {e}"], [], {}
    if root.tag != f"{{{SVG}}}svg":
        errs.append("root is not an <svg> in the SVG namespace (missing xmlns?)")
    for a in ("viewBox", "width", "height"):
        if a not in root.attrib:
            errs.append(f"root has no {a}")
    ids, n = {}, 0
    for el in root.iter():
        n += 1
        t = local(el.tag)
        if "id" in el.attrib:
            ids[el.attrib["id"]] = el
        if t in BAD:
            errs.append(f"<{t}>: {BAD[t]}")
        elif t not in OK:
            warns.append(f"unexpected element <{t}>")
        for a in ("class", "style"):
            if a in el.attrib:
                errs.append(f"<{t} {a}=...>: Figma ignores CSS; use presentation attributes")
        if ZERO_DASH.match(el.attrib.get("stroke-dasharray", "")):
            errs.append('zero-length dash: Figma draws it as a solid line; use "0.01 N"')
        if t == "path" and ZERO_DOT.search(el.attrib.get("d", "")):
            errs.append("zero-length dot (h0): Figma drops it; use h.01")
    defs_children = set()
    for dfs in root.iter(f"{{{SVG}}}defs"):
        for ch in dfs:
            defs_children.add(id(ch))
    for el in root.iter():
        for v in el.attrib.values():
            for ref in re.findall(r"url\(#([^)]+)\)", v):
                if ref not in ids:
                    errs.append(f"broken reference url(#{ref})")
        if local(el.tag) == "use":
            ref = _href(el)
            tgt = ids.get(ref)
            if tgt is None:
                errs.append(f"<use> points at missing #{ref}")
            elif local(tgt.tag) not in ("g", "path") or id(tgt) not in defs_children:
                errs.append(f"<use> target #{ref} should be a <g>/<path> directly in <defs>")
    expanded = _expanded_count(root, ids)
    if expanded > 60000:
        warns.append(f"{expanded} elements after <use> expansion - Figma may be slow")
    kb = len(raw.encode()) / 1024
    try:
        vbw, vbh = [float(v) for v in (root.get("viewBox") or "").split()[2:4]]
    except ValueError:
        vbw = vbh = 1000.0
    budget = budget_kb(vbw, vbh, print_piece)
    if kb > budget:
        warns.append(
            f"{kb:.0f} KB is over the {budget:.0f} KB budget for a {vbw:.0f}x{vbh:.0f} canvas - define repeats once "
            "and <use> them (strips, rows, borders), raise the field step, use flow= leaf sprigs, or twin() "
            "mirrored non-human motifs"
        )
    stats = dict(
        bytes=len(raw.encode()),
        elements=n,
        expanded=expanded,
        uses=sum(1 for _ in root.iter(f"{{{SVG}}}use")),
        clips=sum(1 for _ in root.iter(f"{{{SVG}}}clipPath")),
    )
    return errs, warns, stats


def _expanded_count(root, ids):
    memo = {}

    def size(el, depth=0):
        if depth > 20:
            return 0
        t = local(el.tag)
        if t == "use":
            ref = _href(el)
            if ref not in memo:
                memo[ref] = size(ids[ref], depth + 1) if ref in ids else 0
            return 1 + memo[ref]
        if t == "defs":
            return 1
        return 1 + sum(size(c, depth) for c in el)

    return size(root)


def flatten(path, out):
    ET.register_namespace("", SVG)
    ET.register_namespace("xlink", XL)
    tree = ET.parse(path)
    root = tree.getroot()
    ids = {el.attrib["id"]: el for el in root.iter() if "id" in el.attrib}

    def expand(parent):
        for i, ch in enumerate(list(parent)):
            if local(ch.tag) == "use":
                ref = _href(ch)
                g = ET.Element(f"{{{SVG}}}g")
                tr = ch.attrib.get("transform", "")
                x, y = ch.attrib.get("x", "0"), ch.attrib.get("y", "0")
                if x != "0" or y != "0":
                    tr = (tr + f" translate({x} {y})").strip()
                if tr:
                    g.set("transform", tr)
                for c in ids[ref]:
                    g.append(copy.deepcopy(c))
                for c in g.iter():
                    c.attrib.pop("id", None)
                parent.remove(ch)
                parent.insert(i, g)
                expand(g)
            else:
                expand(ch)

    expand(root)
    for dfs in root.iter(f"{{{SVG}}}defs"):
        for ch in list(dfs):
            if local(ch.tag) == "g":
                dfs.remove(ch)
    tree.write(out, encoding="utf-8", xml_declaration=False)
    return out


def main():
    ap = argparse.ArgumentParser(description="Lint SVGs for a clean Figma import.")
    ap.add_argument("svgs", nargs="+")
    ap.add_argument("--flatten", metavar="OUT", help="write a <use>-free copy (single input only)")
    ap.add_argument(
        "--print",
        dest="print_piece",
        action="store_true",
        help="print piece (invite, poster, packaging): allow 1.6x the size budget",
    )
    a = ap.parse_args()
    if a.flatten and len(a.svgs) != 1:
        ap.error("--flatten takes exactly one input file")
    failed = False
    for p in a.svgs:
        errs, warns, st = check(p, a.print_piece)
        failed |= bool(errs)
        print(
            f"{'FAIL' if errs else 'ok':4} {os.path.basename(p)}: {st.get('bytes', 0) / 1024:.0f} KB, {st.get('elements', 0)} elements "
            f"({st.get('expanded', 0)} after <use> expansion), {st.get('uses', 0)} <use>, {st.get('clips', 0)} clipPath"
        )
        for e in sorted(set(errs)):
            print("     error:", e)
        for w in sorted(set(warns)):
            print("     warn: ", w)
    if a.flatten and not failed:
        print("flattened ->", flatten(a.svgs[0], a.flatten))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
