import { useState } from 'react'
import { useAuth } from '../context/AuthContext'

export function GoogleSignInButton({ label = 'Continue with Google' }: { label?: string }) {
  const { configured, signInWithGoogle } = useAuth()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!configured) return null

  return (
    <div className="auth-google">
      <button
        className="btn btn-google"
        type="button"
        disabled={busy}
        onClick={() => {
          setBusy(true)
          setError(null)
          void signInWithGoogle()
            .catch((err: unknown) => {
              setError(err instanceof Error ? err.message : 'Sign-in failed')
              setBusy(false)
            })
        }}
      >
        <svg aria-hidden="true" width="18" height="18" viewBox="0 0 48 48">
          <path
            fill="#FFC107"
            d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.3 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3 0 5.8 1.1 7.9 3l5.7-5.7C34.2 6.1 29.4 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.5-.4-3.5z"
          />
          <path
            fill="#FF3D00"
            d="M6.3 14.7l6.6 4.8C14.7 16 19 12 24 12c3 0 5.8 1.1 7.9 3l5.7-5.7C34.2 6.1 29.4 4 24 4 16.1 4 9.2 8.5 6.3 14.7z"
          />
          <path
            fill="#4CAF50"
            d="M24 44c5.2 0 10-2 13.5-5.2l-6.2-5.2C29.3 35.9 26.8 37 24 37c-5.3 0-9.7-3.3-11.3-8l-6.5 5C9.1 39.5 16 44 24 44z"
          />
          <path
            fill="#1976D2"
            d="M43.6 20.5H42V20H24v8h11.3c-1.3 3.7-4.6 6.4-8.3 7.5l.1.1 6.2 5.2C35 42.4 44 36 44 24c0-1.3-.1-2.5-.4-3.5z"
          />
        </svg>
        {busy ? 'Redirecting…' : label}
      </button>
      {error ? <p className="auth-error">{error}</p> : null}
    </div>
  )
}
