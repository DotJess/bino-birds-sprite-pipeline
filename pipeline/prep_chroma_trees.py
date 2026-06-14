#!/usr/bin/env python3
"""prep_chroma_trees.py — key the magenta chroma background out of the
hand-drawn redbox tree art, despill the pink fringe, auto-crop, and write
clean RGBA frames ready for Roblox upload.

The redbox drawings arrive as opaque RGB trees on a bright magenta backdrop
(unlike the magpie frames, which were already cleaned RGBA). This is the
tree-equivalent of the "cleaned frames" the magpie pipeline assumed.

Keying model (magenta is high-R, high-B, low-G):
  - background colour is sampled from the four corners (median).
  - alpha ramps from 0→1 by RGB distance to that bg colour (inner..outer band),
    so anti-aliased leaf edges get partial alpha instead of a hard cut.
  - despill: any pixel still tinted magenta (R>G and B>G) has R and B pulled
    down toward G, killing the pink halo around leaves and bark.
  - auto-crop to the content bbox so every frame is tight (the controller
    letterboxes via a square-ish quad + transparent padding).

Trunk alignment (the reason the flutter reads as leaves-only):
  redbox2/3 + near-bloom/bloom/bare are the SAME tree drawn through states, so
  they share one forked trunk. If each were cropped to its own bbox the trunk
  would shift/rescale on every frame swap. Instead the whole "trunk-matched"
  group is cropped to a SHARED box (union of their content bboxes, in source
  coordinates) and scaled by one shared factor — so the trunk stays pixel-locked
  and only the canopy changes between frames. redbox1 is a different tree and is
  cropped/scaled on its own.

Roblox caps image assets at 1024px per side, so every output is downscaled
(LANCZOS) to a 1024px long edge here rather than letting Roblox resample on upload.

Usage:
  python3 scripts/prep_chroma_trees.py
  python3 scripts/prep_chroma_trees.py --inner 55 --outer 135

Outputs (assets/art-reference/trees/):
  redbox-leaf-a.png    (from redbox2 — flutter frame A)        | trunk-matched,
  redbox-leaf-b.png    (from redbox3 — flutter frame B)        | shared box +
  redbox-nearbloom.png (from regum-nearbloom)                  | shared scale so
  redbox-bloom.png     (from regum-bloom)                      | the trunk never
  redbox-bare.png      (from redbox-bare)                      | moves on swap
  redbox-alt.png       (from redbox1 — second variety tree, independent crop)
"""

import argparse
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "assets", "art-reference", "trees-src")
OUT_DIR = os.path.join(ROOT, "assets", "art-reference", "trees")

# (source filename, output role). Order within a group is preserved.
# Trunk-matched group shares one crop box + scale; "alt" stands alone.
TRUNK_MATCHED = [
    ("redbox2.png", "redbox-leaf-a"),
    ("redbox3.png", "redbox-leaf-b"),
    ("regum-nearbloom.png", "redbox-nearbloom"),
    ("regum-bloom.png", "redbox-bloom"),
    ("redbox-bare.png", "redbox-bare"),
]
STANDALONE = [
    ("redbox1.png", "redbox-alt"),
    ("ghostgum.png", "ghostgum"),  # second tree: pale-bark hollow-trunk gum (one drawing)
]

LONG_EDGE = 1024  # Roblox per-side image cap


def sample_bg(px, w, h):
    """Median-ish background colour from the four corners."""
    pts = [(2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)]
    rs, gs, bs = [], [], []
    for x, y in pts:
        r, g, b = px[x, y][:3]
        rs.append(r); gs.append(g); bs.append(b)
    rs.sort(); gs.sort(); bs.sort()
    mid = len(rs) // 2
    return (rs[mid], gs[mid], bs[mid])


def key_image(src_path, inner, outer):
    """Key the magenta out and despill. Returns (full_size_rgba, content_bbox, bg)."""
    im = Image.open(src_path).convert("RGB")
    w, h = im.size
    px = im.load()
    bg = sample_bg(px, w, h)
    br, bgc, bb = bg

    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    op = out.load()

    band = max(1, outer - inner)
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            dr, dg, db = r - br, g - bgc, b - bb
            dist = (dr * dr + dg * dg + db * db) ** 0.5

            if dist <= inner:
                continue  # fully background -> stays transparent
            if dist >= outer:
                a = 255
            else:
                a = int(round((dist - inner) / band * 255))

            # despill: pull magenta tint (R>G and B>G) down toward G
            if r > g and b > g:
                spill = min(r - g, b - g)
                r = max(g, r - spill)
                b = max(g, b - spill)

            op[x, y] = (r, g, b, a)

    return out, out.getbbox(), bg


def union_bbox(boxes):
    xs0 = min(b[0] for b in boxes); ys0 = min(b[1] for b in boxes)
    xs1 = max(b[2] for b in boxes); ys1 = max(b[3] for b in boxes)
    return (xs0, ys0, xs1, ys1)


def emit(img_full, crop_box, role, scale):
    cropped = img_full.crop(crop_box)
    w, h = cropped.size
    nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
    out = cropped.resize((nw, nh), Image.LANCZOS)
    out.save(os.path.join(OUT_DIR, f"{role}.png"))
    return out.size


def main():
    ap = argparse.ArgumentParser(description="Chroma-key the redbox tree art.")
    ap.add_argument("--inner", type=int, default=55,
                    help="RGB distance below which a pixel is pure background (alpha 0)")
    ap.add_argument("--outer", type=int, default=135,
                    help="RGB distance above which a pixel is fully opaque (alpha 255)")
    args = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"[prep_chroma_trees] inner={args.inner} outer={args.outer}")

    # --- Trunk-matched group: shared crop box + shared scale ---
    keyed, boxes = [], []
    for src_name, role in TRUNK_MATCHED:
        src = os.path.join(SRC_DIR, src_name)
        if not os.path.exists(src):
            print(f"  MISSING: {src}")
            continue
        img, bbox, bg = key_image(src, args.inner, args.outer)
        keyed.append((img, role, src_name))
        boxes.append(bbox)
    if boxes:
        shared = union_bbox(boxes)
        sw, sh = shared[2] - shared[0], shared[3] - shared[1]
        scale = LONG_EDGE / max(sw, sh)
        print(f"  trunk-matched shared box {sw}x{sh}  scale {scale:.4f}:")
        for img, role, src_name in keyed:
            size = emit(img, shared, role, scale)
            print(f"    {src_name:22} -> {role:18} {size[0]}x{size[1]}")

    # --- Standalone trees: own crop, own scale ---
    for src_name, role in STANDALONE:
        src = os.path.join(SRC_DIR, src_name)
        if not os.path.exists(src):
            print(f"  MISSING: {src}")
            continue
        img, bbox, bg = key_image(src, args.inner, args.outer)
        bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
        scale = LONG_EDGE / max(bw, bh)
        size = emit(img, bbox, role, scale)
        print(f"  {src_name:22} -> {role:18} {size[0]}x{size[1]} (standalone)")


if __name__ == "__main__":
    main()
