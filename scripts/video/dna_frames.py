#!/usr/bin/env python3
"""Render the hand-drawn keyframes for the rare-DNA video.

Every frame is drawn from flat shapes with thick, deliberately wobbly outlines
and oversized Impact lettering, matching the channel's crude cartoon look.
Scenes are parameterised so Frame A/B/C of one beat share identical geometry
and only the animated element moves.

Usage:
  python3 scripts/video/dna_frames.py                 # -> output/dna-video/*.png
  python3 scripts/video/dna_frames.py --scale 2       # 3840x2160
"""

import argparse
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
OW = 11  # outline width

BLACK = "#080A08"
OFFWHITE = "#F7F6F0"
GREEN = "#146B32"
GREEN2 = "#20813D"
NAVY = "#101929"
BROWN = "#75482D"
OCHRE = "#A56E45"
GREY = "#A7AAA7"
GREY_DARK = "#5C5F5C"
YELLOW = "#FFD928"
ORANGE = "#F49A24"
RED = "#C94C3F"
BLUE = "#367AB5"
HAIR = "#E0A419"

IMPACT = "/System/Library/Fonts/Supplemental/Impact.ttf"
OUT = Path(__file__).resolve().parents[2] / "output" / "dna-video"


# ----------------------------------------------------------------- primitives

def wobble(points, amt, seed, subdiv=4):
    """Subdivide a polygon's edges and jitter them so it reads as hand-drawn."""
    rng = random.Random(seed)
    out = []
    n = len(points)
    for i in range(n):
        x0, y0 = points[i]
        x1, y1 = points[(i + 1) % n]
        for k in range(subdiv):
            t = k / subdiv
            x = x0 + (x1 - x0) * t + rng.uniform(-amt, amt)
            y = y0 + (y1 - y0) * t + rng.uniform(-amt, amt)
            out.append((x, y))
    return out


def ellipse_pts(cx, cy, rx, ry, seed, amt=None, n=48):
    rng = random.Random(seed)
    amt = amt if amt is not None else max(2, min(rx, ry) * 0.05)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((cx + math.cos(a) * rx + rng.uniform(-amt, amt),
                    cy + math.sin(a) * ry + rng.uniform(-amt, amt)))
    return pts


def shape(d, pts, fill, width=OW, outline=BLACK):
    """Filled polygon with a thick round-jointed outline."""
    d.polygon(pts, fill=fill)
    if outline:
        d.line(list(pts) + [pts[0], pts[1]], fill=outline, width=width, joint="curve")


def blob(d, cx, cy, rx, ry, fill, seed, width=OW, outline=BLACK, amt=None):
    shape(d, ellipse_pts(cx, cy, rx, ry, seed, amt), fill, width, outline)


def stroke(d, pts, width, color=BLACK):
    d.line(pts, fill=color, width=width, joint="curve")
    r = width / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=color)


def limb(d, pts, color, width):
    """A coloured thick line with a black outline (arm, handle, leg)."""
    stroke(d, pts, width + 2 * int(OW * 0.8), BLACK)
    stroke(d, pts, width, color)


def motion_lines(d, pts_pairs, width=None):
    for a, b in pts_pairs:
        stroke(d, [a, b], width or int(OW * 0.8))


def hook_text(img, text, cx, top, height, seed=1, spacing=0.02, squeeze=1.0, max_width=W * 0.94):
    """Oversized, tall, off-white Impact lettering with a thick black outline.

    Each letter is drawn separately, stretched tall and rotated a degree or two
    so the line looks hand-lettered rather than typeset.
    """
    rng = random.Random(seed)
    size = int(height * 0.78)
    font = ImageFont.truetype(IMPACT, size)
    sw = max(6, int(size * 0.075))
    glyphs = []
    for ch in text:
        if ch == " ":
            glyphs.append(None)
            continue
        l, t, r, b = font.getbbox(ch, stroke_width=sw)
        gw, gh = r - l + 2 * sw, b - t + 2 * sw
        g = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((-l + sw, -t + sw), ch, font=font, fill=OFFWHITE,
                               stroke_width=sw, stroke_fill=BLACK)
        g = g.resize((max(1, int(gw * 0.92 * squeeze)), int(gh * 1.22)), Image.LANCZOS)
        g = g.rotate(rng.uniform(-2.2, 2.2), expand=True, resample=Image.BICUBIC)
        glyphs.append(g)
    gap = int(height * spacing)
    space = int(height * 0.18)
    total = sum(space if g is None else g.width + gap for g in glyphs) - gap
    if total > max_width:
        f = max_width / total
        glyphs = [None if g is None else g.resize((max(1, int(g.width * f)), int(g.height * f)), Image.LANCZOS)
                  for g in glyphs]
        gap, space = int(gap * f), int(space * f)
        total = sum(space if g is None else g.width + gap for g in glyphs) - gap
    x = int(cx - total / 2)
    for g in glyphs:
        if g is None:
            x += space
            continue
        y = int(top + rng.uniform(-height * 0.02, height * 0.02))
        img.alpha_composite(g, (x, y))
        x += g.width + gap


def small_letters(d, box, cols, rows, seed, size, color=GREY, highlight=None):
    """A grid of rough A/C/G/T letters. highlight=(col,row) paints one yellow."""
    rng = random.Random(seed)
    font = ImageFont.truetype(IMPACT, size)
    x0, y0, x1, y1 = box
    cw, rh = (x1 - x0) / cols, (y1 - y0) / rows
    sw = max(2, size // 14)
    for r in range(rows):
        for c in range(cols):
            ch = rng.choice("ACGT")
            x = x0 + c * cw + cw * 0.18 + rng.uniform(-3, 3)
            y = y0 + r * rh + rh * 0.08 + rng.uniform(-3, 3)
            fill = YELLOW if highlight == (c, r) else color
            d.text((x, y), ch, font=font, fill=fill, stroke_width=sw, stroke_fill=BLACK)


def zoom(img, factor):
    if factor <= 1.0:
        return img
    w, h = img.size
    cw, ch = w / factor, h / factor
    box = ((w - cw) / 2, (h - ch) / 2, (w + cw) / 2, (h + ch) / 2)
    return img.crop(tuple(int(v) for v in box)).resize((w, h), Image.LANCZOS)


# ------------------------------------------------------------------ characters

def person(d, cx, ground, h, seed, skin=YELLOW, hair=HAIR, eyes="open",
           pupils=(0.0, 0.0), face=True, mouth=True, eye_fill=OFFWHITE,
           outline=BLACK, arms=(), sil=False, body=True):
    """A simple cartoon person standing on `ground`, `h` tall, centred on cx."""
    r = 0.21 * h
    hcy = ground - h + 0.23 * h
    # body
    body = [(cx - 0.19 * h, ground + 6), (cx - 0.19 * h, ground - 0.40 * h),
            (cx - 0.12 * h, ground - 0.56 * h), (cx + 0.12 * h, ground - 0.56 * h),
            (cx + 0.19 * h, ground - 0.40 * h), (cx + 0.19 * h, ground + 6)]
    if body:
        shape(d, wobble(body, h * 0.006, seed + 1), skin, outline=outline)
    for a in arms:
        limb(d, a, skin, int(0.085 * h)) if not sil else stroke(d, a, int(0.085 * h) + OW, BLACK)
    # head
    blob(d, cx, hcy, r, r * 1.05, skin, seed + 2, outline=outline)
    # hair: spiky cap over the top of the head
    rng = random.Random(seed + 3)
    pts = []
    for i in range(13):
        a = math.pi * (1.02 + i / 12 * 0.96)  # sweep across the top
        rad = r * (1.36 if i % 2 else 1.0) + rng.uniform(-r * 0.05, r * 0.05)
        pts.append((cx + math.cos(a) * rad, hcy + math.sin(a) * rad * 1.05 - r * 0.05))
    pts.append((cx + r * 0.85, hcy - r * 0.15))
    pts.append((cx - r * 0.85, hcy - r * 0.15))
    shape(d, pts, hair, outline=outline)
    if not face:
        return
    er = 0.075 * h
    for side in (-1, 1):
        ex, ey = cx + side * 0.085 * h, hcy - 0.02 * h
        if eyes == "closed":
            stroke(d, [(ex - er * 0.8, ey), (ex, ey + er * 0.35), (ex + er * 0.8, ey)],
                   int(OW * 0.6))
            continue
        if sil:
            # almond eyes for the dark reflection
            leaf = [(ex - er * 1.3, ey), (ex - er * 0.5, ey - er * 0.85),
                    (ex + er * 0.5, ey - er * 0.85), (ex + er * 1.3, ey),
                    (ex + er * 0.5, ey + er * 0.85), (ex - er * 0.5, ey + er * 0.85)]
            shape(d, wobble(leaf, 1.5, seed + 9 + side), eye_fill, width=int(OW * 0.5))
        else:
            blob(d, ex, ey, er, er, eye_fill, seed + 4 + side, width=int(OW * 0.6))
        pr = er * 0.3
        px, py = ex + pupils[0] * er * 0.55, ey + pupils[1] * er * 0.55
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=BLACK)
    if mouth and not sil:
        my = hcy + 0.13 * h
        stroke(d, [(cx - 0.05 * h, my), (cx + 0.05 * h, my + 2)], int(OW * 0.6))


# ---------------------------------------------------------------------- scenes

def canvas(color):
    img = Image.new("RGBA", (W, H), color)
    return img, ImageDraw.Draw(img)


def scene_mirror(frame):
    """0:00  NEVER SEEN — the reflection is not you."""
    img, d = canvas(NAVY)
    ground = H * 0.93
    ph = H * 0.52
    cx = W * 0.33
    pupils = {"A": (0.35, 0.05), "B": (1.0, 0.0), "C": (1.0, 0.0)}[frame]
    arms = []
    if frame == "C":
        arms = [[(cx + 0.14 * ph, ground - 0.40 * ph), (cx + 0.36 * ph, ground - 0.52 * ph)]]
    # mirror
    mx0, mx1 = W * 0.56, W * 0.80
    my0, my1 = H * 0.37, ground
    shape(d, wobble([(mx0 - 26, my0 - 26), (mx1 + 26, my0 - 26), (mx1 + 26, my1 + 6),
                     (mx0 - 26, my1 + 6)], 3, 41), BROWN)
    shape(d, wobble([(mx0, my0), (mx1, my0), (mx1, my1), (mx0, my1)], 2, 42), GREY)
    # reflection: solid black figure with yellow eyes
    rpup = {"A": (0.0, 0.0), "B": (-1.0, 0.0), "C": (-1.0, 0.0)}[frame]
    rarms = []
    if frame == "C":
        rcx = (mx0 + mx1) / 2
        rarms = [[(rcx - 0.14 * ph, my1 - 0.40 * ph), (rcx - 0.30 * ph, my1 - 0.66 * ph)]]
    person(d, (mx0 + mx1) / 2, my1 - 8, ph * 0.94, 7, skin=BLACK, hair=BLACK, eye_fill=YELLOW,
           pupils=rpup, sil=True, outline=BLACK, arms=rarms)
    if frame == "C":
        rcx = (mx0 + mx1) / 2
        motion_lines(d, [((rcx - 0.34 * ph, my1 - 0.74 * ph), (rcx - 0.37 * ph, my1 - 0.84 * ph)),
                         ((rcx - 0.27 * ph, my1 - 0.78 * ph), (rcx - 0.28 * ph, my1 - 0.88 * ph))])
    # frame edge over the reflection so it looks contained
    d.line(wobble([(mx0, my0), (mx1, my0), (mx1, my1), (mx0, my1)], 2, 42) + [(mx0, my0)],
           fill=BLACK, width=OW, joint="curve")
    # the person
    person(d, cx, ground, ph, 3, pupils=pupils, arms=arms)
    if frame == "A":
        hook_text(img, "NEVER SEEN", W / 2, H * 0.03, H * 0.28, seed=11)
    return zoom(img, {"A": 1.0, "B": 1.05, "C": 1.10}[frame])


def scene_book(frame):
    """0:04  3 BILLION LETTERS — a manual taller than the frame."""
    img, d = canvas(GREEN)
    ground = H * 0.90
    bx0, bx1 = W * 0.30, W * 0.70
    open_frac = {"A": 0.0, "B": 0.10, "C": 0.40}[frame]
    # inner page with letters (only visible where the cover has swung open)
    shape(d, wobble([(bx0, -60), (bx1, -60), (bx1, ground), (bx0, ground)], 3, 51), OFFWHITE)
    if open_frac > 0:
        small_letters(d, (bx0 + 30, 20, bx1 - 30, ground - 20), cols=12, rows=18,
                      seed=52, size=int(H * 0.045))
    # cover swinging open: right edge moves left, top corner tilts
    cx1 = bx1 - (bx1 - bx0) * open_frac
    cover = [(bx0, -60), (cx1, -60 + 30 * open_frac), (cx1, ground - 14 * open_frac), (bx0, ground)]
    shape(d, wobble(cover, 3, 53), GREY)
    # spine
    stroke(d, [(bx0 + 52, -40), (bx0 + 52, ground)], int(OW * 0.7))
    # ground line
    stroke(d, [(0, ground), (W, ground)], OW)
    # tiny person looking up
    pcx = W * 0.22 if frame != "B" else W * 0.19
    ph = H * 0.24
    person(d, pcx, ground, ph, 5, pupils=(0.45, -0.95))
    if frame == "B":
        motion_lines(d, [((pcx + 0.28 * ph, ground - 0.06 * ph), (pcx + 0.42 * ph, ground - 0.06 * ph)),
                         ((pcx + 0.30 * ph, ground - 0.16 * ph), (pcx + 0.40 * ph, ground - 0.18 * ph))])
    if frame == "A":
        hook_text(img, "3 BILLION", W * 0.5, H * 0.05, H * 0.27, seed=21)
        hook_text(img, "LETTERS", W * 0.5, H * 0.33, H * 0.27, seed=22)
    return zoom(img, {"A": 1.0, "B": 1.0, "C": 1.05}[frame])


def scene_letter(frame):
    """0:15  ONE LETTER — a single yellow letter in a wall of grey."""
    img, d = canvas(NAVY)
    cols, rows = 30, 14
    hl = (20, 8)
    small_letters(d, (0, -10, W, H + 10), cols, rows, seed=61, size=int(H * 0.062), highlight=hl,
                  color=GREY_DARK)
    cw, rh = W / cols, (H + 20) / rows
    lx, ly = hl[0] * cw + cw * 0.5, -10 + hl[1] * rh + rh * 0.55
    # person from behind, rising from the bottom edge
    ground = H + 0.16 * H
    ph = H * 0.50
    pcx = W * 0.40 if frame == "A" else W * 0.42
    person(d, pcx, ground, ph, 6, face=False)
    if frame != "A":
        # magnifying glass
        gr = H * 0.12
        gx, gy = (lx - gr * 0.9, ly + gr * 0.9) if frame == "B" else (lx, ly)
        hand = (pcx + 0.30 * ph, ground - 0.70 * ph)
        limb(d, [hand, (gx + gr * 0.55, gy + gr * 0.85)], BROWN, int(OW * 2.2))
        if frame == "C":
            # magnified patch of the wall inside the lens
            src = img.crop((int(gx - gr / 1.7), int(gy - gr / 1.7), int(gx + gr / 1.7), int(gy + gr / 1.7)))
            src = src.resize((int(gr * 2), int(gr * 2)), Image.LANCZOS)
            mask = Image.new("L", src.size, 0)
            ImageDraw.Draw(mask).ellipse([0, 0, src.width - 1, src.height - 1], fill=255)
            img.paste(src, (int(gx - gr), int(gy - gr)), mask)
            d = ImageDraw.Draw(img)
        else:
            blob(d, gx, gy, gr, gr, GREY, 62, outline=None)
        d.line(ellipse_pts(gx, gy, gr, gr, 63, amt=2) + ellipse_pts(gx, gy, gr, gr, 63, amt=2)[:2],
               fill=BLACK, width=int(OW * 1.6), joint="curve")
        limb(d, [hand, (pcx + 0.19 * ph, ground - 0.48 * ph)], YELLOW, int(0.085 * ph))
        blob(d, hand[0], hand[1], 0.07 * ph, 0.07 * ph, YELLOW, 64)
        if frame == "B":
            motion_lines(d, [((gx - gr * 1.25, gy - gr * 0.2), (gx - gr * 1.55, gy)),
                             ((gx - gr * 1.15, gy + gr * 0.4), (gx - gr * 1.5, gy + gr * 0.6))])
    if frame == "A":
        hook_text(img, "ONE LETTER", W / 2, H * 0.05, H * 0.32, seed=31)
    return zoom(img, {"A": 1.0, "B": 1.08, "C": 1.16}[frame])


def mallet(d, hx, hy, angle_deg, seed):
    """Mallet head centred at (hx,hy), handle going up-right at angle."""
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), -math.sin(a)          # along handle
    vx, vy = -uy, ux                              # across head
    hl, hw = H * 0.10, H * 0.19                   # half-length along handle, half-width across
    head = [(hx + ux * hl + vx * hw, hy + uy * hl + vy * hw), (hx - ux * hl + vx * hw, hy - uy * hl + vy * hw),
            (hx - ux * hl - vx * hw, hy - uy * hl - vy * hw), (hx + ux * hl - vx * hw, hy + uy * hl - vy * hw)]
    handle_end = (hx + ux * H * 0.72, hy + uy * H * 0.72)
    limb(d, [(hx, hy), handle_end], OCHRE, int(H * 0.035))
    shape(d, wobble(head, 3, seed), BROWN)
    # yellow hand and forearm exiting the frame
    hand = (hx + ux * H * 0.52, hy + uy * H * 0.52)
    limb(d, [hand, (hand[0] + ux * H * 0.5 + vx * H * 0.12, hand[1] + uy * H * 0.5 + vy * H * 0.12)],
         YELLOW, int(H * 0.075))
    blob(d, hand[0], hand[1], H * 0.06, H * 0.06, YELLOW, seed + 1)
    return head


def scene_bone(frame):
    """0:26  UNBREAKABLE? — a mallet frozen above a bone."""
    img, d = canvas(GREEN)
    ground = H * 0.86
    stroke(d, [(0, ground), (W, ground)], OW)
    # bone: rod plus four knobs, drawn as black union then off-white fill
    bx0, bx1, by = W * 0.30, W * 0.70, ground - H * 0.07
    rod_h, kr = H * 0.055, H * 0.055
    for color, pad in ((BLACK, OW), (OFFWHITE, 0)):
        d.rectangle([bx0, by - rod_h - pad, bx1, by + rod_h + pad], fill=color)
        for x in (bx0, bx1):
            for y in (by - rod_h * 0.9, by + rod_h * 0.9):
                d.ellipse([x - kr - pad, y - kr - pad, x + kr + pad, y + kr + pad], fill=color)
    hy = {"A": by - H * 0.36, "B": by - H * 0.285, "C": by - H * 0.42}[frame]
    hx = W * 0.66 if frame != "B" else W * 0.575
    head = mallet(d, hx, hy, {"A": 48, "B": 32, "C": 58}[frame], 71)
    if frame == "A":
        for i in range(3):
            r = H * (0.26 + i * 0.05)
            arc = [(hx - H * 0.05 + math.cos(math.radians(t)) * r, hy + H * 0.05 + math.sin(math.radians(t)) * r)
                   for t in range(150, 200, 6)]
            stroke(d, arc, int(OW * 0.7))
    if frame == "B":
        cx, cy = hx - H * 0.06, by - rod_h - 6
        for t in (195, 220, 245, 270):
            a = math.radians(t)
            stroke(d, [(cx + math.cos(a) * H * 0.17, cy + math.sin(a) * H * 0.17),
                       (cx + math.cos(a) * H * 0.27, cy + math.sin(a) * H * 0.27)], OW)
        for s, px in ((81, cx - H * 0.30), (82, cx + H * 0.34)):
            blob(d, px, by - rod_h - H * 0.05, H * 0.05, H * 0.035, OFFWHITE, s, width=int(OW * 0.7))
    if frame == "C":
        (p0, p1, p2, p3) = head
        mid = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        zig = [mid(p0, p1, 0.45), mid(p0, p2, 0.36), mid(p3, p1, 0.55), mid(p0, p2, 0.62), mid(p3, p2, 0.5)]
        stroke(d, zig, int(OW * 0.8))
        motion_lines(d, [((hx - W * 0.09, hy - H * 0.22), (hx - W * 0.10, hy - H * 0.30)),
                         ((hx - W * 0.03, hy - H * 0.25), (hx - W * 0.03, hy - H * 0.34))])
    if frame == "A":
        hook_text(img, "UNBREAKABLE?", W * 0.40, H * 0.05, H * 0.27, seed=41, squeeze=0.85, max_width=W * 0.66)
    if frame == "B":
        img = img.transform(img.size, Image.AFFINE, (1, 0, 0, 0, 1, -H * 0.03), fillcolor=GREEN)
    return img


def scene_sleep(frame):
    """0:30  4 HOURS — the only one awake, and not tired."""
    img, d = canvas(NAVY)
    floor = H * 0.92
    stroke(d, [(0, floor), (W, floor)], OW)
    n = 4
    bw = W * 0.19
    gap = (W - n * bw) / (n + 1)
    beds = [(gap + i * (bw + gap), gap + i * (bw + gap) + bw) for i in range(n)]
    bed_top = floor - H * 0.22
    for i, (x0, x1) in enumerate(beds):
        # frame + headboard
        shape(d, wobble([(x0, bed_top), (x1, bed_top), (x1, floor), (x0, floor)], 3, 90 + i), BROWN)
        shape(d, wobble([(x0, bed_top - H * 0.16), (x0 + W * 0.02, bed_top - H * 0.16),
                         (x0 + W * 0.02, floor), (x0, floor)], 2, 100 + i), BROWN)
        sleeper = (i != 1)
        if sleeper:
            # grey head on the pillow end, eyes closed
            hh = H * 0.22
            person(d, x0 + W * 0.06, bed_top - 12 + 0.77 * hh, hh, 110 + i, skin=GREY, hair=GREY_DARK,
                   eyes="closed", mouth=False, body=False)
        elif frame == "A":
            person(d, x0 + bw * 0.5, floor - H * 0.04, H * 0.46, 120, pupils=(0.0, 0.05))
        # blanket over the body (heaped at the foot once the character is up)
        if i == 1 and frame != "A":
            shape(d, wobble([(x0 + W * 0.015, bed_top + H * 0.06), (x0 + bw * 0.45, bed_top + 10),
                             (x0 + bw * 0.62, bed_top + H * 0.05), (x1 - 8, bed_top + H * 0.02),
                             (x1 - 8, floor - H * 0.06), (x0 + W * 0.015, floor - H * 0.06)], 5, 130 + i),
                  OFFWHITE)
        else:
            shape(d, wobble([(x0 + W * 0.015, bed_top + 10), (x1 - 8, bed_top + 10),
                             (x1 - 8, floor - H * 0.06), (x0 + W * 0.015, floor - H * 0.06)], 4, 130 + i),
                  OFFWHITE)
    x0, x1 = beds[1]
    if frame == "B":
        # sitting on the edge, looking off to the right
        person(d, x1 + W * 0.03, floor, H * 0.36, 120, pupils=(1.0, 0.0))
    if frame == "C":
        pcx = x1 + W * 0.04
        ph = H * 0.40
        arms = [[(pcx - 0.15 * ph, floor - 0.50 * ph), (pcx - 0.32 * ph, floor - 0.95 * ph)],
                [(pcx + 0.15 * ph, floor - 0.50 * ph), (pcx + 0.32 * ph, floor - 0.95 * ph)]]
        person(d, pcx, floor, ph, 120, pupils=(0.0, -0.2), arms=arms)
        # window with a crescent moon
        wx0, wy0, wx1, wy1 = W * 0.84, H * 0.16, W * 0.96, H * 0.42
        shape(d, wobble([(wx0, wy0), (wx1, wy0), (wx1, wy1), (wx0, wy1)], 3, 140), NAVY, outline=OFFWHITE)
        mcx, mcy, mr = (wx0 + wx1) / 2, (wy0 + wy1) / 2, H * 0.05
        blob(d, mcx, mcy, mr, mr, OFFWHITE, 141, outline=None)
        blob(d, mcx + mr * 0.55, mcy - mr * 0.25, mr * 0.85, mr * 0.85, NAVY, 142, outline=None)
    # wall clock reading 4:00
    ccx, ccy, cr = W * 0.5, H * 0.20 if frame == "A" else H * 0.22, H * 0.075
    if frame == "A":
        ccx = W * 0.90
    blob(d, ccx, ccy, cr, cr, OFFWHITE, 150)
    stroke(d, [(ccx, ccy), (ccx, ccy - cr * 0.75)], int(OW * 0.8))
    a = math.radians(120 - 90)
    stroke(d, [(ccx, ccy), (ccx + math.cos(a) * cr * 0.5, ccy + math.sin(a) * cr * 0.5)], int(OW * 0.9))
    if frame == "A":
        hook_text(img, "4 HOURS", W * 0.44, H * 0.05, H * 0.32, seed=51)
    return zoom(img, {"A": 1.0, "B": 1.0, "C": 1.05}[frame])


SCENES = [
    ("01_never_seen", scene_mirror),
    ("02_3_billion_letters", scene_book),
    ("03_one_letter", scene_letter),
    ("04_unbreakable", scene_bone),
    ("05_4_hours", scene_sleep),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=int, default=1, help="2 for 3840x2160")
    ap.add_argument("--only", help="render just this scene prefix, e.g. 03")
    args = ap.parse_args()
    out = OUT / "4k" if args.scale > 1 else OUT
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in SCENES:
        if args.only and not name.startswith(args.only):
            continue
        for frame in "ABC":
            img = fn(frame).convert("RGB")
            if args.scale > 1:
                img = img.resize((W * args.scale, H * args.scale), Image.LANCZOS)
            path = out / f"{name}_{frame}.png"
            img.save(path)
            print(path)


if __name__ == "__main__":
    main()
