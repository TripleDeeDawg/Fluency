import type { AppState, LanguageCode, SentenceProgress } from '../types'
import { ALL_LANGUAGE_CODES } from '../languages'
import { defaultSettings, defaultState } from './storage'

const IDB_NAME = 'fluency-local-data'
const IDB_STORE = 'handles'
const HANDLE_KEY = 'user-data-folder'

type DirectoryPickerWindow = Window & {
  showDirectoryPicker?: (options?: {
    id?: string
    mode?: 'read' | 'readwrite'
  }) => Promise<FileSystemDirectoryHandle>
}

function getPickerWindow(): DirectoryPickerWindow {
  return window as DirectoryPickerWindow
}

export function supportsFolderSync() {
  return typeof window !== 'undefined' && typeof getPickerWindow().showDirectoryPicker === 'function'
}

function openHandleDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(IDB_NAME, 1)
    request.onupgradeneeded = () => {
      const db = request.result
      if (!db.objectStoreNames.contains(IDB_STORE)) {
        db.createObjectStore(IDB_STORE)
      }
    }
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error ?? new Error('Failed to open IndexedDB'))
  })
}

async function saveDirectoryHandle(handle: FileSystemDirectoryHandle) {
  const db = await openHandleDb()
  await new Promise<void>((resolve, reject) => {
    const tx = db.transaction(IDB_STORE, 'readwrite')
    tx.objectStore(IDB_STORE).put(handle, HANDLE_KEY)
    tx.oncomplete = () => resolve()
    tx.onerror = () => reject(tx.error ?? new Error('Failed to save folder handle'))
  })
  db.close()
}

async function loadDirectoryHandle(): Promise<FileSystemDirectoryHandle | null> {
  const db = await openHandleDb()
  const handle = await new Promise<FileSystemDirectoryHandle | null>((resolve, reject) => {
    const tx = db.transaction(IDB_STORE, 'readonly')
    const request = tx.objectStore(IDB_STORE).get(HANDLE_KEY)
    request.onsuccess = () => resolve((request.result as FileSystemDirectoryHandle | undefined) ?? null)
    request.onerror = () => reject(request.error ?? new Error('Failed to load folder handle'))
  })
  db.close()
  return handle
}

async function clearDirectoryHandle() {
  const db = await openHandleDb()
  await new Promise<void>((resolve, reject) => {
    const tx = db.transaction(IDB_STORE, 'readwrite')
    tx.objectStore(IDB_STORE).delete(HANDLE_KEY)
    tx.oncomplete = () => resolve()
    tx.onerror = () => reject(tx.error ?? new Error('Failed to clear folder handle'))
  })
  db.close()
}

async function ensurePermission(
  handle: FileSystemDirectoryHandle,
  mode: 'read' | 'readwrite' = 'readwrite',
) {
  const permissioned = handle as FileSystemDirectoryHandle & {
    queryPermission?: (options?: { mode?: 'read' | 'readwrite' }) => Promise<PermissionState>
    requestPermission?: (options?: { mode?: 'read' | 'readwrite' }) => Promise<PermissionState>
  }

  if (permissioned.queryPermission) {
    const current = await permissioned.queryPermission({ mode })
    if (current === 'granted') return true
  }
  if (permissioned.requestPermission) {
    const next = await permissioned.requestPermission({ mode })
    return next === 'granted'
  }
  return true
}

async function getOrCreateDir(
  parent: FileSystemDirectoryHandle,
  name: string,
): Promise<FileSystemDirectoryHandle> {
  return parent.getDirectoryHandle(name, { create: true })
}

async function writeJsonFile(
  dir: FileSystemDirectoryHandle,
  name: string,
  data: unknown,
) {
  const fileHandle = await dir.getFileHandle(name, { create: true })
  const writable = await fileHandle.createWritable()
  await writable.write(`${JSON.stringify(data, null, 2)}\n`)
  await writable.close()
}

async function readJsonFile<T>(dir: FileSystemDirectoryHandle, name: string): Promise<T | null> {
  try {
    const fileHandle = await dir.getFileHandle(name)
    const file = await fileHandle.getFile()
    const text = await file.text()
    return JSON.parse(text) as T
  } catch {
    return null
  }
}

function progressByLanguage(state: AppState): Record<LanguageCode, Record<string, SentenceProgress>> {
  const result = Object.fromEntries(ALL_LANGUAGE_CODES.map((code) => [code, {}])) as Record<
    LanguageCode,
    Record<string, SentenceProgress>
  >

  for (const [key, value] of Object.entries(state.sentenceProgress)) {
    const colon = key.indexOf(':')
    if (colon <= 0) continue
    const lang = key.slice(0, colon) as LanguageCode
    const id = key.slice(colon + 1)
    if (ALL_LANGUAGE_CODES.includes(lang) && id) {
      result[lang][id] = value
    }
  }

  return result
}

export function buildUserDataFiles(state: AppState) {
  const byLang = progressByLanguage(state)
  const progressFiles = Object.fromEntries(
    ALL_LANGUAGE_CODES.map((code) => [`progress/${code}.json`, byLang[code]]),
  ) as Record<`progress/${LanguageCode}.json`, Record<string, SentenceProgress>>

  return {
    'state.json': state,
    'settings.json': state.settings,
    'stats.json': {
      practiceMinutes: state.practiceMinutes,
      sessionsToday: state.sessionsToday,
      lastPracticeDate: state.lastPracticeDate,
      nativeLanguage: state.nativeLanguage,
      targetLanguage: state.targetLanguage,
      onboarded: state.onboarded,
    },
    'collections.json': state.collections,
    'recent-lessons.json': state.recentLessons,
    ...progressFiles,
  }
}

async function writeStateFiles(root: FileSystemDirectoryHandle, state: AppState) {
  const progressDir = await getOrCreateDir(root, 'progress')
  const files = buildUserDataFiles(state)

  await writeJsonFile(root, 'state.json', files['state.json'])
  await writeJsonFile(root, 'settings.json', files['settings.json'])
  await writeJsonFile(root, 'stats.json', files['stats.json'])
  await writeJsonFile(root, 'collections.json', files['collections.json'])
  await writeJsonFile(root, 'recent-lessons.json', files['recent-lessons.json'])
  for (const code of ALL_LANGUAGE_CODES) {
    await writeJsonFile(progressDir, `${code}.json`, files[`progress/${code}.json`])
  }
}

function mergeProgressMaps(
  ...maps: Array<Record<string, SentenceProgress> | null | undefined>
): Record<string, SentenceProgress> {
  const out: Record<string, SentenceProgress> = {}
  for (const map of maps) {
    if (!map) continue
    for (const [id, value] of Object.entries(map)) {
      const prev = out[id]
      out[id] = {
        stars: Math.max(prev?.stars ?? 0, value.stars ?? 0),
        revealed: Boolean(prev?.revealed || value.revealed),
      }
    }
  }
  return out
}

function flattenLangProgress(
  lang: LanguageCode,
  map: Record<string, SentenceProgress> | null | undefined,
): Record<string, SentenceProgress> {
  if (!map) return {}
  const out: Record<string, SentenceProgress> = {}
  for (const [id, value] of Object.entries(map)) {
    out[`${lang}:${id}`] = value
  }
  return out
}

export async function connectDataFolder(): Promise<string> {
  const picker = getPickerWindow().showDirectoryPicker
  if (!picker) {
    throw new Error('Folder access is not supported in this browser. Use Chrome or Edge.')
  }

  const handle = await picker({ id: 'fluency-user-data', mode: 'readwrite' })
  const allowed = await ensurePermission(handle, 'readwrite')
  if (!allowed) {
    throw new Error('Permission to write the data folder was denied.')
  }

  await saveDirectoryHandle(handle)
  return handle.name
}

export async function disconnectDataFolder() {
  await clearDirectoryHandle()
}

export async function getConnectedFolderName(): Promise<string | null> {
  const handle = await loadDirectoryHandle()
  return handle?.name ?? null
}

export async function restoreFolderAccess(): Promise<{ name: string; ready: boolean } | null> {
  const handle = await loadDirectoryHandle()
  if (!handle) return null
  const ready = await ensurePermission(handle, 'readwrite')
  return { name: handle.name, ready }
}

export async function writeStateToConnectedFolder(state: AppState): Promise<boolean> {
  const handle = await loadDirectoryHandle()
  if (!handle) return false
  const allowed = await ensurePermission(handle, 'readwrite')
  if (!allowed) return false
  await writeStateFiles(handle, state)
  return true
}

export async function readStateFromConnectedFolder(): Promise<AppState | null> {
  const handle = await loadDirectoryHandle()
  if (!handle) return null
  const allowed = await ensurePermission(handle, 'readwrite')
  if (!allowed) return null

  const full = await readJsonFile<Partial<AppState>>(handle, 'state.json')
  if (full && typeof full === 'object') {
    return {
      ...defaultState,
      ...full,
      settings: { ...defaultSettings, ...full.settings },
      sentenceProgress: full.sentenceProgress ?? {},
      collections: full.collections ?? [],
      recentLessons: full.recentLessons ?? [],
    }
  }

  const settings = await readJsonFile<AppState['settings']>(handle, 'settings.json')
  const stats = await readJsonFile<{
    practiceMinutes?: number
    sessionsToday?: number
    lastPracticeDate?: string | null
    nativeLanguage?: AppState['nativeLanguage']
    targetLanguage?: AppState['targetLanguage']
    onboarded?: boolean
  }>(handle, 'stats.json')
  const collections = await readJsonFile<string[]>(handle, 'collections.json')
  const recentLessons = await readJsonFile<AppState['recentLessons']>(handle, 'recent-lessons.json')

  let progressDir: FileSystemDirectoryHandle | null = null
  try {
    progressDir = await handle.getDirectoryHandle('progress')
  } catch {
    progressDir = null
  }

  const progressMaps = await Promise.all(
    ALL_LANGUAGE_CODES.map(async (code) => {
      if (!progressDir) return flattenLangProgress(code, null)
      const map = await readJsonFile<Record<string, SentenceProgress>>(progressDir, `${code}.json`)
      return flattenLangProgress(code, map)
    }),
  )

  if (
    !settings &&
    !stats &&
    !collections &&
    !recentLessons &&
    progressMaps.every((map) => Object.keys(map).length === 0)
  ) {
    return null
  }

  return {
    ...defaultState,
    nativeLanguage: stats?.nativeLanguage ?? defaultState.nativeLanguage,
    targetLanguage: stats?.targetLanguage ?? null,
    onboarded: stats?.onboarded ?? false,
    practiceMinutes: stats?.practiceMinutes ?? 0,
    sessionsToday: stats?.sessionsToday ?? 0,
    lastPracticeDate: stats?.lastPracticeDate ?? null,
    settings: { ...defaultSettings, ...settings },
    collections: collections ?? [],
    recentLessons: recentLessons ?? [],
    sentenceProgress: mergeProgressMaps(...progressMaps),
  }
}

export function downloadStateBackup(state: AppState) {
  const blob = new Blob([`${JSON.stringify(state, null, 2)}\n`], {
    type: 'application/json',
  })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  const stamp = new Date().toISOString().slice(0, 10)
  anchor.href = url
  anchor.download = `fluency-backup-${stamp}.json`
  anchor.click()
  URL.revokeObjectURL(url)
}

export async function importStateFromFile(file: File): Promise<AppState> {
  const text = await file.text()
  const parsed = JSON.parse(text) as Partial<AppState>
  if (!parsed || typeof parsed !== 'object') {
    throw new Error('Invalid backup file')
  }
  return {
    ...defaultState,
    ...parsed,
    settings: { ...defaultSettings, ...parsed.settings },
    sentenceProgress: parsed.sentenceProgress ?? {},
    collections: parsed.collections ?? [],
    recentLessons: parsed.recentLessons ?? [],
  }
}

export function mergeLocalAndFolder(local: AppState, folder: AppState): AppState {
  const sentenceProgress = { ...local.sentenceProgress }
  for (const [key, value] of Object.entries(folder.sentenceProgress)) {
    const prev = sentenceProgress[key]
    sentenceProgress[key] = {
      stars: Math.max(prev?.stars ?? 0, value.stars ?? 0),
      revealed: Boolean(prev?.revealed || value.revealed),
    }
  }

  const collections = Array.from(new Set([...local.collections, ...folder.collections]))
  const recentLessons = [...folder.recentLessons, ...local.recentLessons]
    .filter((lesson, index, list) => list.findIndex((item) => item.id === lesson.id) === index)
    .sort((a, b) => b.visitedAt - a.visitedAt)
    .slice(0, 20)

  const localDate = local.lastPracticeDate
  const folderDate = folder.lastPracticeDate
  const preferFolderDate = Boolean(folderDate && (!localDate || folderDate >= localDate))

  return {
    ...local,
    nativeLanguage: folder.nativeLanguage || local.nativeLanguage,
    targetLanguage: folder.targetLanguage ?? local.targetLanguage,
    onboarded: folder.onboarded || local.onboarded,
    settings: { ...local.settings, ...folder.settings },
    sentenceProgress,
    collections,
    recentLessons,
    practiceMinutes: Math.max(local.practiceMinutes, folder.practiceMinutes),
    sessionsToday: preferFolderDate ? folder.sessionsToday : local.sessionsToday,
    lastPracticeDate: preferFolderDate ? folderDate : localDate,
  }
}
