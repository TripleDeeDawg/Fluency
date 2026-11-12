#!/usr/bin/env python3
"""Cut one continuous recording of a phrase list into numbered clips.

The voice reads every phrase of the list in order with a pause between them.
Whisper (word timestamps) says where each phrase's words are spoken; the
silences ffmpeg finds between them say where to cut. Writes 01.wav, 02.wav ...
beside the recording, ready for make_slide_video.py.

  python3 scripts/video/split_recording.py video-out/Assets/flirt-audio/source.mp3 \
      --phrases scripts/video/flirt_phrases.txt
"""
import argparse, difflib, json, re, subprocess, sys, unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import align
from make_video import FFMPEG, ROOT
from make_slide_video import load_phrases

PAD_BEFORE, PAD_AFTER = 0.08, 0.15     # room kept around the voice inside each cut
SILENCE = "-35dB", 0.25                # threshold and minimum length of a gap


def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    w = "".join(c for c in w if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ]", "", w)


def silences(src):
    out = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", str(src), "-af",
                          f"silencedetect=n={SILENCE[0]}:d={SILENCE[1]}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    starts = [float(m) for m in re.findall(r"silence_start: ([\d.]+)", out)]
    ends = [float(m) for m in re.findall(r"silence_end: ([\d.]+)", out)]
    return list(zip(starts, ends))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("recording")
    ap.add_argument("--phrases", required=True)
    ap.add_argument("--model", default="base")
    ap.add_argument("--words-json", default="", help="reuse a saved Whisper word list")
    args = ap.parse_args()
    src = Path(args.recording).resolve()
    phrases = load_phrases(Path(args.phrases))

    if args.words_json:
        words = json.loads(Path(args.words_json).read_text())
    else:
        import whisper
        audio = align.decode(FFMPEG, src)
        r = whisper.load_model(args.model).transcribe(audio, language="es",
                                                     word_timestamps=True, fp16=False)
        words = [{"w": w["word"].strip(), "s": w["start"], "e": w["end"]}
                 for seg in r["segments"] for w in seg.get("words", [])]
    heard = [norm(w["w"]) for w in words]
    wanted, owner = [], []
    for p in phrases:
        for w in p["target"].split():
            wanted.append(norm(w)); owner.append(p["n"])

    # which heard word belongs to which phrase: matched runs anchor, and the
    # unmatched words in between are handed to whichever phrase is open
    heard_owner = [None] * len(heard)
    sm = difflib.SequenceMatcher(a=wanted, b=heard, autojunk=False)
    blocks = sm.get_matching_blocks()          # ends with a zero-length sentinel
    for a, b, n in blocks:
        for k in range(n):
            heard_owner[b + k] = owner[a + k]
    # words Whisper misheard sit between two matched runs; they belong to the
    # phrases whose words went unmatched in the same span, shared out in order
    pa, pb = 0, 0
    for a, b, n in blocks:
        w_gap, h_gap = range(pa, a), range(pb, b)
        for j, i in enumerate(h_gap):
            if w_gap:
                heard_owner[i] = owner[w_gap[min(len(w_gap) - 1,
                                                 j * len(w_gap) // len(h_gap))]]
            elif i > 0:
                heard_owner[i] = heard_owner[i - 1]
        pa, pb = a + n, b + n

    bounds = {}
    for i, w in enumerate(words):
        n = heard_owner[i]
        if n is None:
            continue
        s, e = bounds.get(n, (w["s"], w["e"]))
        bounds[n] = (min(s, w["s"]), max(e, w["e"]))
    missing = [p["n"] for p in phrases if p["n"] not in bounds]
    if missing:
        sys.exit(f"no words heard for phrase(s): {missing}")

    total = align.decode(FFMPEG, src).shape[0] / 16000
    gaps = silences(src)
    cuts = [0.0]
    problems = []
    for p, q in zip(phrases, phrases[1:]):
        end, start = bounds[p["n"]][1], bounds[q["n"]][0]
        if start < end:
            problems.append(f"{p['n']:02d}->{q['n']:02d} overlap ({end:.2f} > {start:.2f})")
            cuts.append((end + start) / 2); continue
        # the real gap: the silence nearest the seam Whisper points at
        seam = (end + start) / 2
        near = [g for g in gaps if abs((g[0] + g[1]) / 2 - seam) <= 0.7]
        if near:
            g = min(near, key=lambda g: abs((g[0] + g[1]) / 2 - seam))
            cuts.append((g[0] + g[1]) / 2)
        else:
            problems.append(f"{p['n']:02d}->{q['n']:02d} no silence near {seam:.2f}")
            cuts.append(seam)
    cuts.append(total)

    out_dir = src.parent
    for p, a, b in zip(phrases, cuts, cuts[1:]):
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(src), "-ss", f"{a:.3f}",
                        "-to", f"{b:.3f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
                        str(out_dir / f"{p['n']:02d}.wav")], check=True)
        s, e = bounds[p["n"]]
        heard_text = " ".join(w["w"] for i, w in enumerate(words) if heard_owner[i] == p["n"])
        print(f"{p['n']:02d}  {a:6.2f}-{b:6.2f}  voice {s:6.2f}-{e:6.2f}  {p['target']}"
              + ("" if norm(heard_text) == norm(p["target"].replace(" ", "")) else f"   heard: {heard_text}"))
    print(f"{len(phrases)} clips in {out_dir}")
    if problems:
        print("CHECK:\n  " + "\n  ".join(problems))
        sys.exit(1)


if __name__ == "__main__":
    main()
