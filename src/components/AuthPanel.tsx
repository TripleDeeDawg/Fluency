import { useState, type FormEvent } from 'react'
import { useAuth } from '../context/AuthContext'
import { GoogleSignInButton } from './GoogleSignInButton'

type Mode = 'signin' | 'signup' | 'reset'

const MIN_PASSWORD = 8

export function AuthPanel() {
  const { configured, signInWithEmail, signUpWithEmail, resetPassword } = useAuth()
  const [mode, setMode] = useState<Mode>('signin')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [info, setInfo] = useState<string | null>(null)

  if (!configured) return null

  const onSubmit = (event: FormEvent) => {
    event.preventDefault()
    setError(null)
    setInfo(null)

    const trimmedEmail = email.trim()
    if (!trimmedEmail || !trimmedEmail.includes('@')) {
      setError('Enter a valid email address.')
      return
    }

    if (mode !== 'reset' && password.length < MIN_PASSWORD) {
      setError(`Password must be at least ${MIN_PASSWORD} characters.`)
      return
    }

    setBusy(true)
    void (async () => {
      try {
        if (mode === 'signin') {
          await signInWithEmail(trimmedEmail, password)
        } else if (mode === 'signup') {
          const result = await signUpWithEmail(trimmedEmail, password, fullName)
          if (result.status === 'confirm_email') {
            setInfo('Check your email to confirm your account, then sign in.')
            setMode('signin')
            setPassword('')
          }
        } else {
          await resetPassword(trimmedEmail)
          setInfo('Password reset email sent. Check your inbox.')
          setMode('signin')
        }
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : 'Authentication failed')
      } finally {
        setBusy(false)
      }
    })()
  }

  return (
    <div className="auth-panel">
      <form className="auth-form" onSubmit={onSubmit}>
        {mode === 'signup' ? (
          <label>
            Name
            <input
              type="text"
              name="fullName"
              autoComplete="name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Optional"
              disabled={busy}
            />
          </label>
        ) : null}

        <label>
          Email
          <input
            type="email"
            name="email"
            autoComplete="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            disabled={busy}
          />
        </label>

        {mode !== 'reset' ? (
          <label>
            Password
            <input
              type="password"
              name="password"
              autoComplete={mode === 'signup' ? 'new-password' : 'current-password'}
              required
              minLength={MIN_PASSWORD}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={`At least ${MIN_PASSWORD} characters`}
              disabled={busy}
            />
          </label>
        ) : null}

        <button className="btn btn-primary auth-submit" type="submit" disabled={busy}>
          {busy
            ? 'Please wait…'
            : mode === 'signin'
              ? 'Sign in with email'
              : mode === 'signup'
                ? 'Create account'
                : 'Send reset link'}
        </button>
      </form>

      {error ? <p className="auth-error">{error}</p> : null}
      {info ? <p className="auth-info">{info}</p> : null}

      <div className="auth-mode-links">
        {mode === 'signin' ? (
          <>
            <button type="button" className="auth-link" onClick={() => setMode('signup')}>
              Create an account
            </button>
            <button type="button" className="auth-link" onClick={() => setMode('reset')}>
              Forgot password?
            </button>
          </>
        ) : (
          <button
            type="button"
            className="auth-link"
            onClick={() => {
              setMode('signin')
              setError(null)
              setInfo(null)
            }}
          >
            Back to sign in
          </button>
        )}
      </div>

      <div className="auth-divider">
        <span>or</span>
      </div>
      <GoogleSignInButton label="Continue with Google" />
    </div>
  )
}
