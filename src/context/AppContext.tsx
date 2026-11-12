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
  connectDataFolder,
  disconnectDataFolder,
  downloadStateBackup,
  getConnectedFolderName,
  importStateFromFile,
  mergeLocalAndFolder,
  readStateFromConnectedFolder,
  restoreFolderAccess,
  supportsFolderSync,
  writeStateToConnectedFolder,
} from '../lib/localData'
import { loadState, saveState, todayKey, upsertRecentLesson } from '../lib/storage'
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
  dataFolderName: string | null
  dataFolderReady: boolean
  folderSyncSupported: boolean
  savingToFolder: boolean
  connectFolder: () => Promise<void>
  disconnectFolder: () => Promise<void>
  exportBackup: () => void
  importBackup: (file: File) => Promise<void>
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
  pack: LanguagePack | null
}

const AppContext = createContext<AppContextValue | null>(null)

export function AppProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AppState>(() => loadState())
  const [contentReady, setContentReady] = useState(false)
  const [contentTick, setContentTick] = useState(0)
  const [dataFolderName, setDataFolderName] = useState<string | null>(null)
  const [dataFolderReady, setDataFolderReady] = useState(false)
  const [savingToFolder, setSavingToFolder] = useState(false)
  const folderHydratedRef = useRef(false)
  const folderSyncSupported = supportsFolderSync()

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
    if (!folderSyncSupported) return

    let cancelled = false
    void (async () => {
      try {
        const restored = await restoreFolderAccess()
        if (cancelled) return
        if (!restored) {
          const name = await getConnectedFolderName()
          if (!cancelled) {
            setDataFolderName(name)
            setDataFolderReady(false)
          }
          return
        }

        setDataFolderName(restored.name)
        setDataFolderReady(restored.ready)

        if (restored.ready && !folderHydratedRef.current) {
          const fromFolder = await readStateFromConnectedFolder()
          if (cancelled) return
          folderHydratedRef.current = true
          if (fromFolder) {
            setState((prev) => {
              const merged = mergeLocalAndFolder(prev, fromFolder)
              saveState(merged)
              return merged
            })
          }
        }
      } catch (err) {
        console.error('Failed to restore data folder', err)
      }
    })()

    return () => {
      cancelled = true
    }
  }, [folderSyncSupported])

  useEffect(() => {
    saveState(state)

    if (!dataFolderReady) return

    const handle = window.setTimeout(() => {
      setSavingToFolder(true)
      void writeStateToConnectedFolder(state)
        .catch((err) => console.error('Failed to write data folder', err))
        .finally(() => setSavingToFolder(false))
    }, 500)

    return () => window.clearTimeout(handle)
  }, [state, dataFolderReady])

  const connectFolder = useCallback(async () => {
    const name = await connectDataFolder()
    setDataFolderName(name)
    setDataFolderReady(true)
    folderHydratedRef.current = true
    await writeStateToConnectedFolder(state)
  }, [state])

  const disconnectFolder = useCallback(async () => {
    await disconnectDataFolder()
    setDataFolderName(null)
    setDataFolderReady(false)
    folderHydratedRef.current = false
  }, [])

  const exportBackup = useCallback(() => {
    downloadStateBackup(state)
  }, [state])

  const importBackup = useCallback(async (file: File) => {
    const next = await importStateFromFile(file)
    setState(next)
    saveState(next)
    if (dataFolderReady) {
      await writeStateToConnectedFolder(next)
    }
  }, [dataFolderReady])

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

  const pack = useMemo(() => {
    void contentTick
    return state.targetLanguage ? getPack(state.targetLanguage) : null
  }, [state.targetLanguage, contentTick])

  const value = useMemo(
    () => ({
      state,
      contentReady,
      dataFolderName,
      dataFolderReady,
      folderSyncSupported,
      savingToFolder,
      connectFolder,
      disconnectFolder,
      exportBackup,
      importBackup,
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
      pack,
    }),
    [
      state,
      contentReady,
      dataFolderName,
      dataFolderReady,
      folderSyncSupported,
      savingToFolder,
      connectFolder,
      disconnectFolder,
      exportBackup,
      importBackup,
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
