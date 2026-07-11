#!/usr/bin/env node
/**
 * Scrapes HyperLingua Vocabulary Builder for FR + ES into
 * public/content/vocab-{es,fr}.json and merges into language packs.
 */
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..')
const OUT = join(ROOT, 'public', 'content')
const BASE = 'https://prodapi.hyperlingua.io'

async function api(path) {
  const url = path.startsWith('http') ? path : `${BASE}${path}`
  const res = await fetch(url, { headers: { Accept: 'application/json' } })
  if (!res.ok) throw new Error(`${res.status} ${url}`)
  return res.json()
}

function mapItem(item) {
  return {
    id: String(item.id),
    en: item.nativeText?.text ?? item.translation?.text ?? '',
    target: item.targetLanguage?.text ?? '',
    audioUrl: item.targetLanguage?.audioUrl ?? null,
    audioDuration: item.targetLanguage?.audioDuration ?? null,
  }
}

async function scrapeLang(langCode, shortCode) {
  console.log(`\n=== Vocabulary ${langCode} ===`)
  const cats = await api(
    `/api/vocabulary/categories?languageCode=${langCode}&nativeLanguageCode=en-US`,
  )
  const categories = []

  for (const cat of cats) {
    process.stdout.write(`  ${cat.id} ${cat.name}... `)
    const detail = await api(
      `/api/vocabulary/categories/${cat.id}?languageCode=${langCode}&nativeLanguageCode=en-US`,
    )
    const items = (detail.items ?? []).map(mapItem)
    categories.push({
      id: `vocab-${cat.id}`,
      sourceId: cat.id,
      name: cat.nativeName || cat.name,
      nameTarget: cat.targetName || '',
      description: cat.nativeDescription || cat.description || '',
      descriptionTarget: cat.targetDescription || '',
      level: cat.level, // beginner | intermediate | advanced
      displayOrder: cat.displayOrder ?? 0,
      words: items, // phrase-style vocab items (with audio)
    })
    console.log(`${items.length} items`)
    await new Promise((r) => setTimeout(r, 60))
  }

  // Stable UI order: beginner → intermediate → advanced, then displayOrder
  const levelRank = { beginner: 0, intermediate: 1, advanced: 2 }
  categories.sort(
    (a, b) =>
      (levelRank[a.level] ?? 9) - (levelRank[b.level] ?? 9) ||
      a.displayOrder - b.displayOrder ||
      a.name.localeCompare(b.name),
  )

  return {
    code: shortCode,
    speechLang: langCode,
    categories,
  }
}

function mergeIntoPack(shortCode, vocab) {
  const packPath = join(OUT, `${shortCode}.json`)
  if (!existsSync(packPath)) {
    console.warn(`Missing ${packPath}, writing standalone vocab only`)
    return
  }
  const pack = JSON.parse(readFileSync(packPath, 'utf8'))
  pack.vocabulary = vocab.categories
  writeFileSync(packPath, JSON.stringify(pack))
  console.log(`Merged vocabulary into ${shortCode}.json`)
}

async function main() {
  mkdirSync(OUT, { recursive: true })

  const es = await scrapeLang('es-ES', 'es')
  writeFileSync(join(OUT, 'vocab-es.json'), JSON.stringify(es))
  mergeIntoPack('es', es)

  const fr = await scrapeLang('fr-FR', 'fr')
  writeFileSync(join(OUT, 'vocab-fr.json'), JSON.stringify(fr))
  mergeIntoPack('fr', fr)

  const summary = {
    es: {
      categories: es.categories.length,
      items: es.categories.reduce((n, c) => n + c.words.length, 0),
    },
    fr: {
      categories: fr.categories.length,
      items: fr.categories.reduce((n, c) => n + c.words.length, 0),
    },
  }
  writeFileSync(join(OUT, 'vocab-summary.json'), JSON.stringify(summary, null, 2))
  console.log(summary)
}

main().catch((e) => {
  console.error(e)
  process.exit(1)
})
