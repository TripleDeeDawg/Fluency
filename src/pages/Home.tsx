import { Link } from 'react-router-dom'
import { useApp } from '../context/AppContext'
import { formatRelativeTime, todayKey } from '../lib/storage'

export function Home() {
  const { pack, state } = useApp()
  if (!pack) return null

  const practicedToday = state.lastPracticeDate === todayKey()
  const mastered = Object.entries(state.sentenceProgress).filter(
    ([k, v]) => k.startsWith(`${state.targetLanguage}:`) && v.stars >= 4,
  ).length

  const comprehension = Math.min(5, Math.floor(mastered / 10))
  const speaking = Math.min(5, Math.floor(state.practiceMinutes / 30))
  const todayMins = practicedToday ? Math.round(state.practiceMinutes) || 0 : 0

  const recent = state.recentLessons
    .filter((lesson) => lesson.language === state.targetLanguage)
    .slice(0, 8)

  return (
    <div>
      <div className="home-top">
        <div>
          <h1 className="welcome-title">Welcome back 👋</h1>
          <p className="welcome-sub">Ready to continue</p>
        </div>
      </div>

      <div className="stats-strip">
        <div className="stats-strip-item">
          <span className="stats-strip-icon">⏱</span>
          <div>
            <strong>{todayMins}m</strong>
            <span>Today</span>
          </div>
        </div>
        <div className="stats-strip-divider" />
        <div className="stats-strip-item">
          <span className="stats-strip-icon">🎧</span>
          <div>
            <strong>A{comprehension}</strong>
            <span>Comprehension</span>
          </div>
        </div>
        <div className="stats-strip-divider" />
        <div className="stats-strip-item">
          <span className="stats-strip-icon">🎙</span>
          <div>
            <strong>A{speaking}</strong>
            <span>Speaking</span>
          </div>
        </div>
      </div>

      <div className="info-banner">
        <span className="info-banner-icon">i</span>
        <p>All features are free while you practice — enjoy full access to islands and vocabulary.</p>
      </div>

      <h2 className="path-section-label">Start Learning</h2>
      <p className="path-section-sub">Choose your learning path</p>

      <div className="path-grid">
        <Link to="/islands" className="path-card islands">
          <span className="path-arrow">›</span>
          <span className="path-icon-badge">🗺</span>
          <h3>Language Islands</h3>
          <p>Learn through real-life topics with dialogues, stories, and sentences</p>
          <div className="path-pills">
            <span>📝 Topics</span>
            <span>💬 Dialogues</span>
            <span>📖 Stories</span>
          </div>
        </Link>

        <Link to="/vocabulary" className="path-card vocab">
          <span className="path-arrow">›</span>
          <span className="path-icon-badge">📚</span>
          <h3>Vocabulary Builder</h3>
          <p>Master essential words organized by category and frequency</p>
          <div className="path-pills">
            <span><i className="dot green" /> Beginner</span>
            <span><i className="dot yellow" /> Intermediate</span>
            <span><i className="dot red" /> Advanced</span>
          </div>
        </Link>

        <Link to="/collections" className="path-card collections">
          <span className="path-arrow">›</span>
          <span className="path-icon-badge">⭐</span>
          <h3>My Collections</h3>
          <p>Practice your saved vocab</p>
        </Link>
      </div>

      {recent.length > 0 ? (
        <section className="recent-section">
          <div className="recent-header">
            <h2>Recent Lessons</h2>
            <Link to="/islands" className="recent-see-all">
              See all
            </Link>
          </div>
          <ul className="recent-list">
            {recent.map((lesson) => (
              <li key={lesson.id}>
                <Link to={lesson.href} className="recent-card">
                  <span className={`recent-thumb ${lesson.kind}`} aria-hidden="true">
                    {lesson.kind === 'vocab' ? 'Aa' : '🏝️'}
                  </span>
                  <span className="recent-meta">
                    <strong>{lesson.title}</strong>
                    <span>{formatRelativeTime(lesson.visitedAt)}</span>
                  </span>
                  <span className="recent-play" aria-hidden="true">
                    ▶
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      <div className="tip-banner bottom-tip">
        <span className="tip-bulb">💡</span>
        <p>Practice both Listen & Repeat and Active Recall modes for best results!</p>
      </div>
    </div>
  )
}
