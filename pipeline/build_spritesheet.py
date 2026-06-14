#!/usr/bin/env python3
"""build_spritesheet.py — pack a species' cleaned animation frames into one
uniform-cell atlas for Roblox, addressable by ImageRectOffset.

Source of truth for the magpie (and later species) atlas. Re-run after the
cleaned frames change; never hand-edit the output PNG.

Why an atlas (not 9 separate uploads): mirrors the existing tree pipeline
(src/shared/SpriteTrees.luau), which textures a billboard quad from a single
uploaded spritesheet and picks frames via ImageRectOffset. One upload, one
moderation pass.

Hard constraint: Roblox image assets are capped at 1024x1024. A 3x4 grid of the
11 frames (9 base + alert + forage) needs 256px cells (768x1024 sheet) — 4 rows
no longer fit the old 340px cell, so the default drops to 256 (still ~native size
at the on-screen quad).

Frame order (row-major, index 0..10) is locked to animation-preview.html and the
FRAME table in src/shared/SpriteBird.luau:
  0 perch   1 blink   2 carol
  3 takeoff-up   4 takeoff-mid   5 takeoff-down
  6 fly-up   7 fly-mid   8 fly-down
  9 alert   10 forage      (behaviour-model deltas; cell 11 left blank)

Alignment rules (match the preview's anchor switch):
  - a single SHARED scale across all frames preserves the matched-set sizing
    the art pipeline worked to achieve (separate scales cause swap "pop"). The
    tall alert / low-wide forage silhouettes survive BECAUSE of this shared scale.
  - standing frames (perch/blink/carol/takeoff-*/alert/forage) anchor feet-to-baseline.
  - flight frames (fly-*) anchor body-centre.
  - all frames centre horizontally on their bbox.

Usage:
  python3 scripts/build_spritesheet.py magpie
  python3 scripts/build_spritesheet.py magpie --cell 340

Outputs (in assets/art-reference/anim/):
  <species>-sheet.png          the atlas to upload to Roblox
  <species>-sheet-preview.png  a labelled grid for eyeballing alignment
"""

import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ANIM_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets",
    "art-reference",
    "anim",
)

# Locked frame order — must match animation-preview.html and the FRAME_ORDER
# table in src/shared/SpriteBird.luau.
FRAME_ORDER = [
    "perch",
    "blink",
    "carol",
    "takeoff-up",
    "takeoff-mid",
    "takeoff-down",
    "fly-up",
    "fly-mid",
    "fly-down",
    "alert",
    "forage",
]

COLS = 3
ROWS = 4
MARGIN = 12  # transparent padding inside each cell, px


def is_flight(name: str) -> bool:
    return name.startswith("fly-")


def load_frames(species: str):
    """Return [(name, cropped_rgba_image, bbox_size)] in FRAME_ORDER."""
    frames = []
    for name in FRAME_ORDER:
        path = os.path.join(ANIM_DIR, f"{species}-{name}.png")
        if not os.path.exists(path):
            sys.exit(f"[build_spritesheet] missing frame: {path}")
        im = Image.open(path).convert("RGBA")
        bbox = im.getbbox()
        if not bbox:
            sys.exit(f"[build_spritesheet] frame is fully transparent: {path}")
        cropped = im.crop(bbox)
        frames.append((name, cropped))
    return frames


def build(species: str, cell: int, mirror: bool = False):
    frames = load_frames(species)

    # Shared scale: the largest content dimension across all frames fills the
    # usable cell; every other frame scales by the same factor (relative sizes
    # preserved → no pop on swap).
    usable = cell - 2 * MARGIN
    max_dim = max(max(im.size) for _, im in frames)
    scale = usable / max_dim

    sheet = Image.new("RGBA", (COLS * cell, ROWS * cell), (0, 0, 0, 0))

    placements = []  # (name, col, row) for the report
    for idx, (name, im) in enumerate(frames):
        col = idx % COLS
        row = idx // COLS
        new_w = max(1, round(im.width * scale))
        new_h = max(1, round(im.height * scale))
        scaled = im.resize((new_w, new_h), Image.LANCZOS)
        if mirror:
            # Flip each frame in place — keeps the 3x3 cell layout (so the same
            # ImageRectOffset samples the mirrored frame), just the bird faces the
            # other way. Used for a left/right-facing sprite without a CFrame flip.
            scaled = scaled.transpose(Image.FLIP_LEFT_RIGHT)

        cell_x = col * cell
        cell_y = row * cell
        # Horizontal: centre on the cell.
        px = cell_x + (cell - new_w) // 2
        if is_flight(name):
            # Body-centre vertically.
            py = cell_y + (cell - new_h) // 2
        else:
            # Feet to baseline near the cell bottom.
            py = cell_y + (cell - MARGIN) - new_h

        sheet.alpha_composite(scaled, (px, py))
        placements.append((name, col, row))

    suffix = "-mirror" if mirror else ""
    out_sheet = os.path.join(ANIM_DIR, f"{species}-sheet{suffix}.png")
    sheet.save(out_sheet)

    if not mirror:
        _save_preview(species, sheet, cell, placements)

    print(f"[build_spritesheet] {species}{' (mirrored)' if mirror else ''}: {COLS}x{ROWS} atlas, cell {cell}px")
    print(f"  sheet:   {out_sheet}  ({sheet.width}x{sheet.height})")
    print(f"  shared scale: {scale:.4f}  (max content dim {max_dim}px)")
    print("  frame map (index → col,row):")
    for idx, (name, col, row) in enumerate(placements):
        print(f"    {idx}: {name:13} → col {col}, row {row}")
    print("  → SpriteBird.luau SPRITES.magpie: "
          f"frameW={cell}, frameH={cell}, cols={COLS}, rows={ROWS}")


def _save_preview(species: str, sheet: Image.Image, cell: int, placements):
    """A labelled grid over a checkerboard so transparency + alignment read."""
    # Checkerboard backing so transparent areas are visible.
    bg = Image.new("RGBA", sheet.size, (255, 255, 255, 255))
    draw = ImageDraw.Draw(bg)
    sq = 20
    for y in range(0, sheet.height, sq):
        for x in range(0, sheet.width, sq):
            if (x // sq + y // sq) % 2 == 0:
                draw.rectangle([x, y, x + sq, y + sq], fill=(228, 228, 232, 255))
    bg.alpha_composite(sheet)

    draw = ImageDraw.Draw(bg)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 22)
    except Exception:
        font = ImageFont.load_default()

    for idx, (name, col, row) in enumerate(placements):
        x = col * cell
        y = row * cell
        draw.rectangle([x, y, x + cell - 1, y + cell - 1], outline=(120, 120, 130, 255))
        label = f"{idx}:{name}"
        draw.rectangle([x + 2, y + 2, x + 2 + 9 * len(label), y + 26], fill=(20, 20, 24, 200))
        draw.text((x + 5, y + 4), label, fill=(255, 255, 255, 255), font=font)

    out = os.path.join(ANIM_DIR, f"{species}-sheet-preview.png")
    bg.convert("RGB").save(out)
    print(f"  preview: {out}")


def main():
    ap = argparse.ArgumentParser(description="Pack animation frames into a Roblox atlas.")
    ap.add_argument("species", help="species key prefix, e.g. 'magpie'")
    ap.add_argument("--cell", type=int, default=256,
                    help="cell size px (default 256; keep COLS*cell and ROWS*cell <= 1024)")
    ap.add_argument("--mirror", action="store_true",
                    help="horizontally flip each frame (the left/right-facing variant sheet)")
    args = ap.parse_args()

    if COLS * args.cell > 1024 or ROWS * args.cell > 1024:
        sys.exit(f"[build_spritesheet] cell {args.cell}px exceeds Roblox 1024px sheet cap "
                 f"({COLS}x{args.cell} = {COLS * args.cell})")

    build(args.species, args.cell, args.mirror)


if __name__ == "__main__":
    main()
