#!/usr/bin/env python3
"""Render a 9:16 TikTok "say it in Spanish" quiz clip for one phrase.

Per phrase, on a deep red screen in TikTok Sans, everything centred:

1. the flag, the English sentence and the picture pop in; the English is read
   aloud
2. a ring counts down from 3 while the viewer tries to answer
3. the ring gives way to a gold pill with the target-language sentence (and an
   optional pronunciation line), and the recording plays twice

Usage:
  python3 scripts/video/make_tiktok_quiz.py \
    --en "I take the train." --target "Tomo el tren." --ipa "/ˈto.mo el ˈtɾen/" \
    --image output/tiktok-test/train.png --flag output/tiktok-test/flag-es.png \
    --en-audio output/tiktok-test/en.wav \
    --target-audio public/audio/es-ES/221_6370_1774962724588.mp3 \
    --out output/tiktok-test/tomo-el-tren.mp4
"""

from __future__ import annotations

import argparse
import math
import re
import subprocess
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
TOOLS = Path.home() / ".cache/lingo-video-tools/node_modules"
FFMPEG = TOOLS / "ffmpeg-static/ffmpeg"
FONT = ROOT / "scripts/video/fonts/TikTokSans.ttf"
IPA_FALLBACK = Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf")

W, H, FPS = 1080, 1920, 30
BG = (46, 0, 6)
GLOW = (92, 10, 22)
WHITE = (255, 255, 255)
GOLD = (247, 201, 72)
IPA_COLOR = (255, 214, 206)
TRACK = (255, 255, 255, 40)

# Vertical centres of each element. The block sits in the middle of the frame,
# clear of TikTok's caption area at the bottom and its buttons on the right.
FLAG_Y, EN_Y, IMAGE_Y, ANSWER_Y = 360, 580, 1000, 1450
FLAG_W = 210
IMAGE_BOX = (620, 580)
STICKER_BORDER = 16   # white rim around doodles cut from a white page
PILL_MAX_W = 900
RING_R, RING_STROKE = 118, 16

# Timeline, in seconds.
POP = 0.45            # intro pop-in
EN_AT = 0.5           # English voice starts
COUNT_GAP = 0.25      # after the English voice, before the countdown
COUNT = 3.0
REVEAL = 0.35         # pill pop-in
TARGET_LEAD = 0.15    # reveal -> target voice
REPLAY_GAP = 0.9
HOLD_AFTER = 1.2


def font(size: int, weight: str = "Bold") -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT), size)
    f.set_variation_by_name(weight)
    return f


def ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    return 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def audio_length(path: Path) -> float:
    out = subprocess.run([str(FFMPEG), "-hide_banner", "-i", str(path), "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    times = re.findall(r"time=(\d+):(\d+):([\d.]+)", out)
    h, m, s = times[-1]
    return int(h) * 3600 + int(m) * 60 + float(s)


def text_sprite(text: str, f: ImageFont.FreeTypeFont, fill, max_w: int, shadow=True) -> Image.Image:
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    words, lines, line = text.split(), [], ""
    for w in words:
        cand = f"{line} {w}".strip()
        if probe.textlength(cand, font=f) <= max_w or not line:
            line = cand
        else:
            lines.append(line)
            line = w
    lines.append(line)
    asc, desc = f.getmetrics()
    lh = int((asc + desc) * 1.08)
    width = int(max(probe.textlength(l, font=f) for l in lines)) + 40
    img = Image.new("RGBA", (width, lh * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        x = (width - probe.textlength(l, font=f)) / 2
        d.text((x, 20 + i * lh), l, font=f, fill=fill)
    if not shadow:
        return img
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.putalpha(img.getchannel("A").point(lambda a: a * 0.45))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (0, 6))
    out.alpha_composite(img)
    return out


def flag_sprite(path: Path) -> Image.Image:
    flag = Image.open(path).convert("RGBA")
    flag = flag.resize((FLAG_W, round(FLAG_W * flag.height / flag.width)), Image.LANCZOS)
    mask = Image.new("L", (flag.width * 4, flag.height * 4), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *mask.size), radius=14 * 4, fill=255)
    flag.putalpha(mask.resize(flag.size, Image.LANCZOS))
    pad = 30
    out = Image.new("RGBA", (flag.width + pad * 2, flag.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 150), (pad, pad + 8), flag.getchannel("A"))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    out.alpha_composite(flag, (pad, pad))
    return out


def sticker(img: Image.Image) -> Image.Image:
    """Cut a doodle on white out of its page and give it a white sticker border.

    Only the white connected to the page edge is removed, so the doodle's own
    white fills stay and its black outline still reads on the dark background.
    """
    rgb = img.convert("RGB")
    ink = rgb.convert("L").point(lambda v: 255 if v < 232 else 0).getbbox()
    rgb = rgb.crop(ink)
    s = min(IMAGE_BOX[0] / rgb.width, IMAGE_BOX[1] / rgb.height)
    rgb = rgb.resize((round(rgb.width * s), round(rgb.height * s)), Image.LANCZOS)
    border = STICKER_BORDER
    page = Image.new("RGB", (rgb.width + border * 4, rgb.height + border * 4), WHITE)
    page.paste(rgb, (border * 2, border * 2))
    light = page.convert("L").point(lambda v: 255 if v > 232 else 0)
    ImageDraw.floodfill(light, (0, 0), 128)
    shape = light.point(lambda v: 0 if v == 128 else 255)
    shape = shape.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))  # close pinholes
    edge = shape.filter(ImageFilter.MaxFilter(border * 2 + 1)).filter(ImageFilter.GaussianBlur(2))
    out = Image.new("RGBA", page.size, (0, 0, 0, 0))
    out.paste(WHITE + (255,), (0, 0), edge)
    art = page.convert("RGBA")
    art.putalpha(shape.filter(ImageFilter.GaussianBlur(0.8)))
    out.alpha_composite(art)
    return out.crop(out.getbbox())


def picture_sprite(path: Path) -> Image.Image:
    img = Image.open(path)
    if img.mode in ("RGBA", "LA") and img.getchannel("A").getextrema()[0] < 250:
        img = img.convert("RGBA")
        # shave the edge so cut-outs don't carry a fringe of their old background
        img.putalpha(img.getchannel("A").filter(ImageFilter.MinFilter(7)).filter(ImageFilter.GaussianBlur(1.2)))
        img = img.crop(img.getbbox())
        s = min(IMAGE_BOX[0] / img.width, IMAGE_BOX[1] / img.height)
        img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    else:
        img = sticker(img)
    pad = 60
    out = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 170), (pad, pad + 24), img.getchannel("A"))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22)))
    out.alpha_composite(img, (pad, pad))
    return out


def pill_sprite(text: str) -> Image.Image:
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    px, py = 64, 34
    for size in range(112, 60, -4):  # shrink long phrases to keep a side margin
        f = font(size, "ExtraBold")
        l, t, r, b = probe.textbbox((0, 0), text, font=f)
        if r - l + px * 2 <= PILL_MAX_W:
            break
    w, h = int(r - l) + px * 2, int(b - t) + py * 2
    pad = 30
    k = 4
    big = Image.new("RGBA", ((w + pad * 2) * k, (h + pad * 2) * k), (0, 0, 0, 0))
    ImageDraw.Draw(big).rounded_rectangle((pad * k, pad * k, (pad + w) * k, (pad + h) * k),
                                          radius=30 * k, fill=GOLD)
    body = big.resize((w + pad * 2, h + pad * 2), Image.LANCZOS)
    out = Image.new("RGBA", body.size, (0, 0, 0, 0))
    sh = Image.new("RGBA", body.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 160), (0, 10), body.getchannel("A"))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    out.alpha_composite(body)
    ImageDraw.Draw(out).text((pad + px - l, pad + py - t), text, font=f, fill=BG)
    return out


def ipa_sprite(text: str) -> Image.Image:
    f = font(58, "SemiBold")
    cmap = TTFont(str(FONT)).getBestCmap()
    if any(ord(ch) not in cmap for ch in text) and IPA_FALLBACK.exists():
        f = ImageFont.truetype(str(IPA_FALLBACK), 58)
    return text_sprite(text, f, IPA_COLOR, 900, shadow=False)


def ring_sprite(progress: float, number: int) -> Image.Image:
    k = 3
    size = (RING_R + RING_STROKE) * 2 + 8
    big = Image.new("RGBA", (size * k, size * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    c = size * k / 2
    r = RING_R * k
    box = (c - r, c - r, c + r, c + r)
    d.ellipse(box, outline=TRACK, width=RING_STROKE * k)
    if progress > 0:
        d.arc(box, -90, -90 + 360 * progress, fill=GOLD, width=RING_STROKE * k)
        # round caps
        for ang in (-90, -90 + 360 * progress):
            a = math.radians(ang)
            x, y = c + (r - RING_STROKE * k / 2) * math.cos(a), c + (r - RING_STROKE * k / 2) * math.sin(a)
            e = RING_STROKE * k / 2
            d.ellipse((x - e, y - e, x + e, y + e), fill=GOLD)
    img = big.resize((size, size), Image.LANCZOS)
    f = font(124, "Bold")
    dd = ImageDraw.Draw(img)
    dd.text((size / 2, size / 2), str(number), font=f, fill=WHITE, anchor="mm")
    return img


def place(frame: Image.Image, sprite: Image.Image, cy: int, scale: float = 1.0, alpha: float = 1.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    s = sprite
    if abs(scale - 1) > 1e-3:
        s = s.resize((max(1, round(s.width * scale)), max(1, round(s.height * scale))), Image.BICUBIC)
    if alpha < 1:
        s = s.copy()
        s.putalpha(s.getchannel("A").point(lambda a: int(a * alpha)))
    frame.alpha_composite(s, ((W - s.width) // 2, cy - s.height // 2))


def background() -> Image.Image:
    bg = Image.new("RGBA", (W, H), BG + (255,))
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((W / 2 - 480, IMAGE_Y - 420, W / 2 + 480, IMAGE_Y + 420), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(160)).point(lambda a: int(a * 0.8))
    bg.paste(GLOW + (255,), (0, 0), glow)
    return bg


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--en", required=True)
    ap.add_argument("--target", required=True)
    ap.add_argument("--ipa", default="")
    ap.add_argument("--image", type=Path, required=True)
    ap.add_argument("--flag", type=Path, required=True)
    ap.add_argument("--en-audio", type=Path, required=True)
    ap.add_argument("--target-audio", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    en_len = audio_length(args.en_audio)
    tg_len = audio_length(args.target_audio)
    count_at = EN_AT + en_len + COUNT_GAP
    reveal_at = count_at + COUNT
    tg1 = reveal_at + TARGET_LEAD
    tg2 = tg1 + tg_len + REPLAY_GAP
    total = tg2 + tg_len + HOLD_AFTER

    bg = background()
    flag = flag_sprite(args.flag)
    en = text_sprite(args.en, font(92, "Bold"), WHITE, 900)
    pic = picture_sprite(args.image)
    pill = pill_sprite(args.target)
    ipa = ipa_sprite(args.ipa) if args.ipa else None
    rings: dict[tuple[int, int], Image.Image] = {}

    args.out.parent.mkdir(parents=True, exist_ok=True)
    video_only = args.out.with_suffix(".video.mp4")
    enc = subprocess.Popen(
        [str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
         "-crf", "18", "-pix_fmt", "yuv420p", str(video_only)],
        stdin=subprocess.PIPE)

    for i in range(math.ceil(total * FPS)):
        t = i / FPS
        frame = bg.copy()
        # intro: staggered pop-in
        for sprite, cy, delay in ((flag, FLAG_Y, 0.0), (en, EN_Y, 0.08), (pic, IMAGE_Y, 0.16)):
            p = (t - delay) / POP
            place(frame, sprite, cy, 0.6 + 0.4 * ease_out_back(p), ease_out(p * 1.6))
        # countdown ring
        if t < reveal_at + 0.2:
            p_in = (t - 0.24) / POP
            left = max(0.0, min(COUNT, reveal_at - t))
            num = max(1, math.ceil(left)) if t >= count_at else 3
            prog = left / COUNT
            key = (round(prog * 240), num)
            if key not in rings:
                rings[key] = ring_sprite(key[0] / 240, num)
            out = (t - reveal_at) / 0.2
            scale = (0.6 + 0.4 * ease_out_back(p_in)) * (1 - 0.4 * ease_out(out))
            place(frame, rings[key], ANSWER_Y, scale, ease_out(p_in * 1.6) * (1 - ease_out(out)))
        # answer
        if t >= reveal_at:
            p = (t - reveal_at) / REVEAL
            pulse = 0.0
            for start in (tg1, tg2):
                q = (t - start) / 0.3
                if 0 <= q <= 1:
                    pulse = 0.05 * math.sin(math.pi * q)
            place(frame, pill, ANSWER_Y, 0.5 + 0.5 * ease_out_back(p) + pulse, ease_out(p * 2))
            if ipa is not None:
                q = (t - reveal_at - 0.15) / 0.35
                place(frame, ipa, ANSWER_Y + pill.height // 2 + 40, 1.0, ease_out(q))
        enc.stdin.write(frame.convert("RGB").tobytes())
    enc.stdin.close()
    enc.wait()

    ms = lambda s: int(s * 1000)  # noqa: E731
    subprocess.run(
        [str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_only),
         "-i", str(args.en_audio), "-i", str(args.target_audio), "-i", str(args.target_audio),
         "-filter_complex",
         f"[1:a]aresample=48000,adelay={ms(EN_AT)}:all=1[a1];"
         f"[2:a]aresample=48000,adelay={ms(tg1)}:all=1[a2];"
         f"[3:a]aresample=48000,adelay={ms(tg2)}:all=1[a3];"
         f"[a1][a2][a3]amix=inputs=3:normalize=0,apad[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-shortest", str(args.out)],
        check=True)
    video_only.unlink()
    print(f"{args.out}  {total:.1f}s")


if __name__ == "__main__":
    main()
