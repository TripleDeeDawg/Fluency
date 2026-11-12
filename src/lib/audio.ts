/** Prefer local MP3 audio under /audio/; fall back to Web Speech API TTS.
 * Never plays remote HyperLingua (or other http) URLs.
 */

let voicesReady: Promise<SpeechSynthesisVoice[]> | null = null
let currentAudio: HTMLAudioElement | null = null

/** Only allow same-origin local mirrored clips (/audio/...). */
export function resolveAudioUrl(url?: string | null): string | null {
  if (!url) return null
  if (url.startsWith('/audio/') && url.endsWith('.mp3')) return url
  return null
}

function loadVoices(): Promise<SpeechSynthesisVoice[]> {
  if (typeof window === 'undefined' || !window.speechSynthesis) {
    return Promise.resolve([])
  }
  if (!voicesReady) {
    voicesReady = new Promise((resolve) => {
      const existing = window.speechSynthesis.getVoices()
      if (existing.length) {
        resolve(existing)
        return
      }
      const onVoices = () => {
        window.speechSynthesis.removeEventListener('voiceschanged', onVoices)
        resolve(window.speechSynthesis.getVoices())
      }
      window.speechSynthesis.addEventListener('voiceschanged', onVoices)
      setTimeout(() => resolve(window.speechSynthesis.getVoices()), 800)
    })
  }
  return voicesReady
}

function normalizeLang(lang: string) {
  return lang.replace('_', '-')
}

function pickVoice(voices: SpeechSynthesisVoice[], lang: string): SpeechSynthesisVoice | null {
  const wanted = normalizeLang(lang).toLowerCase()
  const prefix = wanted.slice(0, 2)

  const scored = voices
    .map((v) => {
      const vl = normalizeLang(v.lang).toLowerCase()
      let score = 0
      if (vl === wanted) score += 100
      if (vl.startsWith(prefix)) score += 50
      if (v.localService) score += 10
      const name = v.name.toLowerCase()
      if (prefix === 'fr' && /(french|français|thomas|amelie|aurelie|marie|google français)/i.test(name))
        score += 20
      if (prefix === 'es' && /(spanish|español|jorge|monica|paulina|google español)/i.test(name))
        score += 20
      if (prefix === 'de' && /(german|deutsch|anna|helena|google deutsch)/i.test(name)) score += 20
      if (prefix === 'it' && /(italian|italiano|alice|luca|google italiano)/i.test(name)) score += 20
      if (prefix === 'ar' && /(arabic|عربي|maged|naayf|google العربية)/i.test(name)) score += 20
      if (prefix === 'ru' && /(russian|русский|milena|yuri|google русский)/i.test(name)) score += 20
      if (prefix === 'pt' && /(portuguese|português|luciana|google português)/i.test(name)) score += 20
      if (prefix === 'zh' && /(chinese|mandarin|中文|普通话|tingting|meijia|google 中文)/i.test(name))
        score += 20
      return { v, score }
    })
    .filter((x) => x.score >= 50)
    .sort((a, b) => b.score - a.score)

  return scored[0]?.v ?? null
}

export function stopSpeaking() {
  if (typeof window !== 'undefined' && window.speechSynthesis) {
    window.speechSynthesis.cancel()
  }
  if (currentAudio) {
    currentAudio.pause()
    currentAudio.src = ''
    currentAudio = null
  }
}

function playAudioUrl(url: string): Promise<void> {
  return new Promise((resolve, reject) => {
    stopSpeaking()
    const audio = new Audio(url)
    currentAudio = audio
    audio.onended = () => {
      if (currentAudio === audio) currentAudio = null
      resolve()
    }
    audio.onerror = () => {
      if (currentAudio === audio) currentAudio = null
      reject(new Error(`Failed to play audio: ${url}`))
    }
    void audio.play().catch(reject)
  })
}

async function speakTts(
  text: string,
  lang: string,
  options?: { rate?: number; pitch?: number },
): Promise<void> {
  if (typeof window === 'undefined' || !window.speechSynthesis) {
    console.warn('Speech synthesis not available')
    return
  }

  stopSpeaking()
  window.speechSynthesis.resume()
  const voices = await loadVoices()
  const voice = pickVoice(voices, lang)

  return new Promise((resolve, reject) => {
    const utter = new SpeechSynthesisUtterance(text)
    utter.lang = normalizeLang(lang)
    if (voice) {
      utter.voice = voice
      utter.lang = normalizeLang(voice.lang)
    }
    utter.rate = options?.rate ?? 0.92
    utter.pitch = options?.pitch ?? 1

    let settled = false
    const done = () => {
      if (settled) return
      settled = true
      resolve()
    }
    const fail = (e: SpeechSynthesisErrorEvent) => {
      if (e.error === 'interrupted' || e.error === 'canceled') done()
      else if (!settled) {
        settled = true
        reject(e)
      }
    }
    utter.onend = done
    utter.onerror = fail

    setTimeout(() => {
      window.speechSynthesis.speak(utter)
    }, 20)

    setTimeout(done, Math.max(4000, text.length * 120))
  })
}

export async function speak(
  text: string,
  lang: string,
  options?: { rate?: number; pitch?: number; audioUrl?: string | null },
): Promise<void> {
  const audioUrl = resolveAudioUrl(options?.audioUrl)
  if (audioUrl) {
    try {
      await playAudioUrl(audioUrl)
      return
    } catch (e) {
      console.warn('Audio failed, falling back to TTS', e)
    }
  }
  await speakTts(text, lang, options)
}

function sleep(ms: number) {
  return new Promise((r) => setTimeout(r, ms))
}

export async function speakWithRepetitions(
  text: string,
  lang: string,
  reps: number,
  pauseSeconds: number,
  signal?: { cancelled: boolean },
  audioUrl?: string | null,
): Promise<void> {
  for (let i = 0; i < reps; i++) {
    if (signal?.cancelled) return
    await speak(text, lang, { audioUrl })
    if (signal?.cancelled) return
    if (i < reps - 1 && pauseSeconds > 0) {
      await sleep(pauseSeconds * 1000)
    }
  }
}
