#!/usr/bin/env python3
"""When each word of a phrase is spoken, so the reveal can land with the voice.

`word_times` returns one (start, end) pair per word of the target sentence, in
the timebase of the source recording. It gets there in three steps:

1. **Speech bounds.** Frame energy against the clip's own peak says where the
   voice actually starts and stops. The recordings carry up to a third of a
   second of dead air at either end, which is what made the old reveal — spread
   evenly across the whole file — run ahead of the speaker.
2. **Word boundaries.** Whisper transcribes the clip with word timestamps. Its
   interior boundaries are good; its first and last are not, and it habitually
   reports the opening word as starting at exactly 0.
3. **Reconciling the two.** Whisper's words are matched against the sentence we
   already know, and its span is stretched onto the measured speech bounds. So
   the ends come from the energy, the middle from Whisper.

If Whisper is unavailable, step 2 is skipped and the speech bounds are divided
between the words by syllable count. That is far coarser, but it still beats
spreading the reveal across silence.
"""

import re
import subprocess
import unicodedata
from difflib import SequenceMatcher

SR = 16000              # what Whisper wants, and fine for measuring energy
FRAME = 0.01            # energy is measured over 10 ms frames
SPEECH_FLOOR = 0.02     # a frame under this share of the clip's peak is silence
PAD = 0.02              # a hair either side, so no consonant onset is clipped
MIN_WORD = 0.04         # no word may be given less time than this

_model = None


def decode(ffmpeg: str, src) -> "numpy.ndarray":
    """The clip as mono 16 kHz floats. Whisper shells out to its own `ffmpeg`,
    which is not on PATH here, so the decode is done up front and passed in."""
    import numpy as np

    raw = subprocess.run(
        [ffmpeg, "-v", "error", "-i", str(src), "-f", "s16le", "-ac", "1",
         "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def speech_bounds(audio):
    """First and last moment carrying voice, measured against the clip's peak.

    A share of the peak rather than a fixed dB floor, because the recordings are
    not levelled to each other.
    """
    import numpy as np

    step = int(SR * FRAME)
    frames = audio[: len(audio) // step * step].reshape(-1, step)
    energy = np.sqrt((frames ** 2).mean(axis=1))
    if not len(energy) or not energy.max():
        return 0.0, len(audio) / SR
    loud = np.flatnonzero(energy >= energy.max() * SPEECH_FLOOR)
    if not len(loud):
        return 0.0, len(audio) / SR
    return (max(0.0, loud[0] * FRAME - PAD),
            min(len(audio) / SR, (loud[-1] + 1) * FRAME + PAD))


def normalise(word: str) -> str:
    """Bare letters, so 'Dónde' and '¿donde' compare equal."""
    stripped = unicodedata.normalize("NFD", word.lower())
    return re.sub(r"[^a-z0-9]", "", stripped.encode("ascii", "ignore").decode())


def syllables(word: str) -> int:
    """Vowel groups — a rough stand-in for how long a word takes to say."""
    return max(1, len(re.findall(r"[aeiouy]+", normalise(word))))


def spread(words, start: float, end: float):
    """Divide a span between words in proportion to their syllables."""
    weights = [syllables(w) for w in words]
    total, at, out = sum(weights), start, []
    for weight in weights:
        step = (end - start) * weight / total
        out.append((at, at + step))
        at += step
    return out


def heard_words(audio, lang: str, model_name: str):
    """What Whisper hears, as (word, start, end). Empty if it is unavailable."""
    global _model
    try:
        import whisper
    except ImportError:
        return []
    if _model is None:
        _model = whisper.load_model(model_name)
    result = _model.transcribe(audio, language=lang, word_timestamps=True,
                               condition_on_previous_text=False, fp16=False)
    return [(w["word"], w["start"], w["end"])
            for seg in result["segments"] for w in seg.get("words", [])]


def stitch(words, heard, start: float, end: float):
    """Give every word of the sentence a span, using Whisper where it agrees.

    Whisper is transcribing freely, so it can drop, add or mangle a word. Its
    output is matched against the sentence we already have, the words it got
    right become anchors, and anything between two anchors is shared out by
    syllable count. That way one misheard word costs only its own timing.
    """
    matcher = SequenceMatcher(None, [normalise(w) for w in words],
                              [normalise(h) for h, _, _ in heard])
    times = [None] * len(words)
    for tag, i0, i1, j0, j1 in matcher.get_opcodes():
        if tag == "equal":
            for k in range(i1 - i0):
                times[i0 + k] = (heard[j0 + k][1], heard[j0 + k][2])

    anchored = [i for i, t in enumerate(times) if t]
    if not anchored:
        return spread(words, start, end)

    # fill each unanchored run from the gap its neighbours leave it
    for lo, hi in zip([-1] + anchored, anchored + [len(words)]):
        if hi - lo < 2:
            continue
        gap_start = times[lo][1] if lo >= 0 else times[anchored[0]][0] - 0.3
        gap_end = times[hi][0] if hi < len(words) else times[anchored[-1]][1] + 0.3
        for k, span in enumerate(spread(words[lo + 1:hi], gap_start, gap_end)):
            times[lo + 1 + k] = span

    # Whisper's own first and last boundaries are the ones it gets worst, so the
    # whole run is stretched onto the bounds the energy gave us
    heard_start, heard_end = times[0][0], times[-1][1]
    if heard_end - heard_start > 1e-3:
        scale = (end - start) / (heard_end - heard_start)
        times = [(start + (s - heard_start) * scale, start + (e - heard_start) * scale)
                 for s, e in times]
    return times


def tidy(times, start: float, end: float):
    """Monotonic, inside the speech bounds, and no word starved of time."""
    out, at = [], start
    for k, (_, word_end) in enumerate(times):
        remaining = len(times) - k - 1
        stop = min(max(word_end, at + MIN_WORD), end - remaining * MIN_WORD)
        out.append((at, stop))
        at = stop
    return out


def word_times(ffmpeg: str, src, target: str, lang: str, model_name: str):
    """The recording's true length, and one (start, end) per word of `target`.

    The length is the decoded length, not the container duration: an mp3 header
    overstates its own clip by the encoder's padding — by 5% on these — and the
    word times have to share a clock with the samples that reach the video.
    """
    words = target.split()
    audio = decode(ffmpeg, src)
    seconds = len(audio) / SR
    start, end = speech_bounds(audio)
    if end - start < len(words) * MIN_WORD:      # nothing usable to align to
        return seconds, spread(words, start, end)
    heard = heard_words(audio, lang, model_name)
    times = stitch(words, heard, start, end) if heard else spread(words, start, end)
    return seconds, tidy(times, start, end)
