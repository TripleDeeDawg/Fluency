import { sanitizeState } from './storage'
import type { AppState } from '../types'

export const BACKUP_FORMAT = 'fluency-progress'
export const BACKUP_VERSION = 1

export interface BackupFile {
  format: typeof BACKUP_FORMAT
  version: number
  exportedAt: string
  state: AppState
}

export function buildBackup(state: AppState): BackupFile {
  return {
    format: BACKUP_FORMAT,
    version: BACKUP_VERSION,
    exportedAt: new Date().toISOString(),
    state,
  }
}

function timestampSlug(date = new Date()) {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}-${pad(
    date.getHours(),
  )}${pad(date.getMinutes())}`
}

/** Trigger a browser download of the current progress as a JSON file. */
export function downloadBackup(state: AppState) {
  const blob = new Blob([JSON.stringify(buildBackup(state), null, 2)], {
    type: 'application/json',
  })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `fluency-progress-${timestampSlug()}.json`
  document.body.appendChild(link)
  link.click()
  link.remove()
  // Revoke on the next tick so Safari has started the download.
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

/**
 * Parse a backup file's text into an AppState. Accepts both the wrapped backup
 * shape and a bare state object (e.g. copied straight out of localStorage).
 */
export function parseBackup(text: string): AppState {
  let raw: unknown
  try {
    raw = JSON.parse(text)
  } catch {
    throw new Error('That file is not valid JSON.')
  }
  if (!raw || typeof raw !== 'object') {
    throw new Error('That file does not contain progress data.')
  }
  const candidate = raw as Partial<BackupFile> & Partial<AppState>
  const state = candidate.format === BACKUP_FORMAT ? candidate.state : candidate

  if (!state || typeof state !== 'object') {
    throw new Error('That file does not contain progress data.')
  }
  const hasProgressFields =
    'sentenceProgress' in state ||
    'collections' in state ||
    'targetLanguage' in state ||
    'practiceMinutes' in state
  if (!hasProgressFields) {
    throw new Error('That file does not look like a Fluency progress backup.')
  }
  return sanitizeState(state)
}

export function summarize(state: AppState) {
  const starred = Object.values(state.sentenceProgress).filter((p) => p.stars > 0).length
  return {
    starred,
    collections: state.collections.length,
    minutes: Math.round(state.practiceMinutes),
  }
}
