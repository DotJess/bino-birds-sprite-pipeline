#!/usr/bin/env python3
"""Generate Bino Birds art via the fal.ai queue API.

Two modes, chosen by whether --ref is supplied:
  * text-to-image (no --ref): default model fal-ai/flux/dev, builds the first
    anchor frame from a full prompt.
  * Kontext edit (--ref IMAGE): model fal-ai/flux-pro/kontext, conditions on the
    reference frame so identity holds across poses. The ref is sent inline as a
    base64 data URI, so no separate upload step is needed.

Usage:
  python3 scripts/gen_fal.py --prompt-file p.txt --out out.png \
      [--model fal-ai/flux/dev] [--image-size square_hd] [--seed 7] \
      [--ref perch.png]            # presence of --ref switches to Kontext

Reads FAL_KEY from the project .env (same file as OPENAI_API_KEY). External
network: run with the sandbox disabled.
"""

import argparse
import base64
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
KONTEXT_MODEL = "fal-ai/flux-pro/kontext"


def load_api_key() -> str:
    env_path = PROJECT_ROOT / ".env"
    for line in env_path.read_text().splitlines():
        if line.startswith("FAL_KEY="):
            key = line.split("=", 1)[1].strip().strip('"').strip("'")
            if key:
                return key
    sys.exit(f"FAL_KEY not found in {env_path} (add a line: FAL_KEY=...)")


def _get(url: str, key: str) -> dict:
    req = urllib.request.Request(url, headers={"Authorization": f"Key {key}"})
    return _send(req)


def _post(url: str, key: str, payload: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Key {key}", "Content-Type": "application/json"},
        method="POST",
    )
    return _send(req)


def _send(req: urllib.request.Request) -> dict:
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        sys.exit(f"fal API error {e.code} on {req.full_url}: {detail}")


def data_uri(path: str) -> str:
    raw = Path(path).read_bytes()
    return "data:image/png;base64," + base64.b64encode(raw).decode()


def submit_and_wait(model_id: str, key: str, arguments: dict, timeout_s: int = 300) -> dict:
    job = _post(f"https://queue.fal.run/{model_id}", key, arguments)
    status_url = job["status_url"]
    response_url = job["response_url"]
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        status = _get(status_url, key)
        state = status.get("status")
        if state == "COMPLETED":
            return _get(response_url, key)
        if state in ("FAILED", "ERROR"):
            sys.exit(f"fal job {state}: {json.dumps(status)[:500]}")
        time.sleep(2)
    sys.exit(f"fal job timed out after {timeout_s}s ({model_id})")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt-file")
    ap.add_argument("--prompt")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="fal-ai/flux/dev", help="text-to-image model when no --ref")
    ap.add_argument("--ref", help="reference image -> Kontext edit mode (identity lock)")
    ap.add_argument("--image-size", default="square_hd", help="flux/dev: square_hd|square|...")
    ap.add_argument("--aspect-ratio", default="1:1", help="Kontext aspect ratio preset")
    ap.add_argument("--seed", type=int, help="fix for reproducibility; printed if omitted")
    ap.add_argument("--steps", type=int, default=32)
    ap.add_argument("--guidance", type=float, default=3.5)
    args = ap.parse_args()

    if not args.prompt and not args.prompt_file:
        ap.error("--prompt or --prompt-file required")
    prompt = args.prompt or Path(args.prompt_file).read_text().strip()
    key = load_api_key()

    if args.ref:
        model_id = KONTEXT_MODEL
        arguments = {
            "prompt": prompt,
            "image_url": data_uri(args.ref),
            "guidance_scale": args.guidance,
            "num_images": 1,
            "output_format": "png",
            "aspect_ratio": args.aspect_ratio,
            "safety_tolerance": "5",
        }
    else:
        model_id = args.model
        arguments = {
            "prompt": prompt,
            "image_size": args.image_size,
            "num_inference_steps": args.steps,
            "guidance_scale": args.guidance,
            "num_images": 1,
            "output_format": "png",
            "enable_safety_checker": False,
        }
    if args.seed is not None:
        arguments["seed"] = args.seed

    result = submit_and_wait(model_id, key, arguments)
    images = result.get("images") or []
    if not images:
        sys.exit(f"no images in response: {json.dumps(result)[:500]}")
    img_url = images[0]["url"]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(img_url, timeout=120) as resp:
        out.write_bytes(resp.read())
    print(f"saved {out} ({out.stat().st_size // 1024} KB) seed={result.get('seed', '?')} via {model_id}")


if __name__ == "__main__":
    main()
