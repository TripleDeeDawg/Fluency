import { useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { findTopic } from '../data'
import { useApp } from '../context/AppContext'

export function TopicDetail() {
  const { topicId } = useParams()
  const { state, pack, contentReady } = useApp()
  const navigate = useNavigate()
  const [query, setQuery] = useState('')

  const topic =
    pack && state.targetLanguage && topicId
      ? findTopic(state.targetLanguage, topicId)
      : null

  const islands = useMemo(() => {
    if (!topic) return []
    const q = query.trim().toLowerCase()
    if (!q) return topic.islands
    return topic.islands.filter(
      (i) =>
        i.name.toLowerCase().includes(q) ||
        i.nameTarget.toLowerCase().includes(q) ||
        i.description.toLowerCase().includes(q),
    )
  }, [topic, query])

  if (!contentReady) {
    return <div className="empty">Loading island content…</div>
  }

  if (!pack || !state.targetLanguage || !topicId) return null
  if (!topic) {
    return (
      <div className="empty">
        Topic not found. <Link to="/islands">Back to islands</Link>
      </div>
    )
  }

  return (
    <div>
      <div className="hero-banner">
        <div className="back-row">
          <button className="btn btn-ghost" type="button" onClick={() => navigate('/islands')} aria-label="Back">
            ←
          </button>
        </div>
        <h1>
          {topic.icon} {topic.name}
        </h1>
        <p>{topic.description}</p>
        <div className="hero-stats">
          <div className="hero-stat">
            <strong>{topic.islands.length}</strong>
            <span>Islands</span>
          </div>
          <div className="hero-flag" aria-hidden>
            {pack.flag}
          </div>
        </div>
      </div>

      <input
        className="search-input"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Search islands…"
      />

      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
        {islands.map((island, i) => (
          <Link
            key={island.id}
            to={`/island/${island.id}`}
            className="island-row"
            style={{ animationDelay: `${i * 0.03}s` }}
          >
            <div className="island-row-icon">🏝️</div>
            <div className="island-row-body">
              <h3>
                {island.name}
                {island.isProOnly && <span className="tag popular">PRO</span>}
                {island.tag && <span className={`tag ${island.tag}`}>{island.tag}</span>}
              </h3>
              <p className="target-name">{island.nameTarget}</p>
              {island.namePinyin ? <p className="sentence-pinyin">{island.namePinyin}</p> : null}
              {island.description ? <p className="desc">{island.description}</p> : null}
              <div className="card-meta">
                <span>{island.sentences.length} sentences</span>
                {island.dialogues?.length ? <span>{island.dialogues.length} dialogues</span> : null}
                {island.narrations?.length ? <span>{island.narrations.length} narrations</span> : null}
              </div>
            </div>
            <span className="topic-chevron">›</span>
          </Link>
        ))}
      </div>
    </div>
  )
}
