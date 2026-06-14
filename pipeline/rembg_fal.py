#!/usr/bin/env python3
"""Background removal via fal.ai BiRefNet v2 -> transparent PNG (no shadow).

The soft contact shadow is part of the background, so segmentation drops it
along with the white field, leaving a clean alpha cutout for the sprite atlas.

Usage: python3 scripts/rembg_fal.py --in frame.png --out frame_cut.png
       [--model "General Use (Heavy)"]

Reads FAL_KEY from .env. External network: run sandbox-disabled.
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
MODEL = "fal-ai/birefnet/v2"


def load_api_key() -> str:
    for line in (PROJECT_ROOT / ".env").read_text().splitlines():
        if line.startswith("FAL_KEY="):
            k = line.split("=", 1)[1].strip().strip('"').strip("'")
            if k:
                return k
    sys.exit("FAL_KEY not found in .env")


def _req(url: str, key: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Authorization": f"Key {key}"}
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"fal error {e.code} on {url}: {e.read().decode(errors='replace')[:400]}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="General Use (Heavy)")
    args = ap.parse_args()
    key = load_api_key()

    uri = "data:image/png;base64," + base64.b64encode(Path(args.inp).read_bytes()).decode()
    job = _req(f"https://queue.fal.run/{MODEL}", key, {
        "image_url": uri, "model": args.model, "output_format": "png", "refine_foreground": True,
    })
    deadline = time.time() + 180
    while time.time() < deadline:
        st = _req(job["status_url"], key)
        if st.get("status") == "COMPLETED":
            result = _req(job["response_url"], key)
            break
        if st.get("status") in ("FAILED", "ERROR"):
            sys.exit(f"birefnet {st.get('status')}: {json.dumps(st)[:300]}")
        time.sleep(2)
    else:
        sys.exit("birefnet timed out")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(result["image"]["url"], timeout=120) as r:
        out.write_bytes(r.read())
    print(f"saved {out} ({out.stat().st_size // 1024} KB) transparent cutout")


if __name__ == "__main__":
    main()
