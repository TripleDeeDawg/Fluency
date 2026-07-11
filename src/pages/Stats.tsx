import { useApp } from '../context/AppContext'
import { todayKey } from '../lib/storage'

export function Stats() {
  const { state, pack } = useApp()
  if (!pack || !state.targetLanguage) return null

  const rated = Object.entries(state.sentenceProgress).filter(
    ([k, v]) => k.startsWith(`${state.targetLanguage}:`) && v.stars > 0,
  )
  const mastered = rated.filter(([, v]) => v.stars >= 4).length
  const avg =
    rated.length === 0
      ? 0
      : rated.reduce((sum, [, v]) => sum + v.stars, 0) / rated.length

  const comprehension = Math.min(5, Math.floor(mastered / 10))
  const speaking = Math.min(5, Math.floor(state.practiceMinutes / 30))

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Stats</h1>
          <p>Your progress in {pack.name}</p>
        </div>
      </div>

      <div className="card-grid">
        <div className="panel">
          <h2>Today</h2>
          <p className="stat-value">
            {state.lastPracticeDate === todayKey()
              ? `${Math.round(state.practiceMinutes * 10) / 10}m`
              : '0m'}
          </p>
        </div>
        <div className="panel">
          <h2>Total practice</h2>
          <p className="stat-value">{Math.round(state.practiceMinutes)}m</p>
        </div>
        <div className="panel">
          <h2>Sentences rated</h2>
          <p className="stat-value">{rated.length}</p>
        </div>
        <div className="panel">
          <h2>Mastered (4–5★)</h2>
          <p className="stat-value">{mastered}</p>
        </div>
        <div className="panel">
          <h2>Comprehension</h2>
          <p className="stat-value">A{comprehension}</p>
          <p>Based on sentences you rate highly</p>
        </div>
        <div className="panel">
          <h2>Speaking</h2>
          <p className="stat-value">A{speaking}</p>
          <p>Based on total practice time</p>
        </div>
        <div className="panel">
          <h2>Average stars</h2>
          <p className="stat-value">{avg.toFixed(1)}</p>
        </div>
        <div className="panel">
          <h2>Saved collection</h2>
          <p className="stat-value">
            {state.collections.filter((c) => c.startsWith(`${state.targetLanguage}:`)).length}
          </p>
        </div>
      </div>
    </div>
  )
}
