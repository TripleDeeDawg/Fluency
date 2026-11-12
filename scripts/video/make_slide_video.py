#!/usr/bin/env python3
"""Render a phrase video from a plain phrase list, in the "romantic" style.

Per phrase, on a white screen in Playfair Display (a Didone serif):

  * the Spanish sentence slides in from the right and settles in the centre of
    the frame while its audio plays, holds a beat, then slides out to the left
  * after a short gap it slides in from the right a second time, with the
    audio again
  * the English translation fades in underneath, small and grey
  * both hold for 3 s, the screen goes blank for 0.8 s, then the next phrase

The phrase list is a text file, one phrase per line, `Spanish<TAB>English`.
Blank lines and lines starting with # are ignored.

Audio is optional. Put one clip per phrase in the audio directory, named by
the phrase's position in the list: 01.mp3, 02.mp3 ... (1.mp3, 01_anything.wav
and .m4a work too). A phrase with no clip is shown silently for a fixed hold.

Usage:
  python3 scripts/video/make_slide_video.py --phrases scripts/video/flirt_phrases.txt
  python3 scripts/video/make_slide_video.py --phrases scripts/video/flirt_phrases.txt \
      --limit 3 --out video-out/flirt-preview.mp4
"""

import argparse
import hashlib
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_video as mv                                        # noqa: E402
from make_video import (FFMPEG, WIDTH, HEIGHT, FPS, BG, ROOT,   # noqa: E402
                        run, duration, draw_block, fit)

FONT = Path(__file__).resolve().parent / "fonts" / "PlayfairDisplay.ttf"
mv.FONT = FONT                      # the cards and the phrases share one face

TARGET_COLOR = (0, 0, 0)
TARGET_SIZE, TARGET_WEIGHT = 128, "Regular"
EN_COLOR = (128, 128, 128)
EN_SIZE, EN_WEIGHT = 52, "Regular"
BLOCK_GAP = 56                      # between the phrase and its translation

SPEED = 0.85            # audio playback rate; pitch is preserved
SLIDE_IN = 0.7          # the sentence travels from off the right edge to centre
SLIDE_OUT = 0.45        # and, after the first play, off the left edge
AUDIO_LEAD = 0.25       # the voice starts this long after the slide begins
HOLD_AFTER = 0.5        # the sentence rests in the centre after the voice stops
GAP = 0.5               # blank screen between the two plays
EN_DELAY = 0.15         # after the second play, before the translation shows
EN_FADE = 0.3
EN_HOLD = 3.0
BLANK = 0.8
SILENT_HOLD = 2.2       # stands in for the voice when a phrase has no clip

AUDIO_DIR = ROOT / "video-out" / "Assets" / "flirt-audio"
AUDIO_EXT = (".mp3", ".wav", ".m4a", ".aac", ".ogg")

# The whole video can sit over a photo instead of white. It is scaled to cover
# the frame and centre-cropped; the text turns white with a soft shadow so it
# reads over anything, and the cards fade over the photo rather than through
# white.  `--bg none` for the plain white look.
BG_IMAGE = ROOT / "video-out" / "Assets" / "vidflirt.png"
IMG_TARGET_COLOR = (255, 255, 255)
IMG_EN_COLOR = (222, 222, 222)
SHADOW_BLUR, SHADOW_ALPHA = 10, 170      # under the text, over a photo


def cover(src: Path, dst: Path):
    """The photo scaled to fill the frame and cropped to it, centred."""
    from PIL import Image

    im = Image.open(src).convert("RGB")
    scale = max(WIDTH / im.width, HEIGHT / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    x, y = (im.width - WIDTH) // 2, (im.height - HEIGHT) // 2
    im.crop((x, y, x + WIDTH, y + HEIGHT)).save(dst)


def shadowed(layer):
    """The layer over its own blurred black silhouette."""
    from PIL import Image, ImageFilter

    alpha = layer.getchannel("A").filter(ImageFilter.GaussianBlur(SHADOW_BLUR))
    alpha = alpha.point(lambda v: min(255, v * SHADOW_ALPHA // 255))
    shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    shadow.putalpha(alpha)
    return Image.alpha_composite(shadow, layer)


def intro_over_photo(card: Path):
    """The subscribe art keyed by its paper only, so its white lettering stays.

    make_video keys every white pixel, which is fine on a white screen but
    over a photo would punch the word SUBSCRIBE out of its red button. Here
    only the white that touches the picture's edge is cleared.
    """
    from PIL import Image, ImageDraw

    art = Image.open(mv.INTRO_IMAGE).convert("RGB")
    paper = art.convert("L").point(lambda v: 255 if v >= 235 else 0)
    outside = Image.new("L", (paper.width + 2, paper.height + 2), 255)   # white frame
    outside.paste(paper, (1, 1))
    ImageDraw.floodfill(outside, (0, 0), 128)            # paper reachable from the edge
    mask = outside.crop((1, 1, paper.width + 1, paper.height + 1))
    alpha = mask.point(lambda v: 0 if v == 128 else 255)
    art.putalpha(alpha)
    art = art.crop(art.getbbox())
    h = mv.INTRO_H
    w = round(art.width * h / art.height)
    if w > mv.INTRO_W:
        w, h = mv.INTRO_W, round(h * mv.INTRO_W / w)
    art = art.resize((w, h), Image.LANCZOS)
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    layer.paste(art, ((WIDTH - w) // 2, (HEIGHT - h) // 2), art)
    layer.save(card)


def card_over_photo(bg: Path, card: Path, clip: Path, hold: float, fade: float):
    """A silent card over the photo, its art fading up and back down."""
    run([FFMPEG, "-y",
         "-loop", "1", "-i", str(bg),
         "-loop", "1", "-i", str(card),
         "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
         "-filter_complex",
         f"[1:v]format=rgba,fade=t=in:st=0:d={fade}:alpha=1,"
         f"fade=t=out:st={hold - fade:.3f}:d={fade}:alpha=1[c];"
         f"[0:v][c]overlay=0:0[v]",
         "-map", "[v]", "-map", "2:a",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS * 2),
         "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
         "-t", f"{hold}", "-f", "mpegts", str(clip)])


def load_phrases(path: Path):
    phrases = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "\t" not in line:
            sys.exit(f"{path.name}: no tab between Spanish and English in: {line}")
        target, english = (part.strip() for part in line.split("\t", 1))
        phrases.append({"target": target, "en": english})
    for n, p in enumerate(phrases, 1):
        p["n"] = n
        p["id"] = f"{n:02d}-" + hashlib.md5(
            (p["target"] + "\t" + p["en"]).encode()).hexdigest()[:8]
    return phrases


def find_audio(audio_dir: Path, n: int):
    """The clip for phrase `n`: 01.mp3, 1.mp3, 01_anything.wav ..."""
    if not audio_dir.exists():
        return None
    for f in sorted(audio_dir.iterdir()):
        if f.suffix.lower() not in AUDIO_EXT:
            continue
        m = re.match(r"^0*(\d+)(?:\D|$)", f.stem)
        if m and int(m.group(1)) == n:
            return f
    return None


def phrase_layers(target: str, english: str, target_png: Path, en_png: Path,
                  on_photo: bool = False):
    """Two full-frame transparent layers: the phrase centred, English under it."""
    from PIL import Image, ImageDraw

    t_color = IMG_TARGET_COLOR if on_photo else TARGET_COLOR
    e_color = IMG_EN_COLOR if on_photo else EN_COLOR
    finish = shadowed if on_photo else (lambda layer: layer)

    probe = ImageDraw.Draw(Image.new("RGBA", (WIDTH, HEIGHT)))
    t_font, t_lines, t_size = fit(probe, target, TARGET_SIZE, TARGET_WEIGHT, 2)
    e_font, e_lines, e_size = fit(probe, english, EN_SIZE, EN_WEIGHT, 2)

    scratch = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    boxes = draw_block(scratch, t_lines, t_font, t_size, t_color, 0)
    top = (HEIGHT - (boxes[0][1] + boxes[-1][3])) / 2       # ink centred

    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    boxes = draw_block(layer, t_lines, t_font, t_size, t_color, top)
    finish(layer).save(target_png)

    en_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw_block(en_layer, e_lines, e_font, e_size, e_color, boxes[-1][3] + BLOCK_GAP)
    finish(en_layer).save(en_png)


def timeline(spoken: float):
    """Every cue of one phrase's clip, from the length of one play of the voice."""
    out0 = AUDIO_LEAD + spoken + HOLD_AFTER      # first slide-out starts
    out_end = out0 + SLIDE_OUT
    replay = out_end + GAP                        # second slide-in starts
    en_at = replay + AUDIO_LEAD + spoken + EN_DELAY
    blank_at = en_at + EN_HOLD
    return dict(out0=out0, out_end=out_end, replay=replay, en_at=en_at,
                blank_at=blank_at, total=blank_at + BLANK)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phrases", default=str(ROOT / "scripts" / "video" / "flirt_phrases.txt"))
    ap.add_argument("--audio", default=str(AUDIO_DIR),
                    help="directory of clips named by phrase number (01.mp3 ...)")
    ap.add_argument("--limit", type=int, default=0, help="only the first N phrases")
    ap.add_argument("--speed", type=float, default=SPEED)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--no-cards", action="store_true",
                    help="skip the subscribe card at the start and sign-off at the end")
    ap.add_argument("--bg", default=str(BG_IMAGE),
                    help="photo behind the whole video, or 'none' for white")
    ap.add_argument("--out", default="")
    ap.add_argument("--work", default="")
    args = ap.parse_args()

    phrase_file = Path(args.phrases).resolve()
    phrases = load_phrases(phrase_file)
    if args.limit:
        phrases = phrases[: args.limit]
    audio_dir = Path(args.audio).resolve()
    bg_src = None if args.bg.lower() == "none" else Path(args.bg).resolve()
    if bg_src and not bg_src.exists():
        sys.exit(f"background photo not found: {bg_src}")
    on_photo = bg_src is not None

    out = (Path(args.out) if args.out
           else ROOT / "video-out" / f"{phrase_file.stem}.mp4").resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    work = (Path(args.work) if args.work
            else out.parent / f".work-{out.stem}{'-photo' if on_photo else ''}").resolve()
    layers, segs, clips = work / "layers", work / "audio", work / "clips"
    for d in (layers, segs, clips):
        d.mkdir(parents=True, exist_ok=True)

    bg_png = work / "bg.png"
    if on_photo:
        if not bg_png.exists() or bg_png.stat().st_mtime < bg_src.stat().st_mtime:
            cover(bg_src, bg_png)
        mv.TARGET_COLOR = IMG_TARGET_COLOR       # the sign-off card too
        print(f"over {bg_src.name}, white text")

    key = lambda p: p["id"]
    with_audio = {key(p): find_audio(audio_dir, p["n"]) for p in phrases}
    found = sum(1 for f in with_audio.values() if f)
    print(f"{phrase_file.name}: {len(phrases)} phrases, {found} with audio in {audio_dir}")
    if found < len(phrases):
        missing = [p["n"] for p in phrases if not with_audio[key(p)]]
        print(f"  no clip for {len(missing)} phrase(s): "
              + ", ".join(f"{n:02d}" for n in missing[:20])
              + (" ..." if len(missing) > 20 else "")
              + f"  (shown silently for {SILENT_HOLD}s per play)")

    # 1. text layers
    print("rendering text layers...")
    for p in phrases:
        t_png, e_png = layers / f"{key(p)}t.png", layers / f"{key(p)}e.png"
        if not (t_png.exists() and e_png.exists()):
            phrase_layers(p["target"], p["en"], t_png, e_png, on_photo)

    # 2. audio: one play of the phrase at speed, so the clip knows its length
    print(f"preparing audio (speed {args.speed}x)...")
    spoken = {}

    def one_play(p):
        src = with_audio[key(p)]
        if not src:
            spoken[key(p)] = SILENT_HOLD
            return
        play = segs / f"{key(p)}.wav"
        if not play.exists() or play.stat().st_mtime < src.stat().st_mtime:
            run([FFMPEG, "-y", "-i", str(src), "-af",
                 f"atempo={args.speed},aresample=48000",
                 "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(play)])
        spoken[key(p)] = duration(play)

    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(one_play, phrases))

    # 3. one clip per phrase
    print(f"encoding {len(phrases)} clips...")
    done = [0]

    def build_clip(p):
        clip = clips / f"{key(p)}.ts"
        tl = timeline(spoken[key(p)])
        stamp = clips / f"{key(p)}.json"
        want = json.dumps({"tl": tl, "speed": args.speed})
        if clip.exists() and stamp.exists() and stamp.read_text() == want:
            done[0] += 1
            return tl["total"]

        # u: time since the current slide-in began (the second play folds
        # onto the first). The sentence eases in from the right edge, rests
        # at centre, and after the first play eases out to the left.
        ease_in = f"{WIDTH}*pow(1-clip(ld(0)/{SLIDE_IN},0,1),4)"
        ease_out = (f"if(lt(t,{tl['replay']:.4f}),"
                    f"-{WIDTH}*pow(clip((ld(0)-{tl['out0']:.4f})/{SLIDE_OUT},0,1),3),0)")
        x = (f"st(0,if(lt(t,{tl['replay']:.4f}),t,t-{tl['replay']:.4f}));"
             f"{ease_in}+{ease_out}")
        shown = (f"enable='between(t,0,{tl['out_end']:.3f})"
                 f"+between(t,{tl['replay']:.3f},{tl['blank_at']:.3f})'")
        with_en = f"enable='between(t,{tl['en_at']:.3f},{tl['blank_at']:.3f})'"
        graph = (
            f"[0:v][1:v]overlay=x='{x}':y=0:{shown}[a];"
            f"[2:v]format=rgba,fade=t=in:st={tl['en_at']:.3f}:d={EN_FADE}:alpha=1[en];"
            f"[a][en]overlay=0:0:{with_en}[v]")

        play = segs / f"{key(p)}.wav"
        if with_audio[key(p)]:
            audio_in = ["-i", str(play), "-i", str(play)]
            lead1 = round(AUDIO_LEAD * 1000)
            lead2 = round((tl["replay"] + AUDIO_LEAD) * 1000)
            graph += (f";[3:a]adelay={lead1}:all=1[s1];[4:a]adelay={lead2}:all=1[s2];"
                      f"[s1][s2]amix=inputs=2:normalize=0,"
                      f"apad=whole_dur={tl['total']:.3f}[aud]")
        else:
            audio_in = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            graph += ";[3:a]anull[aud]"

        base = (["-loop", "1", "-i", str(bg_png)] if on_photo else
                ["-f", "lavfi", "-i",
                 f"color=c={BG}:s={WIDTH}x{HEIGHT}:r={FPS}:d={tl['total']:.3f}"])
        run([FFMPEG, "-y", *base,
             "-loop", "1", "-i", str(layers / f"{key(p)}t.png"),
             "-loop", "1", "-i", str(layers / f"{key(p)}e.png"),
             *audio_in,
             "-filter_complex", graph, "-map", "[v]", "-map", "[aud]",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
             "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS * 2),
             "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
             "-t", f"{tl['total']:.3f}", "-f", "mpegts", str(clip)])
        stamp.write_text(want)
        done[0] += 1
        if done[0] % 10 == 0:
            print(f"  {done[0]}/{len(phrases)}")
        return tl["total"]

    with ThreadPoolExecutor(args.jobs) as pool:
        totals = list(pool.map(build_clip, phrases))

    # 4. cards, then join
    entries = [clips / f"{key(p)}.ts" for p in phrases]
    if not args.no_cards:
        def card(png, clip, hold, fade):
            if on_photo:
                from PIL import Image
                shadowed(Image.open(png).convert("RGBA")).save(png)
                card_over_photo(bg_png, png, clip, hold, fade)
            else:
                mv.card_clip(png, clip, hold, fade)

        if mv.INTRO_IMAGE.exists():
            (intro_over_photo if on_photo else mv.intro_card)(work / "intro.png")
            card(work / "intro.png", clips / "intro.ts", mv.INTRO_HOLD, mv.INTRO_FADE)
            entries.insert(0, clips / "intro.ts")
        mv.outro_card(work / "outro.png", [mv.OUTRO_ASK, mv.OUTRO_LAST])
        card(work / "outro.png", clips / "outro.ts", mv.OUTRO_HOLD, mv.OUTRO_FADE)
        entries.append(clips / "outro.ts")

    print(f"joining {sum(totals) / 60:.1f} min of phrases...")
    clip_list = work / "clips.txt"
    clip_list.write_text("".join(f"file '{e}'\n" for e in entries))
    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(clip_list),
         "-c", "copy", "-movflags", "+faststart", str(out)])
    print(f"done: {out}  ({out.stat().st_size / 1e6:.1f} MB, {duration(out) / 60:.1f} min)")


if __name__ == "__main__":
    main()
