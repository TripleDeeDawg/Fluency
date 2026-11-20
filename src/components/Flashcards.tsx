import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { speakWithRepetitions, stopSpeaking } from '../lib/audio'
import type { PinyinSegment } from '../types'
import { PinyinText } from './PinyinText'

export interface FlashcardItem {
  id: string
  target: string
  en: string
  pinyin?: string
  segments?: PinyinSegment[]
  audioUrl?: string | null
}

interface Props {
  items: FlashcardItem[]
  speechLang: string
  /** Show the pinyin toggle and pinyin line (Chinese only). */
  hasPinyin: boolean
  glossary?: Record<string, string>
  rtl?: boolean
  autoPlay: boolean
  showPinyin: boolean
  onChangeOptions: (opts: { flashcardAudio?: boolean; flashcardPinyin?: boolean }) => void
  getStars: (id: string) => number
  setStars: (id: string, stars: number) => void
}

function shuffled(n: number) {
  const a = Array.from({ length: n }, (_, i) => i)
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[a[i], a[j]] = [a[j], a[i]]
  }
  return a
}

/** One card at a time: the phrase on the front, the English on the back. */
export function Flashcards({
  items,
  speechLang,
  hasPinyin,
  glossary,
  rtl,
  autoPlay,
  showPinyin,
  onChangeOptions,
  getStars,
  setStars,
}: Props) {
  const deckKey = `${items.length}:${items[0]?.id ?? ''}`
  const [order, setOrder] = useState<number[]>(() => items.map((_, i) => i))
  const [pos, setPos] = useState(0)
  const [revealed, setRevealed] = useState(false)
  const [isShuffled, setIsShuffled] = useState(false)
  const [playing, setPlaying] = useState(false)
  const cancelRef = useRef({ cancelled: false })

  // New deck (different island or category): start from the top.
  useEffect(() => {
    setOrder(items.map((_, i) => i))
    setPos(0)
    setRevealed(false)
    setIsShuffled(false)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [deckKey])

  const done = pos >= order.length
  const card = done ? null : items[order[pos]]

  const play = useCallback(
    async (item: FlashcardItem) => {
      cancelRef.current.cancelled = true
      stopSpeaking()
      const token = { cancelled: false }
      cancelRef.current = token
      setPlaying(true)
      try {
        await speakWithRepetitions(item.target.replace(/^[A-Za-z]+:\s*/, ''), speechLang, 1, 0, token, item.audioUrl)
      } finally {
        if (cancelRef.current === token) setPlaying(false)
      }
    },
    [speechLang],
  )

  // Play each card as it appears (on by default).
  useEffect(() => {
    if (card && autoPlay) void play(card)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [card?.id, autoPlay])

  useEffect(
    () => () => {
      cancelRef.current.cancelled = true
      stopSpeaking()
    },
    [],
  )

  const go = useCallback(
    (delta: number) => {
      setRevealed(false)
      setPos((p) => Math.min(Math.max(p + delta, 0), order.length))
    },
    [order.length],
  )

  const grade = useCallback(
    (knewIt: boolean) => {
      if (!card) return
      const stars = getStars(card.id)
      if (knewIt) {
        setStars(card.id, Math.min(5, stars + 1))
        go(1)
        return
      }
      // Still learning: drop a star and see the card again a few cards later.
      setStars(card.id, Math.max(1, stars - 1))
      setOrder((o) => {
        const next = [...o]
        const [idx] = next.splice(pos, 1)
        next.splice(Math.min(pos + 3, next.length), 0, idx)
        return next
      })
      setRevealed(false)
    },
    [card, getStars, setStars, go, pos],
  )

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement
      if (el.closest('input, select, textarea')) return
      if (e.key === ' ' || e.key === 'Enter') {
        if (el.closest('button')) return // let the focused button handle it
        e.preventDefault()
        if (revealed) grade(true)
        else setRevealed(true)
      } else if (e.key === 'ArrowRight') go(1)
      else if (e.key === 'ArrowLeft') go(-1)
      else if (e.key === '1' && revealed) grade(false)
      else if (e.key === '2' && revealed) grade(true)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [go, grade, revealed])

  const restart = (shuffle: boolean) => {
    setOrder(shuffle ? shuffled(items.length) : items.map((_, i) => i))
    setIsShuffled(shuffle)
    setPos(0)
    setRevealed(false)
  }

  const progressPct = useMemo(
    () => (order.length ? Math.round((Math.min(pos, order.length) / order.length) * 100) : 0),
    [pos, order.length],
  )

  if (!items.length) return <div className="empty">No cards in this set.</div>

  return (
    <div className="flashcards">
      <div className="flashcard-options">
        <label className="flashcard-switch">
          <input
            type="checkbox"
            checked={autoPlay}
            onChange={(e) => {
              onChangeOptions({ flashcardAudio: e.target.checked })
              e.target.blur() // keep Space / arrow shortcuts working
            }}
          />
          <span>Play audio</span>
        </label>
        {hasPinyin && (
          <label className="flashcard-switch">
            <input
              type="checkbox"
              checked={showPinyin}
              onChange={(e) => {
              onChangeOptions({ flashcardPinyin: e.target.checked })
              e.target.blur() // keep Space / arrow shortcuts working
            }}
            />
            <span>Show pinyin</span>
          </label>
        )}
        <div style={{ flex: 1 }} />
        <button
          type="button"
          className={`btn btn-ghost flashcard-shuffle${isShuffled ? ' active' : ''}`}
          onClick={(e) => {
            restart(!isShuffled)
            e.currentTarget.blur()
          }}
          aria-pressed={isShuffled}
        >
          ⇄ Shuffle
        </button>
      </div>

      <div className="flashcard-progress" aria-hidden>
        <div style={{ width: `${progressPct}%` }} />
      </div>

      {done || !card ? (
        <div className="flashcard flashcard-done">
          <div className="flashcard-done-title">Deck complete</div>
          <p>You went through all {items.length} cards.</p>
          <div className="flashcard-actions">
            <button type="button" className="btn btn-secondary" onClick={() => restart(false)}>
              Start over
            </button>
            <button type="button" className="btn btn-primary" onClick={() => restart(true)}>
              Shuffle &amp; restart
            </button>
          </div>
        </div>
      ) : (
        <div
          className={`flashcard${revealed ? ' revealed' : ''}`}
          onClick={() => !revealed && setRevealed(true)}
          role="group"
          aria-label={`Card ${pos + 1} of ${order.length}`}
        >
          <div className="flashcard-top">
            <span className="flashcard-count">
              {pos + 1} / {order.length}
            </span>
            <span className="flashcard-stars" aria-label={`${getStars(card.id)} of 5 stars`}>
              {'★'.repeat(getStars(card.id))}
              <span className="dim">{'★'.repeat(5 - getStars(card.id))}</span>
            </span>
          </div>

          <div className="flashcard-front">
            <div className="flashcard-target" dir={rtl ? 'rtl' : undefined}>
              {card.target}
            </div>
            {hasPinyin && showPinyin ? (
              <div className="flashcard-pinyin" onClick={(e) => e.stopPropagation()}>
                <PinyinText pinyin={card.pinyin} segments={card.segments} glossary={glossary} />
              </div>
            ) : null}
            <button
              type="button"
              className={`btn-play flashcard-play${playing ? ' playing' : ''}`}
              title="Play audio"
              onClick={(e) => {
                e.stopPropagation()
                void play(card)
              }}
            >
              ▶
            </button>
          </div>

          {revealed ? (
            <div className="flashcard-back">
              <div className="flashcard-en">{card.en}</div>
              <div className="flashcard-actions" onClick={(e) => e.stopPropagation()}>
                <button type="button" className="btn btn-secondary" onClick={() => grade(false)}>
                  Still learning <kbd>1</kbd>
                </button>
                <button type="button" className="btn btn-primary" onClick={() => grade(true)}>
                  Got it <kbd>2</kbd>
                </button>
              </div>
            </div>
          ) : (
            <button
              type="button"
              className="btn btn-secondary flashcard-reveal"
              onClick={(e) => {
                e.stopPropagation()
                setRevealed(true)
              }}
            >
              Show translation <kbd>Space</kbd>
            </button>
          )}
        </div>
      )}

      <div className="flashcard-nav">
        <button type="button" className="btn btn-ghost" onClick={() => go(-1)} disabled={pos === 0}>
          ← Prev
        </button>
        <button type="button" className="btn btn-ghost" onClick={() => go(1)} disabled={done}>
          Skip →
        </button>
      </div>
    </div>
  )
}
