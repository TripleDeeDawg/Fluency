#!/usr/bin/env python3
"""Render a YouTube pronunciation video for one island of the course content.

Per phrase, on a white screen in Nunito (the app's font):

  * the target-language sentence — large, regular weight, black, its ink centred
    on the frame — fades in from left to right in step with its audio, one line
    at a time when it wraps
  * 1.5 s after that audio ends, the same audio plays again and the sentence
    wipes in again the same way
  * 0.15 s later the English translation appears underneath, small and grey,
    with the phrase's hint doodle above the sentence
  * all three hold for 3 s, the screen goes blank for 0.8 s, then the next

Usage:
  python3 scripts/video/make_video.py --lang es --island hl-356
  python3 scripts/video/make_video.py --lang es --island hl-356 --limit 5 --out preview.mp4
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FONT = Path(__file__).resolve().parent / "fonts" / "Nunito.ttf"

WIDTH, HEIGHT = 1920, 1080
FPS = 30
BG = "#ffffff"

TARGET_COLOR = (0, 0, 0)            # the phrase being taught
TARGET_SIZE, TARGET_WEIGHT = 120, "Regular"
EN_COLOR = (128, 128, 128)          # the translation underneath
EN_SIZE, EN_WEIGHT = 48, "Regular"
LINE_SPACING = 1.25
BLOCK_GAP = 64                      # between the phrase and its translation
MARGIN_X = 200
MARGIN_Y = 40                       # keep art clear of the top edge

SKETCH_DIR = ROOT / "scripts" / "images"   # one hint doodle per phrase, {order}_{id}.png
SKETCH_H = 320                      # how tall the doodle is drawn
SKETCH_GAP = 48                     # between the doodle and the phrase

FEATHER = 300           # width of the soft edge on the left-to-right reveal
SPEED = 0.85            # audio playback rate; pitch is preserved
REPLAY_GAP = 1.5        # silence between the two plays
EN_DELAY = 0.15         # after the second play, before the translation shows
EN_HOLD = 3.0           # both lines on screen, long enough to read and take in
BLANK = 0.8             # empty screen before the next phrase

INTRO_IMAGE = SKETCH_DIR / "subscribe-button-bell.png"
INTRO_H = 480           # how tall the subscribe/bell art is drawn, width permitting
INTRO_W = WIDTH - 2 * MARGIN_X      # it is a wide badge, so width is the real limit
INTRO_HOLD = 3.5        # how long the opening card stays up
INTRO_FADE = 0.6        # it fades up out of white and back down again

OUTRO_ASK = "Comment what languages you want next."
OUTRO_NEXT = "Subscribe for Part {n}"           # every part points at the next one
OUTRO_LAST = "Subscribe and follow for more"    # the last has nothing to point at
OUTRO_SIZE, OUTRO_WEIGHT = 96, "Regular"
OUTRO_GAP = 56          # a beat between the two messages
OUTRO_HOLD = 6.0        # how long the closing card stays up
OUTRO_FADE = 1.0        # the last phrase ends on white, so it fades straight in

# ffmpeg/ffprobe live outside the project so a plain `npm install` here can't
# prune them:  npm install --prefix ~/.cache/lingo-video-tools ffmpeg-static ffprobe-static
TOOLS = Path.home() / ".cache" / "lingo-video-tools" / "node_modules"


def bin_path(pkg: str, exe: str) -> str:
    """Locate a binary from an npm package, falling back to $PATH."""
    for base in (TOOLS / pkg, ROOT / "node_modules" / pkg):
        if base.exists():
            for candidate in base.rglob(exe):
                if candidate.is_file() and os.access(candidate, os.X_OK):
                    return str(candidate)
    found = shutil.which(exe)
    if not found:
        sys.exit(f"{exe} not found. Run: npm install --prefix {TOOLS.parent} {pkg}")
    return found


FFMPEG = bin_path("ffmpeg-static", "ffmpeg")
FFPROBE = bin_path("ffprobe-static", "ffprobe")


def run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode:
        sys.exit(f"ffmpeg failed:\n{' '.join(map(str, cmd))}\n\n{proc.stderr[-2000:]}")


def duration(path) -> float:
    out = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        check=True, capture_output=True, text=True,
    )
    return float(out.stdout.strip())


def load_island(lang: str, island_id: str):
    data = json.loads((ROOT / "public" / "content" / f"{lang}.json").read_text())
    for topic in data["topics"]:
        for island in topic["islands"]:
            if island["id"] == island_id or island["name"] == island_id:
                return data, topic, island
    names = [i["id"] + "  " + i["name"] for t in data["topics"] for i in t["islands"]]
    sys.exit("island not found. Available:\n  " + "\n  ".join(names))


# --- text layers ----------------------------------------------------------

def load_font(size, weight):
    from PIL import ImageFont

    font = ImageFont.truetype(str(FONT), size)
    font.set_variation_by_name(weight)
    return font


def wrap(draw, font, text, max_width):
    words, lines, line = text.split(), [], ""
    for word in words:
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def fit(draw, text, size, weight, max_lines):
    """Largest size at or below `size` that wraps into at most `max_lines`."""
    while size > 24:
        font = load_font(size, weight)
        lines = wrap(draw, font, text, WIDTH - 2 * MARGIN_X)
        if len(lines) <= max_lines:
            return font, lines, size
        size -= 4
    return font, lines, size


def draw_block(img, lines, font, size, color, top):
    """Draw the lines centred, and report each one's ink box."""
    from PIL import Image, ImageDraw

    draw = ImageDraw.Draw(img)
    line_h = size * LINE_SPACING
    boxes, y = [], top
    for line in lines:
        w = draw.textlength(line, font=font)
        x = (WIDTH - w) / 2
        draw.text((x, y), line, font=font, fill=color + (255,))

        solo = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        ImageDraw.Draw(solo).text((x, y), line, font=font, fill=color + (255,))
        boxes.append(solo.getbbox())
        y += line_h
    return boxes


def keyed_art(src: Path, height: int):
    """A doodle with its white paper keyed out, scaled to `height`."""
    from PIL import Image

    art = Image.open(src).convert("RGB")
    grey = art.convert("L")
    # the doodles come on white paper; fade it out but keep the soft line edges
    art.putalpha(grey.point(
        lambda v: 255 if v <= 238 else (0 if v >= 250 else int((250 - v) * 255 / 12))))
    art = art.crop(art.getbbox())
    return art.resize((round(art.width * height / art.height), height), Image.LANCZOS)


def sketch_layer(src: Path, out_png: Path, bottom: int):
    """The hint doodle, white keyed out, resting just above the phrase."""
    from PIL import Image

    art = keyed_art(src, min(SKETCH_H, bottom - MARGIN_Y))   # never crowd the top
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    layer.paste(art, ((WIDTH - art.width) // 2, bottom - art.height), art)
    layer.save(out_png)


def intro_card(card: Path):
    """The subscribe button and notification bell, centred on white."""
    from PIL import Image

    art = keyed_art(INTRO_IMAGE, INTRO_H)
    if art.width > INTRO_W:                    # a wide badge is capped by its width
        art = keyed_art(INTRO_IMAGE, round(INTRO_H * INTRO_W / art.width))
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    layer.paste(art, ((WIDTH - art.width) // 2, (HEIGHT - art.height) // 2), art)
    layer.save(card)


def fit_lines(draw, lines, size, weight):
    """Largest size at or below `size` that keeps every line on its own row."""
    while size > 24:
        font = load_font(size, weight)
        if all(draw.textlength(l, font=font) <= WIDTH - 2 * MARGIN_X for l in lines):
            return font, size
        size -= 4
    return font, size


def draw_sign_off(layer, lines, font, size, top):
    """The ask, a beat of space, then the line pointing at the next part."""
    boxes = draw_block(layer, lines[:1], font, size, TARGET_COLOR, top)
    return boxes + draw_block(layer, lines[1:], font, size, TARGET_COLOR,
                              boxes[-1][3] + OUTRO_GAP)


def outro_card(card: Path, lines):
    """The sign-off centred on white, in the same font as the rest."""
    from PIL import Image, ImageDraw

    probe = ImageDraw.Draw(Image.new("RGBA", (WIDTH, HEIGHT)))
    font, size = fit_lines(probe, lines, OUTRO_SIZE, OUTRO_WEIGHT)
    scratch = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    boxes = draw_sign_off(scratch, lines, font, size, 0)
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw_sign_off(layer, lines, font, size,
                  (HEIGHT - (boxes[0][1] + boxes[-1][3])) / 2)
    layer.save(card)


def card_clip(card: Path, clip: Path, hold: float, fade: float):
    """A silent card that fades up out of the white and settles back into it.

    Both ends of a part meet plain white — the last phrase clears the screen
    before the tail, and the first one starts blank — so fading through white
    joins the card to the phrases without a visible cut.
    """
    run([FFMPEG, "-y",
         "-f", "lavfi", "-i", f"color=c={BG}:s={WIDTH}x{HEIGHT}:r={FPS}:d={hold}",
         "-loop", "1", "-i", str(card),
         "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
         "-filter_complex",
         f"[0:v][1:v]overlay=0:0,fade=t=in:st=0:d={fade}:c={BG},"
         f"fade=t=out:st={hold - fade:.3f}:d={fade}:c={BG}[v]",
         "-map", "[v]", "-map", "2:a",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS * 2),
         "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
         "-t", f"{hold}", "-f", "mpegts", str(clip)])


def split_points(lengths, parts):
    """Phrase boundaries that carve the run into `parts` runs of even length."""
    total, cuts, at = sum(lengths), [], 0.0
    running = []
    for length in lengths:
        at += length
        running.append(at)
    for k in range(1, parts):
        wanted = total * k / parts
        cuts.append(min(range(len(running)), key=lambda i: abs(running[i] - wanted)) + 1)
    return [0] + cuts + [len(lengths)]


def phrase_layers(target: str, english: str, target_png: Path, en_png: Path,
                  sketch_src: Path = None, sketch_png: Path = None):
    """Two transparent layers, laid out together so the phrase never moves."""
    from PIL import Image, ImageDraw

    probe = ImageDraw.Draw(Image.new("RGBA", (WIDTH, HEIGHT)))
    t_font, t_lines, t_size = fit(probe, target, TARGET_SIZE, TARGET_WEIGHT, 2)
    e_font, e_lines, e_size = fit(probe, english, EN_SIZE, EN_WEIGHT, 2)

    # the phrase itself is the anchor: its ink is centred on the frame, and the
    # translation and doodle hang off it, so neither can shift it
    probe_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    probe_boxes = draw_block(probe_layer, t_lines, t_font, t_size, TARGET_COLOR, 0)
    ink_top, ink_bottom = probe_boxes[0][1], probe_boxes[-1][3]
    top = (HEIGHT - (ink_top + ink_bottom)) / 2

    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    boxes = draw_block(layer, t_lines, t_font, t_size, TARGET_COLOR, top)
    layer.save(target_png)

    en_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw_block(en_layer, e_lines, e_font, e_size, EN_COLOR, boxes[-1][3] + BLOCK_GAP)
    en_layer.save(en_png)

    if sketch_src:
        sketch_layer(sketch_src, sketch_png, boxes[0][1] - SKETCH_GAP)

    # each line gets its own wipe: a horizontal span and a vertical band that
    # stops short of its neighbours, so revealing one never covers another.
    # Each line also carries the x its words end at, and the index of its first
    # word, so the wipe can be paced by when those words are actually spoken.
    bands, word_at = [], 0
    for k, (x0, y0, x1, y1) in enumerate(boxes):
        band_top = 0 if k == 0 else (boxes[k - 1][3] + y0) // 2
        band_bottom = HEIGHT if k == len(boxes) - 1 else (y1 + boxes[k + 1][1]) // 2
        line_words = t_lines[k].split()
        left = (WIDTH - probe.textlength(t_lines[k], font=t_font)) / 2
        edges = [min(x1, round(left + probe.textlength(" ".join(line_words[:j + 1]),
                                                       font=t_font)))
                 for j in range(len(line_words))]
        edges[-1] = x1                       # the line ends where its ink ends
        bands.append((x0, band_top, band_bottom - band_top, word_at, edges))
        word_at += len(line_words)
    return bands


def even_spread(target: str, length: float):
    """Word spans with no alignment: the clip shared out by word length.

    Only used with `--align off`, and only as good as the old behaviour — the
    reveal drifts wherever the recording carries silence.
    """
    words = target.split()
    widths = [len(w) for w in words]
    out, at = [], 0.0
    for width in widths:
        step = length * width / sum(widths)
        out.append((at, at + step))
        at += step
    return out


def curtain(path: Path):
    """White cover with a soft left edge; sliding it right reveals the text."""
    from PIL import Image

    img = Image.new("RGBA", (WIDTH + FEATHER, HEIGHT), (255, 255, 255, 255))
    alpha = img.getchannel("A").load()
    for x in range(FEATHER):
        value = round(255 * x / FEATHER)
        for y in range(HEIGHT):
            alpha[x, y] = value
    img.save(path)


# --- ordering -------------------------------------------------------------

def difficulty(sentence) -> float:
    """How hard the target phrase is to take in: length plus word weight.

    Longer sentences, longer words, and a heavier tail of long words all make a
    phrase harder to follow at speaking speed, so the score mixes all three.
    """
    words = sentence["target"].split()
    avg_len = sum(len(w) for w in words) / len(words)
    long_words = sum(1 for w in words if len(w) > 8)
    return len(words) + 0.6 * avg_len + 1.5 * long_words


TIERS = ("Easy", "Medium", "Hard")


def by_difficulty(sentences):
    """Sorted easiest first, tagged with an even split into the three tiers."""
    ranked = sorted(sentences, key=difficulty)
    size = len(ranked) / len(TIERS)
    return [(s, TIERS[min(int(i / size), len(TIERS) - 1)]) for i, s in enumerate(ranked)]


# --- build ----------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="es")
    ap.add_argument("--island", default="hl-356")
    ap.add_argument("--limit", type=int, default=0, help="only the first N sentences")
    ap.add_argument("--speed", type=float, default=SPEED,
                    help="audio rate, 1.0 = original (pitch is preserved)")
    ap.add_argument("--order", choices=("difficulty", "source"), default="difficulty",
                    help="difficulty: easy phrases first, then medium, then hard")
    ap.add_argument("--parts", type=int, default=0,
                    help="also write N evenly split videos, each with the closing card")
    ap.add_argument("--jobs", type=int, default=6, help="parallel segment encodes")
    ap.add_argument("--align", choices=("auto", "off"), default="auto",
                    help="auto: time the reveal to the words as they are spoken")
    ap.add_argument("--whisper-model", default="base",
                    help="whisper model used to find the word boundaries")
    ap.add_argument("--out", default="")
    ap.add_argument("--work", default="")
    args = ap.parse_args()

    data, _, island = load_island(args.lang, args.island)
    sentences = [s for s in island["sentences"] if s.get("audioUrl")]
    if args.limit:
        sentences = sentences[: args.limit]
    if args.order == "difficulty":
        ordered = by_difficulty(sentences)
    else:
        ordered = [(s, "") for s in sentences]
    sentences = [s for s, _ in ordered]
    key = lambda s: str(s["id"])          # cache by phrase, so reordering is free
    sketches = {f.name.split("_", 1)[1].removesuffix(".png"): f
                for f in SKETCH_DIR.glob("*_*.png")} if SKETCH_DIR.exists() else {}

    out = (Path(args.out) if args.out
           else ROOT / "video-out" / f"{args.lang}-{args.island}.mp4").resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    work = (Path(args.work) if args.work
            else out.parent / f".work-{args.lang}-{args.island}").resolve()
    layers, segs, clips = work / "layers", work / "audio", work / "clips"
    for d in (layers, segs, clips):
        d.mkdir(parents=True, exist_ok=True)

    print(f"{data['name']} — {island['name']}: {len(sentences)} phrases")

    # 1. text layers, plus the reveal curtain
    print("rendering text layers...")
    spans_file = work / "lines.json"
    spans = json.loads(spans_file.read_text()) if spans_file.exists() else {}
    print(f"  {len(sketches)} hint sketches found in {SKETCH_DIR}")
    for s in sentences:
        target_png, en_png = layers / f"{key(s)}t.png", layers / f"{key(s)}e.png"
        sketch_png = layers / f"{key(s)}s.png"
        if (key(s) not in spans or not (target_png.exists() and en_png.exists())
                or (key(s) in sketches and not sketch_png.exists())):
            spans[key(s)] = phrase_layers(s["target"], s["en"], target_png, en_png,
                                          sketches.get(key(s)), sketch_png)
    spans_file.write_text(json.dumps(spans))
    curtain_png = work / "curtain.png"
    if not curtain_png.exists():
        curtain(curtain_png)

    # 1b. when each word is spoken, so the reveal can be paced by the voice
    times_file = work / "times.json"
    cache = json.loads(times_file.read_text()) if times_file.exists() else {}
    times, source = {}, {}
    fresh = 0
    aligner = None
    if args.align == "auto":
        try:
            import align as aligner
            aligner.decode(FFMPEG, ROOT / "public"
                           / sentences[0]["audioUrl"].lstrip("/"))
        except ImportError as missing:
            # the README promises a render on Pillow alone; fall back rather
            # than fail, and say what was lost
            print(f"  {missing.name} not installed: the reveal falls back to an "
                  f"even spread, so it will drift over any silence")
            args.align, aligner = "off", None
        else:
            print(f"aligning words to the audio ({args.whisper_model})...")
    for s in sentences:
        src = ROOT / "public" / s["audioUrl"].lstrip("/")
        hit = cache.get(key(s))
        if not hit or hit["target"] != s["target"] or hit["align"] != args.align:
            if aligner:
                length, spans_ = aligner.word_times(FFMPEG, src, s["target"],
                                                    args.lang, args.whisper_model)
            else:
                # no alignment: the old pacing, the whole clip shared out by
                # word length, silence and all
                length = duration(src)
                spans_ = even_spread(s["target"], length)
            hit = {"target": s["target"], "align": args.align,
                   "dur": length, "words": spans_}
            cache[key(s)] = hit
            fresh += 1
            if fresh % 25 == 0:
                print(f"  {fresh} aligned")
        times[key(s)] = hit["words"]
        source[key(s)] = hit["dur"]
    times_file.write_text(json.dumps(cache))

    # 2. audio: the phrase, a gap, the phrase again, then the tail silence
    print(f"building audio (speed {args.speed}x, played twice)...")
    tail = EN_DELAY + EN_HOLD + BLANK

    def build_audio(s):
        seg = segs / f"{key(s)}.wav"
        if seg.exists():
            return
        src = ROOT / "public" / s["audioUrl"].lstrip("/")
        slow = f"atempo={args.speed},aresample=48000"
        run([FFMPEG, "-y", "-i", str(src), "-filter_complex",
             f"[0:a]{slow},apad=pad_dur={REPLAY_GAP}[a1];"
             f"[0:a]{slow},apad=pad_dur={tail}[a2];"
             f"[a1][a2]concat=n=2:v=0:a=1[out]",
             "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(seg)])

    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(build_audio, sentences))

    # 3. one clip per phrase: white screen, phrase wiped in twice, then English
    print(f"encoding {len(sentences)} clips...")
    done = [0]

    def build_clip(s):
        clip = clips / f"{key(s)}.ts"
        total = duration(segs / f"{key(s)}.wav")
        spoken = (total - REPLAY_GAP - tail) / 2       # one play of the phrase
        replay = spoken + REPLAY_GAP                   # second play starts here
        blank_at = 2 * spoken + REPLAY_GAP + EN_DELAY + EN_HOLD
        en_at = 2 * spoken + REPLAY_GAP + EN_DELAY

        if not clip.exists():
            bands = spans[key(s)]
            # the words of this phrase, on the clip's own clock: the recording
            # is stretched by whatever ratio atempo actually produced, not by
            # the requested rate, which is off by about a frame over a sentence
            said = [(a * spoken / source[key(s)], b * spoken / source[key(s)])
                    for a, b in times[key(s)]]
            shown = f"enable='lt(t,{blank_at:.3f})'"
            graph = [f"[0:v][1:v]overlay=0:0:{shown}[a0]"]
            if len(bands) > 1:
                graph.append(f"[3:v]split={len(bands)}"
                             + "".join(f"[c{k}]" for k in range(len(bands))))

            for k, (x0, band_top, band_h, first, edges) in enumerate(bands):
                # The reveal front is a straight line between word boundaries:
                # it reaches the end of each word exactly as that word is
                # finished, so it tracks the voice instead of averaging over it.
                # As a sum of clipped ramps rather than nested ifs, one term per
                # word. `st(0, ...)` folds the second play onto the first.
                stops = [(x0 - FEATHER, said[first][0])]
                for j in range(len(edges)):
                    stops.append((edges[j], said[first + j][1]))
                ramps = "".join(
                    f"+{stops[j][0] - stops[j - 1][0]:.1f}"
                    f"*clip((ld(0)-{stops[j - 1][1]:.4f})"
                    f"/{max(stops[j][1] - stops[j - 1][1], 0.001):.4f},0,1)"
                    for j in range(1, len(stops)))
                x = (f"st(0,t-if(lt(t,{replay:.4f}),0,{replay:.4f}));"
                     f"{stops[0][0]:.1f}{ramps}")
                src = f"[3:v]" if len(bands) == 1 else f"[c{k}]"
                graph.append(f"{src}crop={WIDTH + FEATHER}:{band_h}:0:0[cc{k}]")
                graph.append(f"[a{k}][cc{k}]overlay=y={band_top}"
                             f":x='{x}':{shown}[a{k + 1}]")

            with_en = f"enable='between(t,{en_at:.3f},{blank_at:.3f})'"
            sketch_png = layers / f"{key(s)}s.png"
            graph.append(f"[a{len(bands)}][2:v]overlay=0:0:{with_en}"
                         + ("[e]" if sketch_png.exists() else "[v]"))
            if sketch_png.exists():
                graph.append(f"[e][4:v]overlay=0:0:{with_en}[v]")
            graph = ";".join(graph)
            run([FFMPEG, "-y",
                 "-f", "lavfi", "-i", f"color=c={BG}:s={WIDTH}x{HEIGHT}:r={FPS}:d={total:.3f}",
                 "-loop", "1", "-i", str(layers / f"{key(s)}t.png"),
                 "-loop", "1", "-i", str(layers / f"{key(s)}e.png"),
                 "-loop", "1", "-i", str(curtain_png),
                 *(["-loop", "1", "-i", str(sketch_png)] if sketch_png.exists() else []),
                 "-i", str(segs / f"{key(s)}.wav"),
                 "-filter_complex", graph, "-map", "[v]",
                 "-map", f"{5 if sketch_png.exists() else 4}:a",
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                 "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS * 2),
                 "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
                 "-t", f"{total:.3f}", "-f", "mpegts", str(clip)])
        done[0] += 1
        if done[0] % 25 == 0:
            print(f"  {done[0]}/{len(sentences)}")
        return total

    with ThreadPoolExecutor(args.jobs) as pool:
        totals = list(pool.map(build_clip, sentences))

    # 4. join the clips
    print(f"joining {sum(totals) / 60:.1f} min...")
    clip_list = work / "clips.txt"
    clip_list.write_text("".join(f"file '{clips / f'{key(s)}.ts'}'\n" for s in sentences))
    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(clip_list),
         "-c", "copy", "-movflags", "+faststart", str(out)])

    if args.order == "difficulty":
        chapters, at, seen = [], 0.0, set()
        for (s, tier), length in zip(ordered, totals):
            if tier not in seen:
                seen.add(tier)
                chapters.append(f"{int(at // 60):02d}:{int(at % 60):02d} {tier}")
            at += length
        chapters_file = out.with_suffix(".chapters.txt")
        chapters_file.write_text("\n".join(chapters) + "\n")
        print("chapters: " + "  ".join(chapters))

    print(f"done: {out}  ({out.stat().st_size / 1e6:.1f} MB, {duration(out) / 60:.1f} min)")

    # 5. optional split, cut only between phrases and closed with the sign-off
    if args.parts > 1:
        # the cards are quick encodes, so they are always rebuilt: a change to
        # the wording or the timing shows up on the next run
        intro = clips / "intro.ts"
        if INTRO_IMAGE.exists():
            intro_card(work / "intro.png")
            card_clip(work / "intro.png", intro, INTRO_HOLD, INTRO_FADE)
        else:
            print(f"  no {INTRO_IMAGE.name} in {SKETCH_DIR}; parts open on the phrases")
            intro = None
        bounds = split_points(totals, args.parts)
        for n, (start, end) in enumerate(zip(bounds, bounds[1:]), 1):
            # each part signs off by naming the one that follows it
            outro = clips / f"outro{n}.ts"
            outro_card(work / f"outro{n}.png", [
                OUTRO_ASK,
                OUTRO_NEXT.format(n=n + 1) if n < args.parts else OUTRO_LAST])
            card_clip(work / f"outro{n}.png", outro, OUTRO_HOLD, OUTRO_FADE)

            part_list = work / f"part{n}.txt"
            part_list.write_text(
                (f"file '{intro}'\n" if intro else "")
                + "".join(f"file '{clips / f'{key(s)}.ts'}'\n" for s in sentences[start:end])
                + f"file '{outro}'\n")
            part = out.with_name(f"{out.stem}-part{n}{out.suffix}")
            run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(part_list),
                 "-c", "copy", "-movflags", "+faststart", str(part)])
            tiers = sorted({t for _, t in ordered[start:end]}, key=TIERS.index)
            print(f"  {part.name}: phrases {start + 1}-{end}, "
                  f"{duration(part) / 60:.1f} min, {'/'.join(tiers) or 'source order'}")


if __name__ == "__main__":
    main()
