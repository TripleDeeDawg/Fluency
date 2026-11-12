#!/usr/bin/env python3
"""Render a batch of TikTok quiz clips from the Spanish YouTube video's phrases.

Each phrase is looked up by id in public/content/es.json (Spanish text and
recording) and paired with its hint doodle from scripts/images/ and an English
voice clip at output/tiktok-test/en/<id>.wav.

  python3 scripts/video/tiktok_quiz_batch.py            # all -> output/tiktok-test/
  python3 scripts/video/tiktok_quiz_batch.py 6112 6037  # just these ids
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output/tiktok-test"

# (phrase id, pronunciation — Castilian, to match the Spain flag)
PHRASES = [
    ("6370", "/ˈto.mo el ˈtɾen/"),
    ("6112", "/te ˈa.mo/"),
    ("6086", "/lo ˈsjen.to/"),
    ("6443", "/ˈdoj um paˈse.o/"),
    ("12417", "/ˈko.mo esˈtas/"),
    ("7335", "/ˈa.βlo inˈɡles/"),
    ("6037", "/ne.θeˈsi.to ˈa.ɣwa/"),
    ("6345", "/pɾeˈpa.ɾo mi ˈβol.so/"),
    ("6441", "/me ˈke.ðo en ˈka.sa/"),
    ("6325", "/ˈsal.ɣo ðe la ˈka.ma/"),
    ("6367", "/kaˈmi.no al tɾaˈβa.xo/"),
]


def phrases_by_id() -> dict:
    found = {}

    def walk(node):
        if isinstance(node, dict):
            if "id" in node and "target" in node and node.get("audioUrl"):
                found.setdefault(str(node["id"]), node)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(json.loads((ROOT / "public/content/es.json").read_text()))
    return found


def main() -> None:
    only = set(sys.argv[1:])
    lookup = phrases_by_id()
    for pid, ipa in PHRASES:
        if only and pid not in only:
            continue
        p = lookup[pid]
        image = next((ROOT / "scripts/images").glob(f"*_{pid}.png"))
        slug = image.stem.split("_")[0] + "_" + pid
        subprocess.run(
            [sys.executable, str(ROOT / "scripts/video/make_tiktok_quiz.py"),
             "--en", p["en"], "--target", p["target"], "--ipa", ipa,
             "--image", str(image), "--flag", str(ROOT / "scripts/video/flags/es.png"),
             "--en-audio", str(OUT / "en" / f"{pid}.wav"),
             "--target-audio", str(ROOT / "public" / p["audioUrl"].lstrip("/")),
             "--out", str(OUT / f"{slug}.mp4")],
            check=True)


if __name__ == "__main__":
    main()
