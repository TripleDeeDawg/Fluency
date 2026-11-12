/**
 * Audio hosting for Vercel.
 *
 * Default: MP3s committed under public/audio ship in dist/audio. Vercel's
 * 100MB / 15,000-file caps apply to CLI source uploads only; Git-connected
 * builds have no output-file limit.
 *
 * Opt out: set STRIP_AUDIO=1 to drop dist/audio (e.g. when deploying via the
 * `vercel` CLI). The app then falls back to browser TTS.
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const audioOut = path.join(root, 'dist', 'audio')

if (process.env.STRIP_AUDIO === '1') {
  if (fs.existsSync(audioOut)) {
    fs.rmSync(audioOut, { recursive: true, force: true })
    console.log('STRIP_AUDIO=1 — stripped dist/audio.')
  } else {
    console.log('STRIP_AUDIO=1 — no dist/audio to strip.')
  }
} else if (fs.existsSync(audioOut)) {
  const locales = fs.readdirSync(audioOut, { withFileTypes: true }).filter((d) => d.isDirectory())
  const counts = locales.map((d) => `${d.name}=${fs.readdirSync(path.join(audioOut, d.name)).length}`)
  console.log(`Bundled dist/audio (${counts.join(', ')}).`)
} else {
  console.warn('WARNING: no dist/audio — the app will fall back to browser TTS unless VITE_AUDIO_BASE_URL is set.')
}
