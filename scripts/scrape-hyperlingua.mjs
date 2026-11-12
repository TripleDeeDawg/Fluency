#!/usr/bin/env node
/**
 * Scrapes HyperLingua island content (sentences, dialogs, stories)
 * into public/content/{code}.json for every language in languages.mjs.
 */
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { LANGUAGES } from './languages.mjs'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..')
const OUT = join(ROOT, 'public', 'content')
const BASE = 'https://prodapi.hyperlingua.io'

const TOPIC_ICONS = {
  3: '🏝️',
  4: '👨‍👩‍👧‍👦',
  5: '🏠',
  6: '🗣️',
  7: '🎯',
  8: '💼',
  9: '✈️',
  2: '🍽️',
}

async function api(path, token) {
  const url = path.startsWith('http') ? path : `${BASE}${path}`
  const res = await fetch(url, {
    headers: {
      Accept: 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`${res.status} ${url}: ${text.slice(0, 200)}`)
  }
  return res.json()
}

async function guestToken() {
  const res = await fetch(`${BASE}/api/auth/guest`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: '{}',
  })
  const data = await res.json()
  return data.token
}

function mapSentence(s) {
  const target = s.targetLanguage?.text ?? ''
  const en = s.translation?.text ?? ''
  const audioUrl = s.targetLanguage?.audioUrl ?? null
  return {
    id: String(s.id),
    en,
    target,
    audioUrl,
    audioDuration: s.targetLanguage?.audioDuration ?? null,
    speaker: s.speaker ?? null,
  }
}

async function fetchIslandBundle(islandMeta, langCode, token) {
  const id = islandMeta.id
  // Guest tokens lock most islands (403). Unauthenticated detail reads work.
  const detail = await api(
    `/api/islands/${id}?languageCode=${langCode}&difficultyLevel=0&nativeLanguageCode=en-US`,
    null,
  )

  const sentences = (detail.sentences ?? []).map(mapSentence)

  let dialogues = []
  if ((islandMeta.dialogCount ?? detail.dialogCount ?? 0) > 0) {
    try {
      const list = await api(
        `/api/dialogs?islandId=${id}&languageCode=${langCode}&nativeLanguageCode=en-US`,
        null,
      )
      dialogues = []
      for (const d of list) {
        const full = await api(
          `/api/dialogs/${d.id}?languageCode=${langCode}&nativeLanguageCode=en-US`,
          null,
        )
        dialogues.push({
          id: String(full.id),
          title: full.title ?? d.title,
          titleTarget: full.title,
          lines: (full.sentences ?? []).map((line) => {
            const m = mapSentence(line)
            return {
              speaker: (line.speaker || 'A').replace('SPEAKER_', ''),
              en: m.en,
              target: m.target,
              audioUrl: m.audioUrl,
            }
          }),
        })
      }
    } catch (e) {
      console.warn(`  dialogs failed for island ${id}:`, e.message)
    }
  }

  let narrations = []
  if ((islandMeta.storyCount ?? detail.storyCount ?? 0) > 0) {
    try {
      const list = await api(
        `/api/stories?islandId=${id}&languageCode=${langCode}&nativeLanguageCode=en-US`,
        null,
      )
      narrations = []
      for (const st of list) {
        const full = await api(
          `/api/stories/${st.id}?languageCode=${langCode}&nativeLanguageCode=en-US`,
          null,
        )
        narrations.push({
          id: String(full.id),
          title: full.title ?? st.title,
          titleTarget: full.title,
          paragraphs: (full.sentences ?? [])
            .map((line) => {
              const m = mapSentence(line)
              return {
                en: m.en,
                target: m.target,
                audioUrl: m.audioUrl,
              }
            })
            .filter((p) => p.en.trim() || p.target.trim()),
        })
      }
      narrations = narrations.filter((n) => n.paragraphs.length > 0)
    } catch (e) {
      console.warn(`  stories failed for island ${id}:`, e.message)
    }
  }

  return {
    id: `hl-${id}`,
    sourceId: id,
    name: detail.nativeName || detail.name || islandMeta.name,
    nameTarget: detail.targetName || islandMeta.targetName || '',
    description:
      detail.nativeDescription ||
      detail.description ||
      islandMeta.nativeDescription ||
      islandMeta.description ||
      '',
    tag: undefined,
    isProOnly: Boolean(detail.isProOnly ?? islandMeta.isProOnly),
    sentences,
    dialogues,
    narrations,
  }
}

async function scrapeLanguage(lang, topics, token) {
  const { hlCode, shortCode, flag, name, nativeName, speechLang } = lang
  console.log(`\n=== Scraping ${hlCode} (${shortCode}) ===`)
  const outTopics = []

  for (const topic of topics) {
    console.log(`Topic: ${topic.name} (${topic.id})`)
    const islandsRes = await api(
      `/api/islands?languageCode=${hlCode}&nativeLanguageCode=en-US&topicId=${topic.id}&pageSize=100`,
      token,
    )
    const islandList = islandsRes.data ?? islandsRes.items ?? islandsRes
    const islands = []

    for (const meta of islandList) {
      process.stdout.write(`  island ${meta.id} ${meta.name}... `)
      try {
        const bundle = await fetchIslandBundle(meta, hlCode, token)
        islands.push(bundle)
        console.log(
          `${bundle.sentences.length} sent, ${bundle.dialogues.length} dlg, ${bundle.narrations.length} nar`,
        )
      } catch (e) {
        console.log('FAIL', e.message)
      }
      await new Promise((r) => setTimeout(r, 80))
    }

    outTopics.push({
      id: `hl-topic-${topic.id}`,
      sourceId: topic.id,
      name: topic.name,
      description: topic.description,
      icon: TOPIC_ICONS[topic.id] || topic.icon || '📚',
      tag: topic.tags?.[0],
      islands,
    })
  }

  return {
    code: shortCode,
    name,
    nativeName,
    flag,
    speechLang,
    topics: outTopics,
    vocabulary: [],
  }
}

function packSummary(pack) {
  return {
    topics: pack.topics.length,
    islands: pack.topics.reduce((n, t) => n + t.islands.length, 0),
    sentences: pack.topics.reduce(
      (n, t) => n + t.islands.reduce((m, i) => m + i.sentences.length, 0),
      0,
    ),
  }
}

async function main() {
  mkdirSync(OUT, { recursive: true })
  const token = await guestToken()
  const topics = (await api('/api/topics?languageCode=en-US', token)).items

  const requested = process.argv.find((arg) => arg.startsWith('--language='))?.split('=')[1]
  const languages = requested
    ? LANGUAGES.filter((lang) => lang.shortCode === requested || lang.hlCode === requested)
    : LANGUAGES
  if (requested && languages.length === 0) {
    throw new Error(`Unknown language: ${requested}`)
  }

  const summaryPath = join(OUT, 'summary.json')
  let summary = {}
  try {
    summary = JSON.parse(readFileSync(summaryPath, 'utf8'))
  } catch {
    // Start a new summary when none exists yet.
  }
  for (const lang of languages) {
    const pack = await scrapeLanguage(lang, topics, token)
    writeFileSync(join(OUT, `${lang.shortCode}.json`), JSON.stringify(pack))
    console.log(`Wrote ${lang.shortCode}.json`)
    summary[lang.shortCode] = packSummary(pack)
  }

  writeFileSync(summaryPath, JSON.stringify(summary, null, 2))
  console.log(summary)
}

main().catch((e) => {
  console.error(e)
  process.exit(1)
})
