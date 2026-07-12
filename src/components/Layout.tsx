import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import type { User } from '@supabase/supabase-js'
import { useApp } from '../context/AppContext'
import { useAuth } from '../context/AuthContext'

const links = [
  { to: '/', label: 'Home', icon: '⌂', section: 'MAIN' },
  { to: '/guide', label: 'Guide', icon: 'ⓘ', section: 'MAIN' },
  { to: '/islands', label: 'Islands', icon: '▦', section: 'LEARN' },
  { to: '/vocabulary', label: 'Vocabulary Builder', icon: 'Aa', section: 'LEARN' },
  { to: '/collections', label: 'My Collections', icon: '★', section: 'LEARN' },
  { to: '/stats', label: 'Stats', icon: '◉', section: 'YOU' },
  { to: '/profile', label: 'Profile', icon: '☺', section: 'YOU' },
]

function displayName(user: User) {
  const meta = user.user_metadata ?? {}
  const name = String(meta.full_name ?? meta.name ?? '').trim()
  if (name) return name
  if (user.email) return user.email.split('@')[0] ?? user.email
  return 'Account'
}

function initials(name: string) {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  if (parts.length >= 2) return `${parts[0]![0] ?? ''}${parts[1]![0] ?? ''}`.toUpperCase()
  return name.slice(0, 2).toUpperCase() || '?'
}

export function Layout() {
  const { pack } = useApp()
  const { user } = useAuth()
  const navigate = useNavigate()
  const name = user ? displayName(user) : null
  const avatarUrl = user?.user_metadata?.avatar_url as string | undefined

  const sections = ['MAIN', 'LEARN', 'YOU'] as const

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-name">Fluency</div>
          <div className="brand-sub">Language Learning</div>
        </div>

        {pack && (
          <button className="lang-pill" onClick={() => navigate('/profile')} type="button">
            <span style={{ fontSize: '1.35rem' }}>{pack.flag}</span>
            <span>
              <div className="lang-pill-label">Learning</div>
              <strong style={{ fontWeight: 800 }}>{pack.name}</strong>
            </span>
          </button>
        )}

        {sections.map((section) => (
          <div className="nav-section" key={section}>
            <div className="nav-label">{section}</div>
            {links
              .filter((l) => l.section === section)
              .map((l) => (
                <NavLink
                  key={l.to}
                  to={l.to}
                  end={l.to === '/'}
                  className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
                >
                  <span className="nav-icon">{l.icon}</span>
                  <span>{l.label}</span>
                </NavLink>
              ))}
          </div>
        ))}

        <div className="mobile-nav">
          {links.slice(0, 6).map((l) => (
              <NavLink
                key={l.to}
                to={l.to}
                end={l.to === '/'}
                className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
              >
                {l.icon} {l.label.split(' ')[0]}
              </NavLink>
            ))}
        </div>

        <div className={`sidebar-tip${user ? ' sidebar-tip-user' : ''}`}>
          {user && name ? (
            <button
              className="sidebar-user"
              type="button"
              title={user.email ?? name}
              aria-label={`Signed in as ${name}. Open profile`}
              onClick={() => navigate('/profile')}
            >
              {avatarUrl ? (
                <img
                  className="sidebar-user-avatar"
                  src={avatarUrl}
                  alt=""
                  referrerPolicy="no-referrer"
                />
              ) : (
                <span className="sidebar-user-avatar sidebar-user-initials" aria-hidden="true">
                  {initials(name)}
                </span>
              )}
              <span className="sidebar-user-name">{name}</span>
            </button>
          ) : (
            <button className="btn" type="button" onClick={() => navigate('/sign-in')}>
              Sign in
            </button>
          )}
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  )
}
