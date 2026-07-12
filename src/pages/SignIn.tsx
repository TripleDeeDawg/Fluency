import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { AuthPanel } from '../components/AuthPanel'
import { useAuth } from '../context/AuthContext'

export function SignIn() {
  const { user, configured, loading, signOut } = useAuth()
  const navigate = useNavigate()
  const [signingOut, setSigningOut] = useState(false)

  useEffect(() => {
    if (!loading && user) {
      navigate('/', { replace: true })
    }
  }, [user, loading, navigate])

  return (
    <div className="sign-in-page">
      <div className="sign-in-card">
        <h1>Account</h1>
        {!configured ? (
          <p className="sign-in-lead">Authentication is not configured.</p>
        ) : user ? (
          <>
            <p className="sign-in-lead">You’re signed in as {user.email}. Redirecting…</p>
            <button
              className="btn btn-secondary"
              type="button"
              disabled={signingOut}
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
            <p className="sign-in-lead">
              Sign in with email or Google to keep stars, collections, and practice stats across
              devices.
            </p>
            <AuthPanel />
          </>
        )}
        <Link className="sign-in-back" to="/">
          ← Back to app
        </Link>
      </div>
    </div>
  )
}
