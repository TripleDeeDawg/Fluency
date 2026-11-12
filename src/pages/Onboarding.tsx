import { useState } from 'react'
import { ALL_LANGUAGE_CODES, getPack } from '../data'
import { useApp } from '../context/AppContext'
import type { LanguageCode } from '../types'

const LANGUAGES: { code: LanguageCode; flag: string; name: string; nativeName: string }[] =
  ALL_LANGUAGE_CODES.map((code) => {
    const pack = getPack(code)
    return {
      code,
      flag: pack.flag,
      name: pack.name,
      nativeName: pack.nativeName,
    }
  })

export function Onboarding() {
  const { completeOnboarding, contentReady } = useApp()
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
