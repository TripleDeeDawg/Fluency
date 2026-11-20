import { Link, useNavigate, useParams } from 'react-router-dom'
import { findIsland } from '../data'
import { useApp } from '../context/AppContext'

export function IslandDetail() {
  const { islandId } = useParams()
  const { state, contentReady } = useApp()
  const navigate = useNavigate()

  if (!contentReady) {
    return <div className="empty">Loading island content…</div>
  }

  if (!state.targetLanguage || !islandId) return null
  const found = findIsland(state.targetLanguage, islandId)
  if (!found) {
    return (
      <div className="empty">
        Island not found. <Link to="/islands">Back</Link>
      </div>
    )
  }

  const { island, topic } = found

  const types = [
    {
      type: 'sentences' as const,
      title: 'Sentences',
      count: island.sentences.length,
      desc: 'Practice individual sentences at your own pace',
      icon: '📝',
    },
    {
      type: 'dialogues' as const,
      title: 'Dialogues',
      count: island.dialogues?.length ?? 0,
      desc: 'Practice with real conversations between characters',
      icon: '💬',
    },
    {
      type: 'narrations' as const,
      title: 'Narrations',
      count: island.narrations?.length ?? 0,
      desc: 'Listen to narratives and learn in context',
      icon: '📖',
    },
  ].filter((t) => t.count > 0)

  return (
    <div>
      <div className="back-row">
        <button
          className="btn btn-ghost"
          type="button"
          onClick={() => navigate(`/islands/${topic.id}`)}
          aria-label="Back"
        >
          ←
        </button>
      </div>

      <div className="page-header">
        <div>
          <h1>🏝️ {island.name}</h1>
          <p>{island.nameTarget}</p>
          {island.namePinyin ? <p className="sentence-pinyin">{island.namePinyin}</p> : null}
        </div>
      </div>

      <div className="panel" style={{ marginBottom: '1.25rem' }}>
        <h2>Choose Practice Type</h2>
        <p>Each practice type offers 2 modes: Listen & Repeat · Active Recall</p>
      </div>

      <div className="practice-type-grid">
        {types.map((t) => (
          <Link
            key={t.type}
            to={`/practice/${island.id}/${t.type}`}
            className="practice-type-card"
          >
            <div className="pt-icon">{t.icon}</div>
            <h3>{t.title}</h3>
            <p>{t.desc}</p>
            <div className="pt-count">{t.count} items</div>
          </Link>
        ))}
      </div>
    </div>
  )
}
