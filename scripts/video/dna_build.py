#!/usr/bin/env python3
"""Assemble the rare-DNA video from whatever frames exist plus the voiceover.

Every beat in dna_prompts.py becomes a shot that starts when its trigger word
is spoken and runs until the next beat (the last one runs to the end of the
audio). Starts come from video-out/.dna-work/timing.json (dna_align.py);
without it the transcript timestamps are used, with mid-sentence cuts guessed
by word position. A shot uses the matching image from the assets folder; beats
with no image yet get a labelled placeholder card so the timeline is complete
and the gaps are obvious. Shots get one slow, eased camera move (zoom in, zoom
out, pan left or pan right, alternating shot by shot); very short shots, the
frame before a headline and the headline frame itself are held still so the cut
lands hard.

Images are matched three ways:
  * by the beat's `name` in the filename in video-out/Assets/ (e.g. 003_000_never_seen.png)
  * by video-out/Assets/map.json: {"<filename>": {"name": "003_000_never_seen"}}
  * from output/dna-video/gemini/, where dna_gemini.py saves frames by beat name
    (the older {"time": "3:48", "step": "text"} form still works: "text" picks
    the sentence's headline frame, "clean"/"single" its lead scene)

Usage:
  python3 scripts/video/dna_build.py                 # -> video-out/dna-video.mp4
  python3 scripts/video/dna_build.py --preview 60    # first 60 seconds only
"""

import argparse
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dna_prompts import beats  # noqa: E402

ASSETS = ROOT / "video-out" / "Assets"
GENERATED = ROOT / "output" / "dna-video" / "gemini"   # dna_gemini.py output, named by beat
WORK = ROOT / "video-out" / ".dna-work"
OUT = ROOT / "video-out" / "dna-video.mp4"
AUDIO = ASSETS / "Vid.wav"
TIMING = WORK / "timing.json"   # from dna_align.py: shot starts and headline moments snapped to the voiceover
TOOLS = Path.home() / ".cache" / "lingo-video-tools" / "node_modules"
FFMPEG = str(TOOLS / "ffmpeg-static" / "ffmpeg")
FFPROBE = str(TOOLS / "ffprobe-static" / "bin" / "darwin" / "arm64" / "ffprobe")
IMPACT = "/System/Library/Fonts/Supplemental/Impact.ttf"

W, H, FPS = 1920, 1080, 30
ZOOM = 0.04            # push-in over the shot (eased, starts and ends gently)
FILTER_VERSION = "v7"  # bump to invalidate cached clips when the motion filter changes
MIN_MOVE = 1.2         # shots shorter than this (seconds) are held still
MOVES = ["in", "right", "out", "left"]   # camera move cycle for single shots
JOBS = 4


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"command failed:\n{' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")


def seconds(ts):
    m, s = ts.split(":")
    return int(m) * 60 + int(s)


def audio_duration():
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of",
                        "default=nw=1:nk=1", str(AUDIO)], capture_output=True, text=True)
    return float(r.stdout.strip())


def resolve_old_mapping(bs, m):
    """Beat name for an old-style map.json entry {"time", "step"}."""
    group = [b for b in bs if b["time"] == m["time"]]
    if m.get("step") == "text":
        with_text = [b for b in group if b["text"] != "no text"]
        return with_text[0]["name"] if with_text else None
    lead = [b for b in group if b["kind"] == "lead"]
    return lead[0]["name"] if lead else None


def find_images(bs):
    """Return {beat name: Path} from filenames and map.json."""
    found = {}
    names = {b["name"] for b in bs}
    mapping = {}
    mp = ASSETS / "map.json"
    if mp.exists():
        mapping = json.loads(mp.read_text())
    files = [f for f in sorted(ASSETS.iterdir()) if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]
    if GENERATED.exists():   # script output first, so a hand-placed file in Assets overrides it
        for f in sorted(GENERATED.iterdir()):
            if f.stem in names:
                found[f.stem] = f
    for f in files:
        if f.stem in names:
            found[f.stem] = f
    # old-style entries: lead scenes first so a headline frame mapped to the same beat wins
    old = [(f, mapping[f.name]) for f in files if f.name in mapping and "name" not in mapping[f.name]]
    for f, m in sorted(old, key=lambda x: x[1].get("step") == "text"):
        name = resolve_old_mapping(bs, m)
        if name:
            found[name] = f
    for f in files:
        m = mapping.get(f.name)
        if m and m.get("name") in names:
            found[m["name"]] = f
    return found


def placeholder(time, n, label):
    path = WORK / "cards" / f"{n}_{hashlib.md5(label.encode()).hexdigest()[:6]}.png"
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (W, H), "#101929")
    d = ImageDraw.Draw(img)
    big = ImageFont.truetype(IMPACT, 260)
    small = ImageFont.truetype(IMPACT, 64)
    d.text((W / 2, H * 0.42), time, font=big, fill="#F7F6F0", anchor="mm", stroke_width=10, stroke_fill="#080A08")
    d.text((W / 2, H * 0.68), f"IMAGE {n}  •  {label}", font=small, fill="#A7AAA7", anchor="mm")
    d.text((W / 2, H * 0.78), "MISSING", font=small, fill="#C94C3F", anchor="mm")
    img.save(path)
    return path


def clip_for(image: Path, dur: float, move: str):
    """Encode one still into a clip with a slow eased camera move ("in", "out", "left", "right", "none")."""
    key = hashlib.md5(f"{FILTER_VERSION}|{image}|{image.stat().st_mtime_ns}|{dur:.3f}|{move}".encode()).hexdigest()[:16]
    out = WORK / "clips" / f"{key}.mp4"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    if move == "none":
        vf = f"scale={W}:{H}:flags=lanczos,format=yuv420p"
    else:
        # Work at 4x output size so every step is a quarter pixel, then downsample: no judder.
        p = f"min(t/{dur:.3f},1)"
        ease = f"(3*pow({p},2)-2*pow({p},3))"
        bw, bh = 4 * W, 4 * H
        if move == "in":
            scale_w, cx = f"{bw}*(1+{ZOOM}*{ease})", f"(iw-{bw})/2"
        elif move == "out":
            scale_w, cx = f"{bw}*(1+{ZOOM}*(1-{ease}))", f"(iw-{bw})/2"
        elif move == "right":   # frame drifts right across a slightly enlarged image
            scale_w, cx = f"{bw}*(1+{ZOOM})", f"(iw-{bw})*{ease}"
        else:                   # left
            scale_w, cx = f"{bw}*(1+{ZOOM})", f"(iw-{bw})*(1-{ease})"
        vf = (f"scale=w='{scale_w}':h=-1:eval=frame:flags=bicubic,"
              f"crop={bw}:{bh}:x='{cx}':y='(ih-{bh})/2',"
              f"scale={W}:{H}:flags=lanczos,format=yuv420p")
    tmp = out.with_suffix(".part.mp4")   # encode to a temp name so a failed run never leaves a cached clip
    run([FFMPEG, "-y", "-v", "error", "-loop", "1", "-framerate", str(FPS), "-i", str(image),
         "-vf", vf, "-t", f"{dur:.3f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "fast",
         "-crf", "18", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", str(tmp)])
    tmp.rename(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", type=float, help="only build the first N seconds")
    args = ap.parse_args()
    if not AUDIO.exists():
        sys.exit(f"audio not found: {AUDIO}")
    bs = beats()
    total = audio_duration()
    timing = json.loads(TIMING.read_text()) if TIMING.exists() else {}
    stale = [b["name"] for b in bs if b["name"] not in timing]
    if not timing:
        print("no timing.json: using transcript timestamps (run scripts/video/dna_align.py to snap to the audio)")
    elif stale:
        print(f"timing.json is missing {len(stale)} beats (run scripts/video/dna_align.py again); guessing those")
    starts = [timing.get(b["name"], {}).get("start", b["estimate"]) for b in bs]
    for i in range(1, len(starts)):                      # never let a shot start before the previous one
        starts[i] = max(starts[i], starts[i - 1] + 0.2)
    images = find_images(bs)

    # shot list: (image, duration, move)
    shots, missing, used = [], [], set()
    move_i = 0
    for i, b in enumerate(bs):
        start = starts[i]
        end = starts[i + 1] if i + 1 < len(bs) else total
        if args.preview and start >= args.preview:
            break
        if args.preview:
            end = min(end, args.preview)
        dur = end - start
        label = b["text"] if b["text"] != "no text" else (b["trigger"] or "start")
        img = images.get(b["name"])
        hook_next = i + 1 < len(bs) and bs[i + 1]["kind"] == "hook"
        if img:
            used.add(img)
            if dur < MIN_MOVE or b["kind"] == "hook" or hook_next:
                shots.append((img, dur, "none"))
            else:
                shots.append((img, dur, MOVES[move_i % len(MOVES)]))
                move_i += 1
        else:
            missing.append((b["time"], b["n"], label))
            shots.append((placeholder(b["time"], b["n"], label), dur, "none"))

    unmatched = [f.name for f in ASSETS.iterdir() if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
                 and f not in used]

    print(f"{len(bs)} beats, {len(images)} matched frames, {len(missing)} missing", flush=True)
    with ThreadPoolExecutor(JOBS) as ex:
        clips = list(ex.map(lambda s: clip_for(*s), shots))

    concat = WORK / "concat.txt"
    concat.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips))
    out = OUT if not args.preview else OUT.with_name("dna-video.preview.mp4")
    run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat), "-i", str(AUDIO),
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)])

    report = OUT.with_suffix(".missing.txt")
    report.write_text("\n".join(f"{t}  image {n}  {label}" for t, n, label in missing) + "\n")
    print(f"wrote {out}")
    print(f"missing list: {report} ({len(missing)} beats)")
    if unmatched:
        print("unmatched files in Assets (add them to map.json):")
        for u in unmatched:
            print("  ", u)


if __name__ == "__main__":
    main()
