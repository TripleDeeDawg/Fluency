import { useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useApp } from '../context/AppContext'
import type { VocabCategory } from '../types'

type Level = 'beginner' | 'intermediate' | 'advanced'

interface VocabGroup {
  key: string
  title: string
  description: string
  level: Level
  kind: 'group' | 'single'
  categories: VocabCategory[]
}

const LEVEL_META: Record<
  Level,
  { label: string; color: string; soft: string; badge: string }
> = {
  beginner: {
    label: 'Beginner',
    color: 'var(--green)',
    soft: 'var(--surface-2)',
    badge: 'var(--green)',
  },
  intermediate: {
    label: 'Intermediate',
    color: 'var(--amber)',
    soft: 'var(--surface-2)',
    badge: 'var(--amber)',
  },
  advanced: {
    label: 'Advanced',
    color: 'var(--red)',
    soft: 'var(--surface-2)',
    badge: 'var(--red)',
  },
}

const LEVEL_ORDER: Level[] = ['beginner', 'intermediate', 'advanced']

function groupKey(name: string): string | null {
  const m = name.match(/^(A1|A2|B1|B2)\s+Level/i)
  return m ? m[1].toUpperCase() : null
}

function buildGroups(categories: VocabCategory[]): Record<Level, VocabGroup[]> {
  const byLevel: Record<Level, VocabCategory[]> = {
    beginner: [],
    intermediate: [],
    advanced: [],
  }
  for (const c of categories) {
    const level = (c.level as Level) || 'beginner'
    byLevel[level]?.push(c)
  }

  const result: Record<Level, VocabGroup[]> = {
    beginner: [],
    intermediate: [],
    advanced: [],
  }

  for (const level of LEVEL_ORDER) {
    const cats = [...byLevel[level]].sort(
      (a, b) => (a.displayOrder ?? 0) - (b.displayOrder ?? 0) || a.name.localeCompare(b.name),
    )
    const bucket = new Map<string, VocabCategory[]>()
    const singles: VocabCategory[] = []

    for (const c of cats) {
      const gk = groupKey(c.name)
      if (gk) {
        const list = bucket.get(gk) ?? []
        list.push(c)
        bucket.set(gk, list)
      } else {
        singles.push(c)
      }
    }

    const groupOrder = level === 'beginner' ? ['A1', 'A2'] : level === 'intermediate' ? ['B1', 'B2'] : []
    for (const key of groupOrder) {
      const parts = bucket.get(key)
      if (!parts?.length) continue
      result[level].push({
        key: `${level}-${key}`,
        title: key,
        description: parts[0].description || '',
        level,
        kind: 'group',
        categories: parts,
      })
    }

    for (const c of singles) {
      result[level].push({
        key: c.id,
        title: c.name,
        description: c.description || '',
        level,
        kind: 'single',
        categories: [c],
      })
    }
  }

  return result
}

export function Vocabulary() {
  const { pack, contentReady } = useApp()
  const navigate = useNavigate()
  const [expanded, setExpanded] = useState<Record<string, boolean>>({
    'beginner-A1': true,
  })

  const groups = useMemo(
    () => buildGroups(pack?.vocabulary ?? []),
    [pack?.vocabulary],
  )

  if (!contentReady) return <div className="empty">Loading vocabulary…</div>
  if (!pack) return null

  const totalCats = pack.vocabulary.length

  return (
    <div>
      <div className="hero-banner hero-vocab">
        <button className="btn btn-ghost hero-back" type="button" onClick={() => navigate('/')}>
          ‹
        </button>
        <span className="hero-flag" aria-hidden>
          {pack.flag}
        </span>
        <h1>Vocabulary Builder</h1>
        <p>Build your word power</p>
        <div className="hero-stats">
          <div className="hero-stat">
            <strong>{totalCats}</strong>
            <span>categories</span>
          </div>
        </div>
      </div>

      {LEVEL_ORDER.map((level) => {
        const meta = LEVEL_META[level]
        const list = groups[level]
        if (!list.length) return null
        const leafCount = list.reduce((n, g) => n + g.categories.length, 0)
        return (
          <section key={level} className="level-section">
            <div className="level-header">
              <div className="level-header-left">
                <span className="level-dot" style={{ background: meta.badge }} />
                <h2>{meta.label}</h2>
              </div>
              <span className="level-count">
                {leafCount} categor{leafCount === 1 ? 'y' : 'ies'}
              </span>
            </div>

            <div className="vocab-group-list">
              {list.map((g) => {
                const isOpen = Boolean(expanded[g.key])
                if (g.kind === 'single') {
                  const cat = g.categories[0]
                  return (
                    <Link
                      key={g.key}
                      to={`/vocabulary/${cat.id}`}
                      className="card"
                      style={{ display: 'block' }}
                    >
                      <div style={{ display: 'flex', gap: '0.85rem', alignItems: 'center' }}>
                        <span className="book-icon" style={{ color: meta.color }}>
                          {cat.words.length}
                        </span>
                        <div style={{ flex: 1, minWidth: 0 }}>
                          <h3 style={{ margin: 0 }}>{g.title}</h3>
                          <p style={{ margin: '0.25rem 0 0' }}>{g.description}</p>
                          <div className="card-meta">
                            <span>{cat.words.length} items</span>
                          </div>
                        </div>
                        <span className="topic-chevron">›</span>
                      </div>
                    </Link>
                  )
                }

                return (
                  <div key={g.key} className="card" style={{ cursor: 'default' }}>
                    <button
                      type="button"
                      className="vocab-expand-btn"
                      onClick={() =>
                        setExpanded((e) => ({ ...e, [g.key]: !e[g.key] }))
                      }
                    >
                      <span className="cefr-circle" style={{ color: meta.badge }}>
                        {g.title}
                      </span>
                      <div style={{ flex: 1, minWidth: 0, textAlign: 'left' }}>
                        <h3 style={{ margin: 0 }}>{g.title}</h3>
                        <p style={{ margin: '0.25rem 0 0' }}>{g.description}</p>
                      </div>
                      <span
                        style={{
                          color: 'var(--text-muted)',
                          transform: isOpen ? 'rotate(180deg)' : undefined,
                          transition: 'transform 0.15s ease',
                          fontSize: '0.9rem',
                        }}
                      >
                        ▾
                      </span>
                    </button>

                    {isOpen && (
                      <div className="vocab-sub-list">
                        {g.categories.map((cat) => (
                          <Link
                            key={cat.id}
                            to={`/vocabulary/${cat.id}`}
                            className="vocab-sub-link"
                            style={{ background: meta.soft }}
                          >
                            <span>
                              <strong>{cat.name}</strong>
                              <span
                                style={{
                                  color: 'var(--text-muted)',
                                  marginLeft: '0.5rem',
                                  fontSize: '0.85rem',
                                  fontWeight: 600,
                                }}
                              >
                                {cat.words.length} items
                              </span>
                            </span>
                            <span className="topic-chevron">›</span>
                          </Link>
                        ))}
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          </section>
        )
      })}
    </div>
  )
}
