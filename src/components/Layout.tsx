import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useApp } from '../context/AppContext'

const links = [
  { to: '/', label: 'Home', icon: '⌂', section: 'MAIN' },
  { to: '/guide', label: 'Guide', icon: 'ⓘ', section: 'MAIN' },
  { to: '/inbox', label: 'Inbox', icon: '✉', section: 'MAIN', disabled: true },
  { to: '/islands', label: 'Islands', icon: '▦', section: 'LEARN' },
  { to: '/vocabulary', label: 'Vocabulary Builder', icon: 'Aa', section: 'LEARN' },
  { to: '/collections', label: 'My Collections', icon: '★', section: 'LEARN' },
  { to: '/stats', label: 'Stats', icon: '◉', section: 'YOU' },
  { to: '/profile', label: 'Profile', icon: '☺', section: 'YOU' },
]

export function Layout() {
  const { pack } = useApp()
  const navigate = useNavigate()

  const sections = ['MAIN', 'LEARN', 'YOU'] as const

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-name">LingoIsle</div>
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
              .map((l) =>
                l.disabled ? (
                  <span key={l.to} className="nav-link disabled" title="Coming soon">
                    <span className="nav-icon">{l.icon}</span>
                    <span>{l.label}</span>
                  </span>
                ) : (
                  <NavLink
                    key={l.to}
                    to={l.to}
                    end={l.to === '/'}
                    className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
                  >
                    <span className="nav-icon">{l.icon}</span>
                    <span>{l.label}</span>
                  </NavLink>
                ),
              )}
          </div>
        ))}

        <div className="mobile-nav">
          {links
            .filter((l) => !l.disabled)
            .slice(0, 6)
            .map((l) => (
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

        <div className="sidebar-tip">
          <p>
            Practice both Listen & Repeat and Active Recall for best results.
          </p>
          <button
            className="btn"
            type="button"
            onClick={() => navigate('/profile')}
          >
            Switch language
          </button>
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  )
}
