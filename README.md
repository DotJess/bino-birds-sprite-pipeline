# Bino Birds Sprite Pipeline

An open, reproducible pipeline for a thing current image models are bad at: keeping one character's identity stable across every animation frame, when the character isn't a human.

It was built for **Bino Birds**, an Australian birdwatching sim (in development on Roblox), where it draws 600+ bird species and the plants of their habitats as frame-consistent 2.5D sprites. The game is the proving ground. The reusable part is the recipe: generate turnaround and animation frames of the same non-humanoid subject on [FLUX](https://fal.ai) without the identity drifting between frames.

## The problem

Generating one nice picture of a bird is easy. Generating *the same bird* across a perch frame, a blink, a wing-up and a wing-down, so they flip cleanly as an animation, is not.

- **gpt-image (OpenAI)** can't hold identity across calls: no seed, masks redraw the whole frame, and reference images guide rather than lock. Confirmed by their own support as intended behaviour.
- **Most character-reference tools** are built around human faces and fall apart on a magpie.
- **FLUX holds**, two ways, both in this repo:
  - **Kontext**, with every frame anchored back to frame one (never to the previous output), so drift can't accumulate.
  - **Per-species LoRA**, with the subject's identity baked into the weights.

The same approach works for the plants, which is the point: it is a method for frame-consistent sprites of *non-humanoid* subjects, not just birds.

## What's here

```
pipeline/
  gen_fal.py            FLUX generation: flux/dev for the anchor frame,
                        flux-pro/kontext for identity-locked edits
  run_bakeoff.sh        the Kontext-vs-gpt-image bake-off (magpie + currawong)
  prep_chroma_trees.py  chroma-key alpha + despill + trunk-matched crop
  isolate_sprite.py     sprite isolation / cutout
  rembg_fal.py          background removal via fal
  make_flutter_frames.py  derive flutter / idle frames
  build_spritesheet.py  assemble frames into a spritesheet
  contact_sheet.py      QA contact sheets
taxonomy/
  gen_animation_tags.py      the movement-archetype tagger (15 archetypes)
  family-archetype-map.json  the open dataset: bird family -> movement archetype
```

## Quickstart

Generating frames needs Python 3.10+ and a [fal.ai](https://fal.ai) key.

```bash
cp .env.example .env      # then add your own FAL_KEY
```

`gen_fal.py` runs standalone. Build an anchor frame, then lock identity on the edits by anchoring every one back to that first frame:

```bash
# 1. anchor frame (text to image)
python3 pipeline/gen_fal.py --prompt-file perch.txt --out perch.png \
    --model fal-ai/flux/dev --seed 7

# 2. identity-locked edit (Kontext, anchored to the anchor — not the previous output)
python3 pipeline/gen_fal.py --prompt-file blink.txt --ref perch.png \
    --out blink.png --seed 7
```

The rule that matters: **always anchor to frame one**, never to the last output, or small drifts compound across the set.

## The dataset

`taxonomy/family-archetype-map.json` maps each Australian bird family to one of 15 movement archetypes (strider, perch-hunter, parrot-climber, flitter, cockatoo, trunk-climber, wader, swimmer, aerialist, skulker, gleaner, dove, honeyeater, raptor, ground-fowl). `gen_animation_tags.py` is the generator, with the full family-to-archetype table inline. The map drives procedural motion (gait, flight, take-off, forage) so hundreds of species animate from a small set of hand-tuned archetypes rather than per-bird rigging.

## A note on the code

These are the working scripts from Bino Birds, shared as a reference implementation of the method. `gen_fal.py` is standalone. The others assume the game's folder layout and input art (prompt files, source frames), so treat them as the recipe rather than a turnkey library, and adjust paths for your own project. No game data, no keys, and no proprietary species data are included.

## Licence

- **Code** (`pipeline/`, `taxonomy/*.py`): MIT, see [`LICENSE`](LICENSE).
- **Dataset** (`taxonomy/family-archetype-map.json`): CC BY 4.0, see [`DATA_LICENSE`](DATA_LICENSE).

Built by Jess Jones (DotJess) for Bino Birds.
