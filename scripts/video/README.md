# Pronunciation videos

Renders a YouTube-ready 1080p video from any island in `public/content/<lang>.json`.

Per phrase, on a white screen in Nunito (the app's font):

1. the **target-language** sentence — large, regular weight, black — fades in
   from left to right in step with its audio, which plays slowed to 0.85x
   (pitch preserved)
2. 1.5 s after that audio ends, it plays again and the sentence wipes in the
   same way a second time
3. 0.15 s later the **English** translation appears underneath, small and grey,
   together with the phrase's hint sketch above the sentence
4. all three hold for 3 s, the screen goes blank for 0.8 s, then the next phrase

A wrapped sentence reveals **one line at a time**: each line wipes across its
own band, so finished lines stay put while the next one comes in.

## Timing the reveal to the voice

The reveal front is paced word by word, not spread evenly across the clip. Each
word of the sentence is given a start and an end, and the wipe travels in a
straight line between them — so the last letter of every word is uncovered at
the moment the speaker finishes saying it, to within about 20 ms.

`align.py` works those times out, in three steps:

1. **Speech bounds** from frame energy against the clip's own peak. This is the
   step that mattered most: the recordings carry up to a third of a second of
   dead air, and the reveal used to be spread across the whole file, silence
   included, so it ran ahead of the speaker from the first word.
2. **Word boundaries** from Whisper's word timestamps.
3. **Reconciling the two.** Whisper's words are matched against the sentence we
   already have — words it got right become anchors, and anything between two
   anchors is shared out by syllable count, so one misheard word costs only its
   own timing. Its run is then stretched onto the bounds from step 1, because
   Whisper's first and last boundaries are the ones it gets worst; it routinely
   reports the opening word as starting at exactly 0.

Times are cached per phrase in `times.json` in the work directory, so the pass
runs once (about a second a phrase) and re-renders are free. Re-word a phrase
and only that phrase is re-aligned.

`--align off` falls back to the old even spread, and Whisper being unavailable
falls back to dividing the measured speech by syllable count — coarser, but
still clear of the silence. `--whisper-model` picks the model (`base` by
default); it needs `openai-whisper` and its weights already cached, since it is
never downloaded on demand.

Lengths come from the **decoded** audio, never the container: these mp3 headers
overstate their own clips by about 5%, and the reveal has to share a clock with
the samples that actually reach the video.

## One-time setup

```sh
npm install --prefix ~/.cache/lingo-video-tools ffmpeg-static ffprobe-static
```

They live outside the repo on purpose — an `npm install` in the project prunes
packages that aren't in `package.json`, which would delete them.

Python needs Pillow (`python3 -m pip install pillow`). Aligning the reveal to
the voice also needs `openai-whisper` (which brings numpy and torch); without
it the render still works, on the coarser fallback described below.

## Render

```sh
# the whole island -> video-out/es-hl-356.mp4
python3 scripts/video/make_video.py --lang es --island hl-356

# a short preview to check the look
python3 scripts/video/make_video.py --lang es --island hl-356 --limit 3 \
  --out video-out/preview.mp4 --work video-out/.preview
```

## Order

Phrases play easiest first: `--order difficulty` (the default) scores each one
on length, average word length and how many long words it carries, then splits
the island into three even tiers — Easy, Medium, Hard — and plays them in
blocks. The run writes `<output>.chapters.txt` with the timestamp each tier
starts at, ready to paste into the YouTube description. `--order source` keeps
the island's own order.

Everything is cached per phrase id rather than per position, so re-ordering
re-joins the existing clips instead of re-encoding them.

## Splitting into episodes

`--parts 5` also writes five evenly balanced `-part1..5.mp4` files beside the
full render — about ten and a half minutes each for a 300-phrase island. Cuts
land only between phrases, never inside one, and because the order is by
difficulty part 1 is the easiest phrases and part 5 the hardest.

Every part is topped and tailed with a silent card:

* it opens on `scripts/images/subscribe-button-bell.png` — the subscribe button
  and notification bell — centred on white for 3.5 s
* it closes for 6 s on two lines in the same font as the phrases: "Comment what
  languages you want next." and, under it, a pointer to the next episode —
  "Subscribe for Part 2" on part 1, "Subscribe for Part 3" on part 2, and so on.
  The final part has nothing to point at, so it falls back to `OUTRO_LAST`,
  "Subscribe and follow for more".

Both cards fade up out of the white and settle back into it rather than cutting.
The phrases already start and end on a blank screen, so the fade joins the card
to the body of the video with no visible seam. The sign-off shrinks its type
until both lines fit on a row of their own, so re-wording either one is safe.

Wording, size and pacing are `INTRO_IMAGE`, `INTRO_H`, `INTRO_HOLD`,
`INTRO_FADE`, `OUTRO_ASK`, `OUTRO_NEXT`, `OUTRO_LAST`, `OUTRO_GAP`,
`OUTRO_HOLD` and `OUTRO_FADE`. The cards are re-encoded on every run, so a
change to any of them shows up on the next render without clearing the work
directory.

## Hint sketches

`sketch_prompts.py` holds one image prompt per phrase — a single doodle that
hints at the meaning, in the channel's style (thick black outline, small green
accents, no background). Run it to regenerate `sketch-prompts/es-hl-356.json`
(machine-readable, keyed by phrase id) and `.md` (copy-paste list in video
order).

The rendered doodles live in `scripts/images/` as `{order}_{id}.png` and are
matched to phrases by the id in the filename. Whatever white they come on is
keyed out, they are scaled to `SKETCH_H` and drawn above the sentence. Their
space is reserved in the layout from the first frame, so the sentence sits in
one place whether or not the doodle is showing. A phrase with no matching file
simply renders without one.

## Flags

`--speed` sets the audio rate (`1.0` = original) and `--jobs` the number of
parallel clip encodes. `--align` and `--whisper-model` are covered above. `--island` also accepts the island's full name; pass a
bad one to list them all. Any other language with mirrored audio works too
(`--lang fr`, `de`, `it`, `pt`, `ru`, `ar`).

Each phrase is encoded as its own clip and the clips are joined without
re-encoding. Layers, audio and clips are cached in the work directory, so
re-running after a tweak only redoes what changed; delete the work directory to
start clean. Output and work files land in `video-out/`, which is gitignored.

Look and pacing are the constants at the top of `make_video.py` — sizes,
weights, colours, `FEATHER` (softness of the reveal edge), `REPLAY_GAP`,
`EN_DELAY`, `EN_HOLD`, `BLANK`.

# Rare-DNA explainer video

A separate pipeline, `dna_*.py`, builds the cartoon explainer from a voiceover
(`video-out/Assets/Vid.wav`), its transcript (`dna_transcript.txt`) and one
generated image per **trigger word**.

## Trigger words

The voiceover is cut on the words that justify a fresh picture — the nouns,
numbers and turns of phrase a viewer's eye wants to see — so a new image lands
every two or three seconds and the screen never sits still:

    There's a [version] of you that you've [never] seen.
    You know your [height], your [eye] color, but [beneath] all of that's a
    [microscopic] instruction manual containing roughly [three billion] letters.

`dna_prompts.py` holds the beat list: every image as
`(time, trigger, kind, cast, headline, scene)`, where `time` is the transcript
line, `trigger` the word in that line the image cuts in on, and `kind` says
whether the image is the sentence's main scene (`lead`), a standalone
cut-away (`scene`), or the previous image one beat later (`next`, generated
from the previous image with only the change described; `hook` when it also
lands a headline). Running the file checks every trigger against the
transcript and writes `dna-prompts/`:

- `dna-prompts.md` — the complete prompts, grouped by sentence, with the
  image to attach for continuation frames
- `dna-triggers.txt` — the transcript with the image number after each trigger
- `dna-prompts.json` — the same for the scripts below

## Timing, generating, building

```sh
python3 scripts/video/dna_prompts.py   # prompts + trigger sheet
python3 scripts/video/dna_align.py     # when is each trigger spoken? (Whisper, cached)
python3 scripts/video/dna_gemini.py    # generate frames -> output/dna-video/gemini/
python3 scripts/video/dna_build.py     # cut frames to the voice -> video-out/dna-video.mp4
```

`dna_align.py` transcribes the voiceover with Whisper word timestamps, lines
the transcript's words up with what Whisper heard, and writes the second each
trigger starts to `video-out/.dna-work/timing.json` (plus
`transcript-words.txt`, the transcript with a time after every word, to check
by eye). `dna_build.py` runs each image from its trigger to the next, adds a
slow camera move to shots long enough to carry one, holds the frame before a
headline and the headline itself still, and drops a labelled placeholder card
wherever an image is missing. Frames are picked up from `output/dna-video/gemini/`
(where `dna_gemini.py` saves them by beat name) and from `video-out/Assets/`, by
the beat name in the filename (`002_000_version.png`) or through `map.json`
(`{"<filename>": {"name": "002_000_version"}}`).

# Slide-in phrase videos

`make_slide_video.py` renders the same kind of phrase video from a plain text
list instead of an island, in the "romantic" serif style: Playfair Display
(`fonts/PlayfairDisplay.ttf`, the closest free match to the Didone face in the
reference image), black on white, centred.

Per phrase: the Spanish slides in from the right and settles at centre while
its audio plays, rests half a second, slides out to the left; after a short
gap it slides in again with the audio; then the English fades in underneath,
both hold for 3 s, and the screen goes blank. About 10 s per phrase, so a
ten-minute video is roughly 60 phrases. Timings are the constants at the top
of the file (`SLIDE_IN`, `SLIDE_OUT`, `AUDIO_LEAD`, `HOLD_AFTER`, `GAP`,
`EN_HOLD`, `BLANK`, `SILENT_HOLD`).

The list is `Spanish<TAB>English`, one per line; `#` lines and blanks are
skipped. `flirt_phrases.txt` is the first one.

Audio is one clip per phrase in `video-out/Assets/flirt-audio/` (or
`--audio DIR`), named by the phrase's number in the list: `01.mp3`, `02.mp3`
... A phrase with no clip renders silently on a fixed hold, so a preview works
before any audio exists.

```sh
python3 scripts/video/make_slide_video.py                  # -> video-out/flirt_phrases.mp4
python3 scripts/video/make_slide_video.py --limit 3 \
  --out video-out/flirt-preview.mp4 --work video-out/.flirt-preview --no-cards
```

The subscribe card opens the video and the "Comment what languages you want
next" sign-off closes it, in the same face; `--no-cards` drops both.

The whole video sits over a photo, `video-out/Assets/vidflirt.png` by default
(`--bg other.png`, or `--bg none` for plain white). The photo is scaled to
cover the frame and centre-cropped, the text turns white with a soft shadow
so it reads over anything, and both cards fade over the photo rather than
through white. The subscribe art is keyed by the white that touches its edge
only, so the word on the red button survives. Work files for the photo look
go in `.work-<name>-photo/`, separate from the white-screen cache.

### One recording instead of 65 clips

If the voice is one continuous recording of the whole list, split it first:

```sh
python3 scripts/video/split_recording.py video-out/Assets/flirt-audio/source.mp3 \
  --phrases scripts/video/flirt_phrases.txt
```

Whisper (word timestamps, through the bundled ffmpeg) finds where each
phrase's words are spoken; the cut between two phrases goes at the middle of
the nearest silence ffmpeg detects between them. It writes `01.wav`,
`02.wav` ... beside the recording, prints one line per phrase with the cut and
the voice bounds, and lists any seam it could not find a silence for.
