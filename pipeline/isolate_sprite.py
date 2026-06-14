#!/usr/bin/env python3
"""Clean a background-removed cutout: keep the largest connected shape (drops
stray slivers), trim to the subject's bounding box, centre on a square canvas.

Usage: python3 scripts/isolate_sprite.py --in cut.png --out sprite.png [--size 1024]
       [--grey out_grey.png]   # also write a grey-composited preview
"""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image


def largest_component(alpha: np.ndarray) -> np.ndarray:
    mask = (alpha > 30).astype(np.uint8)
    try:
        from scipy import ndimage
        lbl, n = ndimage.label(mask)
        if n <= 1:
            return mask.astype(bool)
        sizes = ndimage.sum(mask, lbl, range(1, n + 1))
        keep = int(np.argmax(sizes)) + 1
        return lbl == keep
    except ImportError:
        pass
    # BFS fallback from the densest column/row (subject centre of mass)
    ys, xs = np.where(mask > 0)
    cy, cx = int(ys.mean()), int(xs.mean())
    h, w = mask.shape
    seed = (cy, cx)
    if not mask[cy, cx]:
        # snap seed to nearest foreground pixel on the centre row
        row = np.where(mask[cy] > 0)[0]
        seed = (cy, int(row[np.argmin(abs(row - cx))])) if len(row) else (int(ys[0]), int(xs[0]))
    from collections import deque
    seen = np.zeros_like(mask, bool)
    dq = deque([seed]); seen[seed] = True
    while dq:
        y, x = dq.popleft()
        for ny, nx in ((y+1, x), (y-1, x), (y, x+1), (y, x-1)):
            if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True; dq.append((ny, nx))
    return seen


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", type=int, default=1024)
    ap.add_argument("--grey")
    args = ap.parse_args()

    img = Image.open(args.inp).convert("RGBA")
    a = np.array(img)
    keep = largest_component(a[:, :, 3])
    a[~keep, 3] = 0
    cut = Image.fromarray(a)
    bbox = cut.getbbox()
    trim = cut.crop(bbox)
    side = max(trim.size)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(trim, ((side - trim.size[0]) // 2, (side - trim.size[1]) // 2))
    canvas = canvas.resize((args.size, args.size))
    canvas.save(args.out)
    print(f"saved {args.out} (largest component, trimmed, centred {args.size}px)")
    if args.grey:
        bg = Image.new("RGBA", canvas.size, (150, 156, 162, 255))
        Image.alpha_composite(bg, canvas).convert("RGB").save(args.grey)
        print(f"saved {args.grey} (grey preview)")


if __name__ == "__main__":
    main()
