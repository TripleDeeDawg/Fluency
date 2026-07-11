import { Link, useNavigate } from 'react-router-dom'
import { useApp } from '../context/AppContext'

export function Islands() {
  const { pack } = useApp()
  const navigate = useNavigate()
  if (!pack) return null

  const islandCount = pack.topics.reduce((n, t) => n + t.islands.length, 0)

  return (
    <div>
      <div className="hero-banner">
        <button className="btn btn-ghost hero-back" type="button" onClick={() => navigate('/')}>
          ‹
        </button>
        <span className="hero-flag" aria-hidden>
          {pack.flag}
        </span>
        <h1>Language Islands</h1>
        <p>Explore curated topic collections with dialogues, stories, and sentences.</p>
        <div className="hero-stats">
          <div className="hero-stat">
            <span>📚</span>
            <strong>{pack.topics.length}</strong>
            <span>Topics</span>
          </div>
          <div className="hero-stat">
            <span>🏝️</span>
            <strong>{islandCount}</strong>
            <span>Islands</span>
          </div>
        </div>
      </div>

      <div className="card-grid two-col">
        {pack.topics.map((topic, i) => (
          <Link
            key={topic.id}
            to={`/islands/${topic.id}`}
            className="topic-card"
            style={{ animationDelay: `${i * 0.04}s` }}
          >
            <div className={`topic-icon tone-${(i % 6) + 1}`}>{topic.icon}</div>
            <div className="topic-card-body">
              <div className="topic-card-title-row">
                <h3>{topic.name}</h3>
                {topic.tag && <span className={`tag ${topic.tag}`}>{topic.tag}</span>}
              </div>
              <p>{topic.description}</p>
              <div className="topic-card-meta">🏆 {topic.islands.length} islands</div>
            </div>
            <span className="topic-chevron">›</span>
          </Link>
        ))}
      </div>
    </div>
  )
}
