import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { supabase, supabaseConfigured } from '../lib/supabase'

export function AuthCallback() {
  const navigate = useNavigate()
  const [message, setMessage] = useState('Finishing sign-in…')

  useEffect(() => {
    if (!supabaseConfigured) {
      setMessage('Auth is not configured.')
      return
    }

    let settled = false
    const finish = (ok: boolean, detail?: string) => {
      if (settled) return
      settled = true
      if (!ok) setMessage(detail ?? 'Sign-in failed.')
      navigate(ok ? '/' : '/', { replace: true })
    }

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event, session) => {
      if (event === 'SIGNED_IN' || session) finish(true)
    })

    void supabase.auth.getSession().then(({ data, error }) => {
      if (error) {
        finish(false, error.message)
        return
      }
      if (data.session) finish(true)
    })

    const timeout = window.setTimeout(() => {
      finish(false, 'Sign-in timed out. Try again from the home screen.')
    }, 12000)

    return () => {
      settled = true
      subscription.unsubscribe()
      window.clearTimeout(timeout)
    }
  }, [navigate])

  return (
    <div className="onboarding">
      <div className="onboarding-card">
        <div className="brand-mark">Fluency</div>
        <h1>Signing you in</h1>
        <p className="lead">{message}</p>
      </div>
    </div>
  )
}
