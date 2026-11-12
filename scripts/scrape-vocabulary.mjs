#!/usr/bin/env node
/**
 * Scrapes HyperLingua Vocabulary Builder for every language in languages.mjs
 * into public/content/vocab-{code}.json and merges into language packs.
 */
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { LANGUAGES } from './languages.mjs'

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
      level: cat.level,
      displayOrder: cat.displayOrder ?? 0,
      words: items,
    })
    console.log(`${items.length} items`)
    await new Promise((r) => setTimeout(r, 60))
  }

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
  const requested = process.argv.find((arg) => arg.startsWith('--language='))?.split('=')[1]
  const languages = requested
    ? LANGUAGES.filter((lang) => lang.shortCode === requested || lang.hlCode === requested)
    : LANGUAGES
  if (requested && languages.length === 0) {
    throw new Error(`Unknown language: ${requested}`)
  }

  const summaryPath = join(OUT, 'vocab-summary.json')
  let summary = {}
  if (existsSync(summaryPath)) summary = JSON.parse(readFileSync(summaryPath, 'utf8'))

  for (const lang of languages) {
    const vocab = await scrapeLang(lang.hlCode, lang.shortCode)
    writeFileSync(join(OUT, `vocab-${lang.shortCode}.json`), JSON.stringify(vocab))
    mergeIntoPack(lang.shortCode, vocab)
    summary[lang.shortCode] = {
      categories: vocab.categories.length,
      items: vocab.categories.reduce((n, c) => n + c.words.length, 0),
    }
  }

  writeFileSync(summaryPath, JSON.stringify(summary, null, 2))
  console.log(summary)
}

main().catch((e) => {
  console.error(e)
  process.exit(1)
})
