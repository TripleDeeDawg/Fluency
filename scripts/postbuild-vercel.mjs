/**
 * Vercel Hobby deploys cap around 100MB; Pro around 1GB.
 * Local MP3s under public/audio are ~550MB, so strip them from dist on Vercel.
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const audioOut = path.join(root, 'dist', 'audio')

if (process.env.VERCEL) {
  if (fs.existsSync(audioOut)) {
    fs.rmSync(audioOut, { recursive: true, force: true })
    console.log('Stripped dist/audio for Vercel deployment size limits.')
  } else {
    console.log('No dist/audio to strip.')
  }
}
