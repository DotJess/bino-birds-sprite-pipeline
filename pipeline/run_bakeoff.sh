#!/usr/bin/env bash
# Bino Birds sprite bake-off — magpie + pied currawong, 4 frames each.
#   FLUX arm:  perch via flux/dev text-to-image, then blink/carol/flymid via
#              Kontext edits anchored to the approved perch (identity lock).
#   OpenAI arm (control): same 4 frames via gpt-image-1.5, edits style-locked to
#              the perch — the known-drifty incumbent, for baseline comparison.
# Usage: scripts/run_bakeoff.sh [flux|openai|both]   (default: both)
# Needs FAL_KEY (flux) and OPENAI_API_KEY (openai) in .env. Run sandbox-disabled.
set -euo pipefail
cd "$(dirname "$0")/.."
BO=assets/art-reference/bakeoff
SEED=7
ARM="${1:-both}"
POSES=(blink carol flymid)
SPECIES=(magpie currawong)

flux_arm () {
  local sp=$1 out=$BO/out/flux
  mkdir -p "$out"
  echo ">> [flux] $sp perch (flux/dev text-to-image)"
  python3 scripts/gen_fal.py --prompt-file "$BO/prompts/$sp-perch.txt" \
    --out "$out/$sp-perch.png" --model fal-ai/flux/dev --seed $SEED
  for pose in "${POSES[@]}"; do
    echo ">> [flux] $sp $pose (Kontext, anchored to perch)"
    python3 scripts/gen_fal.py --prompt-file "$BO/kontext/$sp-$pose.txt" \
      --ref "$out/$sp-perch.png" --out "$out/$sp-$pose.png" --seed $SEED
  done
}

openai_arm () {
  local sp=$1 out=$BO/out/openai
  mkdir -p "$out"
  echo ">> [openai] $sp perch (gpt-image-1.5)"
  python3 scripts/gen_image_api.py --prompt-file "$BO/prompts/$sp-perch.txt" \
    --out "$out/$sp-perch.png" --background opaque --quality high
  for pose in "${POSES[@]}"; do
    echo ">> [openai] $sp $pose (edits, style-locked to perch)"
    python3 scripts/gen_image_api.py --prompt-file "$BO/prompts/$sp-$pose.txt" \
      --ref "$out/$sp-perch.png" --out "$out/$sp-$pose.png" --background opaque --quality high
  done
}

for sp in "${SPECIES[@]}"; do
  [[ "$ARM" == "flux"   || "$ARM" == "both" ]] && flux_arm "$sp"
  [[ "$ARM" == "openai" || "$ARM" == "both" ]] && openai_arm "$sp"
done
echo "done -> $BO/out/"
