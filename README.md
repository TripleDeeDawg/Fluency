# Fluency

A HyperLingua-inspired language practice app for English speakers learning **French** and **Spanish**.

Single-user by design: there is no sign-in. Progress lives in your browser's `localStorage` and
reloads automatically every time you open the app.

## Run locally

```bash
npm install
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173).

## Progress

Stars, collections, practice minutes, and recent lessons are saved to `localStorage` under
`lingoisle-state-v1` on every change, and restored on load.

Browser storage is per-browser and is wiped if you clear site data. **Profile → Your progress** has:

- **Download my progress** — saves a `fluency-progress-YYYY-MM-DD-HHMM.json` file.
- **Restore from file** — loads that file back (on any browser or device), after a confirmation
  showing what the file contains. Restoring replaces current progress.

If storage is unavailable (private window, blocked site data), the Profile page and sidebar say so
explicitly instead of silently losing progress.

## Deploy on Vercel

1. Import the GitHub repo in [Vercel](https://vercel.com).
2. Framework preset: **Vite** (or leave auto-detect). Build uses `npm run build`, output `dist`.
3. No environment variables are required.

`vercel.json` enables SPA client-side routing and excludes `/assets`, `/content`, and `/audio` from
the fallback rewrite.

### Audio on Vercel

`public/audio` (~554MB, 24,666 MP3s) is **committed to the repo** and ships in `dist/audio`.
Vercel's 100MB / 15,000-file caps apply to CLI source uploads only — Git-connected builds have no
output-file limit, just the 45-minute build budget (this build takes ~10s).

Push them with the `git` CLI, not the GitHub web UI (which caps at 100 files per upload):

```bash
git add public/audio
git commit -m "Add mirrored audio"
git push
```

Leave `VITE_AUDIO_BASE_URL` **unset** so the app uses the bundled `/audio/...` files. If it is set
and wrong, playback fails and the app falls back to robotic browser TTS.

To serve MP3s off a CDN instead (Supabase Storage, R2, S3), set `STRIP_AUDIO=1` in the Vercel
environment to drop `dist/audio`, and set `VITE_AUDIO_BASE_URL` to the public origin hosting the
same `{es-ES,fr-FR}/*.mp3` tree (no trailing slash). Paths like `/audio/es-ES/file.mp3` resolve to
`{base}/es-ES/file.mp3`. With neither, the app falls back to browser TTS.

Mirror audio locally anytime:

```bash
npm run mirror:audio
```

## Content

Island + vocab packs live in `public/content/`. Refresh:

```bash
npm run scrape:content
npm run scrape:vocab
```

## Method

- Vocabulary first
- Listen & Repeat (reps + pause for shadowing)
- Active Recall (English → produce → reveal)
- Stars, collections, stats, recent lessons
