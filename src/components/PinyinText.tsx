import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import type { PinyinSegment } from '../types'

/**
 * Pinyin line. When `segments` are present, every word is clickable and shows
 * its characters and English meaning in a small bubble.
 */
export function PinyinText({
  pinyin,
  segments,
  glossary,
}: {
  pinyin?: string
  segments?: PinyinSegment[]
  glossary?: Record<string, string>
}) {
  const [active, setActive] = useState<number | null>(null)
  const rootRef = useRef<HTMLDivElement>(null)
  const glossRef = useRef<HTMLSpanElement>(null)
  const [shift, setShift] = useState(0)

  // Keep the bubble inside the viewport (it is centred under the word by default).
  useLayoutEffect(() => {
    const el = glossRef.current
    if (!el) return
    el.style.setProperty('--gloss-shift', '0px')
    const rect = el.getBoundingClientRect()
    const margin = 8
    let dx = 0
    if (rect.left < margin) dx = margin - rect.left
    else if (rect.right > window.innerWidth - margin) dx = window.innerWidth - margin - rect.right
    setShift(dx)
  }, [active])

  useEffect(() => {
    if (active === null) return
    const onDown = (e: PointerEvent) => {
      if (!rootRef.current?.contains(e.target as Node)) setActive(null)
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setActive(null)
    }
    document.addEventListener('pointerdown', onDown)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('pointerdown', onDown)
      document.removeEventListener('keydown', onKey)
    }
  }, [active])

  if (!segments?.length) {
    return pinyin ? (
      <div className="sentence-pinyin" lang="zh-Latn-pinyin">
        {pinyin}
      </div>
    ) : null
  }

  return (
    <div className="sentence-pinyin pinyin-interactive" lang="zh-Latn-pinyin" ref={rootRef}>
      {segments.map((seg, i) => {
        if (typeof seg === 'string') return <span key={i}>{seg}</span>
        const [py, zh] = seg
        const en = seg[2] ?? glossary?.[`${zh}|${py.toLowerCase()}`] ?? ''
        const open = active === i
        return (
          <span key={i} className="pinyin-word-wrap">
            <button
              type="button"
              className={`pinyin-word${open ? ' active' : ''}`}
              aria-expanded={open}
              aria-label={`${py}: ${en || 'no translation'}`}
              onClick={(e) => {
                // Don't let the click select or play the surrounding card.
                e.stopPropagation()
                setActive(open ? null : i)
              }}
            >
              {py}
            </button>
            {open ? (
              <span
                className="pinyin-gloss"
                role="tooltip"
                ref={glossRef}
                onClick={(e) => e.stopPropagation()}
                style={{ ['--gloss-shift' as string]: `${shift}px` }}
              >
                <span className="pinyin-gloss-zh" lang="zh-CN">
                  {zh}
                </span>
                <span className="pinyin-gloss-en">{en || 'No translation available'}</span>
              </span>
            ) : null}
          </span>
        )
      })}
    </div>
  )
}
