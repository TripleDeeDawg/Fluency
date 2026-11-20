import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useApp } from '../context/AppContext'
import { speakWithRepetitions, stopSpeaking } from '../lib/audio'
import type { VocabWord } from '../types'
import { Flashcards } from '../components/Flashcards'
import { PinyinText } from '../components/PinyinText'

function Stars({
  value,
  onChange,
}: {
  value: number
  onChange: (n: number) => void
}) {
  return (
    <div className="stars" aria-label="Mastery rating">
      {[1, 2, 3, 4, 5].map((n) => (
        <button
          key={n}
          type="button"
          className={n <= value ? 'on' : ''}
          onClick={() => onChange(n === value ? 0 : n)}
          aria-label={`${n} stars`}
        >
          ★
        </button>
      ))}
    </div>
  )
}

export function VocabPractice() {
  const { categoryId } = useParams()
  const {
    pack,
    state,
    contentReady,
    updateSettings,
    setStars,
    toggleCollection,
    isInCollection,
    getProgress,
    recordPractice,
    recordRecentLesson,
  } = useApp()
  const navigate = useNavigate()

  const [revealed, setRevealed] = useState<Record<string, boolean>>({})
  const [playingId, setPlayingId] = useState<string | null>(null)
  const [showSettings, setShowSettings] = useState(false)
  const [showTip, setShowTip] = useState(true)
  const cancelRef = useRef({ cancelled: false })
  const started = useRef(Date.now())

  useEffect(() => {
    return () => {
      cancelRef.current.cancelled = true
      stopSpeaking()
      const mins = (Date.now() - started.current) / 60000
      if (mins > 0.05) recordPractice(mins)
    }
  }, [recordPractice])

  const category = useMemo(
    () => pack?.vocabulary.find((c) => c.id === categoryId) ?? null,
    [pack, categoryId],
  )

  useEffect(() => {
    if (!category || !state.targetLanguage) return
    recordRecentLesson({
      id: `vocab:${category.id}`,
      kind: 'vocab',
      language: state.targetLanguage,
      title: category.name,
      href: `/vocabulary/${category.id}`,
    })
  }, [category, recordRecentLesson, state.targetLanguage])

  const words: VocabWord[] = category?.words ?? []
  const mode = state.settings.mode
  const isActiveRecall = mode === 'active-recall'
  const isFlashcards = mode === 'flashcards'

  if (!contentReady) return <div className="empty">Loading vocabulary…</div>
  if (!pack || !category) {
    return (
      <div className="empty">
        Category not found. <Link to="/vocabulary">Back</Link>
      </div>
    )
  }

  const playOne = async (w: VocabWord) => {
    cancelRef.current.cancelled = true
    stopSpeaking()
    cancelRef.current = { cancelled: false }
    setPlayingId(w.id)
    try {
      await speakWithRepetitions(
        w.target,
        pack.speechLang,
        state.settings.repetitions,
        state.settings.pauseSeconds,
        cancelRef.current,
        w.audioUrl,
      )
    } finally {
      setPlayingId(null)
    }
  }

  const playAll = async () => {
    cancelRef.current.cancelled = true
    stopSpeaking()
    cancelRef.current = { cancelled: false }
    for (const w of words) {
      if (cancelRef.current.cancelled) break
      setPlayingId(w.id)
      await speakWithRepetitions(
        w.target,
        pack.speechLang,
        state.settings.repetitions,
        state.settings.pauseSeconds,
        cancelRef.current,
        w.audioUrl,
      )
      if (!cancelRef.current.cancelled && state.settings.pauseSeconds > 0) {
        await new Promise((r) => setTimeout(r, state.settings.pauseSeconds * 1000))
      }
    }
    setPlayingId(null)
  }

  const mastered = words.filter((w) => getProgress(w.id).stars >= 4).length

  return (
    <div>
      <div className="back-row">
        <button className="btn btn-ghost" type="button" onClick={() => navigate('/vocabulary')} aria-label="Back">
          ←
        </button>
      </div>

      <div className="page-header">
        <div>
          <h1>Vocabulary</h1>
          <p>{category.name}</p>
        </div>
      </div>

      <div className="practice-toolbar">
        {!isFlashcards && (
          <>
            <button className="btn btn-primary" type="button" onClick={playAll}>
              ▶ Play all
            </button>
            <button
              className="btn btn-secondary"
              type="button"
              onClick={() => {
                cancelRef.current.cancelled = true
                stopSpeaking()
                setPlayingId(null)
              }}
            >
              Stop
            </button>
            <span className="rep-label">Rep {state.settings.repetitions}×</span>
          </>
        )}
        <div className="toolbar-spacer" />
        <div className="mode-toggle">
          <button
            type="button"
            className={mode === 'listen-repeat' ? 'active' : ''}
            onClick={() => updateSettings({ mode: 'listen-repeat' })}
          >
            Listen & Repeat
          </button>
          <button
            type="button"
            className={isActiveRecall ? 'active' : ''}
            onClick={() => updateSettings({ mode: 'active-recall' })}
          >
            Active Recall
          </button>
          <button
            type="button"
            className={isFlashcards ? 'active' : ''}
            onClick={() => updateSettings({ mode: 'flashcards' })}
          >
            Flashcards
          </button>
        </div>
        <button className="btn-icon" type="button" title="Settings" onClick={() => setShowSettings((v) => !v)}>
          ⚙
        </button>
      </div>

      {showSettings && (
        <div className="settings-panel">
          <label>
            Repetitions
            <select
              value={state.settings.repetitions}
              onChange={(e) => updateSettings({ repetitions: Number(e.target.value) })}
            >
              {[1, 2, 3, 4, 5].map((n) => (
                <option key={n} value={n}>
                  {n}×
                </option>
              ))}
            </select>
          </label>
          <label>
            Pause between reps (sec)
            <select
              value={state.settings.pauseSeconds}
              onChange={(e) => updateSettings({ pauseSeconds: Number(e.target.value) })}
            >
              {[0, 0.5, 1, 1.5, 2, 3].map((n) => (
                <option key={n} value={n}>
                  {n}s
                </option>
              ))}
            </select>
          </label>
        </div>
      )}

      {showTip && (
        <div className="tip-banner">
          <div>
            <span className="tip-label">Tip</span>
            <p>
              {isFlashcards
                ? 'Flashcards: read the card, say it aloud, then reveal the English. Space flips, ← → move, 1 / 2 grade.'
                : isActiveRecall
                ? 'Active Recall: read English, say it in the target language, then reveal and check.'
                : 'Shadow: listen, pause, and repeat until fluent. Rate each item with stars.'}
            </p>
          </div>
          <button className="btn btn-ghost" type="button" onClick={() => setShowTip(false)}>
            OK
          </button>
        </div>
      )}

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'minmax(0, 1fr) 280px',
          gap: '1rem',
          alignItems: 'start',
        }}
        className="vocab-practice-layout"
      >
        {isFlashcards ? (
          <Flashcards
            items={words}
            speechLang={pack.speechLang}
            hasPinyin={state.targetLanguage === 'zh'}
            glossary={pack.glossary}
            rtl={state.targetLanguage === 'ar'}
            autoPlay={state.settings.flashcardAudio}
            showPinyin={state.settings.flashcardPinyin}
            onChangeOptions={updateSettings}
            getStars={(id) => getProgress(id).stars}
            setStars={setStars}
          />
        ) : (
          <div className="sentence-list">
            {words.map((w, idx) => {
              const progress = getProgress(w.id)
              const isRevealed = revealed[w.id]
              const showTarget = isActiveRecall ? isRevealed : true
              const showEnglish = isActiveRecall ? true : isRevealed

              return (
                <div
                  key={w.id}
                  className={`sentence-card${playingId === w.id ? ' playing' : ''}`}
                >
                  <div className="sentence-index">#{idx + 1}</div>
                  <button
                    className="btn-play"
                    type="button"
                    title="Play audio"
                    onClick={() => void playOne(w)}
                  >
                    ▶
                  </button>
                  <div className="sentence-body">
                    {showTarget ? (
                      <>
                        <div className="sentence-target" dir={state.targetLanguage === 'ar' ? 'rtl' : undefined}>
                          {w.target}
                        </div>
                        <PinyinText pinyin={w.pinyin} segments={w.segments} glossary={pack.glossary} />
                      </>
                    ) : (
                      <div className="sentence-target" style={{ color: 'var(--text-muted)' }}>
                        Say it in {pack.name}…
                      </div>
                    )}
                    {showEnglish ? (
                      <div className="sentence-en">{w.en}</div>
                    ) : (
                      <button
                        className="reveal-btn"
                        type="button"
                        onClick={() => {
                          setRevealed((r) => ({ ...r, [w.id]: true }))
                          if (state.settings.autoPlay) void playOne(w)
                        }}
                      >
                        Tap to reveal
                      </button>
                    )}
                    {isActiveRecall && !isRevealed && (
                      <button
                        className="reveal-btn"
                        type="button"
                        style={{ display: 'block', marginTop: '0.5rem' }}
                        onClick={() => {
                          setRevealed((r) => ({ ...r, [w.id]: true }))
                          void playOne(w)
                        }}
                      >
                        Reveal answer + play audio
                      </button>
                    )}
                  </div>
                  <div className="sentence-actions">
                    <button
                      className={`btn-icon${isInCollection(w.id) ? ' active' : ''}`}
                      type="button"
                      title="Save"
                      onClick={() => toggleCollection(w.id)}
                    >
                      ★
                    </button>
                    <Stars value={progress.stars} onChange={(n) => setStars(w.id, n)} />
                  </div>
                </div>
              )
            })}
          </div>
        )}
        <aside>
          <div className="panel">
            <h2>Session</h2>
            <div
              className="card-meta"
              style={{
                flexDirection: 'column',
                alignItems: 'flex-start',
                gap: '0.45rem',
                marginTop: '0.65rem',
              }}
            >
              <span>
                <strong>{words.length}</strong> items
              </span>
              <span>
                <strong>{mastered}</strong> mastered (4–5★)
              </span>
            </div>
          </div>
          <div className="panel">
            <h2>TLDR</h2>
            <p style={{ marginTop: '0.5rem' }}>
              <strong>Shadow:</strong> Listen, pause, and repeat until fluent. Rate with stars.
            </p>
            <p style={{ marginTop: '0.5rem' }}>
              <strong>Recall:</strong> Translate aloud from English, then check.
            </p>
            <p style={{ marginTop: '0.5rem' }}>
              <strong>Flashcards:</strong> One card at a time. Flip for the English, then grade yourself.
            </p>
            <p style={{ marginTop: '0.5rem' }}>
              <strong>Customize:</strong> Adjust reps and pauses in Settings.
            </p>
          </div>
        </aside>
      </div>
    </div>
  )
}
