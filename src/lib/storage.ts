import type { AppState, LanguageCode, PracticeSettings, RecentLesson, SentenceProgress } from '../types'
import { ALL_LANGUAGE_CODES } from '../languages'

const STORAGE_KEY = 'lingoisle-state-v1'
const SAVED_AT_KEY = 'lingoisle-saved-at'
const MAX_RECENT = 20

export const defaultSettings: PracticeSettings = {
  repetitions: 1,
  pauseSeconds: 0.5,
  mode: 'listen-repeat',
  showTargetFirst: true,
  autoPlay: true,
  flashcardAudio: true,
  flashcardPinyin: true,
}

export const defaultState: AppState = {
  nativeLanguage: 'en',
  targetLanguage: null,
  onboarded: false,
  sentenceProgress: {},
  collections: [],
  recentLessons: [],
  practiceMinutes: 0,
  sessionsToday: 0,
  lastPracticeDate: null,
  settings: defaultSettings,
}

function asRecentLessons(value: unknown): RecentLesson[] {
  if (!Array.isArray(value)) return []
  return value
    .filter(
      (item): item is RecentLesson =>
        !!item &&
        typeof item === 'object' &&
        typeof (item as RecentLesson).id === 'string' &&
        typeof (item as RecentLesson).title === 'string' &&
        typeof (item as RecentLesson).href === 'string' &&
        typeof (item as RecentLesson).visitedAt === 'number',
    )
    .slice(0, MAX_RECENT)
}

function asSentenceProgress(value: unknown): Record<string, SentenceProgress> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return {}
  const out: Record<string, SentenceProgress> = {}
  for (const [key, raw] of Object.entries(value as Record<string, unknown>)) {
    if (!raw || typeof raw !== 'object') continue
    const stars = Number((raw as SentenceProgress).stars)
    if (!Number.isFinite(stars)) continue
    out[key] = {
      stars: Math.min(5, Math.max(0, Math.round(stars))),
      revealed: (raw as SentenceProgress).revealed === true || undefined,
    }
  }
  return out
}

function asCollections(value: unknown): string[] {
  if (!Array.isArray(value)) return []
  return [...new Set(value.filter((v): v is string => typeof v === 'string'))]
}

function asNumber(value: unknown, fallback: number) {
  const n = Number(value)
  return Number.isFinite(n) && n >= 0 ? n : fallback
}

/**
 * Coerce untrusted data (localStorage or an imported backup file) into a valid
 * AppState. Anything unrecognized falls back to its default rather than throwing,
 * so a partial or older backup still restores what it can.
 */
export function sanitizeState(input: unknown): AppState {
  const parsed = (input && typeof input === 'object' ? input : {}) as Partial<AppState>
  const target = parsed.targetLanguage
  return {
    ...defaultState,
    ...parsed,
    nativeLanguage: 'en',
    targetLanguage: ALL_LANGUAGE_CODES.includes(target as LanguageCode) ? (target as LanguageCode) : null,
    onboarded: parsed.onboarded === true,
    settings: { ...defaultSettings, ...parsed.settings },
    sentenceProgress: asSentenceProgress(parsed.sentenceProgress),
    collections: asCollections(parsed.collections),
    recentLessons: asRecentLessons(parsed.recentLessons),
    practiceMinutes: asNumber(parsed.practiceMinutes, 0),
    sessionsToday: asNumber(parsed.sessionsToday, 0),
    lastPracticeDate:
      typeof parsed.lastPracticeDate === 'string' ? parsed.lastPracticeDate : null,
  }
}

export function loadState(): AppState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return sanitizeState(null)
    return sanitizeState(JSON.parse(raw))
  } catch {
    return sanitizeState(null)
  }
}

export function saveState(state: AppState) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state))
    localStorage.setItem(SAVED_AT_KEY, String(Date.now()))
  } catch (err) {
    // Quota exceeded or storage blocked (private mode). Progress stays in memory
    // for this session; the Profile page nudges toward downloading a backup.
    console.error('Could not save progress to this browser', err)
  }
}

export function lastSavedAt(): number | null {
  try {
    const raw = localStorage.getItem(SAVED_AT_KEY)
    const n = raw ? Number(raw) : NaN
    return Number.isFinite(n) ? n : null
  } catch {
    return null
  }
}

/** True when localStorage is usable — false in private mode or with cookies blocked. */
export function storageAvailable(): boolean {
  try {
    const probe = '__fluency_probe__'
    localStorage.setItem(probe, '1')
    localStorage.removeItem(probe)
    return true
  } catch {
    return false
  }
}

export function todayKey() {
  return new Date().toISOString().slice(0, 10)
}

export function upsertRecentLesson(
  list: RecentLesson[],
  lesson: RecentLesson,
): RecentLesson[] {
  return [lesson, ...list.filter((item) => item.id !== lesson.id)].slice(0, MAX_RECENT)
}

export function formatRelativeTime(visitedAt: number) {
  const seconds = Math.max(0, Math.floor((Date.now() - visitedAt) / 1000))
  if (seconds < 45) return 'just now'
  const minutes = Math.floor(seconds / 60)
  if (minutes < 60) return `${minutes}m ago`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  if (days < 7) return `${days}d ago`
  return new Date(visitedAt).toLocaleDateString()
}
