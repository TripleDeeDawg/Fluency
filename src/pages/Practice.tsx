import { useEffect, useMemo, useRef, useState, type MouseEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { findIsland } from '../data'
import { Flashcards } from '../components/Flashcards'
import { PinyinText } from '../components/PinyinText'
import { useApp } from '../context/AppContext'
import { speak, speakWithRepetitions, stopSpeaking } from '../lib/audio'
import type { PracticeType, Sentence } from '../types'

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

export function Practice() {
  const { islandId, practiceType } = useParams<{
    islandId: string
    practiceType: PracticeType
  }>()
  const { state, pack, contentReady, updateSettings, setStars, toggleCollection, isInCollection, getProgress, recordPractice, recordRecentLesson } =
    useApp()
  const navigate = useNavigate()

  const [revealed, setRevealed] = useState<Record<string, boolean>>({})
  const [playingId, setPlayingId] = useState<string | null>(null)
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [rangeAnchor, setRangeAnchor] = useState<string | null>(null)
  const [showSettings, setShowSettings] = useState(false)
  const [showTip, setShowTip] = useState(true)
  const cancelRef = useRef({ cancelled: false })
  const practiceStarted = useRef(Date.now())

  useEffect(() => {
    return () => {
      cancelRef.current.cancelled = true
      stopSpeaking()
      const mins = (Date.now() - practiceStarted.current) / 60000
      if (mins > 0.05) recordPractice(mins)
    }
  }, [recordPractice])

  const found =
    state.targetLanguage && islandId
      ? findIsland(state.targetLanguage, islandId)
      : null

  useEffect(() => {
    if (!found || !practiceType || !state.targetLanguage) return
    recordRecentLesson({
      id: `island:${found.island.id}:${practiceType}`,
      kind: 'island',
      language: state.targetLanguage,
      title: found.island.name,
      href: `/practice/${found.island.id}/${practiceType}`,
    })
  }, [found?.island.id, found?.island.name, practiceType, recordRecentLesson, state.targetLanguage])

  const sentences: Sentence[] = useMemo(() => {
    if (!found || !practiceType) return []
    if (practiceType === 'sentences') return found.island.sentences
    if (practiceType === 'dialogues') {
      return (found.island.dialogues ?? []).flatMap((d) =>
        d.lines.map((line, idx) => ({
          id: `${d.id}-${idx}`,
          en: `${line.speaker}: ${line.en}`,
          target: `${line.speaker}: ${line.target}`,
          pinyin: line.pinyin,
          segments: line.segments,
          audioUrl: line.audioUrl,
        })),
      )
    }
    return (found.island.narrations ?? []).flatMap((n) =>
      n.paragraphs
        .filter((p) => p.en.trim() || p.target.trim())
        .map((p, idx) => ({
          id: `${n.id}-${idx}`,
          en: p.en,
          target: p.target,
          pinyin: p.pinyin,
          segments: p.segments,
          audioUrl: p.audioUrl,
        })),
    )
  }, [found, practiceType])

  if (!contentReady) {
    return <div className="empty">Loading island content…</div>
  }

  if (!pack || !found || !practiceType) {
    return (
      <div className="empty">
        Practice not found. <Link to="/islands">Back</Link>
      </div>
    )
  }

  const { island } = found
  const mode = state.settings.mode
  const isActiveRecall = mode === 'active-recall'
  const isFlashcards = mode === 'flashcards'

  const playOne = async (s: Sentence) => {
    cancelRef.current.cancelled = true
    stopSpeaking()
    cancelRef.current = { cancelled: false }
    setPlayingId(s.id)
    try {
      await speakWithRepetitions(
        s.target.replace(/^[A-Za-z]+:\s*/, ''),
        pack.speechLang,
        state.settings.repetitions,
        state.settings.pauseSeconds,
        cancelRef.current,
        s.audioUrl,
      )
    } finally {
      setPlayingId(null)
    }
  }

  const playSelection = async () => {
    const ids = selected.size
      ? sentences.filter((s) => selected.has(s.id))
      : sentences
    cancelRef.current.cancelled = true
    stopSpeaking()
    cancelRef.current = { cancelled: false }
    for (const s of ids) {
      if (cancelRef.current.cancelled) break
      setPlayingId(s.id)
      await speakWithRepetitions(
        s.target.replace(/^[A-Za-z]+:\s*/, ''),
        pack.speechLang,
        state.settings.repetitions,
        state.settings.pauseSeconds,
        cancelRef.current,
        s.audioUrl,
      )
      if (!cancelRef.current.cancelled && state.settings.pauseSeconds > 0) {
        await new Promise((r) => setTimeout(r, state.settings.pauseSeconds * 1000))
      }
    }
    setPlayingId(null)
  }

  const onCardClick = (id: string, e: MouseEvent) => {
    if (e.detail === 2) {
      setRangeAnchor(id)
      setSelected(new Set([id]))
      return
    }
    if (rangeAnchor) {
      const a = sentences.findIndex((s) => s.id === rangeAnchor)
      const b = sentences.findIndex((s) => s.id === id)
      if (a >= 0 && b >= 0) {
        const [start, end] = a < b ? [a, b] : [b, a]
        setSelected(new Set(sentences.slice(start, end + 1).map((s) => s.id)))
      }
      return
    }
  }

  const title =
    practiceType === 'sentences'
      ? 'Sentences'
      : practiceType === 'dialogues'
        ? 'Dialogues'
        : 'Narrations'

  return (
    <div>
      <div className="back-row">
        <button className="btn btn-ghost" type="button" onClick={() => navigate(`/island/${island.id}`)} aria-label="Back">
          ←
        </button>
      </div>

      <div className="page-header">
        <div>
          <h1>{title}</h1>
          <p>{island.name}</p>
        </div>
      </div>

      <div className="practice-toolbar">
        {!isFlashcards && (
          <>
            <button className="btn btn-primary" type="button" onClick={playSelection}>
              ▶ Play {selected.size ? `(${selected.size})` : 'all'}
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
        <button
          className="btn-icon"
          type="button"
          title="Settings"
          onClick={() => setShowSettings((v) => !v)}
        >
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
          <label>
            Selection
            <button
              className="btn btn-secondary"
              type="button"
              onClick={() => {
                setSelected(new Set())
                setRangeAnchor(null)
              }}
            >
              Clear selection
            </button>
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
                ? 'Active Recall: read the English, say the translation aloud, then reveal and check.'
                : 'Listen & Repeat: play audio and shadow the native cadence. Double-click a sentence to start a range, click another to extend it.'}
            </p>
          </div>
          <button className="btn btn-ghost" type="button" onClick={() => setShowTip(false)}>
            OK
          </button>
        </div>
      )}

      {isFlashcards ? (
        <Flashcards
          items={sentences}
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
          {sentences.map((s, idx) => {
            const progress = getProgress(s.id)
            const isRevealed = revealed[s.id]
            const showTarget = isActiveRecall ? isRevealed : true
            const showEnglish = isActiveRecall ? true : isRevealed

            return (
              <div
                key={s.id}
                className={`sentence-card${selected.has(s.id) ? ' selected' : ''}${playingId === s.id ? ' playing' : ''}`}
                onClick={(e) => onCardClick(s.id, e)}
              >
                <div className="sentence-index">#{idx + 1}</div>
                <button
                  className="btn-play"
                  type="button"
                  title="Play audio"
                  onClick={(e) => {
                    e.stopPropagation()
                    void playOne(s)
                  }}
                >
                  ▶
                </button>
                <div className="sentence-body">
                  {showTarget ? (
                    <>
                      <div className="sentence-target" dir={state.targetLanguage === 'ar' ? 'rtl' : undefined}>
                        {s.target}
                      </div>
                      <PinyinText pinyin={s.pinyin} segments={s.segments} glossary={pack.glossary} />
                    </>
                  ) : (
                    <div className="sentence-target" style={{ color: 'var(--text-muted)' }}>
                      Say it in {pack.name}…
                    </div>
                  )}
                  {showEnglish ? (
                    <div className="sentence-en">{s.en}</div>
                  ) : (
                    <button
                      className="reveal-btn"
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation()
                        setRevealed((r) => ({ ...r, [s.id]: true }))
                        if (state.settings.autoPlay) void playOne(s)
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
                      onClick={(e) => {
                        e.stopPropagation()
                        setRevealed((r) => ({ ...r, [s.id]: true }))
                        void playOne(s)
                      }}
                    >
                      Reveal answer + play audio
                    </button>
                  )}
                </div>
                <div className="sentence-actions">
                  <button
                    className={`btn-icon${isInCollection(s.id) ? ' active' : ''}`}
                    type="button"
                    title="Save to collection"
                    onClick={(e) => {
                      e.stopPropagation()
                      toggleCollection(s.id)
                    }}
                  >
                    ★
                  </button>
                  <Stars value={progress.stars} onChange={(n) => setStars(s.id, n)} />
                </div>
              </div>
            )
          })}
        </div>
      )}

      <button
        type="button"
        style={{ display: 'none' }}
        onClick={() => sentences[0] && speak(sentences[0].target, pack.speechLang)}
      />
    </div>
  )
}
