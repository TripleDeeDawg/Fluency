# Fluency

A HyperLingua-inspired language practice app for English speakers learning **French** and **Spanish**.

## Run locally

```bash
npm install
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173).

Copy `.env.example` → `.env` and set Supabase keys for auth/sync.

## Deploy on Vercel

1. Import the GitHub repo in [Vercel](https://vercel.com).
2. Framework preset: **Vite** (or leave auto-detect). Build uses `npm run build`, output `dist`.
3. Add environment variables:
   - `VITE_SUPABASE_URL`
   - `VITE_SUPABASE_ANON_KEY`
   - `VITE_AUDIO_BASE_URL` (optional — see Audio below)
4. In Supabase **Auth → URL configuration**, set:
   - Site URL → your Vercel URL (e.g. `https://your-app.vercel.app`)
   - Redirect URLs → `https://your-app.vercel.app/**` and `https://your-app.vercel.app/auth/callback`
5. For Google OAuth, add the same production origin to Google Cloud authorized origins/redirects (Supabase callback stays `https://<project>.supabase.co/auth/v1/callback`).

`vercel.json` enables SPA client-side routing (`/sign-in`, `/islands/...`, etc.).

### Audio on Vercel

Local `public/audio` is ~550MB (over Vercel Hobby size limits). The build **strips** `dist/audio` when `VERCEL=1`.

- **Without** `VITE_AUDIO_BASE_URL`: browser TTS fallback still works.
- **With** `VITE_AUDIO_BASE_URL`: host the same `{es-ES,fr-FR}/*.mp3` tree on Supabase Storage / R2 / S3 and set the public origin (no trailing slash). Paths like `/audio/es-ES/file.mp3` resolve to `{base}/es-ES/file.mp3`.

Mirror locally anytime:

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
