/**
 * Subproblem breakdown this script solves:
 *  1) Collect unique HyperLingua audioUrl values from island + vocab JSON
 *  2) Download each MP3 into public/audio/{locale}/{filename}.mp3 (resumable)
 *  3) Rewrite all audioUrl fields to local paths (/audio/...)
 *
 * Usage:
 *   node scripts/mirror-audio.mjs              # download + rewrite
 *   node scripts/mirror-audio.mjs --download   # download only
 *   node scripts/mirror-audio.mjs --rewrite    # rewrite JSON only (from map)
 *   node scripts/mirror-audio.mjs --concurrency=32
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { contentFiles } from './languages.mjs'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const root = path.resolve(__dirname, '..')
const contentDir = path.join(root, 'public', 'content')
const audioDir = path.join(root, 'public', 'audio')
const mapPath = path.join(root, 'public', 'audio', 'url-map.json')

const args = process.argv.slice(2)
const downloadOnly = args.includes('--download')
const rewriteOnly = args.includes('--rewrite')
const requestedLanguage = args.find((a) => a.startsWith('--language='))?.split('=')[1]
const CONTENT_FILES = requestedLanguage
  ? [`${requestedLanguage}.json`, `vocab-${requestedLanguage}.json`]
  : contentFiles()
const concurrency = Number(
  args.find((a) => a.startsWith('--concurrency='))?.split('=')[1] ?? 24,
)

function walkCollect(node, urls) {
  if (!node || typeof node !== 'object') return
  if (typeof node.audioUrl === 'string' && node.audioUrl) urls.add(node.audioUrl)
  for (const value of Object.values(node)) {
    if (Array.isArray(value)) value.forEach((item) => walkCollect(item, urls))
    else if (value && typeof value === 'object') walkCollect(value, urls)
  }
}

function localPathFor(remoteUrl) {
  const u = new URL(remoteUrl)
  // .../audio/ae/gc/fr-FR/219_6037_....mp3 → locale = fr-FR, file = basename
  const parts = u.pathname.split('/').filter(Boolean)
  const filename = parts.at(-1)
  const locale = parts.at(-2) // es-ES | fr-FR
  if (!filename || !locale || !filename.endsWith('.mp3')) {
    throw new Error(`Unexpected audio URL shape: ${remoteUrl}`)
  }
  const rel = `/audio/${locale}/${filename}`
  const abs = path.join(audioDir, locale, filename)
  return { rel, abs, locale, filename }
}

async function fetchWithRetry(url, tries = 4) {
  let lastErr
  for (let i = 0; i < tries; i++) {
    try {
      const res = await fetch(url, {
        headers: { Accept: 'audio/mpeg,audio/*,*/*' },
      })
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const buf = Buffer.from(await res.arrayBuffer())
      if (buf.length < 100) throw new Error(`Tiny file (${buf.length} bytes)`)
      return buf
    } catch (err) {
      lastErr = err
      await new Promise((r) => setTimeout(r, 400 * (i + 1)))
    }
  }
  throw lastErr
}

async function poolMap(items, limit, worker) {
  let index = 0
  let active = 0
  let failed = 0
  let done = 0
  const total = items.length
  const errors = []

  return new Promise((resolve) => {
    const next = () => {
      while (active < limit && index < items.length) {
        const item = items[index++]
        active++
        Promise.resolve()
          .then(() => worker(item))
          .catch((err) => {
            failed++
            errors.push({ url: item, error: String(err?.message ?? err) })
          })
          .finally(() => {
            active--
            done++
            if (done % 200 === 0 || done === total) {
              console.log(`  progress ${done}/${total} (failed ${failed})`)
            }
            if (done === total) resolve({ failed, errors })
            else next()
          })
      }
    }
    if (total === 0) resolve({ failed: 0, errors: [] })
    else next()
  })
}

function rewriteTree(node, urlMap) {
  if (!node || typeof node !== 'object') return 0
  let changed = 0
  if (typeof node.audioUrl === 'string' && node.audioUrl) {
    const mapped = urlMap[node.audioUrl]
    if (mapped && mapped !== node.audioUrl) {
      node.audioUrl = mapped
      changed++
    } else if (node.audioUrl.startsWith('https://audio.hyperlingua.app/')) {
      // derive local path even if map missing (file may exist)
      try {
        const { rel } = localPathFor(node.audioUrl)
        node.audioUrl = rel
        changed++
      } catch {
        /* keep remote */
      }
    }
  }
  for (const value of Object.values(node)) {
    if (Array.isArray(value)) value.forEach((item) => (changed += rewriteTree(item, urlMap)))
    else if (value && typeof value === 'object') changed += rewriteTree(value, urlMap)
  }
  return changed
}

async function main() {
  const urls = new Set()
  for (const file of CONTENT_FILES) {
    const full = path.join(contentDir, file)
    if (!fs.existsSync(full)) {
      console.warn('missing', file)
      continue
    }
    walkCollect(JSON.parse(fs.readFileSync(full, 'utf8')), urls)
  }

  const list = [...urls].filter((u) => u.startsWith('http'))
  console.log(`Found ${list.length} remote audio URLs`)

  const urlMap = fs.existsSync(mapPath)
    ? JSON.parse(fs.readFileSync(mapPath, 'utf8'))
    : {}

  if (!rewriteOnly) {
    fs.mkdirSync(audioDir, { recursive: true })
    const pending = []
    let skipped = 0
    for (const url of list) {
      const { abs, rel } = localPathFor(url)
      urlMap[url] = rel
      if (fs.existsSync(abs) && fs.statSync(abs).size > 100) {
        skipped++
        continue
      }
      pending.push(url)
    }
    console.log(`Already on disk: ${skipped}; to download: ${pending.length}`)
    console.log(`Concurrency: ${concurrency}`)

    const { failed, errors } = await poolMap(pending, concurrency, async (url) => {
      const { abs, locale } = localPathFor(url)
      fs.mkdirSync(path.join(audioDir, locale), { recursive: true })
      const buf = await fetchWithRetry(url)
      const tmp = `${abs}.part`
      fs.writeFileSync(tmp, buf)
      fs.renameSync(tmp, abs)
    })

    fs.writeFileSync(mapPath, JSON.stringify(urlMap, null, 0))
    if (errors.length) {
      fs.writeFileSync(
        path.join(audioDir, 'download-errors.json'),
        JSON.stringify(errors, null, 2),
      )
    }
    console.log(`Download finished. Failed: ${failed}`)
  }

  if (!downloadOnly) {
    let totalChanged = 0
    for (const file of CONTENT_FILES) {
      const full = path.join(contentDir, file)
      if (!fs.existsSync(full)) continue
      const data = JSON.parse(fs.readFileSync(full, 'utf8'))
      const changed = rewriteTree(data, urlMap)
      fs.writeFileSync(full, JSON.stringify(data))
      console.log(`Rewrote ${file}: ${changed} audioUrl fields`)
      totalChanged += changed
    }
    console.log(`Total rewritten fields: ${totalChanged}`)
  }

  // quick sanity: sample local files exist for rewritten paths
  const sampleRemote = list[0]
  if (sampleRemote) {
    const { abs, rel } = localPathFor(sampleRemote)
    console.log(`Sample local path ${rel} exists=${fs.existsSync(abs)}`)
  }
}

main().catch((err) => {
  console.error(err)
  process.exit(1)
})
