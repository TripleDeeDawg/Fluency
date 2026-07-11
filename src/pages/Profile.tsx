import { getPack } from '../data'
import { useApp } from '../context/AppContext'
import type { LanguageCode } from '../types'

const CODES: LanguageCode[] = ['es', 'fr']

export function Profile() {
  const { state, pack, setTargetLanguage, resetOnboarding } = useApp()

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Profile</h1>
          <p>Native: English · Target: {pack?.name ?? '—'}</p>
        </div>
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
