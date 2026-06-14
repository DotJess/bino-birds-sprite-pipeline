#!/usr/bin/env python3
"""Build bake-off comparison sheets for eyeballing.

Per species: rows = arms (flux, openai), cols = poses (perch, blink, carol,
flymid), labelled. Plus a 256px magpie-vs-currawong strip for the
disambiguation test. Reads assets/art-reference/bakeoff/out/{arm}/{sp}-{pose}.png.

Usage: python3 scripts/contact_sheet.py
"""

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
BO = ROOT / "assets/art-reference/bakeoff"
OUT = BO / "out"
ARMS = ["flux", "openai"]
POSES = ["perch", "blink", "carol", "flymid"]
SPECIES = ["magpie", "currawong"]
CELL = 320
PAD = 14
LABEL = 26
BG = (245, 243, 238)


def load(arm: str, sp: str, pose: str):
    p = OUT / arm / f"{sp}-{pose}.png"
    if not p.exists():
        return None
    img = Image.open(p).convert("RGB")
    img.thumbnail((CELL, CELL))
    return img


def species_sheet(sp: str) -> Path | None:
    present = [(a, po) for a in ARMS for po in POSES if (OUT / a / f"{sp}-{po}.png").exists()]
    if not present:
        return None
    cols, rows = len(POSES), len(ARMS)
    W = PAD + cols * (CELL + PAD)
    H = LABEL + PAD + rows * (CELL + LABEL + PAD)
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 6), f"{sp.upper()}  —  rows: flux / openai   cols: perch / blink / carol / fly-mid", fill=(40, 40, 50))
    for r, arm in enumerate(ARMS):
        y0 = LABEL + PAD + r * (CELL + LABEL + PAD)
        for c, pose in enumerate(POSES):
            x0 = PAD + c * (CELL + PAD)
            d.text((x0, y0), f"{arm} · {pose}", fill=(90, 90, 100))
            img = load(arm, sp, pose)
            if img:
                sheet.paste(img, (x0, y0 + LABEL))
            else:
                d.rectangle([x0, y0 + LABEL, x0 + CELL, y0 + LABEL + CELL], outline=(200, 80, 80), width=2)
                d.text((x0 + 8, y0 + LABEL + 8), "missing", fill=(200, 80, 80))
    out = OUT / f"sheet-{sp}.png"
    sheet.save(out)
    return out


def disambig_strip() -> Path | None:
    """magpie vs currawong perch at 256 and 32 — the species-accuracy gate."""
    tiles = []
    for sp in SPECIES:
        for arm in ARMS:
            p = OUT / arm / f"{sp}-perch.png"
            if p.exists():
                tiles.append((f"{sp} ({arm})", Image.open(p).convert("RGB")))
    if not tiles:
        return None
    sizes = [256, 32]
    W = PAD + len(tiles) * (256 + PAD)
    H = LABEL + PAD + sum(s + LABEL + PAD for s in sizes)
    strip = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(strip)
    d.text((PAD, 6), "DISAMBIGUATION — perch at 256px and 32px (magpie must not read as currawong)", fill=(40, 40, 50))
    y = LABEL + PAD
    for s in sizes:
        for i, (label, img) in enumerate(tiles):
            x0 = PAD + i * (256 + PAD)
            d.text((x0, y), f"{label} @{s}", fill=(90, 90, 100))
            t = img.copy()
            t.thumbnail((s, s))
            strip.paste(t, (x0, y + LABEL))
        y += s + LABEL + PAD
    out = OUT / "sheet-disambiguation.png"
    strip.save(out)
    return out


def main() -> None:
    made = []
    for sp in SPECIES:
        s = species_sheet(sp)
        if s:
            made.append(s)
    strip = disambig_strip()
    if strip:
        made.append(strip)
    if not made:
        print("no output frames found yet — run scripts/run_bakeoff.sh first")
    for m in made:
        print(f"built {m}")


if __name__ == "__main__":
    main()
