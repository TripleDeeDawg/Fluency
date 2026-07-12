import { useState } from 'react'
import { Link } from 'react-router-dom'
import { getPack } from '../data'
import { useApp } from '../context/AppContext'
import { useAuth } from '../context/AuthContext'
import type { LanguageCode } from '../types'

const CODES: LanguageCode[] = ['es', 'fr']

export function Profile() {
  const { state, pack, setTargetLanguage, resetOnboarding, syncing } = useApp()
  const { user, configured, signOut } = useAuth()
  const [signingOut, setSigningOut] = useState(false)

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Profile</h1>
          <p>Native: English · Target: {pack?.name ?? '—'}</p>
        </div>
      </div>

      {configured ? (
        <div className="panel">
          <h2>Account</h2>
          {user ? (
            <>
              <div className="account-row">
                {user.user_metadata?.avatar_url ? (
                  <img
                    className="account-avatar"
                    src={user.user_metadata.avatar_url as string}
                    alt=""
                    referrerPolicy="no-referrer"
                  />
                ) : (
                  <div className="account-avatar account-avatar-fallback">
                    {(user.email ?? '?').slice(0, 1).toUpperCase()}
                  </div>
                )}
                <div>
                  <strong>
                    {(user.user_metadata?.full_name as string | undefined) ??
                      (user.user_metadata?.name as string | undefined) ??
                      'Signed in'}
                  </strong>
                  <p>{user.email}</p>
                  <p style={{ marginTop: '0.25rem' }}>
                    {syncing ? 'Syncing progress…' : 'Progress saved to your account'}
                  </p>
                </div>
              </div>
              <button
                className="btn btn-secondary"
                type="button"
                disabled={signingOut}
                style={{ marginTop: '1rem' }}
                onClick={() => {
                  setSigningOut(true)
                  void signOut().finally(() => setSigningOut(false))
                }}
              >
                {signingOut ? 'Signing out…' : 'Sign out'}
              </button>
            </>
          ) : (
            <>
              <p style={{ marginBottom: '0.85rem' }}>
                Sign in with email or Google to keep stars, collections, and practice stats across
                devices.
              </p>
              <Link className="btn btn-primary" to="/sign-in">
                Sign in
              </Link>
            </>
          )}
        </div>
      ) : null}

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
