import { useRef, useState } from 'react'
import { getPack } from '../data'
import { useApp } from '../context/AppContext'
import { downloadBackup, parseBackup, summarize } from '../lib/backup'
import { formatRelativeTime } from '../lib/storage'
import type { AppState, LanguageCode } from '../types'

const CODES: LanguageCode[] = ['es', 'fr']

type Notice = { tone: 'ok' | 'error'; text: string }

export function Profile() {
  const { state, pack, setTargetLanguage, resetOnboarding, replaceState, persistent, savedAt } =
    useApp()
  const fileInput = useRef<HTMLInputElement>(null)
  const [notice, setNotice] = useState<Notice | null>(null)
  const [pending, setPending] = useState<{ state: AppState; name: string } | null>(null)

  const stats = summarize(state)

  const handleFile = async (file: File) => {
    setNotice(null)
    try {
      const incoming = parseBackup(await file.text())
      setPending({ state: incoming, name: file.name })
    } catch (err) {
      setPending(null)
      setNotice({ tone: 'error', text: err instanceof Error ? err.message : 'Could not read that file.' })
    }
  }

  const confirmRestore = () => {
    if (!pending) return
    replaceState(pending.state)
    const s = summarize(pending.state)
    setPending(null)
    setNotice({
      tone: 'ok',
      text: `Restored ${s.starred} starred sentences and ${s.collections} saved items.`,
    })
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
        <h2>Your progress</h2>
        <p style={{ marginBottom: '0.85rem' }}>
          {persistent ? (
            <>
              Everything is stored in this browser and reloads automatically — no account needed.
              {savedAt ? ` Last saved ${formatRelativeTime(savedAt)}.` : ''}
            </>
          ) : (
            <>
              <strong>This browser is not saving progress.</strong> You are likely in a private
              window or have site data blocked. Download a backup before you close the tab.
            </>
          )}
        </p>

        <div className="backup-stats">
          <div>
            <strong>{stats.starred}</strong>
            <span>starred sentences</span>
          </div>
          <div>
            <strong>{stats.collections}</strong>
            <span>in collections</span>
          </div>
          <div>
            <strong>{stats.minutes}</strong>
            <span>minutes practiced</span>
          </div>
        </div>

        <p style={{ margin: '0.85rem 0' }}>
          Browser storage is cleared if you wipe site data or switch devices. Download a backup file
          to keep a copy you can restore anywhere.
        </p>

        <div className="backup-actions">
          <button className="btn btn-primary" type="button" onClick={() => downloadBackup(state)}>
            Download my progress
          </button>
          <button className="btn btn-secondary" type="button" onClick={() => fileInput.current?.click()}>
            Restore from file
          </button>
          <input
            ref={fileInput}
            type="file"
            accept="application/json,.json"
            hidden
            onChange={(e) => {
              const file = e.target.files?.[0]
              // Reset so picking the same file twice still fires onChange.
              e.target.value = ''
              if (file) void handleFile(file)
            }}
          />
        </div>

        {pending ? (
          <div className="backup-confirm">
            <p>
              <strong>{pending.name}</strong> contains {summarize(pending.state).starred} starred
              sentences and {summarize(pending.state).collections} saved items. Restoring{' '}
              <strong>replaces</strong> your current progress.
            </p>
            <div className="backup-actions">
              <button className="btn btn-primary" type="button" onClick={confirmRestore}>
                Replace my progress
              </button>
              <button className="btn btn-ghost" type="button" onClick={() => setPending(null)}>
                Cancel
              </button>
            </div>
          </div>
        ) : null}

        {notice ? (
          <p className={`backup-notice backup-notice-${notice.tone}`}>{notice.text}</p>
        ) : null}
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
        <p style={{ marginBottom: '0.85rem' }}>
          Return to the language picker welcome flow. Your stars and collections are kept.
        </p>
        <button className="btn btn-secondary" type="button" onClick={resetOnboarding}>
          Restart setup
        </button>
      </div>
    </div>
  )
}
