import type { AppState, PracticeSettings } from '../types'

const STORAGE_KEY = 'lingoisle-state-v1'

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
  practiceMinutes: 0,
  sessionsToday: 0,
  lastPracticeDate: null,
  settings: defaultSettings,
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
