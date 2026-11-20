import { Link } from 'react-router-dom'
import { allSentences, allVocabWords } from '../data'
import { PinyinText } from '../components/PinyinText'
import { useApp } from '../context/AppContext'
import { speak } from '../lib/audio'

export function Collections() {
  const { state, pack, toggleCollection, getProgress } = useApp()
  if (!pack || !state.targetLanguage) return null

  const items = [
    ...allSentences(state.targetLanguage),
    ...allVocabWords(state.targetLanguage),
  ]
  const byId = new Map(items.map((s) => [s.id, s]))

  const saved = state.collections
    .filter((k) => k.startsWith(`${state.targetLanguage}:`))
    .map((k) => k.split(':').slice(1).join(':'))
    .map((id) => byId.get(id))
    .filter(Boolean)

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>My Collections</h1>
          <p>Sentences and vocab you starred for extra repetition.</p>
        </div>
      </div>

      {saved.length === 0 ? (
        <div className="empty">
          <p>No saved items yet.</p>
          <p style={{ marginTop: '0.5rem' }}>
            Open an <Link to="/islands">island</Link> or{' '}
            <Link to="/vocabulary">vocabulary</Link> pack, then tap ★.
          </p>
        </div>
      ) : (
        <div className="sentence-list">
          {saved.map((s, idx) =>
            s ? (
              <div key={s.id} className="sentence-card">
                <div className="sentence-index">#{idx + 1}</div>
                <button
                  className="btn-play"
                  type="button"
                  onClick={() =>
                    speak(s.target, pack.speechLang, { audioUrl: s.audioUrl })
                  }
                >
                  ▶
                </button>
                <div className="sentence-body">
                  <div
                    className="sentence-target"
                    dir={state.targetLanguage === 'ar' ? 'rtl' : undefined}
                  >
                    {s.target}
                  </div>
                  <PinyinText pinyin={s.pinyin} segments={s.segments} glossary={pack.glossary} />
                  <div className="sentence-en">{s.en}</div>
                  <div className="sentence-en">Stars: {getProgress(s.id).stars}/5</div>
                </div>
                <div className="sentence-actions">
                  <button className="btn-icon active" type="button" onClick={() => toggleCollection(s.id)}>
                    ★
                  </button>
                </div>
              </div>
            ) : null,
          )}
        </div>
      )}
    </div>
  )
}
