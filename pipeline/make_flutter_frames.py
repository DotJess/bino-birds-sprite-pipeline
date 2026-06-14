#!/usr/bin/env python3
"""make_flutter_frames.py — turn ONE clean tree drawing into a short loop of
flutter frames, so a single hand-drawn (or AI-drawn) tree animates as if a
breeze is moving through the canopy. No second drawing required.

Why this exists: getting an image model to redraw a tree with ONLY the leaves
shifted — trunk pixel-locked — is the one thing it can't do reliably. So we draw
the tree once, then manufacture the movement here. The trick is a horizontal
sine displacement applied per row that RAMPS WITH HEIGHT: zero at the trunk base,
maximum at the canopy top. The trunk is pinned by construction; only the leaves
sway. A traveling-wave phase advances per frame so the frames form a seamless
loop, and two stacked frequencies keep it reading as rustle rather than a rigid
S-bend.

Drops into the existing flutter pipeline: SpriteRedboxController swaps the
ImageLabel.Image through the frame list on a clock (see SpriteRedbox.luau STATES
`frames`). This is the leaf-rustle layer; the controller also adds a gentle
whole-quad sway on top.

Input is a CLEAN keyed RGBA tree (the output of prep_chroma_trees.py), not raw
chroma art. All frames for a tree share one horizontally-padded canvas so they
swap with no jump and the trunk stays put.

Usage:
  python3 scripts/make_flutter_frames.py redbox-alt
  python3 scripts/make_flutter_frames.py redbox-alt redbox-leaf-a --frames 4
  python3 scripts/make_flutter_frames.py redbox-alt --amp 22 --wave 1.8

Outputs (assets/art-reference/trees/):
  <stem>-1.png .. <stem>-N.png   the flutter loop (upload each, list them in
                                  SpriteRedbox.luau SPRITES + the state's frames)
"""

import argparse
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TREES_DIR = os.path.join(ROOT, "assets", "art-reference", "trees")

DEFAULT_STEMS = ["redbox-leaf-a"]  # the existing redbox canopy, handy for testing


def displacement(t: float, frame: int, n: int, amp: float, wave: float) -> float:
    """Horizontal shift (px) for a content row at height-fraction `t`
    (0 = trunk base, 1 = canopy top) on flutter frame `frame` of `n`.

    Ramps with height (trunk pinned), travels down the canopy as frame advances
    (so the set loops), and stacks two frequencies so it rustles instead of
    bending like a rigid rod.
    """
    t = min(max(t, 0.0), 1.0)
    ramp = t ** 1.5  # ease-in: lower trunk barely moves, canopy moves most
    sp = wave * t * 2.0 * math.pi  # spatial phase: `wave` waves down the canopy
    fp = 2.0 * math.pi * frame / n  # frame phase: advances the wave each frame
    return amp * ramp * (0.72 * math.sin(sp - fp) + 0.28 * math.sin(2.3 * sp - 1.7 * fp))


def make_frames(stem: str, n: int, amp: float, wave: float, center: bool):
    src = os.path.join(TREES_DIR, f"{stem}.png")
    if not os.path.exists(src):
        sys.exit(f"[make_flutter_frames] missing clean tree: {src}")

    arr = np.asarray(Image.open(src).convert("RGBA"))
    h, w = arr.shape[:2]
    alpha = arr[:, :, 3]

    # Content vertical extent from the alpha channel: the trunk base is the
    # lowest opaque row, the canopy top is the highest.
    opaque_rows = np.where(alpha.max(axis=1) > 0)[0]
    if opaque_rows.size == 0:
        sys.exit(f"[make_flutter_frames] fully transparent: {src}")
    top_y, base_y = int(opaque_rows.min()), int(opaque_rows.max())
    content_h = max(1, base_y - top_y)

    # Trunk-base X: centroid of the opaque pixels in the bottom 8% of the content.
    # The controller sways by rolling the quad about its CENTRELINE, so the trunk
    # base must sit on that centreline or it swings instead of staying planted.
    band_y0 = base_y - int(content_h * 0.08)
    ys, xs = np.where(alpha[band_y0 : base_y + 1] > 16)
    trunk_x = float(xs.mean()) if xs.size else w / 2.0

    pad = int(math.ceil(amp)) + 2  # warp room each side of the content
    if center:
        # Widen symmetrically about the trunk base so it lands on the canvas
        # centre; guarantees >= pad slack on both sides for the warp.
        half = int(math.ceil(max(trunk_x, w - trunk_x))) + pad
        out_w = 2 * half
        left = half - int(round(trunk_x))  # where the content's left edge goes
    else:
        out_w, left = w + 2 * pad, pad

    # Per-row shift depends only on y, so precompute it per frame. All frames share
    # one canvas + the same trunk column, so swaps don't pop.
    for f in range(n):
        out = np.zeros((h, out_w, 4), dtype=np.uint8)
        for y in range(h):
            t = (base_y - y) / content_h
            sh = left + int(round(displacement(t, f, n, amp, wave)))
            out[y, sh : sh + w] = arr[y]
        Image.fromarray(out, "RGBA").save(os.path.join(TREES_DIR, f"{stem}-{f + 1}.png"))
    centred = "trunk-centred" if center else "padded"
    return (w, h), (out_w, h), n, centred


def main():
    ap = argparse.ArgumentParser(description="Generate canopy-flutter frames from one tree drawing.")
    ap.add_argument("stems", nargs="*", default=DEFAULT_STEMS,
                    help="clean tree stem(s) in assets/art-reference/trees/ (default: redbox-leaf-a)")
    ap.add_argument("--frames", type=int, default=3,
                    help="frames in the flutter loop (default 3; 2 = ping-pong)")
    ap.add_argument("--amp", type=float, default=16.0,
                    help="max horizontal sway at the canopy top, px (default 16)")
    ap.add_argument("--wave", type=float, default=1.5,
                    help="number of wave crests down the canopy (default 1.5)")
    ap.add_argument("--no-center", action="store_true",
                    help="skip trunk-base centring (leaves the pivot off-axis for lopsided trees)")
    args = ap.parse_args()

    if args.frames < 2:
        sys.exit("[make_flutter_frames] need at least 2 frames to animate")

    print(f"[make_flutter_frames] frames={args.frames} amp={args.amp} wave={args.wave}")
    for stem in args.stems:
        src_size, out_size, n, centred = make_frames(stem, args.frames, args.amp, args.wave, not args.no_center)
        print(f"  {stem}: {src_size[0]}x{src_size[1]} -> {n} frames on "
              f"{out_size[0]}x{out_size[1]} canvas ({centred})  ({stem}-1..{stem}-{n}.png)")
        print(f"    aspect for SpriteRedbox STATES: {out_size[0]}/{out_size[1]}")
    print("  → list the frames in SpriteRedbox.luau SPRITES + the state's `frames` array")


if __name__ == "__main__":
    main()
