import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useApp } from '../context/AppContext'
import { useAuth } from '../context/AuthContext'
import type { LanguageCode } from '../types'

const LANGUAGES: { code: LanguageCode; flag: string; name: string; nativeName: string }[] = [
  { code: 'es', flag: '🇪🇸', name: 'Spanish', nativeName: 'Español' },
  { code: 'fr', flag: '🇫🇷', name: 'French', nativeName: 'Français' },
]

export function Onboarding() {
  const { completeOnboarding, contentReady, syncing } = useApp()
  const { user, configured } = useAuth()
  const [step, setStep] = useState<'native' | 'target'>('native')

  return (
    <div className="onboarding">
      <div className="onboarding-card">
        <div className="brand-mark">Fluency</div>
        {step === 'native' ? (
          <>
            <h1>What is your native language?</h1>
            <p className="lead">We build practice from an English speaker’s perspective for now.</p>
            <div className="lang-list">
              <button className="lang-option" type="button" onClick={() => setStep('target')}>
                <span className="flag">🇺🇸</span>
                <span>
                  <strong>English</strong>
                  <div style={{ color: 'var(--text-muted)', fontSize: '0.9rem', fontWeight: 500 }}>
                    English
                  </div>
                </span>
              </button>
            </div>
            {configured ? (
              <div className="auth-block">
                <div className="auth-divider">
                  <span>Save progress across devices</span>
                </div>
                {user ? (
                  <p className="auth-signed-in">
                    Signed in as <strong>{user.email}</strong>
                    {syncing ? ' · Syncing…' : ''}
                  </p>
                ) : (
                  <Link className="btn btn-primary" to="/sign-in" style={{ width: '100%' }}>
                    Sign in
                  </Link>
                )}
              </div>
            ) : null}
          </>
        ) : (
          <>
            <h1>Great choice! Now pick your goal</h1>
            <p className="lead">
              What language do you want to learn?
              {!contentReady ? ' Loading full island content…' : ''}
            </p>
            <div className="lang-list">
              {LANGUAGES.map((lang) => (
                <button
                  key={lang.code}
                  className="lang-option"
                  type="button"
                  onClick={() => completeOnboarding(lang.code)}
                >
                  <span className="flag">{lang.flag}</span>
                  <span>
                    <strong>{lang.name}</strong>
                    <div style={{ color: 'var(--text-muted)', fontSize: '0.9rem', fontWeight: 500 }}>
                      {lang.nativeName}
                    </div>
                  </span>
                </button>
              ))}
            </div>
            <button
              className="btn btn-ghost"
              style={{ marginTop: '1rem' }}
              type="button"
              onClick={() => setStep('native')}
              aria-label="Back"
            >
              ←
            </button>
          </>
        )}
      </div>
    </div>
  )
}
