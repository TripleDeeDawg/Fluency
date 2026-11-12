import { useRef, useState } from 'react'
import { ALL_LANGUAGE_CODES, getPack } from '../data'
import { useApp } from '../context/AppContext'
import type { LanguageCode } from '../types'

const CODES: LanguageCode[] = ALL_LANGUAGE_CODES

export function Profile() {
  const {
    state,
    pack,
    setTargetLanguage,
    resetOnboarding,
    folderSyncSupported,
    dataFolderName,
    dataFolderReady,
    savingToFolder,
    connectFolder,
    disconnectFolder,
    exportBackup,
    importBackup,
  } = useApp()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const run = async (action: () => Promise<void>, success: string) => {
    setBusy(true)
    setError(null)
    setMessage(null)
    try {
      await action()
      setMessage(success)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Profile</h1>
          <p>Native: English · Target: {pack?.name ?? '—'}</p>
        </div>
      </div>

      <div className="panel">
        <h2>Local data</h2>
        <p style={{ marginBottom: '0.85rem' }}>
          Progress is always saved in this browser. Optionally connect a folder on your computer
          (Chrome/Edge) so stars, collections, and stats are written into files as you practice.
        </p>

        {folderSyncSupported ? (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '0.85rem' }}>
            {dataFolderReady && dataFolderName ? (
              <>
                <p style={{ margin: 0, flex: '1 1 100%' }}>
                  Connected to <strong>{dataFolderName}</strong>
                  {savingToFolder ? ' · Saving…' : ' · Up to date'}
                </p>
                <button
                  className="btn btn-secondary"
                  type="button"
                  disabled={busy}
                  onClick={() => void run(disconnectFolder, 'Data folder disconnected')}
                >
                  Disconnect folder
                </button>
              </>
            ) : (
              <button
                className="btn btn-primary"
                type="button"
                disabled={busy}
                onClick={() =>
                  void run(async () => {
                    await connectFolder()
                  }, 'Data folder connected — files will update as you practice')
                }
              >
                Connect data folder
              </button>
            )}
          </div>
        ) : (
          <p style={{ marginBottom: '0.85rem', color: 'var(--text-muted)' }}>
            Folder sync needs Chrome or Edge. You can still export/import a backup JSON file below.
          </p>
        )}

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem' }}>
          <button className="btn btn-secondary" type="button" disabled={busy} onClick={exportBackup}>
            Download backup
          </button>
          <button
            className="btn btn-secondary"
            type="button"
            disabled={busy}
            onClick={() => fileInputRef.current?.click()}
          >
            Import backup
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept="application/json,.json"
            hidden
            onChange={(event) => {
              const file = event.target.files?.[0]
              event.target.value = ''
              if (!file) return
              void run(async () => {
                await importBackup(file)
              }, 'Backup imported')
            }}
          />
        </div>

        {message ? (
          <p className="auth-info" style={{ marginTop: '0.85rem' }}>
            {message}
          </p>
        ) : null}
        {error ? (
          <p className="auth-error" style={{ marginTop: '0.85rem' }}>
            {error}
          </p>
        ) : null}

        <p style={{ marginTop: '1rem', color: 'var(--text-muted)', fontSize: '0.9rem' }}>
          Connected folder layout: <code>state.json</code>, <code>settings.json</code>,{' '}
          <code>stats.json</code>, <code>collections.json</code>, <code>recent-lessons.json</code>,{' '}
          <code>progress/es.json</code> … <code>progress/zh.json</code> (one file per language)
        </p>
      </div>

      <div className="panel">
        <h2>Learning language</h2>
        <p style={{ marginBottom: '0.85rem' }}>Switch anytime — progress is stored per language.</p>
        <div className="lang-list">
          {CODES.map((code) => {
            const p = getPack(code)
            const active = state.targetLanguage === code
            return (
              <button
                key={code}
                className={`lang-option${active ? ' active' : ''}`}
                type="button"
                onClick={() => setTargetLanguage(code)}
              >
                <span className="flag">{p.flag}</span>
                <span>
                  <strong>{p.name}</strong>
                  <div style={{ color: 'var(--text-muted)', fontSize: '0.9rem', fontWeight: 500 }}>
                    {p.nativeName}
                  </div>
                </span>
              </button>
            )
          })}
        </div>
      </div>

      <div className="panel">
        <h2>Reset onboarding</h2>
        <p style={{ marginBottom: '0.85rem' }}>Return to the language picker welcome flow.</p>
        <button className="btn btn-secondary" type="button" onClick={resetOnboarding}>
          Restart setup
        </button>
      </div>
    </div>
  )
}
