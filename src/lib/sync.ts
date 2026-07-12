import type { User } from '@supabase/supabase-js'
import type {
  AppState,
  LanguageCode,
  PracticeSettings,
  RecentLesson,
  SentenceProgress,
} from '../types'
import { defaultSettings, upsertRecentLesson } from './storage'
import { supabase } from './supabase'

export interface CloudProgress {
  profile: {
    nativeLanguage: AppState['nativeLanguage']
    targetLanguage: LanguageCode | null
    onboarded: boolean
    settings: PracticeSettings
    practiceMinutes: number
    sessionsToday: number
    lastPracticeDate: string | null
    recentLessons: RecentLesson[]
  } | null
  sentenceProgress: Record<string, SentenceProgress>
  collections: string[]
}

function progressKey(language: string, sentenceId: string) {
  return `${language}:${sentenceId}`
}

export function parseProgressKey(
  key: string,
): { language: LanguageCode; sentenceId: string } | null {
  const i = key.indexOf(':')
  if (i <= 0) return null
  const language = key.slice(0, i)
  const sentenceId = key.slice(i + 1)
  if ((language !== 'es' && language !== 'fr') || !sentenceId) return null
  return { language, sentenceId }
}

function asSettings(value: unknown): PracticeSettings {
  if (!value || typeof value !== 'object') return { ...defaultSettings }
  return { ...defaultSettings, ...(value as Partial<PracticeSettings>) }
}

function asRecentLessons(value: unknown): RecentLesson[] {
  if (!Array.isArray(value)) return []
  return value.filter(
    (item): item is RecentLesson =>
      !!item &&
      typeof item === 'object' &&
      typeof (item as RecentLesson).id === 'string' &&
      typeof (item as RecentLesson).title === 'string' &&
      typeof (item as RecentLesson).href === 'string' &&
      typeof (item as RecentLesson).visitedAt === 'number',
  )
}

function mergeRecentLessons(local: RecentLesson[], remote: RecentLesson[]) {
  let merged = [...local]
  for (const lesson of remote) {
    merged = upsertRecentLesson(merged, lesson)
  }
  return merged.sort((a, b) => b.visitedAt - a.visitedAt).slice(0, 20)
}

export async function ensureProfile(user: User) {
  const meta = user.user_metadata ?? {}
  const { error } = await supabase.from('profiles').upsert(
    {
      id: user.id,
      email: user.email ?? null,
      full_name:
        (meta.full_name as string | undefined) ??
        (meta.name as string | undefined) ??
        null,
      avatar_url: (meta.avatar_url as string | undefined) ?? null,
    },
    { onConflict: 'id', ignoreDuplicates: false },
  )
  if (error) throw error
}

export async function pullUserData(userId: string): Promise<CloudProgress> {
  const [profileRes, progressRes, collectionsRes] = await Promise.all([
    supabase.from('profiles').select('*').eq('id', userId).maybeSingle(),
    supabase
      .from('sentence_progress')
      .select('language, sentence_id, stars, revealed')
      .eq('user_id', userId),
    supabase
      .from('collections')
      .select('language, sentence_id')
      .eq('user_id', userId),
  ])

  if (profileRes.error) throw profileRes.error
  if (progressRes.error) throw progressRes.error
  if (collectionsRes.error) throw collectionsRes.error

  const sentenceProgress: Record<string, SentenceProgress> = {}
  for (const row of progressRes.data ?? []) {
    sentenceProgress[progressKey(row.language, row.sentence_id)] = {
      stars: row.stars,
      revealed: row.revealed,
    }
  }

  const collections = (collectionsRes.data ?? []).map((row) =>
    progressKey(row.language, row.sentence_id),
  )

  const profile = profileRes.data
    ? {
        nativeLanguage: 'en' as const,
        targetLanguage: (profileRes.data.target_language as LanguageCode | null) ?? null,
        onboarded: Boolean(profileRes.data.onboarded),
        settings: asSettings(profileRes.data.settings),
        practiceMinutes: profileRes.data.practice_minutes ?? 0,
        sessionsToday: profileRes.data.sessions_today ?? 0,
        lastPracticeDate: profileRes.data.last_practice_date ?? null,
        recentLessons: asRecentLessons(profileRes.data.recent_lessons),
      }
    : null

  return { profile, sentenceProgress, collections }
}

export function mergeLocalAndCloud(local: AppState, cloud: CloudProgress): AppState {
  const sentenceProgress = { ...local.sentenceProgress }
  for (const [key, remote] of Object.entries(cloud.sentenceProgress)) {
    const current = sentenceProgress[key]
    if (!current) {
      sentenceProgress[key] = remote
      continue
    }
    sentenceProgress[key] = {
      stars: Math.max(current.stars ?? 0, remote.stars ?? 0),
      revealed: Boolean(current.revealed || remote.revealed),
    }
  }

  const collections = Array.from(
    new Set([...local.collections, ...cloud.collections]),
  )

  const profile = cloud.profile
  return {
    ...local,
    nativeLanguage: profile?.nativeLanguage ?? local.nativeLanguage,
    targetLanguage: profile?.targetLanguage ?? local.targetLanguage,
    onboarded: Boolean(local.onboarded || profile?.onboarded),
    settings: profile ? { ...defaultSettings, ...profile.settings } : local.settings,
    practiceMinutes: Math.max(local.practiceMinutes, profile?.practiceMinutes ?? 0),
    sessionsToday: Math.max(local.sessionsToday, profile?.sessionsToday ?? 0),
    lastPracticeDate:
      [local.lastPracticeDate, profile?.lastPracticeDate]
        .filter(Boolean)
        .sort()
        .at(-1) ?? null,
    sentenceProgress,
    collections,
    recentLessons: mergeRecentLessons(local.recentLessons, profile?.recentLessons ?? []),
  }
}

export async function pushUserData(userId: string, state: AppState) {
  const { error: profileError } = await supabase.from('profiles').upsert({
    id: userId,
    native_language: state.nativeLanguage,
    target_language: state.targetLanguage,
    onboarded: state.onboarded,
    settings: state.settings,
    practice_minutes: state.practiceMinutes,
    sessions_today: state.sessionsToday,
    last_practice_date: state.lastPracticeDate,
    recent_lessons: state.recentLessons,
  })
  if (profileError) throw profileError

  const progressRows = Object.entries(state.sentenceProgress)
    .map(([key, value]) => {
      const parsed = parseProgressKey(key)
      if (!parsed) return null
      return {
        user_id: userId,
        language: parsed.language,
        sentence_id: parsed.sentenceId,
        stars: value.stars,
        revealed: Boolean(value.revealed),
      }
    })
    .filter((row): row is NonNullable<typeof row> => row !== null)

  if (progressRows.length > 0) {
    const { error } = await supabase
      .from('sentence_progress')
      .upsert(progressRows, { onConflict: 'user_id,language,sentence_id' })
    if (error) throw error
  }

  const desired = new Set(state.collections)
  const { data: existing, error: existingError } = await supabase
    .from('collections')
    .select('language, sentence_id')
    .eq('user_id', userId)
  if (existingError) throw existingError

  const existingKeys = new Set(
    (existing ?? []).map((row) => progressKey(row.language, row.sentence_id)),
  )

  const toInsert = [...desired]
    .filter((key) => !existingKeys.has(key))
    .map((key) => {
      const parsed = parseProgressKey(key)
      if (!parsed) return null
      return {
        user_id: userId,
        language: parsed.language,
        sentence_id: parsed.sentenceId,
      }
    })
    .filter((row): row is NonNullable<typeof row> => row !== null)

  const toDelete = [...existingKeys].filter((key) => !desired.has(key))

  if (toInsert.length > 0) {
    const { error } = await supabase.from('collections').insert(toInsert)
    if (error) throw error
  }

  for (const key of toDelete) {
    const parsed = parseProgressKey(key)
    if (!parsed) continue
    const { error } = await supabase
      .from('collections')
      .delete()
      .eq('user_id', userId)
      .eq('language', parsed.language)
      .eq('sentence_id', parsed.sentenceId)
    if (error) throw error
  }
}
