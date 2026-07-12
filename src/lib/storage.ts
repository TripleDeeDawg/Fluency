import type { AppState, PracticeSettings, RecentLesson } from '../types'

const STORAGE_KEY = 'lingoisle-state-v1'
const MAX_RECENT = 20

export const defaultSettings: PracticeSettings = {
  repetitions: 1,
  pauseSeconds: 0.5,
  mode: 'listen-repeat',
  showTargetFirst: true,
  autoPlay: true,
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

export function loadState(): AppState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return { ...defaultState, settings: { ...defaultSettings } }
    const parsed = JSON.parse(raw) as Partial<AppState>
    return {
      ...defaultState,
      ...parsed,
      settings: { ...defaultSettings, ...parsed.settings },
      sentenceProgress: parsed.sentenceProgress ?? {},
      collections: parsed.collections ?? [],
      recentLessons: asRecentLessons(parsed.recentLessons),
    }
  } catch {
    return { ...defaultState, settings: { ...defaultSettings } }
  }
}

export function saveState(state: AppState) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state))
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
