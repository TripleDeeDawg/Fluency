# LingoIsle

A HyperLingua-inspired language practice app for English speakers learning **French** and **Spanish**.

## Content

Full Language Islands catalogs for FR + ES are scraped into `public/content/`:

- **8 topics / 54 islands** per language  
- **~9,023 sentences** each, with native MP3 `audioUrl`s  
- Dialogues and narrations where available  

Refresh content:

```bash
npm run scrape:content
```

## Vocabulary

Full Vocabulary Builder catalogs (20 categories / ~4,078 items each for FR + ES) live inside `public/content/{es,fr}.json`.

```bash
npm run scrape:vocab
```

## Method

- Vocabulary first  
- Listen & Repeat (reps + pause for shadowing)  
- Active Recall (English → produce → reveal)  
- Stars, collections, stats  

## Run

```bash
npm install
npm run dev
```

Open the Vite URL (usually `http://localhost:5173`).
