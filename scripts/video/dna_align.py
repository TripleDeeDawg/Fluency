#!/usr/bin/env python3
"""Snap every image cut to the moment its trigger word is spoken.

The transcript's timestamps are rounded to the second and drift from the
recording, and most images now cut in mid-sentence. This transcribes Vid.wav
with Whisper word timestamps (cached in the work directory), lines the
transcript's words up with Whisper's, and reads off when each beat's trigger
word starts. Words Whisper misheard are placed between their neighbours.

Writes video-out/.dna-work/timing.json for dna_build.py:
  {"002_000_version": {"start": 1.06, "time": "0:00", "trigger": "version"}, ...}
and video-out/.dna-work/transcript-words.txt, the transcript with a time after
every word, for checking by eye.

Usage:
  python3 scripts/video/dna_align.py                  # align (transcribes on first run)
  python3 scripts/video/dna_align.py --retranscribe   # redo the Whisper pass
  python3 scripts/video/dna_align.py --model small    # a better Whisper model (needs a download)
"""

import argparse
import bisect
import difflib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dna_prompts import SENTENCES, beats, norm_token, tokens, trigger_index  # noqa: E402

AUDIO = ROOT / "video-out" / "Assets" / "Vid.wav"
WORK = ROOT / "video-out" / ".dna-work"
WORDS = WORK / "words.json"
TIMING = WORK / "timing.json"
WORD_REPORT = WORK / "transcript-words.txt"
MIN_GAP = 0.3   # seconds; a cut never lands on top of the previous one

FFMPEG = str(Path.home() / ".cache" / "lingo-video-tools" / "node_modules" / "ffmpeg-static" / "ffmpeg")


def decode_audio():
    """16 kHz mono float32 samples via the bundled ffmpeg (Whisper expects ffmpeg on PATH otherwise)."""
    import subprocess
    import numpy as np
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", str(AUDIO), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def transcribe(model_name):
    import whisper
    model = whisper.load_model(model_name)
    result = model.transcribe(decode_audio(), word_timestamps=True, fp16=False, language="en")
    words = []
    for seg in result["segments"]:
        for w in seg.get("words", []):
            words.append({"w": w["word"].strip(), "s": float(w["start"]), "e": float(w["end"])})
    WORK.mkdir(parents=True, exist_ok=True)
    WORDS.write_text(json.dumps(words))
    return words


def word_times(words):
    """{time: [(token, start, heard)]} for every transcript line: each word's start in the audio.

    Transcript tokens are matched to Whisper's as two sequences; matched words take Whisper's time
    (heard=True), the rest are spread evenly between the nearest matched neighbours."""
    flat = [(time, tok) for time, sentence in SENTENCES for tok in tokens(sentence)]
    heard = [norm_token(w["w"]) for w in words]
    sm = difflib.SequenceMatcher(None, [t for _, t in flat], heard, autojunk=False)
    starts = [None] * len(flat)
    for a, b, size in sm.get_matching_blocks():
        for k in range(size):
            starts[a + k] = words[b + k]["s"]
    known = [i for i, s in enumerate(starts) if s is not None]
    if not known:
        sys.exit("no transcript words matched the audio; is Vid.wav the right recording?")
    out = {}
    for i, (time, tok) in enumerate(flat):
        s, was_heard = starts[i], starts[i] is not None
        if s is None:
            j = bisect.bisect_left(known, i)
            lo = known[j - 1] if j > 0 else None
            hi = known[j] if j < len(known) else None
            if lo is not None and hi is not None:
                s = starts[lo] + (starts[hi] - starts[lo]) * (i - lo) / (hi - lo)
            elif lo is not None:
                s = starts[lo] + 0.3 * (i - lo)
            else:
                s = max(0.0, starts[hi] - 0.3 * (hi - i))
        out.setdefault(time, []).append((tok, s, was_heard))
    matched = len(known) / len(flat)
    print(f"{len(words)} words heard, {matched:.0%} of the transcript matched", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--retranscribe", action="store_true")
    ap.add_argument("--model", default="base", help="Whisper model (default base)")
    args = ap.parse_args()
    if WORDS.exists() and not args.retranscribe:
        words = json.loads(WORDS.read_text())
    else:
        print(f"transcribing with Whisper ({args.model})...", flush=True)
        words = transcribe(args.model)

    times = word_times(words)
    WORD_REPORT.write_text("\n".join(
        f"{time:>5}  " + " ".join(f"{tok}[{s:.2f}{'' if heard else '?'}]" for tok, s, heard in times[time])
        for time, _ in SENTENCES) + "\n")

    timing, report = {}, []
    prev = -1.0
    for b in beats():
        k = trigger_index(b["time"], b["trigger"])
        tok, start, heard = times[b["time"]][k]
        note = "" if heard else "  (word not heard: placed between its neighbours)"
        if start < prev + MIN_GAP:
            note += f"  (pushed {prev + MIN_GAP - start:.2f}s to clear the previous cut)"
            start = prev + MIN_GAP
        timing[b["name"]] = {"start": round(start, 3), "time": b["time"], "trigger": b["trigger"]}
        report.append(f"{b['n']}  {b['time']:>5}  {start:7.2f}  {b['trigger'] or '(start)':<22} "
                      f"{start - b['estimate']:+.2f}s vs guess{note}")
        prev = start
    WORK.mkdir(parents=True, exist_ok=True)
    TIMING.write_text(json.dumps(timing, indent=1))
    print("\n".join(report))
    print(f"wrote {TIMING} ({len(timing)} cuts) and {WORD_REPORT}")


if __name__ == "__main__":
    main()
