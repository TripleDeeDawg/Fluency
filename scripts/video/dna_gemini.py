#!/usr/bin/env python3
"""Generate the rare-DNA video keyframes with Gemini image models.

One image per beat, prompts from dna_prompts.py. Continuation frames ("next"
and headline "hook" beats) are generated from the previous beat's image, which
is attached as the reference, so they are made in order and a missing reference
skips the frame. Every image is written to disk as soon as it arrives; existing
files are skipped, so a rerun resumes.

Usage:
  python3 scripts/video/dna_gemini.py             # all frames
  python3 scripts/video/dna_gemini.py --only 007  # one image
  python3 scripts/video/dna_gemini.py --force     # regenerate existing frames
"""

import argparse
import io
import sys
import time
from pathlib import Path

from google import genai
from google.genai import types
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output" / "dna-video" / "gemini"
MODELS = ["gemini-3-pro-image", "gemini-3.1-flash-image", "gemini-2.5-flash-image"]

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dna_prompts import beats  # noqa: E402


def api_key():
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("GEMINI_API_KEY="):
            return line.split("=", 1)[1].strip()
    sys.exit("GEMINI_API_KEY missing from .env")


def generate(client, prompt, ref: Image.Image | None):
    contents = [prompt] if ref is None else [ref, prompt]
    config = types.GenerateContentConfig(
        response_modalities=["IMAGE"],
        image_config=types.ImageConfig(aspect_ratio="16:9", image_size="2K"),
    )
    last = None
    for model in MODELS:
        for attempt in range(3):
            try:
                r = client.models.generate_content(model=model, contents=contents, config=config)
                for part in r.candidates[0].content.parts:
                    if part.inline_data and part.inline_data.data:
                        return Image.open(io.BytesIO(part.inline_data.data)), model
                last = RuntimeError(f"{model}: no image in response")
            except Exception as e:  # noqa: BLE001
                last = e
                msg = str(e)
                if "RESOURCE_EXHAUSTED" in msg or "429" in msg:
                    time.sleep(20 * (attempt + 1))
                    continue
                if "image_size" in msg or "not supported" in msg.lower():
                    config = types.GenerateContentConfig(
                        response_modalities=["IMAGE"],
                        image_config=types.ImageConfig(aspect_ratio="16:9"))
                    continue
                break
        print(f"    {model} failed: {str(last)[:160]}", flush=True)
    raise last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="image number prefix, e.g. 007")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    client = genai.Client(api_key=api_key())
    for b in beats():
        if args.only and not b["name"].startswith(args.only):
            continue
        path = OUT / f"{b['name']}.png"
        if path.exists() and not args.force:
            print(f"skip {path.name}", flush=True)
            continue
        ref = None
        if b.get("ref"):
            ref_path = OUT / f"{b['ref']}.png"
            if not ref_path.exists():
                print(f"skip {path.name}: reference {ref_path.name} missing", flush=True)
                continue
            ref = Image.open(ref_path)
        t = time.time()
        img, model = generate(client, b["prompt"], ref)
        img.convert("RGB").save(path)
        print(f"saved {path.name}  {img.size[0]}x{img.size[1]}  {model}  {time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    main()
