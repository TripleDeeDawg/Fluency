import type { LanguageCode, LanguagePack, Topic } from '../types'
import { ALL_LANGUAGE_CODES } from '../languages'
import { frenchPack as fallbackFrench } from './french'
import { spanishPack as fallbackSpanish } from './spanish'
import { stubPack } from './stubs'

export { ALL_LANGUAGE_CODES }

const cache: Partial<Record<LanguageCode, LanguagePack>> = {}
let loadPromise: Promise<void> | null = null

const fallbacks: Record<LanguageCode, LanguagePack> = {
  es: fallbackSpanish,
  fr: fallbackFrench,
  de: stubPack('de', 'German', 'Deutsch', '🇩🇪', 'de-DE'),
  it: stubPack('it', 'Italian', 'Italiano', '🇮🇹', 'it-IT'),
  ar: stubPack('ar', 'Arabic', 'العربية', '🇸🇦', 'ar-SA'),
  ru: stubPack('ru', 'Russian', 'Русский', '🇷🇺', 'ru-RU'),
  pt: stubPack('pt', 'Portuguese (Brazil)', 'Português (Brasil)', '🇧🇷', 'pt-BR'),
  zh: stubPack('zh', 'Chinese (Simplified)', '简体中文', '🇨🇳', 'zh-CN'),
  tp: stubPack('tp', 'Toki Pona', 'toki pona', '🌴', 'en-US'),
}

function normalizeTag(tag?: string): Topic['tag'] {
  if (tag === 'hot' || tag === 'popular' || tag === 'new') return tag
  return undefined
}

function normalizePack(raw: LanguagePack, fallback: LanguagePack): LanguagePack {
  return {
    ...raw,
    vocabulary: raw.vocabulary?.length ? raw.vocabulary : fallback.vocabulary,
    topics: (raw.topics ?? []).map((t) => ({
      ...t,
      tag: normalizeTag(t.tag as string | undefined),
      islands: (t.islands ?? []).map((island) => ({
        ...island,
        tag: normalizeTag(island.tag as string | undefined),
        sentences: island.sentences ?? [],
        dialogues: island.dialogues ?? [],
        narrations: island.narrations ?? [],
      })),
    })),
  }
}

export async function loadContentPacks(): Promise<void> {
  const needsReload = ALL_LANGUAGE_CODES.some((code) => {
    const pack = cache[code]
    return !pack || (pack.topics?.length ?? 0) === 0
  })

  if (!needsReload) return
  if (loadPromise) return loadPromise

  loadPromise = (async () => {
    try {
      await Promise.all(
        ALL_LANGUAGE_CODES.map(async (code) => {
          const res = await fetch(`/content/${code}.json?v=langs10`)
          if (!res.ok) throw new Error(`HTTP ${res.status} for ${code}.json`)
          const data = (await res.json()) as LanguagePack
          if (!data.topics?.length) throw new Error(`${code}.json has no topics`)
          cache[code] = normalizePack(data, fallbacks[code])
        }),
      )
    } catch (e) {
      loadPromise = null
      console.warn('Failed to load content packs, using fallback', e)
      for (const code of ALL_LANGUAGE_CODES) {
        cache[code] = cache[code] ?? fallbacks[code]
      }
      throw e
    }
  })()

  return loadPromise
}

export function getPack(code: LanguageCode): LanguagePack {
  return cache[code] ?? fallbacks[code]
}

export function findIsland(code: LanguageCode, islandId: string) {
  const pack = getPack(code)
  for (const topic of pack.topics) {
    const island = topic.islands.find((i) => i.id === islandId)
    if (island) return { topic, island }
  }
  return null
}

export function findTopic(code: LanguageCode, topicId: string) {
  return getPack(code).topics.find((t) => t.id === topicId) ?? null
}

export function allSentences(code: LanguageCode) {
  const pack = getPack(code)
  return pack.topics.flatMap((t) => t.islands.flatMap((i) => i.sentences))
}

export function findVocabCategory(code: LanguageCode, categoryId: string) {
  return getPack(code).vocabulary.find((c) => c.id === categoryId) ?? null
}

export function allVocabWords(code: LanguageCode) {
  return getPack(code).vocabulary.flatMap((c) => c.words)
}

export function progressKey(code: LanguageCode, sentenceId: string) {
  return `${code}:${sentenceId}`
}
