import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react'
import { getPack, loadContentPacks } from '../data'
import {
  lastSavedAt,
  loadState,
  saveState,
  storageAvailable,
  todayKey,
  upsertRecentLesson,
} from '../lib/storage'
import type {
  AppState,
  LanguageCode,
  LanguagePack,
  PracticeSettings,
  RecentLesson,
  SentenceProgress,
} from '../types'

interface AppContextValue {
  state: AppState
  contentReady: boolean
  /** False when localStorage is unavailable (private window) — progress won't survive a reload. */
  persistent: boolean
  savedAt: number | null
  setTargetLanguage: (code: LanguageCode) => void
  completeOnboarding: (code: LanguageCode) => void
  resetOnboarding: () => void
  updateSettings: (partial: Partial<PracticeSettings>) => void
  setStars: (sentenceId: string, stars: number) => void
  toggleCollection: (sentenceId: string) => void
  isInCollection: (sentenceId: string) => boolean
  getProgress: (sentenceId: string) => SentenceProgress
  recordPractice: (minutes: number) => void
  recordRecentLesson: (lesson: Omit<RecentLesson, 'visitedAt'> & { visitedAt?: number }) => void
  /** Replace all progress at once — used when restoring a downloaded backup. */
  replaceState: (next: AppState) => void
  pack: LanguagePack | null
}

const AppContext = createContext<AppContextValue | null>(null)

export function AppProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AppState>(() => loadState())
  const [contentReady, setContentReady] = useState(false)
  const [contentTick, setContentTick] = useState(0)
  const [savedAt, setSavedAt] = useState<number | null>(() => lastSavedAt())
  const persistent = useRef(storageAvailable()).current

  useEffect(() => {
    let cancelled = false
    const load = async () => {
      try {
        await loadContentPacks()
      } catch {
        // fallback packs already applied
      }
      if (!cancelled) {
        setContentReady(true)
        setContentTick((n) => n + 1)
      }
    }
    void load()
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    saveState(state)
    setSavedAt(lastSavedAt())
  }, [state])

  const setTargetLanguage = useCallback((code: LanguageCode) => {
    setState((s) => ({ ...s, targetLanguage: code }))
  }, [])

  const completeOnboarding = useCallback((code: LanguageCode) => {
    setState((s) => ({
      ...s,
      targetLanguage: code,
      onboarded: true,
    }))
  }, [])

  const resetOnboarding = useCallback(() => {
    setState((s) => ({
      ...s,
      onboarded: false,
      targetLanguage: null,
    }))
  }, [])

  const updateSettings = useCallback((partial: Partial<PracticeSettings>) => {
    setState((s) => ({
      ...s,
      settings: { ...s.settings, ...partial },
    }))
  }, [])

  const setStars = useCallback((sentenceId: string, stars: number) => {
    setState((s) => {
      if (!s.targetLanguage) return s
      const key = `${s.targetLanguage}:${sentenceId}`
      return {
        ...s,
        sentenceProgress: {
          ...s.sentenceProgress,
          [key]: { ...s.sentenceProgress[key], stars },
        },
      }
    })
  }, [])

  const toggleCollection = useCallback((sentenceId: string) => {
    setState((s) => {
      if (!s.targetLanguage) return s
      const key = `${s.targetLanguage}:${sentenceId}`
      const has = s.collections.includes(key)
      return {
        ...s,
        collections: has
          ? s.collections.filter((c) => c !== key)
          : [...s.collections, key],
      }
    })
  }, [])

  const isInCollection = useCallback(
    (sentenceId: string) => {
      if (!state.targetLanguage) return false
      return state.collections.includes(`${state.targetLanguage}:${sentenceId}`)
    },
    [state.collections, state.targetLanguage],
  )

  const getProgress = useCallback(
    (sentenceId: string): SentenceProgress => {
      if (!state.targetLanguage) return { stars: 0 }
      return (
        state.sentenceProgress[`${state.targetLanguage}:${sentenceId}`] ?? {
          stars: 0,
        }
      )
    },
    [state.sentenceProgress, state.targetLanguage],
  )

  const recordPractice = useCallback((minutes: number) => {
    setState((s) => {
      const today = todayKey()
      const isNewDay = s.lastPracticeDate !== today
      return {
        ...s,
        practiceMinutes: s.practiceMinutes + minutes,
        sessionsToday: isNewDay ? 1 : s.sessionsToday + (minutes > 0 ? 0 : 0),
        lastPracticeDate: today,
      }
    })
  }, [])

  const recordRecentLesson = useCallback(
    (lesson: Omit<RecentLesson, 'visitedAt'> & { visitedAt?: number }) => {
      setState((s) => ({
        ...s,
        recentLessons: upsertRecentLesson(s.recentLessons, {
          ...lesson,
          visitedAt: lesson.visitedAt ?? Date.now(),
        }),
      }))
    },
    [],
  )

  const replaceState = useCallback((next: AppState) => {
    setState(next)
  }, [])

  const pack = useMemo(() => {
    void contentTick
    return state.targetLanguage ? getPack(state.targetLanguage) : null
  }, [state.targetLanguage, contentTick])

  const value = useMemo(
    () => ({
      state,
      contentReady,
      persistent,
      savedAt,
      setTargetLanguage,
      completeOnboarding,
      resetOnboarding,
      updateSettings,
      setStars,
      toggleCollection,
      isInCollection,
      getProgress,
      recordPractice,
      recordRecentLesson,
      replaceState,
      pack,
    }),
    [
      state,
      contentReady,
      persistent,
      savedAt,
      setTargetLanguage,
      completeOnboarding,
      resetOnboarding,
      updateSettings,
      setStars,
      toggleCollection,
      isInCollection,
      getProgress,
      recordPractice,
      recordRecentLesson,
      replaceState,
      pack,
    ],
  )

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>
}

export function useApp() {
  const ctx = useContext(AppContext)
  if (!ctx) throw new Error('useApp must be used within AppProvider')
  return ctx
}
