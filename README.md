# Fluency

A HyperLingua-inspired language practice app for English speakers learning **Spanish**, **French**, **German**, **Italian**, **Arabic**, **Russian**, **Brazilian Portuguese**, and **Simplified Chinese**.

Personal / local-first: no accounts. Progress is saved in the browser, and you can optionally connect a folder so files update as you practice.

Single-user by design: there is no sign-in. Progress lives in your browser's `localStorage` and
reloads automatically every time you open the app.

## Run locally

```bash
npm install
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173).

Native MP3s live in `public/audio/` (`es-ES` and `fr-FR`, ~550MB). Re-download if needed:

```bash
npm run mirror:audio
```

## Your data

Progress always lives in browser storage.

In **Profile**, you can:

- **Connect data folder** (Chrome/Edge) — pick `user-data/` in this repo (or any folder). As you earn stars and save collections, the app writes:

  - `state.json` — full backup
  - `settings.json`
  - `stats.json`
  - `collections.json`
  - `recent-lessons.json`
  - `progress/{es,fr,de,it,ar,ru,pt,zh,tp}.json`

- **Download / import backup** — portable `fluency-backup-YYYY-MM-DD.json` for any browser.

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
